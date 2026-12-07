#!/bin/sh
# Makes a run directory for the judge stage alone (docs/feature-pipeline.md, section 65): the flow, the role, and a set's
# requests, cut and stubs as they were when the set was built. A measurement's tool; no part of Forge.
# Usage: start.sh <run dir, absolute, not there yet> <set: webcam2 | webcam3 | markers> [step: section 67, one step a start]
set -eu
here=$(cd "$(dirname "$0")" && pwd); run=$1; set_=$2; step=${3:-}
[ ! -e "$run" ] || { echo "$run is there already"; exit 2; }
mkdir -p "$run/set/proofs" "$run/spec" "$run/stub/src" "$run/judge/ref/src"
cp "$here/flow.tsv" "$run/"; cp -R "$here/roles" "$run/"
case $set_ in
  webcam2) s=$here/../webcam2/run1; cp "$s/build/cut.tsv" "$run/set/cut.tsv"; cp "$s/stages/spec/"*.md "$run/spec/"
           for f in "$s/stages/stub/src/"*.cho.txt; do cp "$f" "$run/stub/src/$(basename "$f" .txt)"; done ;;
  webcam3) s=$here/../webcam3/run1; cp "$s/stages/cut.tsv" "$run/set/cut.tsv"; cp "$s/stages/spec/"*.md "$run/spec/"
           cp "$s/stages/stub/xhci_iso.cho.txt" "$run/stub/src/xhci_iso.cho" ;;
  markers) s=$here/../markers/run1; cp "$here/../markers/in/cut.tsv" "$run/set/cut.tsv"; cp "$s/stages/spec/"*.md "$run/spec/"
           for f in "$s/stages/stub/src/"*.cho.txt; do cp "$f" "$run/stub/src/$(basename "$f" .txt)"; done ;;
  *) echo "no set $set_"; exit 2 ;;
esac
if [ -n "$step" ]; then mkdir -p "$run/in"; printf '%s\n' "$step" > "$run/in/step.txt"; fi
