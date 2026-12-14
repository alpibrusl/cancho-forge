#!/bin/sh
# trees-<set>.tsv for judge.sh: the pull requests and patches of m0/targets.tsv, and the incomplete fixes that build and that the finder's script fails, equal ones once
cd /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/m2p
for s in 1 2; do
  awk -F'\t' -v s=$s 'NR==FNR{if($3==s)id[$2]=$1; next} ($2 in id){k=($1~/^pr-/)?"pr":"patch"; su=($1=="pr-125"||$1=="live-0025")?"red":"-"; print id[$2]"\t"$1"\t"k"\t"$3"\t"su}' ids.tsv ../m0/targets.tsv > trees-$s.tsv
  while IFS="$(printf '\t')" read -r t p k; do
    n=$(awk -F'\t' -v p=$p -v s=$s '$2==p&&$3==s{print $1}' ids.tsv); [ -n "$n" ] && [ "$k" != 0 ] && [ "$(cat mlog/$t.rc 2>/dev/null)" = 1 ] || continue
    h=$(cd mtools/$t && cat * | shasum | cut -c1-40); grep -q "$h" seen.$s 2>/dev/null && continue; echo "$h" >> seen.$s
    printf '%s\t%s\tincomplete\tfail\t-\n' $n $t >> trees-$s.tsv
  done < mut.tsv; mv -f seen.$s seen-last.$s 2>/dev/null
done; cut -f3 trees-1.tsv | sort | uniq -c; cut -f3 trees-2.tsv | sort | uniq -c
