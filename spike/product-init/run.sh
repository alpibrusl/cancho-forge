#!/bin/sh
# docs/product-folder.md section 6.4: a batch. For each repository: a fresh shallow clone, `forge product init`, its open issues
# (the operator's gh login, not Forge's), the question (ask.sh), `forge product draft`, and the check of point 3 of 6.5. A
# measuring tool. It leaves each folder in its clone, committed on a branch `forge-folder`; it pushes nothing and opens nothing
# (pr.sh does, after the session has read the results).
# REDO=1: a repository already cloned in <out dir> is done again at the same head without a new clone, and without a new ask
# when its reply ends with END (section 6.7).
# Usage: run.sh <forge binary> <siblings dir> <out dir> <repository>...
# The environment of ask.sh (ASK_BIN, KEY_FILE, CONFIRMED, DOC, CAP), and LEDGER is <out dir>/ledger.
set -u
F=$1; S=$2; O=$3; shift 3
mkdir -p "$O"; export LEDGER="$O/ledger"; : >> "$LEDGER"
here=$(cd "$(dirname "$0")" && pwd)
P='<!-- The drafted half goes here: what it is for, whom it serves, what it will not do, and the intents in order. -->'
for r in "$@"; do
  w="$O/$r"
  if [ "${REDO:-}" = 1 ] && [ -d "$w/checkout" ]; then
    # section 6.7: the same clone at the same head, its folder made again; the reply kept when it is whole
    git -C "$w/checkout" checkout -q -f "$(cat "$w/head")" && git -C "$w/checkout" branch -q -D forge-folder 2> /dev/null; rm -rf "$w/checkout/forge"
    "$F" product init "$w/checkout" "$r" "$S" > "$w/init.out" 2>&1 || { echo "$r: init refused: $(cat "$w/init.out")"; continue; }
    if [ "$(grep -v '^[[:space:]]*$' "$w/reply" 2> /dev/null | tail -1)" = END ]; then echo "$r: reply kept" > "$w/ask.out"
    elif ! sh "$here/ask.sh" "$w/checkout" "$r" "$w" > "$w/ask.out" 2>&1; then echo "$r: $(tail -1 "$w/ask.out")"; continue; fi
  else
  rm -rf "$w"; mkdir -p "$w"
  vis=$(gh repo view "alpibrusl/$r" --json visibility -q .visibility 2> /dev/null)
  if [ "$vis" != PUBLIC ]; then echo "$r: not public ($vis): not asked"; continue; fi
  git clone -q --depth 1 "https://github.com/alpibrusl/$r" "$w/checkout" || { echo "$r: clone failed"; continue; }
  git -C "$w/checkout" rev-parse HEAD > "$w/head"
  if [ -e "$w/checkout/forge" ]; then echo "$r: has forge/ already: left out"; continue; fi
  "$F" product init "$w/checkout" "$r" "$S" > "$w/init.out" 2>&1 || { echo "$r: init refused: $(cat "$w/init.out")"; continue; }
  gh issue list -R "alpibrusl/$r" --state open --limit 200 --json number,title \
    -q '.[] | "\(.number)\t\(.title | gsub("[\t\r\n]"; " "))"' > "$w/issues.tsv" || { echo "$r: issues not listed"; continue; }
  if ! sh "$here/ask.sh" "$w/checkout" "$r" "$w" > "$w/ask.out" 2>&1; then echo "$r: $(tail -1 "$w/ask.out")"; continue; fi
  fi
  "$F" product draft "$w/checkout" "$w/reply" "$w/issues.tsv" > "$w/draft.out" 2>&1; rc=$?
  if [ "$rc" != 0 ]; then echo "$r: draft refused: $(cat "$w/draft.out")"; continue; fi
  # point 3: every sibling line printed with its source; every item of product.md's drafted parts with `(from ...)`; no pattern
  # of rule 3 anywhere in the folder.
  md="$w/checkout/forge/product.md"
  lines=$(wc -l < "$w/checkout/forge/siblings.tsv" | tr -d ' ')
  sourced=$(grep -c ' from ' "$w/init.out")
  bare=$(awk '/^## (What it is for|Whom it serves first|What it will not do|Intents, in order \(draft\))$/ { p = 1; next } /^## / { p = 0 }
    p && /^(- |[0-9]+\. )/ && !/\(from [^)]*\)$/ && $0 != "- Nothing in the files this was drafted from." { n++ } END { print n + 0 }' "$md")
  private=$(grep -rEn '([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}|-----BEGIN|sk-ant-|ghp_|github_pat_|AKIA[A-Z0-9]{16}' "$w/checkout/forge" | wc -l | tr -d ' ')
  kept=$(grep -c '^kept ' "$w/draft.out"); struck=$(grep -c '^struck ' "$w/draft.out")
  v=pass; { [ "$sourced" -ge "$lines" ] && [ "$bare" = 0 ] && [ "$private" = 0 ] && ! grep -qF "$P" "$md"; } || v=FAIL
  printf '%s\tpoint3=%s\tsiblings=%s\tsourced=%s\tunsourced_items=%s\tprivate=%s\tkept=%s\tstruck=%s\t%s\n' \
    "$r" "$v" "$lines" "$sourced" "$bare" "$private" "$kept" "$struck" "$(cat "$w/cost.json")"
  git -C "$w/checkout" checkout -q -b forge-folder
  git -C "$w/checkout" add forge
  git -C "$w/checkout" -c user.name=alpibrupa -c user.email=alfonso@alpibru.com commit -q -m "forge/: what Forge is told of this product (draft)

Started by \`forge product init\` and \`forge product draft\` (cancho-forge docs/product-folder.md section 6).
Status: draft. Nothing here is confirmed; Forge acts on no product whose status is draft.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
done
echo "spent $(awk '{ s += $1 } END { printf "%.6f", s + 0 }' "$LEDGER") USD of $CAP"
