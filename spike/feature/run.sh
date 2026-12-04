#!/bin/sh
# The host steps of a feature, put to the builder one after another (docs/feature-pipeline.md, section 8). A measurement, not product
# logic. Each step's issue is the request as it is: no writer. A step is built in a staging repository (src/, tests/) that starts as
# <seed> and grows by each accepted change; then its held-out test, which the builder was never shown, is run on the result.
# Usage: run.sh <set dir: issues/NN.md, proofs/*_proofNN_test.cho> <seed dir> <cancho> <cancho-build> <operator.json> <ceiling USD> <out dir>
# The agent's command line (and so the key's path) is read from the operator file and never printed.
set -u
set_=$1; seed=$2; cancho=$3; build=$4; operator=$5; ceiling=$6; out=$7
pin=0.1; pout=0.5   # claude-haiku-5-5, USD per million tokens, the pilot's company/prices.json
spent() { awk -v pi=$pin -v po=$pout '{ i=$0; sub(/.*"in":/, "", i); sub(/[,}].*/, "", i); o=$0; sub(/.*"out":/, "", o); sub(/[,}].*/, "", o); c+=(i*pi+o*po)/1000000 } END { printf "%.6f", c+0 }' "$1" 2> /dev/null || echo 0; }
agent=$(jq -r .agent "$operator")
# FIRST=<tokens>: the builder's first output limit, in place of the operator's (the agent takes the last --max-tokens it is given; section 15)
[ -n "${FIRST:-}" ] && agent="$agent --max-tokens $FIRST"
mkdir -p "$out" || exit 2
repo=$out/repo; [ -d "$repo" ] || { cp -r "$seed" "$repo"; git -C "$repo" init -q; git -C "$repo" -c user.name=forge -c user.email=forge@example.invalid add -A; git -C "$repo" -c user.name=forge -c user.email=forge@example.invalid commit -qm seed; }
tsv=$out/results.tsv; [ -f "$tsv" ] || printf 'step\tbuild\tattempts\tproof\tusd\n' > "$tsv"; total=0
for issue in "$set_"/issues/*.md; do
  n=$(basename "$issue" .md); d=$out/$n
  grep -q "^$n	" "$tsv" && continue
  if awk "BEGIN{exit !($total >= $ceiling)}"; then echo "STOPPED at the ceiling \$$total"; break; fi
  rm -rf "$d"; mkdir -p "$d"; cp "$issue" "$d/change.txt"
  # a bound on a request's size (docs/feature-pipeline.md, section 13): over it, nothing is paid for
  if [ "$(wc -c < "$issue")" -gt "${BOUND:-12000}" ]; then printf '%s\trefused (request-too-large)\t0\t-\t0\n' "$n" >> "$tsv"; continue; fi
  "$build" --repo "$repo" --change "$d/change.txt" --kind feature --checker "$cancho" --work "$d/work" --agent "$agent" --provider anthropic --model claude-haiku-5-5 > "$d/build.log" 2>&1
  code=$?; u=$(spent "$d/work/usage.jsonl"); total=$(awk "BEGIN{printf \"%.6f\", $total + $u}")
  attempts=$(grep -c '^\[CHANGE_ATTEMPT\]' "$d/build.log"); proof=-
  if [ $code = 0 ] && grep -q '^\[CHANGE_VERDICT\]	done' "$d/build.log"; then
    b=accepted; cp "$d/work/change.patch" "$d/change.patch"
    ( cd "$repo" && patch -s -p1 < "$d/change.patch" ) > "$d/apply.out" 2>&1 || b="accepted, patch did not apply"
    git -C "$repo" -c user.name=forge -c user.email=forge@example.invalid add -A; git -C "$repo" -c user.name=forge -c user.email=forge@example.invalid commit -qm "step $n"
    # the judge: the held-out test, in a copy
    j=$d/judge; rm -rf "$j"; cp -r "$repo" "$j"; rm -rf "$j/.git"; p=$(ls "$set_"/proofs/*_proof${n}_test.cho); cp "$p" "$j/tests/"
    ( cd "$j" && "$cancho" test --std "tests/$(basename "$p")" src/*.cho ) > "$d/judge.out" 2>&1
    if grep -q '^test result: ok' "$d/judge.out"; then proof=pass; else proof=fail; fi
  else w=$(grep '^\[CHANGE_ATTEMPT\]' "$d/build.log" | tail -1 | cut -f4 | cut -c1-40); [ -n "$w" ] || w=$(grep '^\[CHANGE_ATTEMPT\]' "$d/build.log" | tail -1 | cut -f3 | cut -c1-40); b="refused ($w)"; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$n" "$b" "$attempts" "$proof" "$u" >> "$tsv"
  # STOP=1 (section 19): a step that is not built ends the run, since the harness does not know which later steps need it
  if [ -n "${STOP:-}" ] && [ "$b" != accepted ]; then echo "STOPPED after step $n, which was not built"; break; fi
done
echo "spent \$$total"
