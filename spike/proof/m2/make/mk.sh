#!/bin/sh
# The made-wrong changes: for each distinct right tree with two or more hunks, one tree without hunk K (mut/<name>-K), and the tree as it is (K = 0, a control).
cd /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/m2p; R=../trial2/judge/repo; B=$(pwd); : > mut.tsv; mkdir -p mut
awk '$4>1 && !s[$NF $2]++{print $1"\t"$2"\t"$4}' hunks.txt | while IFS="$(printf '\t')" read -r name proof n; do
  rm -rf pair/b; mkdir -p pair/b; dir=$(awk -F'\t' -v n=$name '$1==n{print $4}' ../m0/targets.tsv)
  case "$name$proof" in pr-*trial2*) git -C $R archive $name | tar -x -C pair/b ;; pr-*) git -C $dir archive HEAD | tar -x -C pair/b ;; *) cp -R $dir/. pair/b/ ;; esac
  rm -rf pair/b/build pair/b/.git
  k=0; while [ $k -le $n ]; do
    rm -rf mut/$name-$k; cp -R pair/b mut/$name-$k
    if [ $k -gt 0 ]; then
      awk -v k=$k '/^--- /&&!b{a=$0;b=1;next} /^\+\+\+ /&&b==1{c=$0;b=2;next} /^@@/{i++; on=(i==k); if(on){print a;print c}} /^--- [ab]\//{a=$0;getline;c=$0;on=0;next} on' hunks/$name.diff > hunks/$name-$k.one
      (cd mut/$name-$k && patch -R -p1 -s -E -i $B/hunks/$name-$k.one) > /dev/null 2>&1 || { echo "no-apply $name-$k"; rm -rf mut/$name-$k; k=$((k+1)); continue; }
      find mut/$name-$k -name '*.orig' -o -name '*.rej' | xargs rm -f
    fi
    printf '%s\t%s\t%s\n' $name-$k $proof $k >> mut.tsv; k=$((k+1))
  done
done; wc -l mut.tsv
