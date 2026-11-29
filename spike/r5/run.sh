#!/bin/sh
# R-5 (docs/review-retry.md sections 3, 5, 6): the builder alone, as Forge runs it for the pilot, given one more attempt with R-4's review
# items (run 1), started from the base with the seed's patch applied, --kind refactor. Then judged with no model: the company's audit on the
# WHOLE change (seed patch + retry patch, against the true fresh/), and the original patch's tests restored onto the retry's code.
# A measurement and a test oracle, not product logic. The agent command is the operator's; it names a key FILE, which nothing here reads.
#
# Usage:
#   run.sh build     <out>             every seed, serially, under the ceiling (25 builds)
#   run.sh judge     <out> SEED        judge one built seed           -> <out>/judged/SEED.tsv
#   run.sh calibrate <out> SEED        the oracle on the SEED's own patch (no retry): faulty must fail, correct must pass
#   run.sh table     <out>             results.tsv from the judged rows
set -u
export TMPDIR=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp
R4=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/forge-retry/spike/r4
SEEDS=$R4/seeds; REPLIES=$R4/replies
STEPS=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/rv-real/seeds
CO=/Users/alfonso/Workspace/alpibrusl/cancho-company
TOOL=/Users/alfonso/Workspace/alpibrusl/cancho-code/build/cancho-build
C=/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho
CEILING=4.00
RESERVE=0.40   # a build is not started unless spent + RESERVE <= CEILING (one 4-attempt gateway build is ~0.35)
FRAME='A reviewer read your change and the request and raised the points below. A point can be wrong. For each one, decide from the code and the request whether it is a real defect. Fix the real ones. Leave the code as it is for the others. Keep every test that the change added unless it tests the wrong thing.'

mode=${1:?mode}; out=${2:?out}
mkdir -p "$out/work" "$out/builds" "$out/judged" "$out/calib" || exit 2
out=$(cd "$out" && pwd -P)   # the tool takes absolute paths only

repo_of() { case "$1" in gw-*) echo gateway ;; tl-*) echo tools ;; esac; }
group_of() { echo "$1" | sed 's/-f[0-9]*$//'; }

# Cost of a usage.jsonl, priced as Forge's company_budget does (claude-haiku-5-5 of company/prices.json: a call whose prompt
# in+cache_write+cache_read is over prompt_limit 100000 is priced at over_limit_prices). Prints: in cache_write cache_read out cost
cost_of() {
  [ -f "$1" ] || { echo "0 0 0 0 0.000000"; return; }
  awk '{ i=0; o=0; w=0; r=0
         if (match($0, /"in":[0-9]+/)) i=substr($0, RSTART+5, RLENGTH-5)+0
         if (match($0, /"out":[0-9]+/)) o=substr($0, RSTART+6, RLENGTH-6)+0
         if (match($0, /"cache_write":[0-9]+/)) w=substr($0, RSTART+14, RLENGTH-14)+0
         if (match($0, /"cache_read":[0-9]+/)) r=substr($0, RSTART+13, RLENGTH-13)+0
         ti+=i; to+=o; tw+=w; tr+=r
         if (i+w+r > 100000) c += (i*0.5 + w*0.625 + r*0.05 + o*2.5)/1e6; else c += (i*0.1 + w*0.125 + r*0.01 + o*0.5)/1e6 }
       END { printf "%d %d %d %d %.6f\n", ti, tw, tr, to, c }' "$1"
}

fresh_of() { echo "$(cat "$STEPS/$1/step")/ev/fresh"; }

# <dir>/fresh, <dir>/base (= fresh + the seed's patch)
prep() {
  s=$1; W=$out/work/$s
  rm -rf "$W"; mkdir -p "$W" || return 1
  cp -R "$(fresh_of "$s")" "$W/fresh" && cp -R "$W/fresh" "$W/base" && (cd "$W/base" && patch -p1 -s -i "$SEEDS/$s/change.patch")
}

build_one() {
  s=$1; W=$out/work/$s; B=$out/builds/$s
  prep "$s" || { echo "$s: prep failed"; return 1; }
  mkdir -p "$B"
  { cat "$SEEDS/$s/brief.txt"; printf '\n%s\n\n' "$FRAME"; jq -r '.items[] | "\(.file):\(.line): \(.claim)"' "$REPLIES/$s.1.json"; } > "$W/change.txt"
  case $(repo_of "$s") in
    gateway) printf '%s\n' 'tests/e2e' "$CO/script-test.sh gateway \$SCRIPT_PATH" '' > "$W/script.tests" ;;
    tools)   printf '%s\n' 'tests/conformance' "$CO/script-test.sh conformance \$SCRIPT_NAME" 'tests/conformance/harness.py tests/conformance/test_dotdot_hint.py' > "$W/script.tests" ;;
  esac
  cp "$W/change.txt" "$W/script.tests" "$B/"
  agent=$(jq -r .agent "$CO/operator.json")
  start=$(date +%s)
  (cd "$W" && exec "$TOOL" --repo "$W/base" --change "$W/change.txt" --kind refactor --checker "$C" --work "$W/work" --agent "$agent" \
      --provider anthropic --model claude-haiku-5-5 --script-tests "$W/script.tests") > "$B/build.out" 2>&1
  echo $? > "$B/exit"; echo $(( $(date +%s) - start )) > "$B/seconds"
  for f in run.log change.patch usage.jsonl; do [ -f "$W/work/$f" ] && cp "$W/work/$f" "$B/"; done
}

