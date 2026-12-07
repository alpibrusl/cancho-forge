#!/bin/sh
# docs/product-folder.md section 6.3: the one question that drafts the rest of a product's `product.md`. A measuring tool, as
# spike/feature/agent-ask.sh: it writes the question and asks once through spike/r1/ask.cho's binary. It never edits the folder;
# `forge product draft` puts the answer in.
# Usage: ask.sh <checkout> <name> <out dir>
#   <out dir>/issues.tsv  the open issues, `<number>` tab `<title>` a line (made by run.sh, which holds the gh login)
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
- Every item ends with its sources: \`(from <source>, <source>)\`. A source is an open issue, written \`#<number>\`, from the
  list of open issues below, or a file shown below, its path in backquotes (\`README.md\`, \`cancho.toml\`). Nothing else is a
  source. A claim you cannot tie to an issue or to a file shown below is left out: an item without a source is struck.
- Say what the files say. Do not invent users, plans or limits. "What it will not do" is what the files say it does not or
  will not do; if they say nothing, leave the part empty.
- Intents are work to do next: an open issue, or a gap the README itself names. Keep each to one sentence.
- Decisions, not design: point at the product's own documents, do not copy them.
- Nothing private: no serial number, hardware address, key, token, personal name or home detail.

The rules of the folder (cancho-forge docs/product-folder.md, section 2):
EOF
  sed -n '/^## 2\. What is in it/,/^## 3\./p' "$DOC" | sed '$d'
  printf '\nTwo product.md files the board confirmed, for the shape and the tone only (their headings differ from yours a little;\nuse yours):\n'
  for x in cancho-tools cancho-jpeg; do printf '\n=== EXAMPLE %s forge/product.md ===\n' "$x"; cat "$CONFIRMED/$x/forge/product.md"; done
  printf '\n\nThe repository alpibrusl/%s. Its files you may name as sources:\n' "$name"
  file "$co" README.md
  file "$co" cancho.toml
  printf '\n=== OPEN ISSUES (number, tab, title) ===\n'
  cat "$o/issues.tsv"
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
