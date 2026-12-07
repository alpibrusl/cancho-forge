#!/bin/sh
# docs/product-folder.md sections 6.4 and 6.8: one pull request a repository from run.sh's branch (BRANCH, default forge-folder), the
# folder only. The body lists each sibling line with the file that gave it, each drafted item kept or struck with why, how far the
# README is behind, and the effects report the question was handed. With REPLACES=<branch>, the open pull request from that branch
# is closed with a link to the new one. A measuring tool, run with the operator's gh login. Merging is the owner's word.
# Usage: pr.sh <out dir of run.sh> <repository>...
set -u
O=$1; shift
br=${BRANCH:-forge-folder}
for r in "$@"; do
  w="$O/$r"; co="$w/checkout"
  [ "$(git -C "$co" branch --show-current)" = "$br" ] || { echo "$r: no $br branch: left out"; continue; }
  [ "$(git -C "$co" diff --name-only HEAD~1 HEAD | grep -cv '^forge/')" = 0 ] || { echo "$r: the commit is not the folder only"; continue; }
  base=$(gh repo view "alpibrusl/$r" --json defaultBranchRef -q .defaultBranchRef.name)
  {
    printf 'A draft of `forge/`, what [cancho-forge](https://github.com/alpibrusl/cancho-forge) is told of %s. **Status: draft.** Forge acts on no product whose `product.md` says draft, and every sibling line says `draft`.\n\n' "$r"
    printf 'Made by `forge product init` and `forge product draft` (cancho-forge `docs/product-folder.md` sections 6 and 6.8), and one question to Haiku for the four drafted parts. The question was handed the code'"'"'s evidence before the README'"'"'s word: the pull requests merged in the last 30 days, the effects report, the file names. The program kept an item only when its sources were there, struck a gap from "What it will not do", and marked a line only the README supports when the README is far behind the code.\n\n'
    printf '## For the board\n\n- Confirm, strike or reorder the intents, and correct any line; then set `Status:` to confirmed with the date.\n- A line marked *README only* rests on a README that is behind the code: check it.\n- The sibling lines are derived; a planned use with no code yet is yours to add.\n\n'
    printf '## How far the README is behind\n\n'
    awk -F '\t' '$1 == "readme" && $2 == "none" { print "No README." } $1 == "readme" && $2 != "none" { printf "README.md last changed at `%s` (%s); %s commits after it touch code (outside `docs/` and `*.md`, merges not counted).\n", $2, $3, $4 }' "$w/facts"
    printf '\n## Sibling lines and the file that gave each\n\n```\n'; grep ' from ' "$w/init.out"; printf '```\n\n'
    printf '## Drafted items, kept or struck\n\n```\n'; grep -v '^wrote ' "$w/draft.out"; printf '```\n\n'
    printf '## The effects report the question was handed (cited as `authority`)\n\n'
    if [ -s "$w/authority.txt" ]; then printf '```\n'; head -c 6000 "$w/authority.txt"; printf '\n```\n\n'; else printf 'Could not be gathered; no line cites it.\n\n'; fi
    printf 'Base commit: `%s`. Evidence: cancho-forge `spike/product-init/batch1/`.\n\n' "$(cat "$w/head")"
    printf '🤖 Generated with [Claude Code](https://claude.com/claude-code)\n'
  } > "$w/pr-body.md"
  git -C "$co" push -q "https://github.com/alpibrusl/$r" "$br" 2>&1 | grep -v -i 'key\|token\|pull/new\|^remote: *$\|Create a pull request' || true
  url=$(gh pr create -R "alpibrusl/$r" --base "$base" --head "$br" --title "forge/: what Forge is told of this product (draft)" --body-file "$w/pr-body.md" 2>/dev/null | grep '^https://')
  echo "$r: $url"
  if [ -n "${REPLACES:-}" ] && [ -n "$url" ]; then
    old=$(gh pr list -R "alpibrusl/$r" --head "$REPLACES" --state open --json number -q '.[0].number')
    [ -n "$old" ] && gh pr close "$old" -R "alpibrusl/$r" --comment "Replaced by $url: drafted again from the code's evidence (cancho-forge docs/product-folder.md section 6.8)." > /dev/null && echo "$r: closed #$old"
  fi
done
