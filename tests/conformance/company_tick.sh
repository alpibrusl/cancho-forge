#!/bin/sh
# `forge company tick` end to end (docs/company.md section 36; docs/tick.md slice B1, on the always-on branch): one pass of intake of each
# issues file the operator file's `sense` names, then run, then notify. The program under test is the forge binary; this script is the oracle
# only (cp, diff, grep). It reaches the verb's refusals: usage (no operator file, a word that is not now=), clock-invalid, path-invalid,
# operator-invalid (inside the company directory, not JSON, a `sense` of the wrong shape with its reason), tick-not-configured; and the good
# paths: two repositories sensed in order, each intake's lines and exit, an intake that fails not stopping the run, the run's exit being the
# tick's and what `forge company run` gives alone on a copy, the journal of a tick equal to that of intake then run by hand, notify not
# configured, notify configured and refusing without changing the tick's exit, a second tick that files nothing, a tick after the
# human gate is approved that exits 0; and slice B2: a repository whose forge/product.md is missing, a draft, without a Status line, Confirmed
# with a capital, over 64 KiB or a directory is skipped as tick-product-unconfirmed with its reason, nothing of it filed, the rest going on;
# and slice B4: outcomes recorded once for closed and merged pull requests with a verdict, the closing comment cleaned and cut, the tally,
# tick-prs-unreadable.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho tests/conformance/company_tick.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/../.." || exit 1
scratch=$1
fail=0
w="$scratch/ctk"
mkdir "$w" || exit 1
if ! $C build src/*.cho --std -o "$w/forge"; then
  echo "FAIL company tick: forge did not build"
  exit 1
fi
F="$w/forge"
ok() { echo "ok   company tick: $1"; }
bad() { echo "FAIL company tick: $1"; fail=1; }
check() { # name, command...
  name=$1; shift
  if "$@"; then ok "$name"; else bad "$name"; fi
}
tick() { # company dir, operator file, [now=...] -> output in $w/out, status in $w/rc
  "$F" company tick "$@" > "$w/out" 2>&1; echo $? > "$w/rc"
}
expect() { # name, status, text
  if [ "$(cat "$w/rc")" = "$2" ] && { [ -z "$3" ] || grep -qF -- "$3" "$w/out"; }; then ok "$1"; else bad "$1 (status $(cat "$w/rc"): $(cat "$w/out"))"; fi
}
has() { # name, text: the last output holds it
  if grep -qF -- "$2" "$w/out"; then ok "$1"; else bad "$1 (output: $(cat "$w/out"))"; fi
}

step='{"id":"fix","role":"builder","task_type":"repo.change","needs":[],"input":"x","check":"c.sh"}'
head='"model":{"provider":"stand","name":"m1"},"budget":{"input":1,"output":1,"cache_write":1,"cache_read":1,"max_cost":1,"price_table":"prices.json"},"human_gates":["go"],"roles":["builder","product"]'
mk() { # company dir
  mkdir -p "$1/changes" || exit 1
  printf '{"id":"co","mission":"m",%s,"repos":[{"id":"diff","kind":"library"},{"id":"api","kind":"service"}],"flows":{"bug":[%s],"feature":[%s]},"steps":[{"id":"ship","role":"product","task_type":"none","needs":[],"input":"x","gate":"go"}]}' "$head" "$step" "$step" > "$1/company.json"
  printf '{"_note":"test","stand":{"m1":{"in":1.0,"cache_write":1.0,"cache_read":1.0,"out":1.0}}}' > "$1/prices.json"
}
row() { # slug, checkout
  printf '{"kind":"library","slug":"%s","checkout":"%s","compiler_rev":"0123456789abcdef0123456789abcdef01234567","publish_allow":["src/**"],"max_patch_files":3,"max_patch_lines":9}' "$1" "$2"
}
confirm() { # checkout: a forge/product.md the board confirmed (slice B2)
  mkdir -p "$1/forge" || exit 1
  printf '# x\n\n**Status: confirmed by the board** (2026-12-07). Forge works only on the intents below.\n' > "$1/forge/product.md"
}
confirm "$w/ck-diff"
confirm "$w/ck-api"
repos="\"repos\":{\"diff\":$(row a/diff "$w/ck-diff"),\"api\":$(row a/api "$w/ck-api")}"
U=https://github.com
L_BUG='[{"name":"bug"}]'
cat > "$w/diff.json" <<EOF
[{"number":1,"title":"diff: a hunk header miscounts","body":"b","url":"$U/a/diff/issues/1","labels":$L_BUG,"state":"OPEN"},
 {"number":2,"title":"no label","body":"b","url":"$U/a/diff/issues/2","labels":[],"state":"OPEN"}]
EOF
cat > "$w/api.json" <<EOF
[{"number":3,"title":"api: a field is dropped","body":"b","url":"$U/a/api/issues/3","labels":$L_BUG,"state":"OPEN"}]
EOF
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"%s"},"api":{"issues":"%s"}}}' "$repos" "$w/diff.json" "$w/api.json" > "$w/op.json"
co="$w/co"
mk "$co"

# refusals: nothing is written by any of them
"$F" company tick "$co" > "$w/out" 2>&1; echo $? > "$w/rc"
expect "no operator file is usage, exit 2" 2 ""
tick "$co" "$w/op.json" "day=2026-12-07";                expect "a word that is not now= is usage, exit 2" 2 ""
tick "$co" "$w/op.json" "now=2026-13-01";                expect "a bad day is clock-invalid" 1 "refusal: clock-invalid"
tick "$co" "relative.json";                              expect "a relative operator file is path-invalid, exit 2" 2 "refusal: path-invalid"
tick "relative" "$w/op.json";                            expect "a relative company directory is path-invalid, exit 2" 2 "refusal: path-invalid"
cp "$w/op.json" "$co/op.json"
tick "$co" "$co/op.json";                                expect "an operator file inside the company directory is operator-invalid" 1 "reason: the operator file is inside the company directory"
rm "$co/op.json"
printf '{' > "$w/op-bad.json"
tick "$co" "$w/op-bad.json";                             expect "an operator file that is not JSON is operator-invalid" 1 "refusal: operator-invalid"
tick "$co" "$w/missing.json";                            expect "an operator file that is not there is operator-invalid" 1 "refusal: operator-invalid"
printf '{"workers":"/nowhere/workers",%s,"sense":{"gone":{"issues":"%s"}}}' "$repos" "$w/diff.json" > "$w/op-gone.json"
tick "$co" "$w/op-gone.json";                            expect "a sense key that is no repos row is operator-invalid" 1 "reason: sense: a key is not a row of repos"
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"rel.json"}}}' "$repos" > "$w/op-rel.json"
tick "$co" "$w/op-rel.json";                             expect "a relative issues file is operator-invalid" 1 "reason: sense.issues: not an absolute path"
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"%s","pr":"%s"}}}' "$repos" "$w/diff.json" "$w/diff.json" > "$w/op-two.json"
tick "$co" "$w/op-two.json";                             expect "an entry not of issues and, optionally, prs is operator-invalid" 1 "reason: sense: each entry is an object of issues and, optionally, prs"
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"%s","prs":"p.json"}}}' "$repos" "$w/diff.json" > "$w/op-prel.json"
tick "$co" "$w/op-prel.json";                            expect "a relative prs file is operator-invalid" 1 "reason: sense.prs: not an absolute path"
printf '{"workers":"/nowhere/workers",%s,"sense":{}}' "$repos" > "$w/op-empty.json"
tick "$co" "$w/op-empty.json";                           expect "an empty sense is operator-invalid" 1 "reason: sense: not an object of 1 to 64 repository ids"
printf '{"workers":"/nowhere/workers",%s}' "$repos" > "$w/op-none.json"
tick "$co" "$w/op-none.json";                            expect "no sense is tick-not-configured" 1 "refusal: tick-not-configured"
check "no refusal wrote a journal or a request file" sh -c "[ ! -e '$co/company.journal' ] && [ -z \"\$(ls '$co/changes')\" ]"

# the same pass by hand, on a copy: intake of each file, then run
hand="$w/hand"
mk "$hand"
"$F" company intake "$hand" "$w/op.json" "$w/diff.json" "now=2026-12-07" > "$w/hand.out" 2>&1
"$F" company intake "$hand" "$w/op.json" "$w/api.json" "now=2026-12-07" >> "$w/hand.out" 2>&1
"$F" company run "$hand" "$w/op.json" "now=2026-12-07" >> "$w/hand.out" 2>&1; hand_run=$?

# the good path
tick "$co" "$w/op.json" "now=2026-12-07"
expect "a tick exits with the run's exit ($hand_run)" "$hand_run" "tick: run exit $hand_run"
has "the first sensed repository is taken first" "tick: intake diff"
has "its bug is filed: chg-0001" "issue $U/a/diff/issues/1 filed as change chg-0001: proposed"
has "its issue with no label is skipped" "issue $U/a/diff/issues/2 skipped: intake-kind-unmapped"
has "its intake's exit is printed" "tick: intake diff exit 0"
has "the second repository's bug is filed: chg-0002" "issue $U/a/api/issues/3 filed as change chg-0002: proposed"
has "its intake's exit is printed" "tick: intake api exit 0"
check "diff is taken before api" sh -c "[ \$(grep -n 'tick: intake diff exit' '$w/out' | cut -d: -f1) -lt \$(grep -n 'tick: intake api\$' '$w/out' | cut -d: -f1) ]"
has "with no notify object, notify is not run" "tick: notify not configured"
has "the last line sums the pass" "tick: done intake 2/2 unconfirmed 0 run $hand_run notify -"
check "the last line is the summary" sh -c "tail -1 '$w/out' | grep -q '^tick: done intake 2/2 unconfirmed 0 run $hand_run notify - shadow 0/0 yes 0\$'"
check "the journal is the one intake and run make by hand" sh -c "sed 's/\"at\":\"[^\"]*\"//g' '$co/company.journal' > '$w/j1'; sed 's/\"at\":\"[^\"]*\"//g' '$hand/company.journal' > '$w/j2'; cmp -s '$w/j1' '$w/j2'"
check "the request files are the ones intake makes by hand" diff -r "$co/changes" "$hand/changes"

# a second tick files nothing new
tick "$co" "$w/op.json" "now=2026-12-07"
has "a second tick files nothing" "intake: 0 filed, 2 skipped"
has "and sums the same" "tick: done intake 2/2 unconfirmed 0 run $hand_run notify -"

check "the pass stops at the open gate, exit 10, as the run alone" sh -c "[ $hand_run = 10 ]"
"$F" company decide "$co" go approved "the board's word" > /dev/null 2>&1
tick "$co" "$w/op.json" "now=2026-12-07"
expect "after the gate is approved a tick exits 0" 0 "tick: done intake 2/2 unconfirmed 0 run 0 notify -"

# an intake that fails does not stop the run
co2="$w/co2"
mk "$co2"
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"%s"},"api":{"issues":"%s"}}}' "$repos" "$w/missing.json" "$w/api.json" > "$w/op-miss.json"
tick "$co2" "$w/op-miss.json" "now=2026-12-07"
has "a missing issues file is the intake's own refusal" "refusal: intake-file-malformed"
has "that intake's exit is printed" "tick: intake diff exit 1"
has "the next repository is still taken" "tick: intake api exit 0"
has "the run still runs" "tick: run exit"
has "the summary counts one intake of two" "tick: done intake 1/2 unconfirmed 0"

# notify configured: run, its exit printed, the tick's exit still the run's
co3="$w/co3"
mk "$co3"
printf '{"workers":"/nowhere/workers",%s,"notify":{"fetch":"/nowhere/fetch","host":"h","path":"/p","state":"%s"},"sense":{"api":{"issues":"%s"}}}' "$repos" "$w/notify-state" "$w/api.json" > "$w/op-note.json"
"$F" company notify "$co3" "$w/op-note.json" > "$w/note-alone.out" 2>&1; note_alone=$?
if grep -q 'operator-invalid' "$w/note-alone.out"; then
  bad "the notify fixture is not of the shape: $(cat "$w/note-alone.out")"
else
  tick "$co3" "$w/op-note.json" "now=2026-12-07"
  has "notify is run when configured, its exit printed" "tick: notify exit"
  rc3=$(cat "$w/rc")
  check "the tick's exit is the run's, not notify's" grep -qF "tick: run exit $rc3" "$w/out"
fi

# slice B2: only a repository whose forge/product.md is confirmed is sensed
unconf() { # name, setup of $w/ck-x (a shell line), reason
  co5="$w/co5-$(printf %s "$1" | tr -c 'a-z' '_')"
  rm -rf "$w/ck-x"; mkdir -p "$w/ck-x"
  sh -c "$2"
  mk "$co5"
  printf '{"workers":"/nowhere/workers","repos":{"diff":%s,"api":%s},"sense":{"diff":{"issues":"%s"},"api":{"issues":"%s"}}}' "$(row a/diff "$w/ck-x")" "$(row a/api "$w/ck-api")" "$w/diff.json" "$w/api.json" > "$w/op-x.json"
  tick "$co5" "$w/op-x.json" "now=2026-12-07"
  has "$1: skipped as tick-product-unconfirmed" "tick: intake diff skipped: tick-product-unconfirmed"
  has "$1: the reason" "reason: $3"
  check "$1: nothing of it is filed" sh -c "! grep -q 'a/diff/issues' '$co5/company.journal'"
  has "$1: the next repository is still taken" "tick: intake api exit 0"
  has "$1: the summary counts it" "tick: done intake 1/1 unconfirmed 1 run"
}
unconf "no forge folder (gateway today)" ":" "its checkout has no forge/product.md of at most 64 KiB that can be read"
unconf "a draft" "mkdir -p '$w/ck-x/forge' && printf 'Status: draft. Set it to Status: confirmed with the date.\n' > '$w/ck-x/forge/product.md'" "its forge/product.md says Status: draft"
unconf "no Status line" "mkdir -p '$w/ck-x/forge' && printf '# a product\nconfirmed\n' > '$w/ck-x/forge/product.md'" "its forge/product.md has no Status: with a word after it"
unconf "Confirmed with a capital" "mkdir -p '$w/ck-x/forge' && printf 'Status: Confirmed\n' > '$w/ck-x/forge/product.md'" "its forge/product.md says Status: Confirmed"
unconf "over 64 KiB" "mkdir -p '$w/ck-x/forge' && { printf 'Status: confirmed\n'; head -c 65536 /dev/zero | tr '\\0' 'x'; } > '$w/ck-x/forge/product.md'" "its checkout has no forge/product.md of at most 64 KiB that can be read"
unconf "product.md a directory" "mkdir -p '$w/ck-x/forge/product.md'" "its checkout has no forge/product.md of at most 64 KiB that can be read"

# slice B4: the outcomes of the shadow record, read from each sensed repository's prs file (docs/company.md section 37)
co6="$w/co6"
mk "$co6"
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"%s"}}}' "$repos" "$w/diff.json" > "$w/op-six.json"
tick "$co6" "$w/op-six.json" "now=2026-12-07"
P=$U/a/diff/pull
n=$(wc -l < "$co6/company.journal" | tr -d ' ')
verdict() { # seq, number
  printf '{"v":1,"seq":%s,"kind":"company.pr.verdict","task":"ship","url":"%s/%s","would":"no","held":"merge-evidence-missing: gate"}\n' "$1" "$P" "$2" >> "$co6/company.journal"
}
verdict $((n + 1)) 1
verdict $((n + 2)) 2
verdict $((n + 3)) 3
verdict $((n + 4)) 4
long=$(head -c 1500 /dev/zero | tr '\0' 'y')
cat > "$w/prs.json" <<EOF
[{"url":"$P/1","state":"CLOSED","comments":[{"body":"first"},{"body":"not needed\\nsee \`x\`"}]},
 {"url":"$P/2","state":"MERGED","comments":[{"body":"thanks"}]},
 {"url":"$P/3","state":"OPEN","comments":[]},
 {"url":"$P/4","state":"CLOSED","comments":[{"body":"$long"}]},
 {"url":"$P/9","state":"MERGED","comments":[]}]
EOF
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"%s","prs":"%s"}}}' "$repos" "$w/diff.json" "$w/prs.json" > "$w/op-prs.json"
tick "$co6" "$w/op-prs.json" "now=2026-12-07"
has "the outcomes of the closed and merged pull requests are recorded" "tick: shadow diff recorded 3"
check "shadow comes before the run" sh -c "[ \$(grep -n 'tick: shadow diff' '$w/out' | cut -d: -f1) -lt \$(grep -n 'tick: run exit' '$w/out' | cut -d: -f1) ]"
check "a close of a no is agreed, with the last comment cleaned" grep -qF '"kind":"company.pr.outcome","task":"ship","url":"'"$P"'/1","board":"closed","would":"no","agreed":true,"reason":"not needed see '"'"'x'"'"'"' "$co6/company.journal"
check "a merge of a no is a disagreement, with no reason" grep -qF '"kind":"company.pr.outcome","task":"ship","url":"'"$P"'/2","board":"merged","would":"no","agreed":false,"reason":""' "$co6/company.journal"
check "an open pull request gets nothing" sh -c "! grep -q 'company.pr.outcome.*pull/3\"' '$co6/company.journal'"
check "a pull request with no verdict gets nothing" sh -c "! grep -q 'pull/9' '$co6/company.journal'"
check "a long comment is cut to 1,000 bytes" grep -qF '"url":"'"$P"'/4","board":"closed","would":"no","agreed":true,"reason":"'"$(head -c 1000 /dev/zero | tr '\0' 'y')"'"' "$co6/company.journal"
has "the summary counts the agreements" "notify - shadow 2/3 yes 0"
"$F" company status "$co6" > "$w/st6" 2>&1
check "the journal with the outcomes replays" sh -c "! grep -q 'refusal' '$w/st6'"
tick "$co6" "$w/op-prs.json" "now=2026-12-07"
has "a second pass records nothing again" "tick: shadow diff recorded 0"
has "and sums the same" "shadow 2/3 yes 0"
check "no outcome is recorded twice" sh -c "[ \$(grep -c 'company.pr.outcome' '$co6/company.journal') = 3 ]"
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"%s","prs":"%s"}}}' "$repos" "$w/diff.json" "$w/missing-prs.json" > "$w/op-noprs.json"
tick "$co6" "$w/op-noprs.json" "now=2026-12-07"
has "a missing prs file is tick-prs-unreadable" "refusal: tick-prs-unreadable"
has "with its reason" "reason: the prs file cannot be read, or is over 1 MiB"
has "its exit is printed" "tick: shadow diff exit 1"
has "and the run still runs" "tick: run exit"
printf '{"url":"x","state":"OPEN"}' > "$w/prs-obj.json"
printf '{"workers":"/nowhere/workers",%s,"sense":{"diff":{"issues":"%s","prs":"%s"}}}' "$repos" "$w/diff.json" "$w/prs-obj.json" > "$w/op-objprs.json"
tick "$co6" "$w/op-objprs.json" "now=2026-12-07"
has "a prs file that is not an array is tick-prs-unreadable" "reason: the prs file is not an array of objects each with a plain url and a state"
check "no refusal wrote an outcome" sh -c "[ \$(grep -c 'company.pr.outcome' '$co6/company.journal') = 3 ]"

if [ "$fail" -eq 0 ]; then echo "company tick: PASS"; else echo "company tick: FAIL"; fi
exit "$fail"
