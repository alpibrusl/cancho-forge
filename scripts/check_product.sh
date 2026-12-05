#!/bin/sh
# `forge product issue` end to end (docs/product-folder.md section 3). The oracle is outside the program: the exit status and the
# output of the forge binary on product directories made here with printf.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho scripts/check_product.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
scratch=$1
fail=0
if $C build src/*.cho --std -o "$scratch/forge"; then
  F="$scratch/forge"
  run() {
    name=$1; code=$2; want=$3; shift 3
    "$@" > "$scratch/out" 2> "$scratch/err"; rc=$?
    if [ "$rc" -eq "$code" ] && { [ "$want" = "-" ] || [ "$(cat "$scratch/out")" = "$want" ]; }; then
      echo "ok   product: $name"
    else
      echo "FAIL product: $name (exit $rc, wanted $code)"; cat "$scratch/out"; fail=1
    fi
  }
  p=$scratch/p; mkdir -p "$p/forge"
  run "siblings-missing: a product with no forge/siblings.tsv" 1 "refusal: siblings-missing" "$F" product issue "$p" compiler
  printf 'compiler\tacme/lang\tneeds\tdraft\ntools\tacme/tools\tbeside\topen\nrobot\tacme/robot\tfeeds\tnone\n' > "$p/forge/siblings.tsv"
  run "draft: the issue is written as a file and waits" 0 "draft acme/lang" "$F" product issue "$p" compiler
  run "open" 0 "open acme/tools" "$F" product issue "$p" tools
  run "sibling-issues-closed" 1 "refusal: sibling-issues-closed" "$F" product issue "$p" robot
  run "sibling-unknown: a repository the product does not name" 1 "refusal: sibling-unknown" "$F" product issue "$p" elsewhere
  before=$(ls -R "$p" | cksum)
  printf 'compiler\tacme/lang\tneeds\n' > "$scratch/bad.tsv"; mkdir -p "$scratch/q/forge"; cp "$scratch/bad.tsv" "$scratch/q/forge/siblings.tsv"
  run "siblings-invalid" 1 "refusal: siblings-invalid" "$F" product issue "$scratch/q" compiler
  awk 'BEGIN { for (i = 0; i < 5000; i++) printf "x" }' > "$scratch/q/forge/siblings.tsv"
  run "siblings-missing: over 4,096 bytes" 1 "refusal: siblings-missing" "$F" product issue "$scratch/q" compiler
  run "a path that is not absolute: path-invalid" 2 "refusal: path-invalid" "$F" product issue p compiler
  run "no sibling is usage" 2 "" "$F" product issue "$p"
  run "an empty sibling is usage" 2 "" "$F" product issue "$p" ""
  if [ "$(ls -R "$p" | cksum)" = "$before" ]; then echo "ok   product: nothing is written"; else echo "FAIL product: the product directory changed"; fail=1; fi
else
  echo "FAIL product: the forge binary did not build"; fail=1
fi
exit $fail
