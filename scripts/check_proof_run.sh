#!/bin/sh
# The acceptance proof's runner (workers/proof_run.cho; docs/acceptance-proof.md section 3.0): its authority report against the checked-in
# one (docs/authority-proof-run.txt), then the program built and run against stand-in tools by tests/conformance/proof_run.sh, and the
# case files of spike/proof read by it (each must be of the form). And the proof step's text (workers/proof_prompt.cho), the same way.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or a build failed.
# Usage: CANCHO=path/to/cancho scripts/check_proof_run.sh <scratch directory, empty, a path with no component that starts with a dash>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
scratch=$1
fail=0
libs=$(ls src/*.cho | grep -v '/main\.cho$')
tr="$scratch/pr"; mkdir "$tr" "$tr/run" || exit 1
# The runner's authority report is its review artefact (docs/authority-proof-run.txt); a change that widens it changes that file in
# the same commit and says so in the message.
$C authority workers/proof_run.cho $libs --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$tr/authority.txt"
if cmp -s "$tr/authority.txt" docs/authority-proof-run.txt; then
  echo "ok   proof runner authority: the report is the checked-in one"
else
  echo "FAIL proof runner authority: differs from docs/authority-proof-run.txt"; diff docs/authority-proof-run.txt "$tr/authority.txt"; fail=1
fi
$C check workers/proof_run.cho $libs --std || fail=1
if $C build workers/proof_run.cho $libs --std -o "$tr/proof_run"; then
  sh tests/conformance/proof_run.sh "$tr/proof_run" "$tr/run" > "$tr/out" || fail=1
  cat "$tr/out"
  if grep -q '^FAIL ' "$tr/out"; then fail=1; fi
  # Each case file of M0 is of the form: with no tool to start, the runner gets past the form and ends `proof-unavailable` (3), not 2.
  mkdir "$tr/none"
  for p in spike/proof/cases/*/*.json; do
    w=$(mktemp -d "$tr/w.XXXXXX"); "$tr/proof_run" "$PWD/$p" "$tr/none" "$w" change > "$tr/o"; rc=$?
    [ "$rc" = 3 ] || { echo "FAIL proof runner: $p ended $rc: $(tail -1 "$tr/o")"; fail=1; }
  done
else
  echo "FAIL proof runner: did not build"
  fail=1
fi
# The proof step's text (workers/proof_prompt.cho): its authority report, then each mode, with the runner's verdict given back.
$C authority workers/proof_prompt.cho $libs --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$tr/authority-prompt.txt"
if cmp -s "$tr/authority-prompt.txt" docs/authority-proof-prompt.txt; then
  echo "ok   proof step authority: the report is the checked-in one"
else
  echo "FAIL proof step authority: differs from docs/authority-proof-prompt.txt"; diff docs/authority-proof-prompt.txt "$tr/authority-prompt.txt"; fail=1
fi
mkdir "$tr/prompt"
if [ -x "$tr/proof_run" ] && $C build workers/proof_prompt.cho $libs --std -o "$tr/proof_prompt"; then
  sh tests/conformance/proof_prompt.sh "$tr/proof_prompt" "$tr/proof_run" "$PWD/prover" "$tr/prompt" > "$tr/out2" || fail=1
  cat "$tr/out2"
  if grep -q '^FAIL ' "$tr/out2"; then fail=1; fi
else
  echo "FAIL proof step: did not build"
  fail=1
fi
exit "$fail"
