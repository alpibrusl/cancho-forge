#!/bin/bash
# M2, the judging: every accepted proof of write.sh on every tree of its issue, in the suite's container, no model.
# Usage: judge.sh <out dir of write.sh> <trees.tsv>; a tree is: issue, tree, kind (pr, patch or incomplete), the finder's verdict (pass or fail),
# suite (green, red or -). $TOOLS/<tree> and $MADE/<tree> hold the trees' tools. Writes judged.tsv: the tree's line, then the proof's verdict:
# pass, fail, none (no accepted proof, or one with a line it cannot say), or odd and the runner's exit code.
set -u
O=$1; T=$2; : "${BIN:?}" "${TOOLS:?}" "${MADE:?}"; IMAGE=${IMAGE:-cancho-tools-suite:0.1.2}
awk -F'\t' '$2=="ok" && $7==0{print $1}' "$O/results.tsv" > "$O/usable.txt"
cat > "$O/in.sh" <<'X'
umask 022; n=0; mkdir /tmp/w
while IFS="$(printf '\t')" read -r issue tree kind want suite; do
  n=$((n+1)); got=none
  if grep -qx "$issue" /o/usable.txt; then
    t=/tools/$tree; [ -d "$t" ] || t=/made/$tree
    mkdir /tmp/w/$n; /bin-m2/proof_run /o/$issue/proof.json $t /tmp/w/$n change > /tmp/o 2>&1; rc=$?
    case $rc in 0) got=pass ;; 1) got=fail ;; *) got=odd-$rc ;; esac
  fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$issue" "$tree" "$kind" "$want" "$suite" $got
done < /trees.tsv
X
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 6g --user "$(id -u)" -e HOME=/tmp -v "$BIN:/bin-m2:ro" \
  -v "$TOOLS:/tools:ro" -v "$MADE:/made:ro" -v "$O:/o:ro" -v "$T:/trees.tsv:ro" "$IMAGE" sh /o/in.sh > "$O/judged.tsv.new" 2> "$O/judged.err" < /dev/null
mv "$O/judged.tsv.new" "$O/judged.tsv"; echo "judged $(grep -c . "$O/judged.tsv") of $(grep -c . "$T") trees"
