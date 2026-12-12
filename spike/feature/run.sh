#!/bin/sh
# The host steps of a feature, put to the builder one after another (docs/feature-pipeline.md, section 8). A measurement, not product
# logic. Each step's issue is the request as it is: no writer. A step is built in a staging repository (src/, tests/) that starts as
# <seed> and grows by each accepted change; then its held-out test, which the builder was never shown, is run on the result.
# Usage: run.sh <set dir: issues/NN.md, proofs/*_proofNN_test.cho, [cut.tsv]> <seed dir> <cancho> <cancho-build> <operator.json> <ceiling USD> <out dir>
# The agent's command line (and so the key's path) is read from the operator file and never printed.
#
# What a step needs (section 21). <set dir>/cut.tsv (or needs.tsv, its older name), when it is there, is the cut's:
# `step<TAB>NN,NN` (or `-`) and, in cut.tsv, `<TAB>module` (section 23, which this script does not read), the earlier steps a
# step's own code uses. A step is built only when every one of them is done (accepted, held-out test passed); else its row says
# `skipped (needs NN)` and nothing is paid. A held-out test may call more than the step does: what it calls is read from the test
# itself (`module.name(`) and from the requests (the first request with `fn name` under the module of its held-out test), and when a
# step it calls is not done the row's proof is `unjudged (needs NN)`, not `fail`.
# KIND=<bug|feature|refactor|rename> (default feature; section 63): the kind the build tool is told the change is. A bug's added test must fail on the code before it.
# FRESH=<n> (default 1): a step the build tool leaves stuck is put again that many times, each from a fresh start (a new work
# directory, no refusals carried over). The attempts column then reads `4+2` (four in the first, two in the second).
set -u
set_=$1; seed=$2; cancho=$3; build=$4; operator=$5; ceiling=$6; out=$7
pin=0.1; pout=0.5   # claude-haiku-5-5, USD per million tokens, the pilot's company/prices.json
spent() { awk -v pi=$pin -v po=$pout '{ i=$0; sub(/.*"in":/, "", i); sub(/[,}].*/, "", i); o=$0; sub(/.*"out":/, "", o); sub(/[,}].*/, "", o); c+=(i*pi+o*po)/1000000 } END { printf "%.6f", c+0 }' "$1" 2> /dev/null || echo 0; }
agent=$(jq -r .agent "$operator")
# FIRST=<tokens>: the builder's first output limit, in place of the operator's (the agent takes the last --max-tokens it is given; section 15)
[ -n "${FIRST:-}" ] && agent="$agent --max-tokens $FIRST"
fresh=${FRESH:-1}
mkdir -p "$out" || exit 2
# FORGE=<forge binary> (section 23): the set is put to `forge feature check` first, and a set it refuses is not built at all
if [ -n "${FORGE:-}" ]; then
  case $set_ in /*) abs=$set_ ;; *) abs=$(pwd)/$set_ ;; esac
  "$FORGE" feature check "$abs" bound="${BOUND:-12000}" > "$out/check.out" 2>&1 || { cat "$out/check.out"; echo "REFUSED by forge feature check: nothing is built"; exit 1; }
fi
repo=$out/repo; [ -d "$repo" ] || { cp -r "$seed" "$repo"; git -C "$repo" init -q; git -C "$repo" -c user.name=forge -c user.email=forge@example.invalid add -A; git -C "$repo" -c user.name=forge -c user.email=forge@example.invalid commit -qm seed; }
tsv=$out/results.tsv; [ -f "$tsv" ] || printf 'step\tbuild\tattempts\tproof\tusd\n' > "$tsv"; total=0
needs=$set_/cut.tsv; [ -f "$needs" ] || needs=$set_/needs.tsv

# is_done <step>: its row says accepted and pass
is_done() { awk -F'\t' -v s="$1" '$1 == s && $2 == "accepted" && $4 == "pass" { f = 1 } END { exit !f }' "$tsv"; }
# first_missing <steps, comma separated or ->: prints the first that is not done, or nothing
first_missing() { for s in $(printf '%s' "$1" | tr ',' ' '); do [ "$s" = - ] && continue; is_done "$s" || { printf '%s' "$s"; return; }; done; }
# module_of <step>: the module its held-out test is named for (<module>_proofNN_test.cho)
module_of() { p=$(ls "$set_"/proofs/*_proof"$1"_test.cho 2> /dev/null | head -1); [ -n "$p" ] && basename "$p" | sed "s/_proof$1_test\.cho\$//"; }
# where a function is first asked for: `module.name<TAB>step`, one line each, from the requests in order
fmap=$out/functions.tsv
if [ -f "$needs" ] && [ ! -f "$fmap" ]; then
  for issue in "$set_"/issues/*.md; do n=$(basename "$issue" .md); m=$(module_of "$n"); [ -n "$m" ] || continue
    sed -n 's/^\(pub \)\{0,1\}fn \([A-Za-z_][A-Za-z0-9_]*\).*/\2/p' "$issue" | while read -r f; do printf '%s.%s\t%s\n' "$m" "$f" "$n"; done
  done | awk -F'\t' '!seen[$1]++' > "$fmap"
