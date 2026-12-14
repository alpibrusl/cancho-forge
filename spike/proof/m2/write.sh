#!/bin/bash
# M2, the writing (docs/acceptance-proof.md section 6): one proof an issue, from the issue and what its tools say of themselves, with the returns of
# section 3.2, run on the base commit in the suite's container. No patch is read here. A harness and an oracle; nothing Forge decides is in it.
# Usage: write.sh <set 1|2> <out dir> <writer: an executable that speaks workers/repo_request.cho's contract> <key file> [issue ...]
# Needs in $BIN: proof_prompt (this machine's), proof_run (Linux's). $IN: issues/N.md, texts-<set>/. $TOOLS: base-<set>/ (Linux's).
# One row an issue in results.tsv. It deletes nothing: an issue that was begun and has no row stops the run, because its replies were paid for.
# With RESUME=1 such an issue goes on from its last reply, which is judged as it is and not asked for again (a run whose container went away).
set -u
F=$(cd "$(dirname "$0")/../../.." && pwd); set_=$1; O=$2; W=$3; KEY=$4; shift 4
: "${BIN:?}" "${IN:?}" "${TOOLS:?}"; IMAGE=${IMAGE:-cancho-tools-suite:0.1.2}; MODEL=${MODEL:-claude-haiku-5-5}
STOP=${STOP:-1.85}   # USD: no issue starts once this is spent; one issue's worst case (6 calls) is under 0.15
mkdir -p "$O"; [ -f "$O/results.tsv" ] || printf 'issue\tending\ttries\tcalls\tusd\tcases\tcannot_say\tsha256\n' > "$O/results.tsv"

# USD of usage files: claude-haiku-5-5's prices of product-tools/prices.json (2026-10-14), the dearer ones for a prompt over 100,000 tokens
usd() {
  cat "$@" 2> /dev/null | jq -s 'map((.in+.cache_write+.cache_read) as $p
    | if $p > 100000 then (.in*0.5+.cache_write*0.625+.cache_read*0.05+.out*2.5) else (.in*0.1+.cache_write*0.125+.cache_read*0.01+.out*0.5) end)
    | add // 0 | . / 1000000'
}

# ask <dir with prompt.txt>: 0 when reply.txt is there
ask() {
  jq -nc --arg d "$1" --arg k "$KEY" --arg m "$MODEL" '{contract:"forge-worker/1",verb:"execute",request_id:"m2",task:{id:"m2",type:"repo.request",input:{}},
    grants:{execution_dir:$d,request:{key_file:$k,host:"api.anthropic.com",model:$m,max_tokens:16000}},limits:{timeout_ms:600000}}' | "$W" > "$1/answer.json"
  [ -s "$1/reply.txt" ]
}

# judge <dir> <issue>: the reply's proof on the base; the last line of verdict.txt is the verdict
judge() {
  if ! "$BIN/proof_prompt" cases "$1/reply.txt" "$IN/issues/$2.md" > "$1/cases.json"; then mv "$1/cases.json" "$1/verdict.txt"; return 1; fi
  mkdir -p "$1/work"
  docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 4g --user "$(id -u)" -e HOME=/tmp \
    -v "$BIN/proof_run:/proof_run:ro" -v "$TOOLS/base-$set_:/tools:ro" -v "$1/cases.json:/cases.json:ro" -v "$1/work:/out" "$IMAGE" \
    timeout 600 sh -c 'umask 022; mkdir /tmp/w; /proof_run /cases.json /tools /tmp/w base; rc=$?; cp /tmp/w/case-*.out /out/ 2> /dev/null; exit $rc' \
    > "$1/verdict.txt" 2>&1 < /dev/null
}

if [ $# = 0 ]; then if [ "$set_" = 1 ]; then set -- $(seq 93 111); else set -- $(seq 128 146); fi; fi
for n in "$@"; do
  grep -q "^$n	" "$O/results.tsv" && continue
  [ ! -e "$O/$n" ] || [ "${RESUME:-}" = 1 ] || { echo "STOPPED: $O/$n was begun and has no row"; exit 2; }
  spent=$(usd "$O"/*/try-*/usage.jsonl)
  if awk -v s="$spent" -v c=$STOP 'BEGIN{exit !(s >= c)}'; then echo "STOPPED before #$n: \$$spent spent"; break; fi
  d=$O/$n/try-1; mkdir -p "$d"; tries=1; end=; form=0; base=0
  while [ -d "$O/$n/try-$((tries+1))" ]; do
    case $(tail -1 "$O/$n/try-$tries/verdict.txt" | jq -r .verdict) in proof-unreadable|proof-line-missing) form=1 ;; *) base=1 ;; esac
    tries=$((tries+1)); d=$O/$n/try-$tries
  done
  [ -s "$d/prompt.txt" ] || "$BIN/proof_prompt" first "$F/prover" "$IN/issues/$n.md" "$IN/texts-$set_" > "$d/prompt.txt" || end=no-prompt
  while [ -z "$end" ]; do
    if [ ! -s "$d/reply.txt" ] && ! ask "$d"; then end=request-failed; break; fi
    if judge "$d" "$n"; then end=ok; break; fi
    rule=$(tail -1 "$d/verdict.txt" | jq -r .verdict 2> /dev/null)
    # a fault of the form and one found on the base are each given back once
    case $rule in
    proof-unreadable|proof-line-missing) [ $form = 0 ] || { end=$rule; break; }; form=1 ;;
    proof-passes-on-base|proof-wrong-about-today|proof-unsteady) [ $base = 0 ] || { end=$rule; break; }; base=1 ;;
    *) end=${rule:-no-verdict}; break ;;
    esac
    tries=$((tries+1)); e=$O/$n/try-$tries; mkdir "$e"
    "$BIN/proof_prompt" again "$F/prover" "$O/$n/try-1/prompt.txt" "$d/reply.txt" "$d/verdict.txt" "$d/work" > "$e/prompt.txt" || end=no-prompt
    d=$e
  done
  sha=-; cs=-; no=-
  if [ "$end" = ok ]; then
    cp "$d/cases.json" "$O/$n/proof.json"; sha=$(shasum -a 256 "$O/$n/proof.json" | cut -c1-64)
    cs=$(jq '.cases|length' "$O/$n/proof.json"); no=$(jq '[.not_covered[]?|select(.why=="cannot-say")]|length' "$O/$n/proof.json")
  fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$n" "${end:-no-verdict}" $tries "$(cat "$O/$n"/try-*/usage.jsonl 2> /dev/null | grep -c .)" \
    "$(usd "$O/$n"/try-*/usage.jsonl)" "$cs" "$no" "$sha" | tee -a "$O/results.tsv"
done
echo "spent \$$(usd "$O"/*/try-*/usage.jsonl)"
