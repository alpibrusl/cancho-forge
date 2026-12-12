#!/bin/sh
# The replay writer (docs/request-step.md section 8, "Replay before paying"): a stand-in for workers/repo_request.cho that answers with a
# reply already paid for, `replies/<issue>.txt` beside it, the issue read from the prompt's `repository: <slug>, issue <n>` line. It calls no
# model and records no tokens. A second call (the narrower try, whose prompt holds `=== YOUR FIRST ANSWER ===`) has no recorded reply: it
# fails `request-unavailable`, so the replay shows which requests a paid run would ask again. A test oracle's fixture, not product logic.
req=$(cat)
dir=$(printf '%s' "$req" | sed -n 's/.*"execution_dir":"\([^"]*\)".*/\1/p')
rid=$(printf '%s' "$req" | sed -n 's/.*"request_id":"\([^"]*\)".*/\1/p')
tid=$(printf '%s' "$req" | sed -n 's/.*"task":{"id":"\([^"]*\)".*/\1/p')
fail() { printf '{"contract":"forge-worker/1","request_id":"%s","state":"failed","task_id":"%s","summary":"replay","evidence":[],"error":{"code":"%s","message":"%s","retryable":false}}\n' "$rid" "$tid" "$1" "$2"; exit 0; }
n=$(sed -n 's/^repository: .*, issue \([0-9][0-9]*\)$/\1/p' "$dir/prompt.txt" | head -1)
grep -q '^=== YOUR FIRST ANSWER ===$' "$dir/prompt.txt" && fail request-unavailable "replay: no recorded reply for the narrower try"
r="$(dirname "$0")/replies/$n.txt"
[ -n "$n" ] && [ -f "$r" ] || fail request-unavailable "replay: no recorded reply for this issue"
cp "$r" "$dir/reply.txt"
printf '{"in":0,"out":0,"cache_write":0,"cache_read":0}\n' > "$dir/usage.jsonl"
ev=""; k=0
for f in reply.txt usage.jsonl; do
  sha=$( { sha256sum "$dir/$f" 2> /dev/null || shasum -a 256 "$dir/$f"; } | cut -c1-64); bytes=$(wc -c < "$dir/$f" | tr -d ' '); k=$((k + 1))
  [ -n "$ev" ] && ev="$ev,"
  ev="$ev{\"id\":\"ev-$k\",\"kind\":\"file\",\"ref\":\"$f\",\"sha256\":\"$sha\",\"bytes\":$bytes}"
done
printf '{"contract":"forge-worker/1","request_id":"%s","state":"succeeded","task_id":"%s","summary":"replay","evidence":[%s],"error":null}\n' "$rid" "$tid" "$ev"
