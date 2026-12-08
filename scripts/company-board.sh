#!/bin/sh
# One page that shows a company (docs/company-board.md section 2): docs/company-board.html with what `forge company board
# <company-dir>` prints put inside it, so the file opens from disk with no server. A viewing tool: it decides nothing and Forge does
# not need it. The operator's timer runs it after each tick.
# Usage: company-board.sh <forge binary> <company dir> <out.html>
set -u
[ $# -eq 3 ] || { echo "usage: company-board.sh <forge binary> <company dir> <out.html>" >&2; exit 2; }
forge=$1; co=$2; out=$3
page=$(dirname "$0")/../docs/company-board.html
"$forge" company board "$co" > "$out.json" 2> /dev/null || { echo "forge refused: $(cat "$out.json")"; rm -f "$out.json"; exit 1; }
awk -v json="$out.json" -v from="$co" '
  /^\/\*BOARD\*\/$/ { printf "window.BOARD = "; while ((getline line < json) > 0) { gsub(/<\//, "<\\/", line); print line } gsub(/[\\"]/, "", from); printf "window.BOARD_FROM = \"%s\";\n", from; next }
  /^<!--REFRESH-->$/ { next }
  { print }' "$page" > "$out.tmp" && mv "$out.tmp" "$out"
rm -f "$out.json"
echo "$out"
