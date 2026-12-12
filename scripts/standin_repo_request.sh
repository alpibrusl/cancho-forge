#!/bin/sh
# The stand-in for the request writer's worker `workers/repo_request.cho` (docs/request-step.md section 3), used by
# tests/conformance/company_request.sh: it speaks the worker contract (one `execute` request on standard input, one response on standard
# output) and makes no network call. A line `MODE=<word>` in the prompt Forge wrote (`prompt.txt`, which holds the issue) says what the
# "model" answers: request (a REQUEST), longtitle (a REQUEST whose title is 84 bytes), toobig (a REQUEST the selection check refuses, then,
# asked again with the refusal, one it fits), toobig2 (refused both times), selbroken (a REQUEST the check fails on), decline (DECLINE unclear and a paragraph), garbage (text of neither shape), cut (the worker fails
# `request-cut`), down (the worker fails `request-unavailable`), silent (no `reply.txt`). It is a test oracle's fixture, not product logic:
# Forge parses the reply itself. It appends the request it was given to `requests.log` beside the execution directory.
req=$(cat)
dir=$(printf '%s' "$req" | sed -n 's/.*"execution_dir":"\([^"]*\)".*/\1/p')
rid=$(printf '%s' "$req" | sed -n 's/.*"request_id":"\([^"]*\)".*/\1/p')
tid=$(printf '%s' "$req" | sed -n 's/.*"task":{"id":"\([^"]*\)".*/\1/p')
printf '%s\n' "$req" >> "$dir/../requests.log"
mode=$(sed -n 's/^MODE=//p' "$dir/prompt.txt" | head -1)
again=no; grep -q '^=== YOUR FIRST ANSWER ===$' "$dir/prompt.txt" && again=yes
fail() { printf '{"contract":"forge-worker/1","request_id":"%s","state":"failed","task_id":"%s","summary":"the request failed","evidence":[],"error":{"code":"%s","message":"the request failed","retryable":false}}\n' "$rid" "$tid" "$1"; exit 0; }
printf '{"in":3000,"out":400,"cache_write":0,"cache_read":0}\n' > "$dir/usage.jsonl"
case "$mode" in
  request) printf 'REQUEST\ntitle: Append a line to a\nkind: bug\n---\nIn `src/a.cho`, call `edit(a, b)` once.\n' > "$dir/reply.txt" ;;
  longtitle) printf 'REQUEST\ntitle: Append a line to a, and say so in the title at a length past the eighty bytes asked\nkind: bug\n---\nIn `src/a.cho`, call `edit(a, b)` once.\n' > "$dir/reply.txt" ;;
  toobig) if [ "$again" = yes ]; then printf 'REQUEST\ntitle: Append a line to a, narrower\nkind: bug\n---\nIn `src/a.cho`, call `edit(a, b)` once.\n' > "$dir/reply.txt"
          else printf 'REQUEST\ntitle: Append a line to a\nkind: bug\n---\nTOOBIG: in `src/a.cho`, call `edit(a, b)` once.\n' > "$dir/reply.txt"; fi ;;
  toobig2) printf 'REQUEST\ntitle: Append a line to a\nkind: bug\n---\nTOOBIG: in `src/a.cho`, call `edit(a, b)` once.\n' > "$dir/reply.txt" ;;
  selbroken) printf 'REQUEST\ntitle: Append a line to a\nkind: bug\n---\nSELBROKEN: in `src/a.cho`, call `edit(a, b)` once.\n' > "$dir/reply.txt" ;;
  decline) printf 'DECLINE unclear\nThe issue does not say which file.\n' > "$dir/reply.txt" ;;
  garbage) printf 'Sure, here is a plan.' > "$dir/reply.txt" ;;
  cut) printf '{"in":3000,"out":16000,"cache_write":0,"cache_read":0}\n' >> "$dir/usage.jsonl"; fail request-cut ;;
  down) fail request-unavailable ;;
  silent) rm -f "$dir/reply.txt" ;;
esac
ev=""; n=0
for f in reply.txt usage.jsonl; do
  [ -f "$dir/$f" ] || continue
  sha=$( { sha256sum "$dir/$f" 2> /dev/null || shasum -a 256 "$dir/$f"; } | cut -c1-64); bytes=$(wc -c < "$dir/$f" | tr -d ' '); n=$((n + 1))
  [ -n "$ev" ] && ev="$ev,"
  ev="$ev{\"id\":\"ev-$n\",\"kind\":\"file\",\"ref\":\"$f\",\"sha256\":\"$sha\",\"bytes\":$bytes}"
done
printf '{"contract":"forge-worker/1","request_id":"%s","state":"succeeded","task_id":"%s","summary":"model request","evidence":[%s],"error":null}\n' "$rid" "$tid" "$ev"
