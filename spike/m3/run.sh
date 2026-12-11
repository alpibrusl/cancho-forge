#!/bin/bash
# M3, writer and builder (docs/request-step.md section 9): one scratch company per trial issue, made from the live cancho-tools company's
# manifest with the `request` step put before `fix` in the `bug` flow and the `pr` step taken out (nothing is pushed: the clone's remote is
# a path that does not exist). Each company is driven by `forge company tick` until its change is published, abandoned, or held for a
# person; a `cap:` item is decided by cap-waiting.md section 3's rule, as the trial's operator did, and nothing else is decided.
# The writer's replies are M2 again's (`replies/`, paid for there: $2.109370), answered by the replay writer, so the request each builder
# gets is the one M2 again measured. MODE=replay also replaces the builder's agent with a stand-in that calls no model ($0); MODE=paid runs
# the live agent (cancho-code 992d600, the trial's). Cap $8 for the whole run, pilot included: an issue starts only if the spend so far plus
# $1.30 (the trial's dearest change, #109, $1.28) stays under it. The spend is Forge's journals. A harness and an oracle: nothing Forge
# decides is in it.
# Usage: MODE=replay|paid ISSUES="95 109 ..." SPENT=<so far> spike/m3/run.sh <scratch directory>
set -u
here=$(cd "$(dirname "$0")" && pwd); F=$(cd "$here/../.." && pwd)
M=$1; mkdir -p "$M/workers" || exit 1
MODE=${MODE:?MODE=replay or MODE=paid}
C=${CANCHO:-cancho}
L=/Users/alfonso/Workspace/alpibrusl/cancho-company
O=$L/operator-tools.json
CAP=8.00; WORST=1.30; NOW=now=2026-12-11
cd "$F"
if [ ! -x "$M/forge" ]; then
  . scripts/packages.sh; libs=$(ls src/*.cho | grep -v '/main\.cho$')
  $C build src/*.cho --std -o "$M/forge" || exit 1
  for w in repo_change check_guard repo_publish; do $C build workers/$w.cho $libs --std -o "$M/workers/$w" || exit 1; done
  $C build workers/repo_review.cho $libs spike/lib/dns.cho vendor/cancho-code/*.cho $PKG/http-client/*.cho $PKG/tls/*.cho $PKG/x509/*.cho --std -o "$M/workers/repo_review" || exit 1
fi
# the writer: M2 again's replies, replayed (spike/m2/replay_writer.sh reads replies/ beside itself)
cp spike/m2/replay_writer.sh "$M/workers/repo_request" && chmod +x "$M/workers/repo_request" && rm -rf "$M/workers/replies" && cp -R "$here/replies" "$M/workers/replies" || exit 1
agent=""; [ "$MODE" = replay ] && agent="/bin/sh $here/standin_agent.sh"
# the checks run script tests through ../script-test.sh, beside the company directory: copied here with its sandbox profiles
cp "$L/script-test.sh" "$L/script-test.sb" "$L/script-test-loopback.sb" "$M/" || exit 1
total=${SPENT:-0}
[ -f "$M/results.tsv" ] || printf 'issue\tending\tusd\tticks\tdecisions\tbranch\n' > "$M/results.tsv"
for n in ${ISSUES:-$(seq 93 111)}; do
  if awk -v t="$total" -v w="$WORST" -v c="$CAP" 'BEGIN{exit !(t + w > c)}'; then echo "STOPPED before #$n: \$$total spent"; break; fi
  co="$M/co-$n"; ck="$M/ck-$n"; rm -rf "$co" "$ck"; mkdir -p "$co/changes" || exit 1
  # the step directories the operator makes (Forge has no mkdir): the one change's four steps
  for s in request fix review publish; do mkdir -p "$co/steps/chg-0001.$s/ev" || exit 1; done
  : > "$co/company.journal"
  # the checkout: the trial's base as main; origin is the allow-listed GitHub URL (publish checks it) and its push URL a path that does not
  # exist, so no step can push anywhere
  git clone -q "$L/checkouts/tools" "$ck" && git -C "$ck" checkout -q -B main 86552ca && git -C "$ck" update-ref refs/remotes/origin/main 86552ca \
    && git -C "$ck" remote set-url origin https://github.com/alpibrusl/cancho-tools \
    && git -C "$ck" config remote.origin.pushurl "$M/no-such-remote" || exit 1
  jq -s '.' "$here/issues/$n.json" > "$co.issues.json" && printf '[]\n' > "$co.prs.json" || exit 1
  jq --arg w "$M/workers" --arg ck "$ck" --arg sheets "$F/writer" --arg env "$F/spike/r6/env/tools.md" --arg agent "$agent" \
     --arg iss "$co.issues.json" --arg prs "$co.prs.json" '{
    workers: $w, tools: .tools, checker: .checker, agent: (if $agent == "" then .agent else $agent end),
    check_timeout_ms: .check_timeout_ms, build_timeout_ms: .build_timeout_ms, admit_authors: .admit_authors, registry: .registry,
    repos: {tools: (.repos.tools | .checkout = $ck | .script_tests.env = $env)},
    review: .review, auto_publish: .auto_publish, github: .github, sense: {tools: {issues: $iss, prs: $prs}},
    request: {worker: "repo_request", provider: .review.provider, model: .review.model, key_file: .review.key_file,
              host: .review.host, max_tokens: 16000, sheets: $sheets}}' "$O" > "$co.op.json" || exit 2
  jq '.roles += ["writer"] | .flows.bug = ([{id: "request", role: "writer", task_type: "repo.request", needs: [],
        input: "Write the change request for the builder."}] + (.flows.bug | map(select(.id != "pr"))
        | map(if .task_type == "repo.change" then .needs = ["request"] else . end)))' "$L/product-tools/company.json" > "$co/company.json" || exit 2
  cp "$L/product-tools/prices.json" "$L"/product-tools/audit_*.sh "$co/" || exit 2   # the checks the flows name, beside the manifest
  ticks=0; decisions=""; approved=0; hard=0
  while [ $ticks -lt ${MAX_TICKS:-30} ]; do
    ticks=$((ticks + 1)); before=$(wc -l < "$co/company.journal" 2>/dev/null || echo 0)
    "$M/forge" company tick "$co" "$co.op.json" "$NOW" >> "$co/tick.log" 2>&1; echo "tick $ticks exit $?" >> "$co/tick.log"
    grep '"task":"chg-0001.publish"' "$co/company.journal" | grep -q 'step.accepted' && break
    # the harness's own bound, whatever Forge's cap does: this issue at most $WORST, the run at most $CAP
    now_usd=$(grep 'company.spend.recorded' "$co/company.journal" | jq -s 'map(.cost_micro) | add // 0 | . / 1000000')
    if awk -v u="$now_usd" -v t="$total" -v w="$WORST" -v c="$CAP" 'BEGIN{exit !(u > w || t + u > c)}'; then
      decisions="${decisions}HARD-STOP "; hard=1; break
    fi
    after=$(wc -l < "$co/company.journal" 2>/dev/null || echo 0)
    [ "$after" -gt "$before" ] && continue
    item=$("$M/forge" company waiting "$co" 2>/dev/null | grep '^cap:chg-0001 ' | head -1)
    [ -n "$item" ] || break
    facts=$(printf '%s' "$item" | sed 's/^.*detail=//')
    if printf '%s' "$item" | grep -q 'last=change-stuck' && printf '%s' "$item" | grep -q ' patch=0$'; then
      "$M/forge" company decide "$co" abandon:chg-0001 approved "cap rule: stuck with no patch ($facts)" >> "$co/tick.log" 2>&1; decisions="${decisions}abandon "; break
    elif [ $approved = 0 ]; then
      "$M/forge" company decide "$co" cap:chg-0001 approved "cap rule: a patch refused late, one more start ($facts)" >> "$co/tick.log" 2>&1; decisions="${decisions}cap "; approved=1
    else
      "$M/forge" company decide "$co" abandon:chg-0001 approved "cap rule: at the cap a second time ($facts)" >> "$co/tick.log" 2>&1; decisions="${decisions}abandon "; break
    fi
  done
  usd=$(grep 'company.spend.recorded' "$co/company.journal" 2>/dev/null | jq -s 'map(.cost_micro) | add // 0 | . / 1000000')
  total=$(awk -v t="$total" -v u="$usd" 'BEGIN{printf "%.6f", t + u}')
  branch=$(git -C "$ck" for-each-ref --format='%(refname:short)' 'refs/heads/forge/*' | head -1)
  ending=$("$M/forge" company status "$co" 2>/dev/null | grep -E '^chg-0001(\.[a-z]+)? ' | tr '\n' ';' | tr -s ' ' | cut -c1-300)
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$n" "$ending" "$usd" "$ticks" "${decisions:-none}" "${branch:-none}" | tee -a "$M/results.tsv"
  [ $hard = 1 ] && { echo "STOPPED after #$n: the harness's bound was reached"; break; }
done
echo "spent \$$total"