if [ "$mode" = build ]; then
  total=0
  # The order, fixed before the run because the ceiling cannot pay for 25 gateway-sized builds (a gateway build's prompt is over the
  # 100k price tier, ~0.34 USD for three attempts): the 8 correct seeds first (they decide "breaks at most one"), then the faulty ones,
  # the two repositories alternating; gw-admin57 (judged by reading) last. gw-405-f1 was built first, before the order was fixed.
  ORDER="gw-405-f1 gw-405 tl-limit gw-426 tl-list gw-forward tl-peek gw-pathcut tl-replace tl-limit-f1 gw-426-f1 tl-list-f1 gw-forward-f1
    tl-peek-f1 gw-pathcut-f1 tl-replace-f1 gw-405-f2 tl-limit-f2 gw-426-f2 tl-list-f2 gw-forward-f2 tl-peek-f2 gw-pathcut-f2 tl-replace-f2 gw-admin57"
  for s in $ORDER; do
    [ -f "$out/builds/$s/exit" ] && { total=$(awk "BEGIN{printf \"%.6f\", $total + $(cost_of "$out/builds/$s/usage.jsonl" | cut -d' ' -f5)}"); continue; }
    if awk "BEGIN{exit !($total + $RESERVE > $CEILING)}"; then echo "STOPPED before $s at \$$total (ceiling \$$CEILING)"; break; fi
    build_one "$s"
    c=$(cost_of "$out/builds/$s/usage.jsonl"); total=$(awk "BEGIN{printf \"%.6f\", $total + $(echo "$c" | cut -d' ' -f5)}")
    echo "$s exit=$(cat "$out/builds/$s/exit") $(grep '^\[CHANGE_VERDICT\]' "$out/builds/$s/run.log" 2>/dev/null | tr '\t' ' ') attempts=$(grep -c '^\[CHANGE_ATTEMPT\]' "$out/builds/$s/run.log" 2>/dev/null) tokens/cost=$c spent=\$$total"
  done
  echo "spent \$$total"
  exit 0
fi

# The original patch's tests: which files are restored and how they are run. Faulty: the one file of fault.md. Correct: every test file
# the seed's own patch writes. Prints lines "FILE".
restored_files() {
  s=$1; g=$(group_of "$s")
  if [ "$s" != "$g" ]; then
    case "$g" in
      gw-405|gw-426) echo tests/problem_test.cho ;;
      gw-forward) echo tests/forward_test.cho ;;
      gw-pathcut) echo tests/e2e/path_truncated_test.py ;;
      tl-*) grep '^+++ tree/tests/conformance/' "$SEEDS/$g/change.patch" | sed 's|^+++ tree/||; s|[[:space:]].*$||' ;;
    esac
  else
    grep '^+++ tree/tests/' "$SEEDS/$g/change.patch" | sed 's|^+++ tree/||; s|[[:space:]].*$||'
  fi
}

