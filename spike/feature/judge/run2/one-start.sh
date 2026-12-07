#!/bin/sh
# section 67: one start a step. A second start in the same run directory is refused here, at no cost.
if ls logs/*.log 2>/dev/null | xargs grep -l '"total_cost_usd"' 2>/dev/null | grep -q .; then echo "one start a step: not started again"; exit 1; fi
exec sh "$@"
