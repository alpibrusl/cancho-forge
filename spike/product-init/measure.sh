#!/bin/sh
# docs/product-folder.md section 6.5, points 1 and 2: `forge product init` against the folders the owner confirmed by hand.
# A measuring tool, not product logic: it makes copies, runs the forge binary and compares with cmp and git.
#   point 1  cancho-tools and cancho-jpeg as at main with `forge/` taken away: the program's siblings.tsv against the confirmed
#            one, as sets of lines; the one difference named in 6.5 (cancho-jpeg's `cancho-os feeds`) is allowed and nothing else.
#   point 2  cancho-os, cancho-tools and cancho-jpeg as they are: init-folder-exists, and `git status` unchanged.
# Usage: spike/product-init/measure.sh <forge binary> <siblings dir: one clone a public repository> <out dir, empty>
set -u
F=$1; S=$2; O=$3
fail=0
mkdir -p "$O"
for r in cancho-tools cancho-jpeg; do
  rm -rf "$O/$r"; mkdir -p "$O/$r"
  git -C "$S/$r" archive HEAD | tar -x -C "$O/$r"
  cp "$S/$r/forge/siblings.tsv" "$O/$r.confirmed.tsv"
  rm -rf "$O/$r/forge"
  "$F" product init "$O/$r" "$r" "$S" > "$O/$r.out" 2>&1; echo "exit $?" >> "$O/$r.out"
  sort "$O/$r.confirmed.tsv" > "$O/a"; sort "$O/$r/forge/siblings.tsv" > "$O/b" 2>/dev/null
  comm -23 "$O/a" "$O/b" > "$O/$r.missing.tsv"; comm -13 "$O/a" "$O/b" > "$O/$r.extra.tsv"
  allowed=""
  [ "$r" = cancho-jpeg ] && allowed="$(printf 'cancho-os\talpibrusl/cancho-os\tfeeds\tdraft')"
  if [ -s "$O/$r.extra.tsv" ] || { [ -s "$O/$r.missing.tsv" ] && [ "$(cat "$O/$r.missing.tsv")" != "$allowed" ]; }; then
    echo "point 1 FAIL $r"; echo "  missing:"; sed 's/^/    /' "$O/$r.missing.tsv"; echo "  extra:"; sed 's/^/    /' "$O/$r.extra.tsv"; fail=1
  else
    echo "point 1 pass $r ($(wc -l < "$O/b" | tr -d ' ') lines; missing: $(wc -l < "$O/$r.missing.tsv" | tr -d ' '), the named one)"
  fi
  sed 's/^/    /' "$O/$r.out"
done
for r in cancho-os cancho-tools cancho-jpeg; do
  before=$(git -C "$S/$r" status --porcelain --ignored | cksum)
  out=$("$F" product init "$S/$r" "$r" "$S" 2>&1); rc=$?
  after=$(git -C "$S/$r" status --porcelain --ignored | cksum)
  if [ "$rc" -eq 1 ] && [ "$out" = "refusal: init-folder-exists" ] && [ "$before" = "$after" ]; then
    echo "point 2 pass $r"
  else
    echo "point 2 FAIL $r (exit $rc: $out)"; fail=1
  fi
done
exit $fail
