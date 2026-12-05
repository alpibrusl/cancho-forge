#!/bin/sh
# One page that shows a feature's stages (docs/feature-pipeline.md section 37): docs/feature-board.html with what
# `forge feature board <run-dir>` prints put inside it, so the file opens from disk with no server. A viewing tool: it decides
# nothing and Forge does not need it.
# Usage: feature-board.sh <forge binary> <run dir> <out.html> [returns] [watch]
#   returns  the bound on returns the run is under (default Forge's)
#   watch    write the page again every 3 seconds until stopped, and have the page reload itself every 5
set -u
forge=$1; run=$2; out=$3; returns=${4:-}; watch=${5:-}
[ "$returns" = watch ] && { watch=watch; returns=""; }
page=$(dirname "$0")/../docs/feature-board.html
once() {
  "$forge" feature board "$run" ${returns:+returns=$returns} > "$out.json" 2> /dev/null || { echo "forge refused: $(cat "$out.json")"; return 1; }
  awk -v json="$out.json" -v from="$run" -v watch="$watch" '
    /^\/\*BOARD\*\/$/ { printf "window.BOARD = "; while ((getline line < json) > 0) { gsub(/<\//, "<\\/", line); print line } gsub(/[\\"]/, "", from); printf "window.BOARD_FROM = \"%s\";\n", from; next }
    /^<!--REFRESH-->$/ { if (watch != "") print "<meta http-equiv=\"refresh\" content=\"5\">"; next }
    { print }' "$page" > "$out.tmp" && mv "$out.tmp" "$out"
}
once || exit 1
[ -n "$watch" ] || { rm -f "$out.json"; echo "$out"; exit 0; }
echo "$out (written again every 3 seconds; stop with Ctrl-C)"
while sleep 3; do once; done
