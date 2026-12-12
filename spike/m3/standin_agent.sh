#!/bin/sh
# The replay's builder agent (spike/m3/run.sh, MODE=replay): a stand-in for scripts/cancho-agent.sh that calls no model and changes nothing,
# so every attempt ends without a patch and the run reaches the cap rule at $0. A test fixture, not product logic.
exit 0
