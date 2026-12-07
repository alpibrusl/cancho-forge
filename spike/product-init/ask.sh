#!/bin/sh
# docs/product-folder.md section 6.3: the one question that drafts the rest of a product's `product.md`. A measuring tool, as
# spike/feature/agent-ask.sh: it writes the question and asks once through spike/r1/ask.cho's binary. It never edits the folder;
# `forge product draft` puts the answer in.
# Usage: ask.sh <checkout> <name> <out dir>
#   <out dir>/issues.tsv     open issues and pull requests merged in 30 days, `<number>` tab `open|merged` tab `<title>` (run.sh)
#   <out dir>/facts          the README's last commit and the code commits after it, and whether the effects were gathered (run.sh)
#   <out dir>/authority.txt  the effects report (spike/product-init/authority.sh), empty when it could not be gathered
# Section 6.8: the question puts the code's evidence (the effects, the merged pull requests, the files) before the README's word.
# Section 6.11: when the README is 10 or more code commits behind, the merged work by area, each area named in the purpose.
# Writes <out dir>/question, reply, usage, cost.json. Exit 0: a reply; 1: not asked (the cap) or the ask failed.
# From the environment (the operator's):
#   ASK_BIN    the ask binary          KEY_FILE   a file holding the key (the path goes to ask; this script never reads it)
#   CONFIRMED  a directory holding cancho-tools/forge/product.md and cancho-jpeg/forge/product.md (the shape)
#   DOC        docs/product-folder.md (section 2 is quoted from it)
#   CAP        what the whole batch may spend, USD     LEDGER  a file of the batch's costs so far, one number a line
#   MODEL (default claude-haiku-5-5), PRICE_IN / PRICE_OUT USD a million tokens (default 1 and 5), MAX_TOKENS (default 4000)
set -u
co=$1; name=$2; o=$3
model=${MODEL:-claude-haiku-5-5}; pin=${PRICE_IN:-1}; pout=${PRICE_OUT:-5}; max=${MAX_TOKENS:-4000}
: "${ASK_BIN:?}" "${KEY_FILE:?}" "${CONFIRMED:?}" "${DOC:?}" "${CAP:?}" "${LEDGER:?}"
mkdir -p "$o" || exit 1
file() { [ -f "$1/$2" ] && { printf '\n=== FILE %s ===\n' "$2"; head -c 40000 "$1/$2"; }; }
{
  cat << EOF
You are drafting part of \`forge/product.md\` for the public repository alpibrusl/$name. A person (the board) will read your draft
and confirm or correct it. Forge, an agent pipeline, will later work on this product only on the intents the board confirms.

Write ONLY these four parts, with exactly these headings, in this order, and then a last line END. Nothing before the first
heading, nothing after END.

## What it is for
## Whom it serves first
## What it will not do
## Intents, in order (draft)

Rules:
- In the first three parts every line is one item beginning \`- \`. In the intents every line is one item beginning \`1. \`,
  \`2. \` and so on, at most five, the most important first. One line an item: do not wrap.
- Every item ends with its sources, "(from <source>, <source>)", and nothing after the closing parenthesis. A source is:
  * #<number>: an open issue or a merged pull request from the lists below;
  * \`authority\` (in backquotes): the effects report below (what the programs can do, checked by the compiler);
  * a file shown below, its path in backquotes: \`README.md\`, \`cancho.toml\`.
  Nothing else is a source. A claim you cannot tie to one is left out: an item without a source is struck.
  Right:  - Serves the 27B over HTTP (from #40, \`README.md\`)
  Wrong:  - Serves the 27B over HTTP (from README.md)       (no backquotes: struck)
  Wrong:  - Serves the 27B over HTTP (from \`README.md\`).    (something after the parenthesis)
- THE CODE BEFORE THE README. What the code does now is in the merged pull requests and the effects report. The README may be
  behind the code; how far is given below. When a merged pull request and the README differ, the pull request is right. Prefer
  a pull request or the effects report as a source. The program marks a line only the README supports: write the item and
  its sources, nothing else (no note to the board, no mark of your own).
EOF
  # 6.11: when the README is far behind, the merged work by area, and the rule that names each area in the purpose
  behind=$(awk -F '\t' '$1 == "readme" && $2 != "none" { print $4 }' "$o/facts")
  if [ "${behind:-0}" -ge 10 ]; then
    cat << EOF
- THE WORK BY AREA. The README is far behind; the merged work, by area, is listed below. Each area listed there is named
  in "What it is for", cited by its pull requests: the README is a source for what it still says, not for what the product is.
EOF
  fi
  cat << EOF
- "What it will not do" is a DECISION: something the product refuses by design (a capability it never holds, a protocol it
  will not speak). It is never a gap: a line with "yet", "not been", "not built" or "so far" is struck there. Gaps are
  intents. Its sources must be the effects report, an issue or pull request, or a document (a \`.md\` file). If there is no
  decision, leave the part empty.
- Intents are work to do next. Follow the work: the pull requests merged in the last 30 days show where the product is going,
  the open issues what is asked. Keep each to one sentence.
- Decisions, not design: point at the product's own documents, do not copy them.
- Nothing private: no serial number, hardware address, key, token, personal name or home detail.

The rules of the folder (cancho-forge docs/product-folder.md, section 2):
EOF
  sed -n '/^## 2\. What is in it/,/^## 3\./p' "$DOC" | sed '$d'
  printf '\nTwo product.md files the board confirmed, for the shape and the tone only (their headings differ from yours a little;\nuse yours):\n'
  for x in cancho-tools cancho-jpeg; do printf '\n=== EXAMPLE %s forge/product.md ===\n' "$x"; cat "$CONFIRMED/$x/forge/product.md"; done
  printf '\n\nThe repository alpibrusl/%s.\n' "$name"
  printf '\n=== HOW FAR THE README IS BEHIND THE CODE ===\n'
  awk -F '\t' '$1 == "readme" && $2 == "none" { print "There is no README." } $1 == "readme" && $2 != "none" { printf "README.md was last changed at %s on %s; %s commits after it touch code (outside docs/ and *.md, merges not counted).\n", $2, $3, $4 }' "$o/facts"
  printf '\n=== PULL REQUESTS MERGED IN THE LAST 30 DAYS (number, merged, title): what the code does now ===\n'
  awk -F '\t' '$2 == "merged"' "$o/issues.tsv" | head -80
  if [ "${behind:-0}" -ge 10 ]; then
    printf '\n=== THE WORK OF THE LAST 30 DAYS BY AREA (areas of 3 or more merged pull requests) ===\n'
    awk -F '\t' '$2 == "merged" { a = tolower($3); sub(/[: ].*/, "", a); gsub(/-/, ".", a); n[a]++; l[a] = l[a] " #" $1 }
      END { for (a in n) if (n[a] >= 3) printf "%s: %d merged:%s\n", a, n[a], l[a] }' "$o/issues.tsv" | sort -t: -k2 -rn
  fi
  printf '\n=== EFFECTS REPORT (cite as `authority`) ===\n'
  if [ -s "$o/authority.txt" ]; then head -c 12000 "$o/authority.txt"; else echo "Could not be gathered: do not cite authority."; fi
  printf '\n\n=== THE FILES OF THE REPOSITORY, by name (only README.md and cancho.toml are shown; name another only as a path you see here) ===\n'
  git -C "$co" ls-files | grep -v '^forge/' | head -400
  printf '\nIts files you may name as sources:\n'
  file "$co" README.md
  file "$co" cancho.toml
  printf '\n=== OPEN ISSUES (number, open, title) ===\n'
  awk -F '\t' '$2 == "open"' "$o/issues.tsv"
  printf '\nWrite the four parts now, then END.\n'
} > "$o/question"
bytes=$(wc -c < "$o/question" | tr -d ' ')
worst=$(awk -v b="$bytes" -v m="$max" -v i="$pin" -v x="$pout" 'BEGIN { printf "%.6f", (b / 2 * i + m * x) / 1000000 }')
spent=$(awk '{ s += $1 } END { printf "%.6f", s + 0 }' "$LEDGER" 2> /dev/null)
if awk -v c="$CAP" -v s="${spent:-0}" -v w="$worst" 'BEGIN { exit !(c - s < w) }'; then
  echo "not asked: worst cost $worst USD, and $CAP - $spent is left"; exit 1
fi
host=api.anthropic.com
ip=$(dscacheutil -q host -a name "$host" 2> /dev/null | awk '/^ip_address:/ {print $2; exit}')
[ -n "$ip" ] || ip=$(getent ahostsv4 "$host" 2> /dev/null | awk '{print $1; exit}')
[ -n "$ip" ] || { echo "cannot resolve $host"; exit 1; }
roots=/etc/ssl/cert.pem; [ -f "$roots" ] || roots=/etc/ssl/certs/ca-certificates.crt
rm -f "$o/reply" "$o/usage"
"$ASK_BIN" --model "$model" --key-file "$KEY_FILE" --host "$host" --ip "$ip" --roots "$roots" --prompt "$o/question" \
  --out "$o/reply" --usage "$o/usage" --max-tokens "$max" --thinking disabled; rc=$?
if [ -s "$o/usage" ]; then
  cost=$(awk -v i="$pin" -v x="$pout" '{ a = $0; b = $0; sub(/^input_tokens=/, "", a); sub(/ .*/, "", a); sub(/.* output_tokens=/, "", b); sub(/ .*/, "", b); t += a * i + b * x } END { printf "%.6f", t / 1000000 }' "$o/usage")
else
  cost=$worst   # an ask not counted is counted as the worst it could be
fi
echo "$cost" >> "$LEDGER"
printf '{"repo": "%s", "cost_usd": %s, "question_bytes": %s, "worst_usd": %s}\n' "$name" "$cost" "$bytes" "$worst" > "$o/cost.json"
cat "$o/cost.json"
[ "$rc" = 0 ] && [ -s "$o/reply" ]
