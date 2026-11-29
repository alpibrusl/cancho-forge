#!/bin/sh
# R-4 (cancho-forge docs/review-step.md section 9b): the product's review worker (workers/repo_review, the one Forge runs, its prompt unchanged) on
# real builder patches of the pilot (fate: merged by a person = correct; gateway issue 57 = faulty) and on faulty variants written by another author
# (fate proven by a test of the original failing on the variant's code). The brief is the change step's change.txt: what Forge gives the review
# since the 2026-11-29 fix. A measurement and a test oracle, not product logic. The key file is passed by path; nothing here reads it.
# The seeds, the 75 replies and their grades (grades.tsv per item, grades-replies.tsv per reply: labels by a separate model grader with the rubric of
# docs/review-step.md section 9b, each TRUE/FALSE with its evidence) are beside this file.
# Usage: run.sh <worker> <key file> <seeds dir> <runs per seed> <ceiling USD> <out dir, empty>
set -u
wk=${1:?worker}; key=${2:?key}; seeds=${3:?seeds}; runs=${4:?runs}; ceiling=${5:?ceiling}; out=${6:?out}
pin=0.1; pout=0.5   # claude-haiku-5-5, USD per million tokens, cancho-company/company/prices.json (fetched 2026-10-14)
mkdir -p "$out" || exit 2
tsv=$out/results.tsv
printf 'seed\trun\tfate\tverdict\titems\tin\tout\tcost_usd\n' > "$tsv"
total=0
r=1
while [ "$r" -le "$runs" ]; do
  for d in "$seeds"/*/; do
    id=$(basename "$d")
    if awk "BEGIN{exit !($total >= $ceiling)}"; then echo "STOPPED at the ceiling \$$total"; break 2; fi
    ev=$out/ev/$id.$r; mkdir -p "$ev"
    cp "$d/brief.txt" "$d/change.patch" "$ev/"
    printf '{"contract":"forge-worker/1","verb":"execute","request_id":"r-%s","task":{"id":"t-%s","type":"repo.review","input":{}},"grants":{"execution_dir":"%s","review":{"key_file":"%s","host":"api.anthropic.com","model":"claude-haiku-5-5","max_tokens":8192,"max_diff_bytes":65536}},"limits":{"timeout_ms":300000}}' \
      "$id.$r" "$id.$r" "$ev" "$key" | "$wk" > "$ev/answer.json" 2> "$ev/worker.err"
    verdict=none; items=0; tin=0; tout=0; cost=0
    if [ -f "$ev/usage.jsonl" ]; then
      tin=$(sed -n 's/.*"in":\([0-9]*\).*/\1/p' "$ev/usage.jsonl" | tail -1); tout=$(sed -n 's/.*"out":\([0-9]*\).*/\1/p' "$ev/usage.jsonl" | tail -1)
      cost=$(awk "BEGIN{printf \"%.6f\", (${tin:-0} * $pin + ${tout:-0} * $pout) / 1000000}")
      total=$(awk "BEGIN{printf \"%.6f\", $total + $cost}")
    fi
    if [ -f "$ev/reply.txt" ]; then
      verdict=$(tr -d '\n' < "$ev/reply.txt" | sed -n 's/^[[:space:]]*{"verdict":"\([a-z]*\)".*/\1/p'); [ -n "$verdict" ] || verdict=unparsed
      items=$(grep -o '"claim"' "$ev/reply.txt" | wc -l | tr -d ' ')
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$id" "$r" "$(cat "$d/fate")" "$verdict" "$items" "${tin:-0}" "${tout:-0}" "$cost" >> "$tsv"
    echo "$id run $r fate=$(cat "$d/fate") verdict=$verdict items=$items spent=\$$total"
  done
  r=$((r + 1))
done
awk -F'\t' 'NR>1 { n++; if ($3=="correct") { c++; if ($4=="approve") ca++; if ($4=="concerns") cc++ } else { f++; if ($4=="approve") fa++; if ($4=="concerns") fc++ } if ($4!="approve" && $4!="concerns") bad++ }
  END { printf "calls %d  correct: approve %d, concerns %d of %d  faulty: concerns %d, approve %d of %d  no verdict %d\n", n, ca+0, cc+0, c+0, fc+0, fa+0, f+0, bad+0 }' "$tsv"
echo "spent \$$total (Haiku 5.5 at \$$pin / \$$pout per million in/out)"
