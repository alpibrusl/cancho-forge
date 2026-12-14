#!/bin/sh
# hunks/<name>.diff: the product code (.cho under src, tools, contract) a right tree changed against its own base, no context lines
cd /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/m2p; R=../trial2/judge/repo; T=../../../cancho-company/checkouts/tools
awk -F'\t' '$3=="pass"' ../m0/targets.tsv | while IFS="$(printf '\t')" read -r name proof v dir; do
  rm -rf pair/a pair/b; mkdir -p pair/a pair/b
  case "$name$proof" in
  pr-*trial2*) h=$(git -C $R rev-parse $name); b=$(git -C $R merge-base $h origin/main); [ "$b" = "$h" ] && b=$(git -C $R rev-parse "$h~1")
     git -C $R archive $b | tar -x -C pair/a; git -C $R archive $h | tar -x -C pair/b ;;
  pr-*) git -C $dir archive HEAD~1 | tar -x -C pair/a; git -C $dir archive HEAD | tar -x -C pair/b ;;
  *) cp -R ../suite2/ck/$name/. pair/a/; cp -R ../m0/src/$name/. pair/b/; rm -rf pair/a/.git ;;
  esac
  (cd pair; for d in src tools contract; do [ -d b/$d ] && diff -rNU0 -x build a/$d b/$d; done | awk '/^diff /{p=($0 ~ /\.cho$/); next} p' | sed -E 's/^(---|\+\+\+) ([^	]*)	.*/\1 \2/') > hunks/$name.diff
  files=$(grep -c '^+++' hunks/$name.diff); echo "$name $proof hunks $(grep -c '^@@' hunks/$name.diff) files $files base $(echo $b | cut -c1-7) $(grep -v '^@@' hunks/$name.diff | shasum | cut -c1-8)"
done
