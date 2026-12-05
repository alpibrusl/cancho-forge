#!/bin/sh
# An agent command for stages.sh (docs/feature-pipeline.md, section 33): ONE question to a model and one answer, by Forge's own
# caller (spike/r1/ask.cho: cancho, the key read by path). No tools and no loop: the model reads nothing and writes nothing
# itself. This script puts the files in the question and puts the answer where its first line says. For a stage whose work is
# reading and judging; a stage that must run a compiler needs another agent. The operator's choice and a measurement's tool.
# stages.sh adds three words: <stage> <run|answer> <order file>. Only `run` is served.
# From the environment (the operator's):
#   STAGE_ASK         the ask binary
#   STAGE_KEY         a file holding the key (the path goes to ask; this script never reads it)
#   STAGE_ASK_MODEL   the model's name
#   STAGE_ASK_TOKENS  the most tokens of one answer, the model's thinking counted in it (default 16000)
#   STAGE_ASK_IN, STAGE_ASK_OUT  what the operator says a million tokens in and out cost, USD (not read from anywhere)
#   STAGE_TOTAL       the most all the starts of this run may spend, USD (as agent-claude.sh): a start whose worst cost (a
#                     token every 2 bytes of the question, a whole answer) is over what is left is not made
#   ASK_HOST, ROOTS   as spike/r1/review.sh
# The question: the order, then every `read`, `before` and `because` file of the order, then every file matching a line of
# roles/<stage>.files (patterns under the run directory), each under a line `=== FILE <path> ===`.
# The answer's first line decides: `HAND ON` (the rest becomes the order's `write` file) or `ASK <stage>` (the rest becomes the
# order's `ask` file to that stage). Its last line must be `END`. Anything else: status 1, nothing left.
# Standard output: ask's own lines, then one JSON object with total_cost_usd, so that every agent command counts the same way.
set -u
stage=$1; kind=$2; order=$3
[ "$kind" = run ] || { echo "agent-ask serves no answer"; exit 1; }
max=${STAGE_ASK_TOKENS:-16000}; pin=${STAGE_ASK_IN:?}; pout=${STAGE_ASK_OUT:?}
host=${ASK_HOST:-api.anthropic.com}
w=logs/ask.$(basename "$order" .txt); mkdir -p "$w" || exit 2
{
  cat "$order"; printf '\n'
  { sed -n 's/^read //p; s/^before //p; s/^because //p' "$order.next"
    [ -f "roles/$stage.files" ] && while read -r g; do [ -n "$g" ] && ls $g 2> /dev/null; done < "roles/$stage.files"
  } | while read -r f; do [ -f "$f" ] && { printf '\n=== FILE %s ===\n' "$f"; cat "$f"; }; done
} > "$w/prompt"
bytes=$(wc -c < "$w/prompt" | tr -d ' ')
worst=$(awk -v b="$bytes" -v m="$max" -v i="$pin" -v o="$pout" 'BEGIN { printf "%.4f", (b / 2 * i + m * o) / 1000000 }')
if [ -n "${STAGE_TOTAL:-}" ]; then
  spent=$(cat logs/*.log 2> /dev/null | grep '^{' | jq -s '[.[].total_cost_usd // 0] | add // 0')
  if awk -v t="$STAGE_TOTAL" -v s="${spent:-0}" -v x="$worst" 'BEGIN { exit !(t - s < x) }'; then
    echo "this start could cost $worst USD and less is left of the run's $STAGE_TOTAL (spent $spent)"; exit 1; fi
fi
ip=$(dscacheutil -q host -a name "$host" 2> /dev/null | awk '/^ip_address:/ {print $2; exit}')
[ -n "$ip" ] || ip=$(getent ahostsv4 "$host" 2> /dev/null | awk '{print $1; exit}')
[ -n "$ip" ] || { echo "cannot resolve $host"; exit 1; }
roots=${ROOTS:-}
if [ -z "$roots" ]; then for f in /etc/ssl/cert.pem /etc/ssl/certs/ca-certificates.crt; do [ -f "$f" ] && { roots=$f; break; }; done; fi
[ -n "$roots" ] || { echo "no CA bundle"; exit 1; }
rm -f "$w/reply" "$w/usage"
"$STAGE_ASK" --model "$STAGE_ASK_MODEL" --key-file "$STAGE_KEY" --host "$host" --ip "$ip" --roots "$roots" \
  --prompt "$w/prompt" --out "$w/reply" --usage "$w/usage" --max-tokens "$max"; rc=$?
tin=$(sed -n 's/^input_tokens=\([0-9]*\) .*/\1/p' "$w/usage" 2> /dev/null | tail -1)
tout=$(sed -n 's/.* output_tokens=\([0-9]*\) .*/\1/p' "$w/usage" 2> /dev/null | tail -1)
if [ -n "$tin" ] && [ -n "$tout" ]; then
  awk -v a="$tin" -v b="$tout" -v i="$pin" -v o="$pout" -v q="$bytes" 'BEGIN { printf "{\"total_cost_usd\": %.6f, \"in_tokens\": %d, \"out_tokens\": %d, \"question_bytes\": %d}\n", (a * i + b * o) / 1000000, a, b, q }'
else
  # an answer that was not counted is counted as the worst it could be
  printf '{"total_cost_usd": %s, "question_bytes": %d}\n' "$worst" "$bytes"
fi
[ "$rc" = 0 ] && [ -s "$w/reply" ] || { echo "ask ended with status $rc"; exit 1; }
[ "$(grep -v '^[[:space:]]*$' "$w/reply" | tail -1)" = END ] || { echo "the answer does not end with END (cut off?)"; exit 1; }
first=$(head -1 "$w/reply")
body() { sed '1d' "$w/reply" | sed '$d'; }
case $first in
  "HAND ON") to=$(sed -n 's/^write //p' "$order.next" | head -1) ;;
  "ASK "*) t=${first#ASK }; to=$(sed -n 's/^ask //p' "$order.next" | grep -- "-to-$t\.md\$" | head -1) ;;
  *) echo "the answer's first line is neither HAND ON nor ASK <stage>"; exit 1 ;;
esac
[ -n "$to" ] || { echo "the order has no file for: $first"; exit 1; }
body > "$to"
echo "$first -> $to"
