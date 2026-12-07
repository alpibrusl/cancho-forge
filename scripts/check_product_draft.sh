#!/bin/sh
# `forge product draft` end to end (docs/product-folder.md sections 6.3 and 6.8). The oracle is outside the program: the exit status, the
# output and the bytes of `product.md` after the forge binary ran on a checkout `forge product init` started here, with answers
# and lists of issues written here with printf.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho scripts/check_product_draft.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
scratch=$1
fail=0
ok() { echo "ok   product draft: $1"; }
no() { echo "FAIL product draft: $1"; fail=1; }
if ! $C build src/*.cho --std -o "$scratch/forge"; then
  echo "FAIL product draft: the forge binary did not build"; exit 1
fi
F="$scratch/forge"
run() { # name, exit wanted, first line wanted (- for any), command...
  name=$1; code=$2; want=$3; shift 3
  "$@" > "$scratch/out" 2> "$scratch/err"; rc=$?
  if [ "$rc" -eq "$code" ] && { [ "$want" = "-" ] || [ "$(head -1 "$scratch/out")" = "$want" ]; }; then
    ok "$name"
  else
    no "$name (exit $rc, wanted $code)"; cat "$scratch/out"
  fi
}
P='<!-- The drafted half goes here: what it is for, whom it serves, what it will not do, and the intents in order. -->'
heads() { printf '## What it is for\n%s## Whom it serves first\n%s## What it will not do\n%s## Intents, in order (draft)\n%sEND\n' "$1" "$2" "$3" "$4"; }

# A checkout started by init: a README, a document, a link to a file outside, the pin.
p=$scratch/prod; mkdir -p "$p/docs" "$scratch/sib" "$scratch/outside"
printf 'prod\n' > "$p/README.md"; printf 'a\n' > "$p/docs/a.md"; printf 'x\n' > "$scratch/outside/l.md"; ln -s "$scratch/outside/l.md" "$p/docs/l.md"
printf 'cancho = "0.1.1"\n' > "$p/cancho.toml"
"$F" product init "$p" prod "$scratch/sib" > /dev/null || no "init did not start the folder"
cp "$p/forge/product.md" "$scratch/orig.md"
printf '3\topen\tAn open issue\n12\tmerged\tA merged pull request\n' > "$scratch/issues"
: > "$scratch/none"
# section 6.8: the README 12 code commits behind (over the bound of 10), and the effects report handed; and its opposite
printf 'readme\tabc1234\t2026-12-01\t12\nauthority\tyes\n' > "$scratch/facts"
printf 'readme\tnone\nauthority\tno\n' > "$scratch/facts0"

heads '- A tool for things (from `README.md`)
- No source here
- From a missing file (from `docs/missing.md`)
Some prose without a mark (from `README.md`)

' '- Agents (from #3, `docs/a.md`)
- Through a link (from `docs/l.md`)
' '- Read its own folder (from `forge/product.md`)
- No network (from `authority`)
- No endpoint yet (from `README.md`)
- Reads only its manifest (from `cancho.toml`)
- No passwords (from `docs/a.md`, #12)
' '1. One (from #3)
2. Not open (from #4)
3. Two (from `README.md`)
4. Three (from `cancho.toml`)
5. Four (from `docs/a.md`)
6. Five (from #12)
7. Six (from #3)
' > "$scratch/answer"
run "the drafted half is put in" 0 "kept for 1 from \`README.md\` (readme-only)" "$F" product draft "$p" "$scratch/answer" "$scratch/issues" "$scratch/facts"
printf '%s\n' 'kept for 1 from `README.md` (readme-only)' 'struck for 2: no sources' 'struck for 3: a path that is not a file of the checkout (or is in forge/)' \
  'struck for 4: not an item' 'kept serves 1 from #3, `docs/a.md`' 'struck serves 2: a path that is not a file of the checkout (or is in forge/)' \
  'struck will-not 1: a path that is not a file of the checkout (or is in forge/)' 'kept will-not 2 from `authority`' \
  'struck will-not 3: a gap, not a decision' 'struck will-not 4: a refusal needs `authority`, an issue or pull request, or a document' \
  'kept will-not 5 from `docs/a.md`, #12' 'kept intent 1 from #3' \
  'struck intent 2: an issue or pull request that is not on the list' 'kept intent 3 from `README.md` (readme-only)' 'kept intent 4 from `cancho.toml`' \
  'kept intent 5 from `docs/a.md` (readme-only)' 'kept intent 6 from #12' 'struck intent 7: over five intents' "wrote $p/forge" > "$scratch/want.out"
if cmp -s "$scratch/out" "$scratch/want.out"; then ok "every item kept or struck, with why"; else no "the printed lines"; diff "$scratch/want.out" "$scratch/out"; fi
M=' — README only; the README is 12 code commits behind'
printf '%s\n' '## What it is for' '' "- A tool for things (from \`README.md\`)$M" '' '## Whom it serves first' '' '- Agents (from #3, `docs/a.md`)' '' \
  '## What it will not do' '' '- No network (from `authority`)' '- No passwords (from `docs/a.md`, #12)' '' '## Intents, in order (draft)' '' '1. One (from #3)' \
  "2. Two (from \`README.md\`)$M" '3. Three (from `cancho.toml`)' "4. Four (from \`docs/a.md\`)$M" '5. Five (from #12)' > "$scratch/half"
printf '%s\n' '- README.md: last changed at `abc1234` (2026-12-01); 12 commits after it touch code, outside `docs/` and `*.md`, merges not counted' \
  "  (from the operator's \`git log\`, cancho-forge \`spike/product-init/run.sh\`). A drafted line only the README says is marked so." \
  '- The effects of each program (`cancho authority`) were handed to the question; a line naming `authority` comes from' \
  '  that report, which the pull request that started this folder quotes.' > "$scratch/more"
awk -v f="$scratch/half" -v g="$scratch/more" -v P="$P" '$0 == P { while ((getline l < f) > 0) print l; next } /^- Compiler pin:/ { while ((getline l < g) > 0) print l } { print }' "$scratch/orig.md" > "$scratch/want.md"
if cmp -s "$p/forge/product.md" "$scratch/want.md"; then ok "the placeholder replaced, the README and effects facts added before the pin, nothing else changed"; else no "product.md"; diff "$scratch/want.md" "$p/forge/product.md"; fi
grep -q '^Status: draft\.' "$p/forge/product.md" && ok "and it still says draft" || no "the status"
[ "$(ls -A "$p/forge" | tr '\n' ' ')" = "README.md features.tsv product.md siblings.tsv " ] && ok "no temporary left" || { no "the folder's files"; ls -A "$p/forge"; }

before=$(cksum < "$p/forge/product.md")
unchanged() { [ "$(cksum < "$p/forge/product.md")" = "$before" ] && ok "  and product.md is unchanged" || no "  product.md changed"; }
run "draft-not-a-draft: drafted already" 1 "refusal: draft-not-a-draft" "$F" product draft "$p" "$scratch/answer" "$scratch/issues" "$scratch/facts"
unchanged

# A fresh product.md for the refusals of the answer and the list.
cp "$scratch/orig.md" "$p/forge/product.md"; before=$(cksum < "$p/forge/product.md")
printf '## What it is for\n## Whom it serves first\n## What it will not do\n## Intents, in order (draft)\n' > "$scratch/a1"
run "draft-answer-invalid: no END" 1 "refusal: draft-answer-invalid" "$F" product draft "$p" "$scratch/a1" "$scratch/none" "$scratch/facts0"
unchanged
printf '## Whom it serves first\n## What it is for\n## What it will not do\n## Intents, in order (draft)\nEND\n' > "$scratch/a2"
run "draft-answer-invalid: the headings out of order" 1 "refusal: draft-answer-invalid" "$F" product draft "$p" "$scratch/a2" "$scratch/none" "$scratch/facts0"
heads "- a$(printf '\r') (from \`README.md\`)
" '' '' '' > "$scratch/a3"
run "draft-answer-invalid: a control byte" 1 "refusal: draft-answer-invalid" "$F" product draft "$p" "$scratch/a3" "$scratch/none" "$scratch/facts0"
heads "$(awk 'BEGIN { for (i = 0; i < 1100; i++) printf "- %060d (from `README.md`)\n", i }')
" '' '' '' > "$scratch/a4"
run "draft-answer-invalid: over 64 KiB" 1 "refusal: draft-answer-invalid" "$F" product draft "$p" "$scratch/a4" "$scratch/none" "$scratch/facts0"
run "draft-answer-invalid: not there" 1 "refusal: draft-answer-invalid" "$F" product draft "$p" "$scratch/nowhere" "$scratch/none" "$scratch/facts0"
heads '- The board is dc:a6:32:01:02:03 (from `README.md`)
' '' '' '' > "$scratch/a5"
run "draft-private: a hardware address" 1 "refusal: draft-private" "$F" product draft "$p" "$scratch/a5" "$scratch/none" "$scratch/facts0"
unchanged
heads '- x (from `README.md`)
' '' '' '' > "$scratch/a6"
printf '3 no tab\n' > "$scratch/bad-issues"
run "draft-issues-invalid: a line that is not number, tab, title" 1 "refusal: draft-issues-invalid" "$F" product draft "$p" "$scratch/a6" "$scratch/bad-issues" "$scratch/facts0"
run "draft-issues-invalid: not there" 1 "refusal: draft-issues-invalid" "$F" product draft "$p" "$scratch/a6" "$scratch/nowhere" "$scratch/facts0"
unchanged
chmod 555 "$p/forge"
printf 'readme\tabc1234\t2026-12-01\nauthority\tyes\n' > "$scratch/bad-facts"
run "draft-facts-invalid: no count" 1 "refusal: draft-facts-invalid" "$F" product draft "$p" "$scratch/a6" "$scratch/none" "$scratch/bad-facts"
run "draft-facts-invalid: not there" 1 "refusal: draft-facts-invalid" "$F" product draft "$p" "$scratch/a6" "$scratch/none" "$scratch/nowhere"
unchanged
run "draft-write-failed: a folder that cannot be written" 1 "refusal: draft-write-failed" "$F" product draft "$p" "$scratch/a6" "$scratch/none" "$scratch/facts0"
chmod 755 "$p/forge"
unchanged
run "an empty list of issues, and parts left with nothing" 0 "kept for 1 from \`README.md\`" "$F" product draft "$p" "$scratch/a6" "$scratch/none" "$scratch/facts0"
[ "$(grep -c '^- Nothing in the files this was drafted from\.$' "$p/forge/product.md")" = 3 ] && ok "  each empty part says so" || no "  the empty parts"

q=$scratch/q1; mkdir -p "$q"
run "draft-folder-missing: no forge/" 1 "refusal: draft-folder-missing" "$F" product draft "$q" "$scratch/a6" "$scratch/none" "$scratch/facts0"
ln -s "$p/forge" "$q/forge"
run "draft-folder-missing: forge/ is a link" 1 "refusal: draft-folder-missing" "$F" product draft "$q" "$scratch/a6" "$scratch/none" "$scratch/facts0"
q=$scratch/q2; mkdir -p "$q/forge"
run "draft-folder-missing: no product.md" 1 "refusal: draft-folder-missing" "$F" product draft "$q" "$scratch/a6" "$scratch/none" "$scratch/facts0"
printf '# hand written\n' > "$q/forge/product.md"
run "draft-not-a-draft: written by hand" 1 "refusal: draft-not-a-draft" "$F" product draft "$q" "$scratch/a6" "$scratch/none" "$scratch/facts0"
run "a relative answer: path-invalid" 2 "refusal: path-invalid" "$F" product draft "$p" answer "$scratch/none" "$scratch/facts0"
run "a relative facts file: path-invalid" 2 "refusal: path-invalid" "$F" product draft "$p" "$scratch/a6" "$scratch/none" facts
run "too few words is usage" 2 "-" "$F" product draft "$p" "$scratch/a6" "$scratch/none"
exit $fail
