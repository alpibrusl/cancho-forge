#!/bin/sh
# The rehearsal's writer: a stand-in for workers/repo_request.cho that answers with the session's own M0 case file of the issue and calls no model.
# The first answer leaves the lines M0's cases do not name unanswered, so the return is rehearsed too; the second lists them as `a-test`. An issue M0
# could not say gets an answer that is no proof. $CASES: files N.json. A test oracle's fixture, not product logic.
req=$(cat); dir=$(printf '%s' "$req" | jq -r .grants.execution_dir); n=$(basename "$(dirname "$dir")")
printf '{"in":%s,"out":1000,"cache_write":0,"cache_read":0}\n' $(($(wc -c < "$dir/prompt.txt") / 3)) > "$dir/usage.jsonl"
if [ ! -f "$CASES/$n.json" ]; then echo 'It cannot be said.' > "$dir/reply.txt"
elif grep -q '^=== YOUR FIRST ANSWER ===$' "$dir/prompt.txt"; then
  lines=$(sed -n '/^=== ITS DONE WHEN LINES ===$/,/^=== THE TOOL /p' "$dir/prompt.txt" | grep -c '^[0-9][0-9]*\. ')
  { echo 'Again:'; jq -c --argjson n "$lines" '.not_covered = ([range(1;$n+1)] - [.cases[].covers[]] | map({line:.,why:"a-test"}))' "$CASES/$n.json"; } > "$dir/reply.txt"
else { echo '```json'; cat "$CASES/$n.json"; echo '```'; } > "$dir/reply.txt"; fi
echo '{"state":"succeeded"}'
