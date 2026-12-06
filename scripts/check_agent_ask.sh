#!/bin/sh
# spike/feature/agent-ask.sh with a stand-in for the ask program (a shell script: no model, no key, no network): an answer with
# no text in it is asked again once with the thinking off, both asks are counted, and no second ask is made that what is left of
# the run's money does not allow (docs/feature-pipeline.md section 47). A measurement's tool checked from outside.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL.   Usage: scripts/check_agent_ask.sh <scratch directory, empty>
set -u
cd "$(dirname "$0")/.." || exit 1
root=$(pwd); scratch=$1; fail=0
ok() { echo "ok   agent-ask: $1"; }
bad() { echo "FAIL agent-ask: $1"; fail=1; }
command -v jq > /dev/null || { echo "ok   agent-ask: skipped, no jq here"; exit 0; }
# the stand-in: with MODE=empty-first it writes no text unless told --thinking disabled; it says what it was told in calls.txt
cat > "$scratch/ask.sh" <<'ASK'
#!/bin/sh
out=; usage=; thinking=none
while [ $# -gt 1 ]; do case $1 in --out) out=$2 ;; --usage) usage=$2 ;; --thinking) thinking=$2 ;; esac; shift; done
echo "thinking=$thinking" >> "$CALLS"
if [ "$MODE" = empty-first ] && [ "$thinking" = none ]; then : > "$out"; echo "input_tokens=1000 output_tokens=16000 cache_creation_input_tokens=0 cache_read_input_tokens=0" >> "$usage"; exit 0; fi
if [ "$MODE" = always-empty ]; then : > "$out"; echo "input_tokens=1000 output_tokens=16000 cache_creation_input_tokens=0 cache_read_input_tokens=0" >> "$usage"; exit 0; fi
printf 'HAND ON\nthe report\nEND\n' > "$out"; echo "input_tokens=1000 output_tokens=200 cache_creation_input_tokens=0 cache_read_input_tokens=0" >> "$usage"
ASK
chmod +x "$scratch/ask.sh"; : > "$scratch/key"; : > "$scratch/roots"
mk() { r=$scratch/$1; mkdir -p "$r/out" "$r/logs" "$r/orders"; printf 'run vet.1\nwrite out/vet.1.md\n' > "$r/orders/1.txt.next"; echo "the role" > "$r/orders/1.txt"; }
go() { # go <run> <mode> [NAME=value ...]: one start of the agent in the run directory
  r=$scratch/$1; mode=$2; shift 2
  ( cd "$r" && env CALLS="$r/calls.txt" MODE="$mode" STAGE_ASK="$scratch/ask.sh" STAGE_KEY="$scratch/key" ROOTS="$scratch/roots" ASK_HOST=localhost \
      STAGE_ASK_MODEL=m STAGE_ASK_IN=3 STAGE_ASK_OUT=15 "$@" sh "$root/spike/feature/agent-ask.sh" vet run orders/1.txt > logs/1.log 2>&1 ); echo $?
}
mk a; rc=$(go a ok)
if [ "$rc" = 0 ] && [ "$(cat "$scratch/a/calls.txt")" = "thinking=none" ] && [ "$(cat "$scratch/a/out/vet.1.md")" = "the report" ]; then ok "an answer with text: one ask, nothing said of thinking"; else bad "an answer with text (exit $rc)"; cat "$scratch/a/logs/1.log"; fi
mk b; rc=$(go b empty-first)
if [ "$rc" = 0 ] && [ "$(tr '\n' ' ' < "$scratch/b/calls.txt")" = "thinking=none thinking=disabled " ] && [ "$(cat "$scratch/b/out/vet.1.md")" = "the report" ]; then ok "an answer with no text is asked again once with the thinking off"; else bad "the second ask (exit $rc)"; cat "$scratch/b/logs/1.log"; fi
if [ "$(grep '^{' "$scratch/b/logs/1.log" | jq '.asks == 2 and .in_tokens == 2000 and .out_tokens == 16200 and .total_cost_usd == 0.249')" = true ]; then ok "both asks are counted"; else bad "the count of two asks"; grep '^{' "$scratch/b/logs/1.log"; fi
mk c; rc=$(go c always-empty)
if [ "$rc" = 1 ] && [ "$(wc -l < "$scratch/c/calls.txt" | tr -d ' ')" = 2 ] && [ ! -e "$scratch/c/out/vet.1.md" ]; then ok "a second answer with no text: no third ask, nothing left, status 1"; else bad "always empty (exit $rc)"; fi
mk d; rc=$(go d empty-first STAGE_TOTAL=0.40)
if [ "$rc" = 1 ] && [ "$(wc -l < "$scratch/d/calls.txt" | tr -d ' ')" = 1 ] && grep -q "does not allow asking again" "$scratch/d/logs/1.log"; then ok "no second ask when what is left does not allow its worst cost"; else bad "the bound on the second ask (exit $rc)"; cat "$scratch/d/logs/1.log"; fi
mk e; rc=$(go e empty-first STAGE_TOTAL=0.60)
if [ "$rc" = 0 ] && [ "$(wc -l < "$scratch/e/calls.txt" | tr -d ' ')" = 2 ]; then ok "a second ask when what is left allows it"; else bad "the second ask under a bound (exit $rc)"; cat "$scratch/e/logs/1.log"; fi
mk f; rc=$(go f always-empty STAGE_ASK_THINKING=disabled)
if [ "$rc" = 1 ] && [ "$(cat "$scratch/f/calls.txt")" = "thinking=disabled" ]; then ok "with the thinking off by the operator's word there is no second ask"; else bad "thinking off from the start (exit $rc)"; fi
mk g; rc=$(go g always-empty STAGE_ASK_RETRY=between_tools)
if [ "$(tr '\n' ' ' < "$scratch/g/calls.txt")" = "thinking=none thinking=between_tools " ]; then ok "the second ask's word is the operator's"; else bad "the operator's word for the second ask"; fi
exit $fail
