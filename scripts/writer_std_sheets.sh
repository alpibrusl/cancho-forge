#!/bin/sh
# The writer's `std` sheets (docs/request-step.md section 5): for each module of the standard library at the compiler this repository pins
# (`.cancho-rev`), its public signatures with the comments above them, as spike/r6/run.sh printed them for R-19. Data for the prompt, made from
# the compiler's own sources; Forge decides nothing with it. Run again when `.cancho-rev` moves; `--check` compares instead of writing (the gate).
# Usage: scripts/writer_std_sheets.sh <a cancho checkout> [--check]
set -u
cd "$(dirname "$0")/.." || exit 1
src=${1:?a cancho checkout}; rev=$(cat .cancho-rev)
out=writer/std; [ "${2:-}" = --check ] && { out=$(mktemp -d "${TMPDIR:-/tmp}/stdsheets.XXXXXX") || exit 2; }
mkdir -p "$out" || exit 2
git -C "$src" ls-tree --name-only "$rev" std/ | sed -n 's|^std/\([a-z_0-9]*\)\.cho$|\1|p' | while read -r m; do
  git -C "$src" show "$rev:std/$m.cho" | awk '/^[[:space:]]*\/\//{c=c $0 "\n"; next} /^[[:space:]]*pub (fn|type|enum|struct|const) /{printf "%s%s\n", c, $0} {c=""}' > "$out/$m.txt"
done
if [ "${2:-}" = --check ]; then diff -r writer/std "$out" > /dev/null; rc=$?; rm -rf "$out"; [ $rc = 0 ] && echo "ok   writer std sheets are the pinned compiler's" || echo "FAIL writer std sheets differ from the pinned compiler's"; exit $rc; fi
