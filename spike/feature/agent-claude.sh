#!/bin/sh
# An agent command for stages.sh (docs/feature-pipeline.md, section 29): the command-line Claude, headless, started in the run's
# directory on one order. It is the operator's choice of agent and no part of Forge; a measurement's tool.
# stages.sh adds three words: <stage> <run|answer> <order file>.
# From the environment (the operator's):
#   STAGE_SETTINGS  a settings file for the agent; it says how the key is read (a command that prints it: the key is never an
#                   argument here and never printed)
#   STAGE_MODEL     the model's name
#   STAGE_BUDGET    the most one start may spend, USD
#   STAGE_TOTAL     the most all the starts of this run may spend, USD: what the logs of the starts before say was spent is taken
#                   from it, and a start with nothing left is not made (status 1)
#   STAGE_READ      directories outside the run's the agent may read (the checkout, the patterns), apart by spaces
#   STAGE_RUN       programs it may run besides the plain tools named below (the compiler, the forge binary), apart by spaces
#   STAGE_TMP       its TMPDIR
# Its standard output (one JSON object: the last message, the turns, the tokens) is what stages.sh keeps as the start's log.
set -u
stage=$1; kind=$2; order=$3
budget=${STAGE_BUDGET:-2}
if [ -n "${STAGE_TOTAL:-}" ]; then
  spent=$(cat logs/*.log 2> /dev/null | grep '^{' | jq -s '[.[].total_cost_usd // 0] | add // 0')
  budget=$(awk -v t="$STAGE_TOTAL" -v s="${spent:-0}" -v b="$budget" 'BEGIN { l = t - s; if (l < b) b = l; printf "%.2f", b }')
  if awk -v b="$budget" 'BEGIN { exit !(b < 0.05) }'; then echo "nothing is left of the run's $STAGE_TOTAL USD (spent $spent)"; exit 1; fi
fi
tools="Read Write Edit Glob Grep"
for p in python3 mkdir cp ls cat head tail sed awk wc grep diff sort cmp ${STAGE_RUN:-}; do tools="$tools Bash($p:*)"; done
dirs=""; for d in ${STAGE_READ:-}; do dirs="$dirs --add-dir $d"; done
exec env -i HOME="$HOME" PATH="$PATH" USER="${USER:-}" TERM=xterm TMPDIR="${STAGE_TMP:-/tmp}" \
  claude -p "Your working directory is the run directory. Read the file $order and do exactly what it says. That file is your whole instruction. About your shell: each command you run must be ONE plain command with absolute paths. No cd, no variable set before a command, no loops, no commands joined by ; or && or |, no redirection: those are refused. Write files with the Write tool, not with the shell. TMPDIR is set already." \
  --bare --settings "$STAGE_SETTINGS" --permission-mode acceptEdits $dirs --allowedTools "$tools" \
  --max-budget-usd "$budget" --model "$STAGE_MODEL" --output-format json
