#!/bin/sh
# An agent command for stages.sh that gives each stage the operator's agent for it (docs/feature-pipeline.md, section 33): the
# stages named in STAGE_ASK_STAGES (apart by spaces) get one question and one answer (agent-ask.sh), every other stage the
# agent with tools: agent-claude.sh, or with STAGE_TOOL_AGENT=cancho cancho's own (agent-cancho.sh; section 42). The operator's
# choice, no part of Forge.
here=$(dirname "$0")
case " ${STAGE_ASK_STAGES:-} " in
  *" $1 "*) exec sh "$here/agent-ask.sh" "$@" ;;
  *) exec sh "$here/agent-${STAGE_TOOL_AGENT:-claude}.sh" "$@" ;;
esac
