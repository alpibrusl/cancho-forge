#!/bin/sh
# Makes a run directory for this case (docs/feature-pipeline.md, section 63): the flow, the roles, what the stages are handed, and the directories the stages write
# into. The tools' `write` makes a file and never a directory, and a stage cannot make one: a directory a role names must be there before the first start.
# A measurement's tool; no part of Forge.  Usage: start.sh <run dir, absolute, not there yet>
set -eu
here=$(cd "$(dirname "$0")" && pwd); run=$1
[ ! -e "$run" ] || { echo "$run is there already"; exit 2; }
mkdir -p "$run/set" "$run/spec" "$run/stub/src" "$run/stub/tests"
cp "$here/flow.tsv" "$run/"; cp -R "$here/roles" "$here/in" "$run/"   # roles/<stage>.files, where there is one, names what a one-question stage is shown
cp "$here/in/cut.tsv" "$run/set/cut.tsv"   # the cut is given: no cut stage runs (section 63)
