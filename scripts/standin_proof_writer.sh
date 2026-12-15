#!/bin/sh
# The stand-in for the model that writes acceptance proofs (docs/company.md section 45), used by tests/conformance/company_proof.sh in the place of
# the worker `workers/repo_request.cho`: one `execute` request on standard input, one response on standard output, no network call. The issue in the
# prompt holds a line `PROOFS=<word> <word> ...`, and call number n of the step answers with the n-th word (the last one again after that):
#   good      a proof that fails on the base and passes once the tool knows `edited`      other    the same, its case named MARKER-IN-THE-PROOF
#   never     one that fails on the base and on the change                 holds    one that passes on the base (given back)
#   today     one wrong about what holds today (given back)                noline   one with no word on line 2 (given back)
#   text      no JSON (given back)      open    one that cannot say whether line 2 is done      test    one that leaves line 2 to a test
#   cut       the worker fails `request-cut` after two calls               down     the worker fails `request-unavailable`
# It keeps each prompt and request beside the execution directory. It is a test oracle's fixture, not product logic.
req=$(cat)
dir=$(printf '%s' "$req" | sed -n 's/.*"execution_dir":"\([^"]*\)".*/\1/p')
rid=$(printf '%s' "$req" | sed -n 's/.*"request_id":"\([^"]*\)".*/\1/p')
tid=$(printf '%s' "$req" | sed -n 's/.*"task":{"id":"\([^"]*\)".*/\1/p')
printf '%s\n' "$req" >> "$dir/../requests.log"
n=$(wc -l < "$dir/../requests.log" | tr -d ' ')
cp "$dir/prompt.txt" "$dir/../sent-$n.txt"
word=$(sed -n 's/^PROOFS=//p' "$dir/prompt.txt" | head -1 | awk -v n="$n" '{ print (n > NF ? $NF : $n) }')
[ -e "$dir/../hold-$n" ] && { : > "$dir/../held-$n"; while [ -e "$dir/../hold-$n" ]; do sleep 0.1; done; }
fail() { printf '{"contract":"forge-worker/1","request_id":"%s","state":"failed","task_id":"%s","summary":"the request failed","evidence":[],"error":{"code":"%s","message":"the request failed","retryable":false}}\n' "$rid" "$tid" "$1"; exit 0; }
printf '{"in":3000,"out":400,"cache_write":0,"cache_read":0}\n' > "$dir/usage.jsonl"
still='{"name":"still knows one","covers":[2],"holds_today":true,"run":[{"argv":["atool","one"],"expect":{"exit":0}}]}'
alone='{"name":"still knows one","covers":[1],"holds_today":true,"run":[{"argv":["atool","one"],"expect":{"exit":0}}]}'
case1() { printf '{"name":"%s","covers":[1],"run":[{"argv":["atool","%s"],"expect":{"exit":%s}}]}' "$1" "$2" "$3"; }
proof() { printf 'Here it is.\n```json\n{"cases":[%s,%s]%s}\n```\n' "$1" "$2" "$3" > "$dir/reply.txt"; }
case "$word" in
  good) proof "$(case1 'knows the new line' edited 0)" "$still" '' ;;
  other) proof "$(case1 MARKER-IN-THE-PROOF edited 0)" "$still" '' ;;
  never) proof "$(case1 'knows @everyone' nobody 0)" "$still" '' ;;
  holds) proof "$(case1 'knows two' two 0)" "$still" '' ;;
  today) proof "$(case1 'knows the new line' edited 0)" '{"name":"wrong","covers":[2],"holds_today":true,"run":[{"argv":["atool","one"],"expect":{"exit":9}}]}' '' ;;
  noline) proof "$(case1 'knows the new line' edited 0)" "$alone" '' ;;
  open) proof "$(case1 'knows the new line' edited 0)" "$alone" ',"not_covered":[{"line":2,"why":"cannot-say"}]' ;;
  test) proof "$(case1 'knows the new line' edited 0)" "$alone" ',"not_covered":[{"line":2,"why":"a-test"}]' ;;
  text) printf 'I would rather not.\n' > "$dir/reply.txt" ;;
  cut) printf '{"in":3000,"out":16000,"cache_write":0,"cache_read":0}\n' >> "$dir/usage.jsonl"; fail request-cut ;;
  *) fail request-unavailable ;;
esac
ev=""; k=0
for f in reply.txt usage.jsonl; do
  sha=$( { sha256sum "$dir/$f" 2> /dev/null || shasum -a 256 "$dir/$f"; } | cut -c1-64); bytes=$(wc -c < "$dir/$f" | tr -d ' '); k=$((k + 1))
  [ -n "$ev" ] && ev="$ev,"
  ev="$ev{\"id\":\"ev-$k\",\"kind\":\"file\",\"ref\":\"$f\",\"sha256\":\"$sha\",\"bytes\":$bytes}"
done
printf '{"contract":"forge-worker/1","request_id":"%s","state":"succeeded","task_id":"%s","summary":"model request","evidence":[%s],"error":null}\n' "$rid" "$tid" "$ev"
