#!/bin/bash
# M3's judge (docs/request-step.md section 9): for one issue, the commit Forge published on its scratch checkout (`forge/*`), or the base
# (86552ca) when the argument is `base`: cancho-tools' CI as `.github/workflows/ci.yml` at the base runs it, every step that can run on
# this Mac, then the issue's hidden proof (the trial's, `cancho-bin/scratch/backlog/found/<id>.patch`) applied and run as the trial's
# check-main.sh ran it. Prints one line per CI step (`ok`/`FAIL`) and `proof rc=<n>`. An oracle only; nothing Forge decides is in it.
# Usage: spike/m3/judge.sh <scratch directory of run.sh> <issue>|base
set -u
M=$1; n=$2; here=$(cd "$(dirname "$0")" && pwd)
B=/Users/alfonso/Workspace/alpibrusl/cancho-bin; L=/Users/alfonso/Workspace/alpibrusl/cancho-company
export TMPDIR=$B/scratch/tmp CANCHO=$B/cancho-d44389e2/bin/cancho CANCHO_PACKAGES=$B/cancho-d44389e2/packages
export PATH=$B/cancho-d44389e2/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
W=$M/judge-$n; rm -rf "$W"
if [ "$n" = base ]; then
  git clone -q "$L/checkouts/tools" "$W" && git -C "$W" checkout -q 86552ca || exit 1
else
  br=$(git -C "$M/ck-$n" for-each-ref --format='%(refname:short)' 'refs/heads/forge/*' | head -1)
  [ -n "$br" ] || { echo "$n no-branch"; exit 1; }
  git clone -q "$M/ck-$n" "$W" && git -C "$W" checkout -q "$br" || exit 1
  echo "$n branch $br $(git -C "$W" log -1 --format=%h) on $(git -C "$W" merge-base HEAD 86552ca | cut -c1-7)"
fi
cd "$W" || exit 1
step() { # name, command...
  name=$1; shift
  if "$@" > "$W.$name.log" 2>&1; then echo "$n ok   $name"; else echo "$n FAIL $name"; fi
}
step fmt cancho fmt --check contract tools tests generated server dev
step build cancho build
step test cancho test
mkdir -p build/dev
step dev sh -c 'for p in manifest package mcp variant run_build schemas demo_race site; do cancho build "dev/$p.cho" dev/lib/*.cho contract/*.cho --std -o "build/dev/$p" || exit 1; done'
step schemas build/dev/schemas --check
step manifest build/dev/manifest --cancho "$CANCHO" --check
step demo_race build/dev/demo_race --build "$PWD/build" --check
step package build/dev/package --cancho "$CANCHO" --check
step mcp build/dev/mcp --check
step site build/dev/site --build "$PWD/build" --out "$W.site"
# the conformance suite: a test counts only if it passes on the base on this Mac (base-conformance-fails.txt lists those that do not)
python3 -W ignore -m unittest discover -s tests/conformance -v > "$W.conformance.log" 2>&1
grep -E '^(FAIL|ERROR): ' "$W.conformance.log" | sed 's/^[A-Z]*: //' | sort > "$W.conformance.fails"
new=$(comm -23 "$W.conformance.fails" "$here/base-conformance-fails.txt")
if [ -z "$new" ] && grep -q '^Ran ' "$W.conformance.log"; then echo "$n ok   conformance"; else echo "$n FAIL conformance $(printf '%s' "$new" | tr '\n' ';' | cut -c1-300)"; fi
# the table-scan mutants without the cost gate (callgrind, Linux only): on the base exactly one mutant then survives, the one only the cost
# gate kills; the check fails if any other mutant survives or a mutant's site is gone (BAD SITE)
sed '/("cost", \["test_cli_lookup.Cost"\]),/d' scripts/cli_mutants.py > "$W.mutants.py"
cp "$W.mutants.py" scripts/cli_mutants_m3.py && env JOBS=4 python3 scripts/cli_mutants_m3.py --check > "$W.mutants.log" 2>&1; rm -f scripts/cli_mutants_m3.py
wrong=$(grep -E '^(SURVIVED|BAD SITE)' "$W.mutants.log" | grep -v '^SURVIVED  cli index_of: reads the table from the start for each entry (as it used to)  \[\]$')
if [ -z "$wrong" ] && grep -q '^unmutated: pass' "$W.mutants.log" && grep -q ' mutants, ' "$W.mutants.log"; then echo "$n ok   mutants"; else echo "$n FAIL mutants $(printf '%s' "$wrong" | tr '\n' ';' | cut -c1-200)"; fi
[ "$n" = base ] && exit 0
case $n in 93|94|95) id=a/0$((n - 92)) ;; 9[6-9]|100|101) id=b/0$((n - 95)) ;; 10[2-6]) id=c/0$((n - 101)) ;; 10[7-9]|11[01]) id=d/0$((n - 106)) ;; esac
p=$B/scratch/backlog/found/$id.patch
# the proof is one new file; it is written under a name of its own, so a test the builder named the same cannot hide it or be run instead
[ "$(grep -c '^+++ ' "$p")" = 1 ] && grep -q '^--- /dev/null' "$p" || { echo "$n proof NOT-ONE-NEW-FILE ($id)"; exit 0; }
f=tests/conformance/test_m3_proof_$(echo $id | tr / _).py
[ ! -e "$f" ] || { echo "$n proof NAME-TAKEN ($id)"; exit 0; }
sed -n '/^@@ /,$p' "$p" | grep '^+' | sed 's/^+//' > "$f"
"$L/script-test.sh" conformance "$(basename "$f")" > "$W.proof.log" 2>&1; rc=$?
echo "$n proof rc=$rc ($id) $(grep -E '^(FAIL|ERROR):|^Ran|^OK' "$W.proof.log" | head -3 | tr '\n' ' ' | cut -c1-160)"
