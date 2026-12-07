#!/bin/sh
# docs/product-folder.md section 6.4: one pull request a repository from run.sh's branch `forge-folder`, the folder only. The body
# lists each sibling line with the file that gave it and each drafted item kept or struck, with why. A measuring tool, run with
# the operator's gh login. Merging is the owner's word (rule 5 of section 2).
# Usage: pr.sh <out dir of run.sh> <repository>...
set -u
O=$1; shift
for r in "$@"; do
  w="$O/$r"; co="$w/checkout"
  [ "$(git -C "$co" branch --show-current)" = forge-folder ] || { echo "$r: no forge-folder branch: left out"; continue; }
  [ "$(git -C "$co" diff --name-only HEAD~1 HEAD | grep -cv '^forge/')" = 0 ] || { echo "$r: the commit is not the folder only"; continue; }
  base=$(gh repo view "alpibrusl/$r" --json defaultBranchRef -q .defaultBranchRef.name)
  {
    printf 'A draft of `forge/`, what [cancho-forge](https://github.com/alpibrusl/cancho-forge) is told of %s. **Status: draft.** Forge acts on no product whose `product.md` says draft, and every sibling line says `draft`.\n\n' "$r"
    printf 'Made by `forge product init` and `forge product draft` (cancho-forge `docs/product-folder.md` section 6), and one question to Haiku for the four drafted parts. The program kept an item only when its sources were there: an open issue of this repository, or a file of this checkout.\n\n'
    printf '## For the board\n\n- Confirm, strike or reorder the intents, and correct any line; then set `Status:` to confirmed with the date.\n- The sibling lines are derived; a planned use with no code yet is yours to add.\n\n'
    printf '## Sibling lines and the file that gave each\n\n```\n'; grep ' from ' "$w/init.out"; printf '```\n\n'
    printf '## Drafted items, kept or struck\n\n```\n'; grep -v '^wrote ' "$w/draft.out"; printf '```\n\n'
    printf 'Base commit: `%s`. Evidence: cancho-forge `spike/product-init/batch1/`.\n\n' "$(cat "$w/head")"
    printf '🤖 Generated with [Claude Code](https://claude.com/claude-code)\n'
  } > "$w/pr-body.md"
  git -C "$co" push -q "https://github.com/alpibrusl/$r" forge-folder 2>&1 | grep -v -i 'key\|token' || true
  gh pr create -R "alpibrusl/$r" --base "$base" --head forge-folder --title "forge/: what Forge is told of this product (draft)" \
    --body-file "$w/pr-body.md"
done
