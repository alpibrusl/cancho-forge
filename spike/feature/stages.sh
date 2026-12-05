#!/bin/sh
# The stages before a build, started one after another as Forge names them (docs/feature-pipeline.md, section 26). This script
# decides nothing: it asks `forge feature next`, starts the operator's agent on what that prints, tells `forge feature ran`, and
# asks again, until Forge says `finished` or refuses. Which stage, which run, which files, when a question goes back and to whom,
# when to stop: all Forge's (src/feature_steer.cho).
# Usage: stages.sh <forge binary> <run dir, absolute: flow.tsv, roles/<stage>.md, in/> <agent command> [returns]
# The agent command is started in the run directory with three more words: the stage, `run` or `answer`, and a file holding the
# role's text followed by what `next` printed. It is the operator's: this script does not know what it is.
# With `-` for the agent command the script starts nothing: it writes the order, prints `order <file>` and `then <stage>`, and ends
# with status 3. Whoever has the agent starts it on that file, runs `forge feature ran <run dir> <stage>` (with `failed` after the stage when the agent did not end well), and starts this again.
# Exit 0: finished. 1: Forge refused (its lines are the last printed). 2: usage, or the agent could not be started. 3: see above.
set -u
forge=$1; run=$2; agent=$3; returns=${4:-}
[ -f "$run/flow.tsv" ] || { echo "no flow.tsv in $run"; exit 2; }
mkdir -p "$run/out" "$run/asks" "$run/orders" "$run/logs" || exit 2
i=$(ls "$run/orders" | grep -c '^[0-9]*\.txt$')
while :; do
  i=$((i + 1)); order=$run/orders/$i.txt
  "$forge" feature next "$run" ${returns:+returns=$returns} > "$order.next"; code=$?
  cat "$order.next"
  [ $code = 0 ] || exit 1
  first=$(head -1 "$order.next")
  case $first in
    finished) exit 0 ;;
    "run "*) kind=run; stage=${first#run }; stage=${stage%.*} ;;
    "answer "*) kind=answer; stage=${first#answer }; stage=${stage%% *} ;;
    *) echo "not a line this script knows: $first"; exit 2 ;;
  esac
  [ -f "$run/roles/$stage.md" ] || { echo "no role file roles/$stage.md"; exit 2; }
  { cat "$run/roles/$stage.md"; printf '\n---\nWhat Forge asks of this run (paths are under the run directory):\n\n'; cat "$order.next"; } > "$order"
  if [ "$agent" = - ]; then echo "order $order"; echo "then $stage"; exit 3; fi
  # a start that does not end well left nothing, whatever files are there (section 30): Forge is told so
  ended=""; ( cd "$run" && $agent "$stage" "$kind" "$order" ) > "$run/logs/$i.log" 2>&1 < /dev/null || { echo "the agent ended with status $?"; ended=failed; }
  "$forge" feature ran "$run" "$stage" $ended ${returns:+returns=$returns} || exit 1
  [ $i -lt 60 ] || { echo "sixty starts: stopped"; exit 1; }
done
