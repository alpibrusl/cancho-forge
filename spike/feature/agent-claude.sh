#!/bin/sh
# An agent command for stages.sh (docs/feature-pipeline.md, section 29): the command-line Claude, headless, started in the run's
# directory on one order. It is the operator's choice of agent and no part of Forge; a measurement's tool.
# stages.sh adds three words: <stage> <run|answer> <order file>.
# From the environment (the operator's):
#   STAGE_SETTINGS  a settings file for the agent; it says how the key is read (a command that prints it: the key is never an
#                   argument here and never printed)
#   STAGE_MODEL     the model's name
#   STAGE_BUDGET    the most one start may spend, USD
#   STAGE_READ      directories outside the run's the agent may read (the checkout, the patterns), apart by spaces
#   STAGE_RUN       programs it may run besides python3, mkdir, cp and ls (the compiler, the forge binary), apart by spaces
#   STAGE_TMP       its TMPDIR
# Its standard output (one JSON object: the last message, the turns, the tokens) is what stages.sh keeps as the start's log.
set -u
stage=$1; kind=$2; order=$3
tools="Read Write Edit Glob Grep Bash(python3:*) Bash(mkdir:*) Bash(cp:*) Bash(ls:*)"
for p in ${STAGE_RUN:-}; do tools="$tools Bash($p:*)"; done
dirs=""; for d in ${STAGE_READ:-}; do dirs="$dirs --add-dir $d"; done
exec env -i HOME="$HOME" PATH="$PATH" USER="${USER:-}" TERM=xterm TMPDIR="${STAGE_TMP:-/tmp}" \
  claude -p "Your working directory is the run directory. Read the file $order and do exactly what it says. That file is your whole instruction." \
  --bare --settings "$STAGE_SETTINGS" --permission-mode acceptEdits $dirs --allowedTools "$tools" \
  --max-budget-usd "${STAGE_BUDGET:-2}" --model "$STAGE_MODEL" --output-format json