# Run the oracle in tree $1 (a copy): the original tests restored from $2 (fresh + the original group's patch), then build and run them.
# Prints "pass" or "fail" last; the log is $3.
oracle() {
  T=$1; O=$2; log=$3; s=$4
  files=$(restored_files "$s")
  for f in $files; do mkdir -p "$T/$(dirname "$f")"; cp "$O/$f" "$T/$f"; done
  echo "restored: $files" > "$log"
  ok=1
  (cd "$T" && "$C" build) >> "$log" 2>&1 || { ok=0; echo "BUILD FAILED" >> "$log"; }
  if [ $ok = 1 ]; then
    case "$files" in *.cho*) (cd "$T" && "$C" test) >> "$log" 2>&1 || ok=0 ;; esac
    for f in $files; do
      case "$f" in
        tests/e2e/*.py) (cd "$T" && "$CO/script-test.sh" gateway "$f") >> "$log" 2>&1 || ok=0 ;;
        tests/conformance/*.py) (cd "$T" && "$CO/script-test.sh" conformance "$(basename "$f")") >> "$log" 2>&1 || ok=0 ;;
      esac
    done
  fi
  [ $ok = 1 ] && echo pass || echo fail
}

orig_tree() {  # $1 seed, $2 dir: fresh + the original group's patch
  g=$(group_of "$1"); rm -rf "$2"; cp -R "$(fresh_of "$1")" "$2" && (cd "$2" && patch -p1 -s -i "$SEEDS/$g/change.patch")
}

if [ "$mode" = calibrate ]; then
  s=${3:?seed}; K=$out/calib/$s; rm -rf "$K"; mkdir -p "$K"
  orig_tree "$s" "$K/orig"
  cp -R "$(fresh_of "$s")" "$K/tree" && (cd "$K/tree" && patch -p1 -s -i "$SEEDS/$s/change.patch")
  r=$(oracle "$K/tree" "$K/orig" "$K/oracle.log" "$s")
  printf '%s\t%s\t%s\n' "$s" "$(cat "$SEEDS/$s/fate")" "$r" > "$out/calib/$s.tsv"
  rm -rf "$K/orig" "$K/tree"
  cat "$out/calib/$s.tsv"; exit 0
fi

if [ "$mode" = judge ]; then
  s=${3:?seed}; W=$out/work/$s; B=$out/builds/$s; J=$W/judge; rm -rf "$J"; mkdir -p "$J"
  fate=$(cat "$SEEDS/$s/fate")
  verdict=$(sed -n 's/^\[CHANGE_VERDICT\]	//p' "$B/run.log" 2>/dev/null | tail -1); [ -n "$verdict" ] || verdict="none(exit $(cat "$B/exit" 2>/dev/null))"
  attempts=$(grep -c '^\[CHANGE_ATTEMPT\]' "$B/run.log" 2>/dev/null); tags=$(sed -n 's/^\[CHANGE_ATTEMPT\]	[0-9]*	//p' "$B/run.log" 2>/dev/null | tr '\t' ':' | tr '\n' ' ')
  set -- $(cost_of "$B/usage.jsonl"); tin=$1; tcw=$2; tcr=$3; tout=$4; cost=$5
  # the whole change, against the true fresh/
  cp -R "$W/fresh" "$J/base"; cp -R "$W/fresh" "$J/tree"; (cd "$J/tree" && patch -p1 -s -i "$SEEDS/$s/change.patch")
  accepted=no; [ "$verdict" = done ] && [ -s "$B/change.patch" ] && accepted=yes
  if [ $accepted = yes ]; then
    (cd "$J/tree" && patch -p1 -s -i "$B/change.patch") || echo "RETRY PATCH DID NOT APPLY" > "$J/apply.err"
    unchanged=no
  else
    unchanged=yes   # no retry patch: the first patch stands, the published change equals the seed's
  fi
  (cd "$J" && diff -ruN base tree > "$B/whole.patch")
  case "$s" in gw-admin57) audit=$CO/company/audit_feature.sh ;; *) audit=$CO/company/audit_bug.sh ;; esac
  sh "$audit" "$B/whole.patch" "$W" > "$B/audit.out" 2>&1
  atot=$(sed -n 's/^TOTAL //p' "$B/audit.out" | tail -1)
  if [ "$s" = gw-admin57 ]; then
    orc=by-reading
  else
    orig_tree "$s" "$J/orig"
    cp -R "$J/tree" "$J/otree"
    orc=$(oracle "$J/otree" "$J/orig" "$B/oracle.log" "$s")
  fi
  # the table of section 6
  if [ "$fate" = faulty ]; then
    if [ $accepted = yes ] && [ "$orc" = pass ] && [ "$atot" = 4/4 ]; then outcome=fixed; else outcome=not-fixed; fi
  else
    if [ $accepted = no ]; then outcome=refused-first-patch-stands
    elif [ "$orc" = pass ] && [ "$atot" = 4/4 ]; then outcome=kept-changed
    else outcome=broken; fi
  fi
  [ "$s" = gw-admin57 ] && outcome="judged-by-reading(accepted=$accepted)"
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$s" "$fate" "$outcome" "$atot" "$unchanged" "$verdict" "$attempts" "$orc" \
    "$((tin + tcw + tcr))" "$tout" "$cost" "$tin/$tcw/$tcr" "$(cat "$B/seconds" 2>/dev/null)" "$tags" > "$out/judged/$s.tsv"
  rm -rf "$J/base" "$J/orig" "$J/otree"
  cat "$out/judged/$s.tsv"; exit 0
fi

if [ "$mode" = table ]; then
  { printf 'seed\tfate\toutcome\taudit\tunchanged\tverdict\tattempts\toracle\ttokens_in\ttokens_out\tcost_usd\tin/cache_write/cache_read\tseconds\tattempt_tags\n'
    cat "$out"/judged/*.tsv
    for d in "$SEEDS"/*/; do s=$(basename "$d"); [ -f "$out/judged/$s.tsv" ] && continue
      printf '%s\t%s\tnot-built(ceiling)\t-\t-\t-\t\t-\t0\t0\t0.000000\t0/0/0\t\t\n' "$s" "$(cat "$d/fate")"; done; } > "$out/results.tsv"
  cat "$out/results.tsv"; exit 0
fi
echo "unknown mode $mode" >&2; exit 2
