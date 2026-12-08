#!/bin/sh
# `forge company waiting` and `forge company notify` end to end (docs/notify.md). The programs under test are the forge binary and the worker
# `workers/notify_send.cho`; this script and the stand-in for the operator's fetch it writes (a shell script: it keeps every body it is sent and
# answers what `$w/hooks/mode` says, as cancho-hooks would through fetch) are the oracle. Nothing here has a network.
#
# The good path: nothing waiting sends nothing; a proposed change is sent once, with the closed event; a rerun sends nothing; the change admitted
# clears it; filed again under a new change it is sent; an item cleared and waited on again (a held step retried and held again) is sent again;
# a 5xx, a refusal of fetch and an answer that is not an envelope leave the item unsent for the next run, which sends it. And one case per tag.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or a build failed.
# Usage: CANCHO=path/to/cancho tests/conformance/company_notify.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/../.." || exit 1
scratch=$1
fail=0
libs=$(ls src/*.cho | grep -v '/main\.cho$')
w="$scratch/cno"
mkdir "$w" "$w/workers" "$w/noworkers" "$w/hooks" "$w/opdir" || exit 1
if ! { $C build src/*.cho --std -o "$w/forge" && $C build workers/notify_send.cho $libs --std -o "$w/workers/notify_send"; }; then
  echo "FAIL company notify: a program did not build"
  exit 1
fi
F="$w/forge"
ok() { echo "ok   company notify: $1"; }
bad() { echo "FAIL company notify: $1"; fail=1; }
check() { # name, command...
  name=$1; shift
  if "$@"; then ok "$name"; else bad "$name"; fi
}
expect() { # name, status, text
  if [ "$(cat "$w/rc")" = "$2" ] && { [ -z "$3" ] || grep -qF -- "$3" "$w/out"; }; then ok "$1"; else bad "$1 (status $(cat "$w/rc"): $(cat "$w/out"))"; fi
}

# ---- the stand-in for fetch: `fetch --host H ... post PATH`, the body on standard input
H="$w/hooks"
cat > "$w/fetch" <<EOF
#!/bin/sh
# test double for cancho-fetch in front of cancho-hooks (tests/conformance/company_notify.sh)
body=\$(cat)
echo "\$*" >> "$H/argv"
mode=\$(cat "$H/mode" 2>/dev/null || echo 202)
case "\$mode" in
  refuse) printf '{"ok":false,"command":"fetch","schema":"fetch.v1","error":{"code":"UNAVAILABLE","rule":"fetch.connect-failed","message":"m"}}\n'; exit 8 ;;
  garbage) echo 'not an envelope'; exit 0 ;;
esac
printf '%s\n' "\$body" >> "$H/posts"
printf '{"ok":true,"command":"fetch","schema":"fetch.v1","data":{"status":%s,"headers":{},"body":"{}"}}\n' "\$mode"
EOF
chmod +x "$w/fetch"
mode() { echo "$1" > "$H/mode"; }
posts() { if [ -f "$H/posts" ]; then wc -l < "$H/posts" | tr -d ' '; else echo 0; fi; }

# ---- a company: `a` gated by `go`, `b` ungated; the flows file a change as one qa step
head='"model":{"provider":"stand","name":"m1"},"budget":{"input":1000,"output":1000,"cache_write":1000,"cache_read":1000,"max_cost":9,"price_table":"prices.json"},"human_gates":["go"],"roles":["builder","qa"]'
co="$w/co"
mkdir -p "$co/changes" || exit 1
printf '{"id":"co","mission":"m",%s,"repos":[{"id":"diff","kind":"library"}],"steps":[{"id":"a","role":"qa","task_type":"repo.gate","needs":[],"input":"x","gate":"go"},{"id":"b","role":"qa","task_type":"repo.gate","needs":[],"input":"x"}]}' "$head" > "$co/company.json"
printf '{"_note":"test","stand":{"m1":{"in":1.0,"cache_write":1.0,"cache_read":1.0,"out":1.0}}}' > "$co/prices.json"
S="$w/opdir/notify.log"
NO='"notify":{"fetch":"'"$w/fetch"'","host":"127.0.0.1:8080","path":"/events","state":"'"$S"'"}'
printf '{"workers":"%s",%s}' "$w/workers" "$NO" > "$w/op.json"
O="$w/op.json"
run() { "$F" company notify "$@" > "$w/out" 2>&1; echo $? > "$w/rc"; }
wait_() { "$F" company waiting "$@" > "$w/out" 2>&1; echo $? > "$w/rc"; }
rec() { # a record of kind $1 for task $2 with the rest $3, at the next seq
  n=$(($(wc -l < "$co/company.journal") + 1))
  printf '{"v":1,"seq":%s,"kind":"%s","task":"%s"%s}\n' "$n" "$1" "$2" "$3" >> "$co/company.journal"
}

# ---- waiting
wait_ "$co";                                   expect "waiting on a journal with none lists the open gate" 0 "gate:go gate gate=go"
wait_ "$co" format=json;                       expect "waiting as JSON" 0 '{"company":"co","items":[{"id":"gate:go","kind":"gate","gate":"go","detail":"","change":"","title":""}]}'
wait_ "$co" format=yaml;                       expect "an unknown format is usage, exit 2" 2 ""
wait_ "relative";                              expect "a relative company directory is path-invalid, exit 2" 2 "refusal: path-invalid"

# ---- refusals of notify, before any post
mode 202
"$F" company notify "$co" > "$w/out" 2>&1; echo $? > "$w/rc"; expect "missing arguments are usage, exit 2" 2 ""
run "$co" "relative.json";                     expect "a relative operator file is path-invalid, exit 2" 2 "refusal: path-invalid"
printf '{"workers":"%s"}' "$w/workers" > "$w/op-none.json"
run "$co" "$w/op-none.json";                   expect "no notify object is notify-not-configured" 1 "refusal: notify-not-configured"
printf '{"workers":"%s","notify":{"fetch":"%s","host":"h","path":"events","state":"%s"}}' "$w/workers" "$w/fetch" "$S" > "$w/op-bad.json"
run "$co" "$w/op-bad.json";                    expect "a path not beginning with / is operator-invalid" 1 "refusal: operator-invalid"
check "the reason names notify.path" grep -q "notify.path" "$w/out"
printf '{"workers":"%s","notify":{"fetch":"%s","host":"h","path":"/e","state":"%s","token":"x"}}' "$w/workers" "$w/fetch" "$S" > "$w/op-extra.json"
run "$co" "$w/op-extra.json";                  expect "a notify object with a key more is operator-invalid" 1 "refusal: operator-invalid"
printf '{"workers":"%s","notify":{"fetch":"%s","host":"h","path":"/e","state":"%s"}}' "$w/workers" "$w/fetch" "$co/notify.log" > "$w/op-inside.json"
run "$co" "$w/op-inside.json";                 expect "a sent list inside the company directory is operator-invalid" 1 "refusal: operator-invalid"
printf 'sent a\nwhat is this\n' > "$w/opdir/bad.log"
printf '{"workers":"%s","notify":{"fetch":"%s","host":"h","path":"/e","state":"%s"}}' "$w/workers" "$w/fetch" "$w/opdir/bad.log" > "$w/op-badlog.json"
run "$co" "$w/op-badlog.json";                 expect "a sent list with a line of another shape is notify-state-invalid" 1 "refusal: notify-state-invalid"
check "no refusal posted anything" [ "$(posts)" = 0 ]

# ---- the good path
"$F" company decide "$co" go approved "ok" > /dev/null 2>&1 || bad "decide go"
run "$co" "$O";                                expect "nothing waiting sends nothing, exit 0" 0 "notify: 0 sent, 0 unsent, 0 cleared"
check "nothing was posted" [ "$(posts)" = 0 ]
printf 'req' > "$w/req.txt"
"$F" company change add "$co" repo=diff kind=feature justification=operator "title=a \"quoted\" title" "file=$w/req.txt" > /dev/null 2>&1 || bad "change add"
run "$co" "$O";                                expect "a proposed change is sent" 0 "sent admit:chg-0001"
check "one post" [ "$(posts)" = 1 ]
check "the event is the closed object" grep -qF '{"type":"forge.waiting","company":"co","id":"admit:chg-0001","kind":"admit","gate":"admit:chg-0001","detail":"","change":"chg-0001","title":"a \"quoted\" title","text":"A change request waits to be admitted or rejected."}' "$H/posts"
check "fetch was asked for a post to the path on the host" grep -qF -- "--host 127.0.0.1:8080 --timeout-ms 10000 --max-bytes 65536 --body-stdin --content-type application/json post /events" "$H/argv"
check "the sent list records it" grep -qx 'sent admit:chg-0001' "$S"
run "$co" "$O";                                expect "a rerun sends nothing" 0 "notify: 0 sent, 0 unsent, 0 cleared"
check "still one post" [ "$(posts)" = 1 ]
"$F" company decide "$co" admit:chg-0001 approved "fine" > /dev/null 2>&1 || bad "decide admit"
run "$co" "$O";                                expect "an admitted change is cleared" 0 "cleared admit:chg-0001"
check "the sent list records the clearing" grep -qx 'cleared admit:chg-0001' "$S"

# ---- cleared, then waited on again: a held step
rec company.step.check_failed b ',"score":1,"total":2'
run "$co" "$O";                                expect "a held step is sent" 0 "sent retry:b"
check "with its tag" grep -qF '"id":"retry:b","kind":"held","gate":"retry:b","detail":"check-failed"' "$H/posts"
"$F" company decide "$co" retry:b approved "again" > /dev/null 2>&1 || bad "decide retry"
run "$co" "$O";                                expect "the retried step is cleared" 0 "cleared retry:b"
rec company.step.check_failed b ',"score":1,"total":2'
n=$(posts)
run "$co" "$O";                                expect "held again, it is sent again" 0 "sent retry:b"
check "one more post" [ "$(posts)" = $((n + 1)) ]

# ---- failures leave the item unsent; the next run sends it
"$F" company change add "$co" repo=diff kind=feature justification=operator "title=second" "file=$w/req.txt" > /dev/null 2>&1 || bad "change add 2"
mode 503
run "$co" "$O";                                expect "a 5xx is notify-http-status, exit 1" 1 "refusal: notify-http-status"
check "the item line says the status" grep -qF "unsent admit:chg-0002: notify-http-status status=503" "$w/out"
check "the sent list does not hold it" sh -c "! grep -q 'admit:chg-0002' '$S'"
mode refuse
run "$co" "$O";                                expect "a refusal of fetch is notify-fetch-failed" 1 "refusal: notify-fetch-failed"
check "the item line names fetch's rule" grep -qF "rule=fetch.connect-failed" "$w/out"
mode garbage
run "$co" "$O";                                expect "an answer that is not an envelope is notify-answer-malformed" 1 "refusal: notify-answer-malformed"
printf '{"workers":"%s",%s}' "$w/noworkers" "$NO" > "$w/op-nowk.json"
mode 202
run "$co" "$w/op-nowk.json";                   expect "no worker is notify-worker-failed" 1 "refusal: notify-worker-failed"
run "$co" "$O";                                expect "the next run sends it" 0 "sent admit:chg-0002"
check "and nothing else" grep -qF "notify: 1 sent, 0 unsent, 0 cleared" "$w/out"
mkdir "$co/lock.d" 2>/dev/null; rmdir "$co/lock.d" 2>/dev/null

# ---- a change held by its cap (docs/cap-waiting.md): a cap of 0 cents holds an admitted change before it starts; abandoned, it is cleared
cc="$w/cc"
mkdir -p "$cc/changes" || exit 1
headc='"model":{"provider":"stand","name":"m1"},"budget":{"input":1000,"output":1000,"cache_write":1000,"cache_read":1000,"max_cost":9,"price_table":"prices.json","per_change":{"max_cents":0}},"human_gates":["go"],"roles":["builder","qa"]'
printf '{"id":"cc","mission":"m",%s,"repos":[{"id":"diff","kind":"library"}],"flows":{"feature":[{"id":"fix","role":"builder","task_type":"repo.change","needs":[],"input":"x","check":"c.sh"}]},"steps":[{"id":"b","role":"qa","task_type":"repo.gate","needs":[],"input":"x"}]}' "$headc" > "$cc/company.json"
cp "$co/prices.json" "$cc/" || exit 1
S2="$w/opdir/notify-cc.log"
printf '{"workers":"%s","notify":{"fetch":"%s","host":"127.0.0.1:8080","path":"/events","state":"%s"}}' "$w/workers" "$w/fetch" "$S2" > "$w/op-cc.json"
"$F" company change add "$cc" repo=diff kind=feature justification=operator "title=capped" "file=$w/req.txt" > /dev/null 2>&1 || bad "change add cc"
"$F" company decide "$cc" admit:chg-0001 approved "fine" > /dev/null 2>&1 || bad "decide admit cc"
run "$cc" "$w/op-cc.json";                     expect "a change held by its cap is sent as cap:chg-0001" 0 "sent cap:chg-0001"
check "with its facts and the fixed sentence" grep -qF '"id":"cap:chg-0001","kind":"cap","gate":"cap:chg-0001","detail":"cost spent=0 cap=0 starts=0 max_starts=none last=unknown patch=unknown","change":"chg-0001","title":"capped","text":"A change is held by its own cap; abandon it or allow it one more start."}' "$H/posts"
"$F" company decide "$cc" abandon:chg-0001 approved "nothing to start" > /dev/null 2>&1 || bad "decide abandon cc"
run "$cc" "$w/op-cc.json";                     expect "abandoned, it is cleared" 0 "cleared cap:chg-0001"
check "the sent list records the clearing" grep -qx 'cleared cap:chg-0001' "$S2"

exit "$fail"
