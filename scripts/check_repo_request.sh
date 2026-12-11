#!/bin/sh
# The request writer's worker, offline (docs/request-step.md section 6, slice 3): workers/repo_request.cho is built here with the vendored provider
# transport and fed one request per case on standard input; the oracle for what it answered and wrote is outside the program (grep on the reply
# and the execution directory). Every case ends before a connection is made: the capabilities, each refusal of the task, the prompt it needs, a key
# it cannot read, a host that does not resolve. The call itself, the cut and the second call are measured by M2 (docs/request-step.md section 7)
# with the provider. The key never appears in what the worker printed or wrote. Prints `ok ...` / `FAIL ...` lines; exit 1 if a FAIL or the build
# failed.
# Usage: CANCHO=path/to/cancho [CANCHO_PACKAGES=dir] scripts/check_repo_request.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
. scripts/packages.sh
scratch=$1
fail=0
rq="$scratch/rq"; mkdir "$rq" || exit 1
ok() { echo "ok   repo request: $1"; }
bad() { echo "FAIL repo request: $1"; fail=1; }
libs=$(ls src/*.cho | grep -v '/main\.cho$')
all="workers/repo_request.cho $libs spike/lib/dns.cho vendor/cancho-code/*.cho $PKG/http-client/*.cho $PKG/tls/*.cho $PKG/x509/*.cho"

# the worker's own authority report is its review artefact
$C authority $all --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$rq/authority.txt"
if cmp -s "$rq/authority.txt" docs/authority-repo-request.txt; then ok "the worker's authority is the checked-in report"; else bad "the worker's authority differs from docs/authority-repo-request.txt"; diff docs/authority-repo-request.txt "$rq/authority.txt"; fi
$C check $all --std || fail=1
if ! $C build $all --std -o "$rq/worker"; then echo "FAIL repo request: the worker did not build"; exit 1; fi

KEY=TOPSECRET-KEY-MARKER-0123456789
printf '%s\n' "$KEY" > "$rq/key"
mkdir "$rq/ev_ok"; printf 'You turn one GitHub issue into a change request.\n' > "$rq/ev_ok/prompt.txt"
# request <name> [kind] [exec dir] [model] [host] [max_tokens] [key file]
request() {
  printf '{"contract":"forge-worker/1","verb":"execute","request_id":"r-%s","task":{"id":"t-%s","type":"%s","input":{}},"grants":{"execution_dir":"%s","request":{"key_file":"%s","host":"%s","model":"%s","max_tokens":%s}},"limits":{"timeout_ms":60000}}' \
    "$1" "$1" "${2:-repo.request}" "${3:-$rq/ev_$1}" "${7:-$rq/key}" "${5:-nonexistent.invalid}" "${4:-claude-haiku-5-5}" "${6:-16000}"
}
run() { request "$@" | "$rq/worker" > "$rq/reply_$1"; echo $? > "$rq/rc_$1"; }
has() { grep -q -- "$2" "$rq/$1"; }
check() { if has "$3" "$4"; then ok "$1: $2"; else bad "$1: $2"; fi; }
code() { check "$1" "answers failed with $2" "reply_$1" "\"state\":\"failed\".*\"code\":\"$2\""; }
fixture() { mkdir "$rq/ev_$1"; cp "$rq/ev_ok/prompt.txt" "$rq/ev_$1/"; }

printf '{"contract":"forge-worker/1","verb":"capabilities","request_id":"r-caps"}' | "$rq/worker" > "$rq/reply_caps"
check caps "names itself, the sync level and the task type" reply_caps '"repo-request".*"sync".*"repo.request"'

# the refusals of the task, before anything is read
fixture kind; run kind repo.review; code kind task-type-invalid
run relative repo.request relative/dir; code relative path-invalid
fixture keyrel; run keyrel repo.request "" "" "" "" relative-key; code keyrel path-invalid
fixture model; run model repo.request "" "bad model"; code model scope-invalid
fixture host; run host repo.request "" "" "a/b"; code host scope-invalid
fixture tokens; run tokens repo.request "" "" "" 0; code tokens limits-invalid
fixture tokensmax; run tokensmax repo.request "" "" "" 32001; code tokensmax limits-invalid
fixture tokensok; run tokensok repo.request "" "" "" 32000; code tokensok request-unavailable

# the prompt it needs
mkdir "$rq/ev_noprompt"; run noprompt; code noprompt input-unreadable
mkdir "$rq/ev_emptyprompt"; : > "$rq/ev_emptyprompt/prompt.txt"; run emptyprompt; code emptyprompt input-unreadable
mkdir "$rq/ev_bigprompt"; head -c 1048577 /dev/zero | tr '\0' 'x' > "$rq/ev_bigprompt/prompt.txt"; run bigprompt; code bigprompt input-unreadable

# a key that cannot be read, and a host that cannot be resolved: unavailable, nothing written, and the key is nowhere
fixture nokey; run nokey repo.request "" "" "" "" "$rq/absent"; code nokey request-unavailable
check nokey "says the key file could not be read" reply_nokey "the key file could not be read"
fixture unresolved; run unresolved; code unresolved request-unavailable
check unresolved "says the host could not be resolved" reply_unresolved "the host could not be resolved"
for n in kind relative keyrel model host tokens tokensmax tokensok noprompt emptyprompt bigprompt nokey unresolved; do
  [ "$(cat "$rq/rc_$n")" = 0 ] && ok "$n: exit 0" || bad "$n: exit status $(cat "$rq/rc_$n")"
  [ "$(wc -l < "$rq/reply_$n" | tr -d ' ')" = 1 ] && ok "$n: one line on standard output" || bad "$n: not one line on standard output"
done
for n in unresolved nokey bigprompt; do
  if [ ! -e "$rq/ev_$n/reply.txt" ] && [ ! -e "$rq/ev_$n/usage.jsonl" ] && [ ! -e "$rq/ev_$n/report.json" ] && [ ! -e "$rq/ev_$n/reply.cut.txt" ]; then ok "$n: nothing written beside the prompt"; else bad "$n: files were written"; fi
done
if grep -rq -- "$KEY" "$rq"/reply_* "$rq"/ev_*; then bad "the key appears in an answer or an execution directory"; else ok "the key appears in no answer and no execution directory"; fi
# garbage is a protocol error, not an answer
printf 'not json' | "$rq/worker" > "$rq/reply_garbage"; echo $? > "$rq/rc_garbage"
[ "$(cat "$rq/rc_garbage")" = 4 ] && ok "garbage on standard input: exit 4" || bad "garbage on standard input: exit $(cat "$rq/rc_garbage")"
exit "$fail"
