#!/bin/sh
# each proof applied alone to the clean clone and run: it must fail (exit not 0)
export TMPDIR=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp CANCHO=/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho CANCHO_PACKAGES=/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/packages
R=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/r19; S=/Users/alfonso/Workspace/alpibrusl/cancho-company/script-test.sh
mkdir -p $R/verify
for repo in tools gateway; do
  cd $R/find-$repo || exit 1
  for p in $R/find-$repo-proofs/*.patch; do
    n=$(basename $p .patch); git checkout -q -- . ; git clean -fdq tests; git status --short | grep -q . && echo "$repo $n DIRTY"
    git apply $p || { echo "$repo $n NOAPPLY"; continue; }
    f=$(grep '^+++ b/' $p | sed 's|^+++ b/||')
    case "$f" in
      tests/conformance/*) $S conformance $(basename $f) > $R/verify/$repo-$n.out 2>&1; rc=$? ;;
      tests/e2e/*) $S gateway $f > $R/verify/$repo-$n.out 2>&1; rc=$? ;;
      *) $CANCHO test > $R/verify/$repo-$n.out 2>&1; rc=$? ;;
    esac
    echo "$repo $n rc=$rc $(grep -c . $R/verify/$repo-$n.out) lines: $(grep -E 'FAIL|Error|FAILED' $R/verify/$repo-$n.out | head -1 | cut -c1-150)"
    git checkout -q -- . ; git clean -fdq tests
  done
done
