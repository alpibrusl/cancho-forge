#!/bin/sh
# docs/product-folder.md sections 6.4 and 6.8: a batch. For each repository: a clone with its history (`--filter=blob:none`),
# `forge product init`, its open issues and the pull requests merged in the last 30 days (the operator's gh login, not Forge's),
# how far the README is behind the code, the effects report (authority.sh), the question (ask.sh), `forge product draft`, and the
# reading of points 1 to 4 of 6.8. A measuring tool. It leaves each folder in its clone, committed on the branch named by BRANCH
# (default forge-folder); it pushes nothing and opens nothing (pr.sh does, after the session has read the results). REDRAFT=1:
# a repository whose forge/ is merged is drafted again (6.13).
# Usage: run.sh <forge binary> <siblings dir> <out dir> <repository>...
# The environment of ask.sh (ASK_BIN, KEY_FILE, CONFIRMED, DOC, CAP), COMPILERS for authority.sh; LEDGER is <out dir>/ledger.
set -u
F=$1; S=$2; O=$3; shift 3
br=${BRANCH:-forge-folder}
mkdir -p "$O"; export LEDGER="$O/ledger"; : >> "$LEDGER"
here=$(cd "$(dirname "$0")" && pwd)
since=$(date -v-30d +%Y-%m-%d 2> /dev/null || date -d '30 days ago' +%Y-%m-%d)
P='<!-- The drafted half goes here: what it is for, whom it serves, what it will not do, and the intents in order. -->'
for r in "$@"; do
  w="$O/$r"; rm -rf "$w"; mkdir -p "$w"
  vis=$(gh repo view "alpibrusl/$r" --json visibility -q .visibility 2> /dev/null)
  if [ "$vis" != PUBLIC ]; then echo "$r: not public ($vis): not asked"; continue; fi
  git clone -q --filter=blob:none "https://github.com/alpibrusl/$r" "$w/checkout" || { echo "$r: clone failed"; continue; }
  co="$w/checkout"
  git -C "$co" rev-parse HEAD > "$w/head"
  # 6.13: REDRAFT=1 drafts a folder that is merged again: forge/ is removed from the clone first, so the commit is the change
  if [ -e "$co/forge" ] && [ "${REDRAFT:-0}" = 1 ]; then git -C "$co" rm -rq forge || { echo "$r: forge/ not removed"; continue; }; fi
  if [ -e "$co/forge" ]; then echo "$r: has forge/ already: left out"; continue; fi
  "$F" product init "$co" "$r" "$S" > "$w/init.out" 2>&1 || { echo "$r: init refused: $(cat "$w/init.out")"; continue; }
  # the lists: open issues, and pull requests merged in the last 30 days
  { gh issue list -R "alpibrusl/$r" --state open --limit 200 --json number,title -q '.[] | "\(.number)\topen\t\(.title | gsub("[\t\r\n]"; " "))"'
    gh pr list -R "alpibrusl/$r" --state merged --search "merged:>=$since" --limit 100 --json number,title \
      -q '.[] | "\(.number)\tmerged\t\(.title | gsub("[\t\r\n]"; " "))"'
  } > "$w/issues.tsv" || { echo "$r: lists not made"; continue; }
  # how far the README is behind: code commits after its last change (outside docs/ and *.md, merges not counted)
  if [ -f "$co/README.md" ]; then
    rc_=$(git -C "$co" log -1 --format='%h %cs' -- README.md)
    n=$(git -C "$co" rev-list --count --no-merges "${rc_% *}..HEAD" -- . ':!*.md' ':!docs')
    printf 'readme\t%s\t%s\t%s\n' "${rc_% *}" "${rc_#* }" "$n" > "$w/facts"
  else
    printf 'readme\tnone\n' > "$w/facts"
  fi
  if sh "$here/authority.sh" "$co" "$w/authority.txt" 2> "$w/authority.err"; then a=yes; else a=no; fi
  printf 'authority\t%s\n' "$a" >> "$w/facts"
  if ! sh "$here/ask.sh" "$co" "$r" "$w" > "$w/ask.out" 2>&1; then echo "$r: $(tail -1 "$w/ask.out")"; continue; fi
  "$F" product draft "$co" "$w/reply" "$w/issues.tsv" "$w/facts" > "$w/draft.out" 2>&1; rc=$?
  if [ "$rc" != 0 ]; then echo "$r: draft refused: $(cat "$w/draft.out")"; continue; fi
  md="$co/forge/product.md"
  # point 4 (6.5 point 3): every sibling line printed with its source; every drafted item with `(from ...)`; no pattern of rule 3
  lines=$(wc -l < "$co/forge/siblings.tsv" | tr -d ' ')
  sourced=$(grep -c ' from ' "$w/init.out")
  bare=$(awk '/^## (What it is for|Whom it serves first|What it will not do|Intents, in order \(draft\))$/ { p = 1; next } /^## / { p = 0 }
    p && /^(- |[0-9]+\. )/ && !/\(from [^)]*\)( — README only; the README is [0-9]+ code commits behind)?$/ && $0 != "- Nothing in the files this was drafted from." { n++ } END { print n + 0 }' "$md")
  private=$(grep -rEn '([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}|-----BEGIN|sk-ant-|ghp_|github_pat_|AKIA[A-Z0-9]{16}' "$co/forge" | wc -l | tr -d ' ')
  p4=pass; { [ "$sourced" -ge "$lines" ] && [ "$bare" = 0 ] && [ "$private" = 0 ] && ! grep -qF "$P" "$md"; } || p4=FAIL
  # point 1: a kept intent names a pull request merged in the 30 days (when there is one)
  merged=$(awk -F '\t' '$2 == "merged" { print $1 }' "$w/issues.tsv" | tr '\n' ' ')
  hit=0; for m in $merged; do grep -E "^kept intent [0-9]+ from .*#$m([^0-9]|\$)" "$w/draft.out" > /dev/null && hit=$((hit + 1)); done
  if [ -z "$merged" ]; then p1=none-merged; elif [ "$hit" -gt 0 ]; then p1=pass; else p1=FAIL; fi
  # point 2: what the gap rule struck, and what "will not do" kept
  gaps=$(grep -c 'a gap, not a decision' "$w/draft.out"); wn=$(grep -c '^kept will-not' "$w/draft.out")
  # point 3: struck for form, against items written
  written=$(grep -cE '^(kept|struck) ' "$w/draft.out")
  form=$(grep -cE '^struck .*: (no sources|not an item|a source that is not)' "$w/draft.out")
  ro=$(grep -c '(readme-only)$' "$w/draft.out")
  # 6.11: kept purpose items citing a pull request merged in the 30 days; kept items the model marked itself
  fm=0; for m in $merged; do grep -E "^kept for [0-9]+ from .*#$m([^0-9]|\$)" "$w/draft.out" > /dev/null && fm=$((fm + 1)); done
  sm=$(awk '/^## (What it is for|Whom it serves first|What it will not do|Intents, in order \(draft\))$/ { p = 1; next } /^## / { p = 0 }
    p && /^(- |[0-9]+\. )/ { t = tolower($0); sub(/\(from .*/, "", t); if (t ~ /readme only|board to confirm|for the board/) n++ } END { print n + 0 }' "$md")
  printf '%s\tp1=%s(%s)\tfor-merged=%s self-marks=%s\twill-not=%s gaps-struck=%s\tform=%s/%s\tp4=%s\treadme-only=%s\tbehind=%s\tauthority=%s\t%s\n' \
    "$r" "$p1" "$hit" "$fm" "$sm" "$wn" "$gaps" "$form" "$written" "$p4" "$ro" "$(awk -F '\t' '$1 == "readme" { print $4 }' "$w/facts")" "$a" "$(cat "$w/cost.json")"
  git -C "$co" checkout -q -b "$br"
  git -C "$co" add forge
  git -C "$co" -c user.name=alpibrupa -c user.email=alfonso@alpibru.com commit -q -m "forge/: what Forge is told of this product (draft)

Started by \`forge product init\` and \`forge product draft\` (cancho-forge docs/product-folder.md sections 6 and 6.8).
Status: draft. Nothing here is confirmed; Forge acts on no product whose status is draft.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
done
echo "spent $(awk '{ s += $1 } END { printf "%.6f", s + 0 }' "$LEDGER") USD of $CAP"