fi
# proof_needs <step> <proof file>: the steps, other than this one, whose functions the held-out test calls
proof_needs() { grep -o '[a-z_][a-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*(' "$2" | tr -d '(' | sort -u | while read -r c; do awk -F'\t' -v c="$c" -v me="$1" '$1 == c && $2 != me { print $2 }' "$fmap"; done | sort -u | tr '\n' ','; }

for issue in "$set_"/issues/*.md; do
  n=$(basename "$issue" .md); d=$out/$n
  grep -q "^$n	" "$tsv" && continue
  if awk "BEGIN{exit !($total >= $ceiling)}"; then echo "STOPPED at the ceiling \$$total"; break; fi
  rm -rf "$d"; mkdir -p "$d"; cp "$issue" "$d/change.txt"
  # a bound on a request's size (docs/feature-pipeline.md, section 13): over it, nothing is paid for
  if [ "$(wc -c < "$issue")" -gt "${BOUND:-12000}" ]; then printf '%s\trefused (request-too-large)\t0\t-\t0\n' "$n" >> "$tsv"; continue; fi
  # what the step's own code needs, by the cut: one not done, and the step is not built
  if [ -f "$needs" ]; then
    miss=$(first_missing "$(awk -F'\t' -v s="$n" '$1 == s { print $2 }' "$needs")")
    if [ -n "$miss" ]; then printf '%s\tskipped (needs %s)\t0\t-\t0\n' "$n" "$miss" >> "$tsv"; continue; fi
  fi
  try=0; attempts=""; u=0; code=1
  while :; do
    try=$((try + 1)); w=$d/work; [ $try -gt 1 ] && w=$d/work$try; log=$d/build.log; [ $try -gt 1 ] && log=$d/build$try.log
    "$build" --repo "$repo" --change "$d/change.txt" --kind "${KIND:-feature}" --checker "$cancho" --work "$w" --agent "$agent" --provider anthropic --model claude-haiku-5-5 > "$log" 2>&1
    code=$?; u=$(awk "BEGIN{printf \"%.6f\", $u + $(spent "$w/usage.jsonl")}")
    a=$(grep -c '^\[CHANGE_ATTEMPT\]' "$log"); attempts="${attempts:+$attempts+}$a"
    # only a build left stuck (every attempt refused) is put again; a provider's failure or a time limit is not
    if [ $code = 0 ] || [ $try -gt "$fresh" ] || ! grep -q '^\[CHANGE_VERDICT\]	stuck' "$log"; then break; fi
  done
  total=$(awk "BEGIN{printf \"%.6f\", $total + $u}"); proof=-
  if [ $code = 0 ] && grep -q '^\[CHANGE_VERDICT\]	done' "$log"; then
    b=accepted; cp "$w/change.patch" "$d/change.patch"
    ( cd "$repo" && patch -s -p1 < "$d/change.patch" ) > "$d/apply.out" 2>&1 || b="accepted, patch did not apply"
    git -C "$repo" -c user.name=forge -c user.email=forge@example.invalid add -A; git -C "$repo" -c user.name=forge -c user.email=forge@example.invalid commit -qm "step $n"
    p=$(ls "$set_"/proofs/*_proof${n}_test.cho)
    pmiss=""; [ -f "$needs" ] && pmiss=$(first_missing "$(proof_needs "$n" "$p")")
    if [ -n "$pmiss" ]; then proof="unjudged (needs $pmiss)"
    else
      # the judge: the held-out test, in a copy
      j=$d/judge; rm -rf "$j"; cp -r "$repo" "$j"; rm -rf "$j/.git"; cp "$p" "$j/tests/"
      ( cd "$j" && "$cancho" test --std "tests/$(basename "$p")" src/*.cho ) > "$d/judge.out" 2>&1
      if grep -q '^test result: ok' "$d/judge.out"; then proof=pass; else proof=fail; fi
    fi
  else w_=$(grep '^\[CHANGE_ATTEMPT\]' "$log" | tail -1 | cut -f4 | cut -c1-40); [ -n "$w_" ] || w_=$(grep '^\[CHANGE_ATTEMPT\]' "$log" | tail -1 | cut -f3 | cut -c1-40); b="refused ($w_)"; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$n" "$b" "$attempts" "$proof" "$u" >> "$tsv"
  # STOP=1 (section 19): a step that is not built ends the run (the crude form, for a set with no needs.tsv)
  if [ -n "${STOP:-}" ] && [ "$b" != accepted ]; then echo "STOPPED after step $n, which was not built"; break; fi
done
echo "spent \$$total"
