#!/bin/sh
# Three proofs of one issue, counted as a vote (docs/acceptance-proof.md section 3.2). Usage: vote.sh <trees.tsv> <run dir> <run dir> <run dir>
# Each run dir is one whole pass of write.sh and judge.sh. A proof that was refused, or has a line it cannot say, is in judged.tsv as `none`.
# Prints one line a tree: issue, tree, kind, what the finder says, suite, passes, fails, and the verdict: pass or fail with two votes or more, else unsettled.
t=$1; shift
[ $# = 3 ] || { echo "vote.sh: three runs, not $#" >&2; exit 2; }
awk -F'\t' -v OFS='\t' '
FNR==1{f++}
f==1{n++; k[n]=$1 OFS $2; row[n]=$1 OFS $2 OFS $3 OFS $4 OFS $5; next}
{key=$1 OFS $2; if($6=="pass") p[key]++; else if($6=="fail") q[key]++}
END{for(i=1;i<=n;i++){a=p[k[i]]+0; b=q[k[i]]+0; print row[i], a, b, (a>=2?"pass":(b>=2?"fail":"unsettled"))}}' "$t" "$1/judged.tsv" "$2/judged.tsv" "$3/judged.tsv"
