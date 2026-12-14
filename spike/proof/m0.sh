#!/bin/sh
# M0 (docs/acceptance-proof.md section 6), as it was run in the suite's container, with the runner at /r, the trees' tools and their list at /m0: every proof on the base (/m0/tools/base-*), then on every tree of its issue. One line a run: proof, tree, expected, got.
umask 022; W=/tmp/w; mkdir $W; n=0; cd /tmp
go() { n=$((n+1)); mkdir $W/$n; /r/proof_run "$1" "$2" $W/$n "$3" > /tmp/o 2>&1; rc=$?; }
[ -x /r/proof_run ] || { echo "no runner"; exit 2; }
for t in 1 2; do for p in /cases/trial-$t/*.json; do
  go "$p" /m0/tools/base-$t base; printf 'trial-%s/%s\tbase\t0\t%s\t%s\n' $t "$(basename "$p" .json)" $rc "$(grep -v '"passed":true' /tmp/o | tail -1 | cut -c1-300)"
done; done
while read -r tree proof v dir; do
  case $proof in backlog/*) c=trial-1/${proof#*/} ;; trial2/*) c=trial-2/${proof#*/} ;; esac
  [ -f "/cases/$c.json" ] || { printf '%s\t%s\tnot-sayable\t-\n' "$c" "$tree"; continue; }
  [ -x /m0/tools/$tree/peek ] || { printf '%s\t%s\tno-build\t-\n' "$c" "$tree"; continue; }
  want=0; [ "$v" = fail ] && want=1
  go "/cases/$c.json" "/m0/tools/$tree" change; printf '%s\t%s\t%s\t%s\t%s\n' "$c" "$tree" $want $rc "$(grep '"passed":false\|proof-un' /tmp/o | head -2 | tr '\n' ' ' | cut -c1-400)"
done < /m0/targets.tsv
