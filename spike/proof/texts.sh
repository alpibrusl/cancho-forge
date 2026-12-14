#!/bin/sh
# What each tool says of itself, as the proof step shows it: texts.sh <raw dir: TOOL.skill, TOOL.introspect> <reference.md> <out dir>. One file a
# tool: its skill without the compiler's authority report, its section of the reference, its introspect without what the skill already says.
set -e
mkdir -p "$3"; : > "$3/tools.txt"
for s in "$1"/*.skill; do
  t=$(basename "$s" .skill); echo "$t" >> "$3/tools.txt"
  { echo "--- $t skill"; sed '/^## Authority/,$d' "$s"
    echo "--- the reference, its part on $t"; awk -v h="### \`$t\`" 'index($0,h)==1{p=1;print;next} /^##/{p=0} p' "$2"
    echo "--- $t introspect (its schemas and limits; then its flags, each with its JSON pointer)"; jq -c '{limits,guarantees,exit_codes,schemas}' "$1/$t.introspect"
    jq -r '.flags|to_entries[]|"/flags/\(.key) \(.value|tojson)"' "$1/$t.introspect"; } > "$3/$t.txt"
done
