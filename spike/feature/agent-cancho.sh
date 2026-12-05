#!/bin/sh
# An agent command for stages.sh (docs/feature-pipeline.md, section 35): cancho-agent's `stage`, a cancho program that asks a model, runs the tools it asks for and goes on to the
# end. The tools are cancho-tools' MCP server, twice: reading the checkout, and reading and writing the run directory. Nothing here is another vendor's agent. The operator's
# choice of agent and a measurement's tool; no part of Forge.
# stages.sh adds three words: <stage> <run|answer> <order file>, and starts this in the run directory.
# From the environment (the operator's):
#   STAGE_BIN        cancho-agent's build/stage
#   STAGE_TOOLS_MCP  cancho-tools' build/mcp
#   STAGE_CHECKOUT   the directory the stage may read (never written: only the read-only tools of that server are offered)
#   STAGE_KEY        a file holding the key (the path goes to the program; this script never reads it)
#   STAGE_KIND, STAGE_HOST, STAGE_MODEL   anthropic|openai, the provider's host, the model (default anthropic, api.anthropic.com)
#   STAGE_PRICES     billionths of a dollar a token: in,out,written to the cache,read from it (the operator's word)
#   STAGE_STEPS      the most answers of one start (default 60);  STAGE_ANSWER  the most tokens of one answer (default 32000)
#   STAGE_THINKING   default|disabled|adaptive: the model's thinking, which counts in an answer's tokens (default disabled: section 35)
#   STAGE_BUDGET     the most one start may spend, USD;  STAGE_TOTAL  the most all the starts of this run may spend, USD
#   STAGE_RUN_MCP    a tool server built with `run` (cancho-tools, `dev/mcp build --with run`), for the run directory: the stage is then offered `run_run`, which
#                    starts a program of that build's programs directory (the operator's choice: here the compiler) in the run directory. Without it no program can be started.
#   STAGE_BIG_STAGES stages (apart by blanks) that are asked of another model: STAGE_BIG_MODEL, STAGE_BIG_PRICES, STAGE_BIG_THINKING (default adaptive)
#   ROOTS            a PEM bundle (default the system's)
# Standard output: the program's line a step, then one JSON object with total_cost_usd, as the other agent commands print.
set -u
stage=$1; kind=$2; order=$3
budget=${STAGE_BUDGET:-1}
model=$STAGE_MODEL; prices=$STAGE_PRICES; thinking=${STAGE_THINKING:-disabled}
case " ${STAGE_BIG_STAGES:-} " in *" $stage "*) model=$STAGE_BIG_MODEL; prices=$STAGE_BIG_PRICES; thinking=${STAGE_BIG_THINKING:-adaptive} ;; esac
runmcp=${STAGE_RUN_MCP:-$STAGE_TOOLS_MCP}; runtools=seek,list,peek,write,replace; runword=""
if [ -n "${STAGE_RUN_MCP:-}" ]; then runtools=$runtools,run; runword=' run_run starts a program in the run directory: give program (a name; the compiler is cancho) and args (a list of words, each its own string; no shell, no pipes), and read exit, stdout and stderr in its answer.'; fi
if [ -n "${STAGE_TOTAL:-}" ]; then
  spent=$(cat logs/*.log 2> /dev/null | grep '^{' | jq -s '[.[].total_cost_usd // 0] | add // 0')
  budget=$(awk -v t="$STAGE_TOTAL" -v s="${spent:-0}" -v b="$budget" 'BEGIN { l = t - s; if (l < b) b = l; printf "%.2f", b }')
  if awk -v b="$budget" 'BEGIN { exit !(b < 0.05) }'; then echo "nothing is left of the run's $STAGE_TOTAL USD (spent $spent)"; exit 1; fi
fi
micro=$(awk -v b="$budget" 'BEGIN { printf "%d", b * 1000000 }')
host=${STAGE_HOST:-api.anthropic.com}
ip=$(dscacheutil -q host -a name "$host" 2> /dev/null | awk '/^ip_address:/ {print $2; exit}')
[ -n "$ip" ] || ip=$(getent ahostsv4 "$host" 2> /dev/null | awk '{print $1; exit}')
[ -n "$ip" ] || { echo "cannot resolve $host"; exit 1; }
roots=${ROOTS:-}
if [ -z "$roots" ]; then for f in /etc/ssl/cert.pem /etc/ssl/certs/ca-certificates.crt; do [ -f "$f" ] && { roots=$f; break; }; done; fi
here=$(pwd); w=$here/logs/stage.$(basename "$order" .txt); mkdir -p "$w" || exit 2
cat > "$w/system" <<'EOT'
You work only through the tools you are given; you have no other way to read or write anything. Tools whose names begin with src_ read the checkout (a source repository; paths are relative to its top, as in docs/usb.md). Tools whose names begin with run_ read and write your run directory (paths relative to it, as in in/brief.md or out/design.1.md); every path your instructions give that is not said to be in the checkout is in the run directory. Read a long file in parts (peek takes a range of lines). Write a file with run_write: its whole text goes in the argument named stdin, with path and create: true for a new file (content-file is NOT for this; to change a file you wrote, give if-sha256 of what it holds, which the write's answer told you, or use run_replace). Do not compose a file before the call: write it as the call's stdin. Nobody reads your messages: what counts is the files you leave. When your work is complete, answer with one short line and no tool call.
EOT
[ -z "$runword" ] || printf '%s\n' "$runword" >> "$w/system"
"$STAGE_BIN" "${STAGE_KIND:-anthropic}" "$STAGE_KEY" "$roots" "$host" "$ip" 443 tls "$model" "$w/system" "$order" "$w" "${STAGE_STEPS:-60}" "$micro" "${STAGE_ANSWER:-32000}" "$thinking" "$prices" \
  "src_=ro=seek,list,peek=$STAGE_TOOLS_MCP --root $STAGE_CHECKOUT" "run_=rw=$runtools=$runmcp --root $here"; rc=$?
awk -F '\t' 'END { printf "{\"total_cost_usd\": %.6f, \"steps\": %d}\n", $6 / 1000000, $1 }' "$w/usage.tsv" 2> /dev/null
[ "$rc" = 0 ] || echo "stage ended: $(cat "$w/end.txt" 2> /dev/null)"
exit $rc
