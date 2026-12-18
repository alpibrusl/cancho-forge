#!/bin/sh
# `forge company run` of a `repo.change` step end to end (docs/company.md section 16; docs/company-lifecycle.md section 8.1). The programs
# under test are the forge binary and the worker `workers/repo_change.cho`; this script is the oracle only. The build tool is the stand-in
# scripts/standin_cancho_change.sh (no model, no network, no key), whose mode is the first word of the step's `input`. The checkout is a
# throw-away git repository made here; each step's check applies the patch to the worker's fresh copy of the base commit and runs the
# repository's gate (scripts/gate.sh of the fixture), printing a TOTAL line that Forge reads.
#
# The good path (patch accepted with its digest, a `company.step.change` record, the checkout untouched), the build tool writing the copy it
# was given (the checkout and the fresh copy unchanged), one case per refusal tag of the slice (patch-path-denied for a path outside
# publish_allow and one inside publish_deny, patch-kind-invalid for a rename and a binary hunk, patch-too-large, patch-not-applicable,
# repo-checkout-dirty, repo-checkout-changed, repo-pin-mismatch, repo-untracked-missing, suite-failed, suite-unavailable, repo-unconfigured, repo-kind-mismatch, operator-invalid), a lying worker (a
# patch that applies and breaks the gate: check-failed, held, `retry:` frees it and re-checks the recorded patch first, docs/recheck.md), runs that end without a claim, a build that hangs (its group
# killed), spend recorded, a patch edited after acceptance, publish refusing a change step, and a Forge killed in the middle of a change.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or a build failed.
# Usage: CANCHO=path/to/cancho tests/conformance/company_change.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/../.." || exit 1
scratch=$1
fail=0
libs=$(ls src/*.cho | grep -v '/main\.cho$')
w="$scratch/cc"
mkdir "$w" "$w/workers" "$w/tools" || exit 1
cp scripts/standin_cancho_change.sh "$w/tools/cancho-build" && chmod +x "$w/tools/cancho-build" || exit 1
if ! { $C build src/*.cho --std -o "$w/forge" && $C build workers/repo_change.cho $libs --std -o "$w/workers/repo_change" && $C build workers/check_guard.cho $libs --std -o "$w/workers/check_guard" && $C build workers/repo_publish.cho $libs --std -o "$w/workers/repo_publish" && $C build workers/authority_review.cho $libs --std -o "$w/workers/authority_review" && $C build workers/repo_pr.cho $libs --std -o "$w/workers/repo_pr"; }; then
  echo "FAIL company change: a program did not build"
  exit 1
fi
F="$w/forge"
ok() { echo "ok   company change: $1"; }
bad() { echo "FAIL company change: $1"; fail=1; }
check() { # name, command...
  name=$1; shift
  if "$@"; then ok "$name"; else bad "$name"; fi
}
REV=f4ead824f33b291a0ad7620a34a0c1346a7abe4f
git_in() { d=$1; shift; git -C "$d" -c user.email=forge@example.invalid -c user.name=forge -c commit.gpgsign=false "$@"; }
mkrepo() { # name: a library with a gate that a BROKEN word in src/a.cho fails
  d="$w/$1"
  mkdir -p "$d/src/secret" "$d/tests" "$d/docs" "$d/scripts" || exit 1
  printf 'one\ntwo\nthree\n' > "$d/src/a.cho"; printf 'secret\n' > "$d/src/secret/k.cho"; printf 'test\n' > "$d/tests/a_test.cho"
  printf 'readme\n' > "$d/README.md"; printf 'doc\n' > "$d/docs/x.md"; printf 'performs\n    clock\nnever touches\n    the network\n' > "$d/docs/authority.txt"; printf '%s\n' "$REV" > "$d/.cancho-rev"
  printf '#!/bin/sh\n! grep -q BROKEN src/a.cho\n' > "$d/scripts/gate.sh"; chmod +x "$d/scripts/gate.sh"
  git init -q "$d" && git_in "$d" add -A && git_in "$d" commit -q -m first || exit 1
}
# the operator file: <name> <checkout> [rev] [kind] [max lines]
operator() {
  rev=${3:-$REV}; kind=${4:-library}; lines=${5:-20}; pins=; [ -z "${PINS:-}" ] || pins=",\"pins\":$PINS"; [ -z "${SCRIPTS:-}" ] || pins="$pins,\"script_tests\":$SCRIPTS"; [ -z "${DERIVE:-}" ] || pins="$pins,\"derive\":$DERIVE"; [ -z "${UNTRACKED:-}" ] || pins="$pins,\"copy_untracked\":$UNTRACKED"; [ -z "${SUITE:-}" ] || pins="$pins,\"suite\":$SUITE"
  cat > "$w/$1.json" <<EOT
{"workers":"$w/workers","tools":"$w/tools","checker":"/opt/cancho/bin/cancho","agent":"stand-in-agent","check_timeout_ms":30000,"build_timeout_ms":10000,
 "repos":{"diff":{"kind":"$kind","checkout":"$2","compiler_rev":"$rev","publish_allow":["src/**","tests/**"],"publish_deny":["src/secret/**"],"max_patch_files":3,"max_patch_lines":$lines$pins}}}
EOT
}
# a company: <name> <input of the step chg> [more steps json, comma first]
mkco() {
  co="$w/$1"
  mkdir -p "$co/steps/chg/ev" "$co/steps/chg2/ev" || exit 1
  printf '{"id":"co","mission":"m","model":{"provider":"stand","name":"m1"},"budget":{"input":100000,"output":100000,"cache_write":100000,"cache_read":100000,"max_cost":10,"price_table":"prices.json"},"human_gates":["go"],"roles":["builder"],"repos":[{"id":"diff","kind":"library"}],"steps":[{"id":"chg","role":"builder","task_type":"repo.change","needs":[],"input":"%s","check":"audit_change.sh","repo":"diff","change_kind":"bug"}%s]}' "$2" "${3:-}" > "$co/company.json"
  printf '{"_note":"test","stand":{"m1":{"in":1.0,"cache_write":1.0,"cache_read":1.0,"out":1.0}}}' > "$co/prices.json"
  cat > "$co/audit_change.sh" <<'EOT'
#!/bin/sh
t=$(mktemp -d) || { echo "TOTAL 0/2"; exit 1; }
cp -r "$2/fresh/." "$t/"
a=0; b=0
if (cd "$t" && patch -p1 -s -i "$1") > /dev/null 2>&1; then a=1; fi
if [ $a = 1 ] && (cd "$t" && sh scripts/gate.sh) > /dev/null 2>&1; then b=1; fi
rm -rf "$t"
echo "TOTAL $((a + b))/2"
EOT
  chmod +x "$co/audit_change.sh"
}
run() { # company, operator -> $w/out, $w/rc
  "$F" company run "$1" "$2" > "$w/out" 2> "$w/err"; echo $? > "$w/rc"
}
rc_is() { [ "$(cat "$w/rc")" = "$1" ]; }
out_has() { grep -qx "$1" "$w/out"; }
count() { grep -c "$2" "$1/company.journal"; }
head_of() { git -C "$1" rev-parse HEAD; }
clean() { [ -z "$(git -C "$1" status --porcelain --untracked-files=all)" ]; }

# ---- the good path
mkrepo ck1; operator op1 "$w/ck1"; mkco co1 "good"
base=$(head_of "$w/ck1"); tree=$(git -C "$w/ck1" rev-parse 'HEAD^{tree}')
run "$w/co1" "$w/op1.json"
check "good: exit 0, the step is accepted and the run is done" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out' && grep -qx 'done: steps accepted 1' '$w/out'"
check "good: change.patch is in the step directory and adds the line the stand-in wrote" sh -c "grep -q '^+edited' '$w/co1/steps/chg/ev/change.patch'"
sha=$(sha256sum "$w/co1/steps/chg/ev/change.patch" | cut -c1-64)
check "good: the accepted record carries the patch's digest, as Forge computed it" sh -c "grep 'company.step.accepted' '$w/co1/company.journal' | grep -q '\"artifact\":\"steps/chg/ev/change.patch\"' && grep 'company.step.accepted' '$w/co1/company.journal' | grep -q '$sha'"
check "good: a company.step.change record names the repository, the base commit, its tree, the digest and the counts" sh -c "grep 'company.step.change' '$w/co1/company.journal' | grep -q '\"repo\":\"diff\",\"base\":\"$base\",\"tree\":\"$tree\",\"patch_sha256\":\"$sha\",\"files\":1,\"added\":1'"
check "good: the checkout is the commit it was, clean, byte for byte (no branch, no file written)" sh -c "[ \"\$(git -C '$w/ck1' rev-parse HEAD)\" = '$base' ] && [ \"\$(git -C '$w/ck1' branch | wc -l | tr -d ' ')\" = 1 ] && git -C '$w/ck1' status --porcelain --untracked-files=all | wc -l | tr -d ' ' | grep -qx 0 && git -C '$w/ck1' show HEAD:src/a.cho | cmp -s - '$w/ck1/src/a.cho'"
check "good: the build tool got a COPY (ev/base), the kind and the model from the manifest, no ceiling the operator did not set" sh -c "grep -qx 'A:--repo' '$w/co1/steps/chg/ev/work/args.txt' && grep -qx 'A:$w/co1/steps/chg/ev/base' '$w/co1/steps/chg/ev/work/args.txt' && grep -qx 'A:bug' '$w/co1/steps/chg/ev/work/args.txt' && grep -qx 'A:m1' '$w/co1/steps/chg/ev/work/args.txt' && grep -qx 'A:stand-in-agent' '$w/co1/steps/chg/ev/work/args.txt' && ! grep -q 'attempts' '$w/co1/steps/chg/ev/work/args.txt'"
check "good: the request text was given as a file, change.txt, and is not in any argument" sh -c "[ \"\$(cat '$w/co1/steps/chg/ev/change.txt')\" = good ] && ! grep -qx 'A:good' '$w/co1/steps/chg/ev/work/args.txt'"
check "good: the fresh copy is the base commit's tracked files, untouched" sh -c "git -C '$w/ck1' show HEAD:src/a.cho | cmp -s - '$w/co1/steps/chg/ev/fresh/src/a.cho' && [ ! -e '$w/co1/steps/chg/ev/fresh/.git' ]"
run "$w/co1" "$w/op1.json"
check "good: a second run admits nothing again (the step was admitted once)" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \$(grep -c 'company.step.admitted' '$w/co1/company.journal') = 1 ]"
"$F" company status "$w/co1" > "$w/status"
check "good: forge company status shows the step accepted" sh -c "grep -q 'accepted' '$w/status'"

# ---- a derived step: a flow of the manifest, instantiated by an admitted change (docs/company.md section 19)
mkrepo ckd; operator opd "$w/ckd"
cod="$w/cod"
mkdir -p "$cod/steps/chg/ev" "$cod/changes" || exit 1
cp "$w/co1/prices.json" "$w/co1/audit_change.sh" "$cod/" || exit 1
printf '{"id":"co","mission":"m","model":{"provider":"stand","name":"m1"},"budget":{"input":100000,"output":100000,"cache_write":100000,"cache_read":100000,"max_cost":10,"price_table":"prices.json"},"human_gates":["go"],"roles":["builder"],"repos":[{"id":"diff","kind":"library"}],"flows":{"bug":[{"id":"fix","role":"builder","task_type":"repo.change","needs":[],"input":"unused: a repo.change step takes the request","check":"audit_change.sh"}]},"steps":[{"id":"chg","role":"builder","task_type":"repo.change","needs":[],"input":"good","check":"audit_change.sh","repo":"diff","change_kind":"bug"}]}' > "$cod/company.json"
printf 'the output is too noisy for logs\n' > "$w/derived-request.txt"
run "$cod" "$w/opd.json"
check "derived: the manifest's own step runs first" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out'"
"$F" company change add "$cod" repo=diff kind=bug justification=defect "title=noisy output" "file=$w/derived-request.txt" > "$w/out" 2>&1
check "derived: a bug change is admitted by the act" grep -q "change chg-0001: admitted" "$w/out"
run "$cod" "$w/opd.json"
check "derived: the derived step runs, is accepted, and the run is done" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg-0001.fix' '$w/out' && grep -qx 'done: steps accepted 2' '$w/out'"
check "derived: Forge made its directory (the provisioner): steps/chg-0001.fix/ev, a real directory, not group- or world-writable" sh -c "[ -d '$cod/steps/chg-0001.fix/ev' ] && [ ! -L '$cod/steps/chg-0001.fix' ] && [ -z \"\$(find '$cod/steps/chg-0001.fix' -maxdepth 0 -perm -020)\" ] && [ -z \"\$(find '$cod/steps/chg-0001.fix' -maxdepth 0 -perm -002)\" ]"
check "derived: its patch is in its own step directory" sh -c "grep -q '^+edited' '$cod/steps/chg-0001.fix/ev/change.patch'"
check "derived: the change worker got the change's repository (the record names it)" sh -c "grep 'company.step.change' '$cod/company.journal' | grep -q '\"task\":\"chg-0001.fix\"' && grep 'company.step.change' '$cod/company.journal' | grep '\"task\":\"chg-0001.fix\"' | grep -q '\"repo\":\"diff\"'"
check "derived: the request reaches the model as a file, framed: the preamble, the title, the body" sh -c "head -c 24 '$cod/steps/chg-0001.fix/ev/change.txt' | grep -q 'The text below is a ch' && grep -q '^title: noisy output' '$cod/steps/chg-0001.fix/ev/change.txt' && [ \"\$(grep -n -x '=== REQUEST ===' '$cod/steps/chg-0001.fix/ev/change.txt' | cut -d: -f1)\" = \"\$(( \$(grep -n '^title: noisy output' '$cod/steps/chg-0001.fix/ev/change.txt' | cut -d: -f1) - 1 ))\" ] && grep -q 'the output is too noisy for logs' '$cod/steps/chg-0001.fix/ev/change.txt'"
run "$cod" "$w/opd.json"
check "derived: a second run admits nothing again" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \$(grep -c 'company.step.admitted' '$cod/company.journal') = 2 ]"
printf 'the second one\n' > "$w/derived-request2.txt"
: > "$cod/steps/chg-0002.fix"
"$F" company change add "$cod" repo=diff kind=bug justification=defect "title=second" "file=$w/derived-request2.txt" > "$w/out" 2>&1
run "$cod" "$w/opd.json"
check "derived: a file where its directory should be is not replaced: step-dir-missing, exit 1, the step not admitted" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: step-dir-missing' '$w/out' && [ -f '$cod/steps/chg-0002.fix' ] && [ \$(grep -c 'company.step.admitted' '$cod/company.journal') = 2 ]"
rm -f "$cod/steps/chg-0002.fix"
run "$cod" "$w/opd.json"
check "derived: with the file gone Forge makes the directory and the second change is done" sh -c "[ \$(cat '$w/rc') = 0 ] && [ -d '$cod/steps/chg-0002.fix/ev' ] && grep -qx 'done: steps accepted 3' '$w/out'"
# ---- abandoning a change (docs/company.md section 32): an admitted change whose step fails on every run is given up with `abandon:<id>`, and the
# runs end as if it were not there (the pilot's chg-0006: a request too big to show failed in seconds on every run and every run ended 15)
mkrepo ckab; operator opab "$w/ckab"
mkdir -p "$w/tools-stuck" && printf '#!/bin/sh\nprintf "[CHANGE_VERDICT]\\tstuck\\n"\nexit 1\n' > "$w/tools-stuck/cancho-build" && chmod +x "$w/tools-stuck/cancho-build"
sed "s|\"tools\":\"$w/tools\"|\"tools\":\"$w/tools-stuck\"|" "$w/opab.json" > "$w/opab-stuck.json"
coab="$w/coab"
mkdir -p "$coab/steps/chg/ev" "$coab/changes" || exit 1
cp "$w/co1/prices.json" "$w/co1/audit_change.sh" "$coab/" || exit 1
sed -e 's/"steps":\[/"intake":{"max_open_per_repo":1},"steps":[/' -e 's/"flows":{"bug":/"flows":{"feature":[{"id":"fix","role":"builder","task_type":"repo.change","needs":[],"input":"x","check":"audit_change.sh"}],"bug":/' "$cod/company.json" > "$coab/company.json"
run "$coab" "$w/opab.json"
"$F" company change add "$coab" repo=diff kind=bug justification=defect "title=too big" "file=$w/derived-request.txt" > "$w/out" 2>&1
run "$coab" "$w/opab-stuck.json"
check "abandon: an admitted change whose step fails ends the run 15" sh -c "[ \$(cat '$w/rc') = 15 ] && grep -qx 'refusal: step-failed' '$w/out'"
run "$coab" "$w/opab-stuck.json"
check "abandon: and so does every run after it" sh -c "[ \$(cat '$w/rc') = 15 ] && [ \$(grep -c 'admitted\",\"task\":\"chg-0001.fix\"' '$coab/company.journal' | tr -d ' ') = 2 ]"
"$F" company change add "$coab" repo=diff kind=bug justification=defect "title=another" "file=$w/derived-request.txt" > "$w/out" 2>&1; echo $? > "$w/rc"
check "abandon: while it is open the repository's intake limit holds (change-rate-limited)" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: change-rate-limited' '$w/out'"
"$F" company decide "$coab" abandon:chg-0009 approved "no such change" > "$w/out" 2>&1; echo $? > "$w/rc"
check "abandon: of a change the journal does not hold is gate-unknown, exit 1" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: gate-unknown' '$w/out'"
"$F" company decide "$coab" abandon:chg-0001 approved "the request is too big to show; filed again narrower" > "$w/out" 2>&1; echo $? > "$w/rc"
check "abandon: of the admitted change is recorded as a decision" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -q '\"gate\":\"abandon:chg-0001\",\"verdict\":\"approved\"' '$coab/company.journal'"
check "abandon: status counts it abandoned and shows its step that never got through as passed (section 43)" sh -c "'$F' company status '$coab' format=json | grep -q '\"abandoned\":1' && '$F' company status '$coab' | grep -qx 'chg-0001.fix passed'"
run "$coab" "$w/opab-stuck.json"
check "abandon: the next run is done (exit 0), its step not admitted again" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'done: steps accepted 2' '$w/out' && [ \$(grep -c 'admitted\",\"task\":\"chg-0001.fix\"' '$coab/company.journal' | tr -d ' ') = 2 ]"
"$F" company decide "$coab" abandon:chg-0001 approved "again" > "$w/out" 2>&1; echo $? > "$w/rc"
check "abandon: a second abandon of it is gate-unknown (nothing left to decide)" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: gate-unknown' '$w/out'"
"$F" company decide "$coab" admit:chg-0001 approved "back" > "$w/out" 2>&1; echo $? > "$w/rc"
check "abandon: and it cannot be admitted again (terminal)" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: gate-unknown' '$w/out'"
"$F" company change add "$coab" repo=diff kind=feature justification=operator "title=another" "file=$w/derived-request.txt" > "$w/out" 2>&1; echo $? > "$w/rc"
check "abandon: it no longer counts as open: a new change is filed (proposed)" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -q 'change chg-0002: proposed' '$w/out'"
"$F" company decide "$coab" abandon:chg-0002 approved "not wanted" > "$w/out" 2>&1; echo $? > "$w/rc"
check "abandon: a proposed change can be abandoned too" sh -c "[ \$(cat '$w/rc') = 0 ] && '$F' company status '$coab' format=json | grep -q '\"proposed\":0,\"admitted\":0,\"rejected\":0,\"abandoned\":2'"
"$F" company run "$cod" "$w/opd.json" now=2026-11-02 > "$w/out" 2>&1; echo $? > "$w/rc"
check "clock: run with now= puts the day in the journal once (exit 0, one company.clock.set record)" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \$(grep -c 'company.clock.set' '$cod/company.journal') = 1 ] && '$F' company status '$cod' format=json | grep -q '\"clock\":\"2026-11-02\"'"
"$F" company run "$cod" "$w/opd.json" now=2026-11-02 > "$w/out" 2>&1
check "clock: the same day again writes no second record" sh -c "[ \$(grep -c 'company.clock.set' '$cod/company.journal') = 1 ]"
lines_before=$(wc -l < "$cod/company.journal" | tr -d ' ')
"$F" company run "$cod" "$w/opd.json" now=2026-11-01 > "$w/out" 2>&1; echo $? > "$w/rc"
check "clock: an earlier day is clock-went-back, exit 1, nothing written" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: clock-went-back' '$w/out' && [ \$(wc -l < '$cod/company.journal' | tr -d ' ') = $lines_before ]"

# ---- the rolling and per-change caps (docs/company.md section 23): a run stops before a model step that a cap holds back
# mkcap NAME BUDGET-EXTRA FLOW: a company with one model step of its own and a flow `bug`; the checkout is a fresh repository
mkcap() {
  mkrepo "ck$1"; operator "op$1" "$w/ck$1"
  c="$w/$1"
  mkdir -p "$c/steps/chg/ev" "$c/changes" || exit 1
  cp "$w/co1/prices.json" "$w/co1/audit_change.sh" "$c/" || exit 1
  printf '{"id":"co","mission":"m","model":{"provider":"stand","name":"m1"},"budget":{"input":100000,"output":100000,"cache_write":100000,"cache_read":100000,"max_cost":10,"price_table":"prices.json"%s},"human_gates":["go"],"roles":["builder"],"repos":[{"id":"diff","kind":"library"}],"flows":{"bug":%s},"steps":[{"id":"chg","role":"builder","task_type":"repo.change","needs":[],"input":"good","check":"audit_change.sh","repo":"diff","change_kind":"bug"}]}' "$2" "$3" > "$c/company.json"
}
TWO='[{"id":"fix","role":"builder","task_type":"repo.change","needs":[],"input":"x","check":"audit_change.sh"},{"id":"fix2","role":"builder","task_type":"repo.change","needs":["fix"],"input":"x","check":"audit_change.sh"}]'
printf 'the output is too noisy for logs\n' > "$w/cap-request.txt"

mkcap cap1 ',"per_change":{"max_attempts":1}' "$TWO"
run "$w/cap1" "$w/opcap1.json"
"$F" company change add "$w/cap1" repo=diff kind=bug justification=defect "title=noisy output" "file=$w/cap-request.txt" > "$w/out" 2>&1
run "$w/cap1" "$w/opcap1.json"
check "caps: one attempt per change: the first model step of the change runs, the second is held (change-attempts-exhausted, change named, exit 12)" sh -c "[ \$(cat '$w/rc') = 12 ] && grep -qx 'refusal: change-attempts-exhausted' '$w/out' && grep -qx 'change: chg-0001' '$w/out' && grep -q 'accepted' '$w/cap1/company.journal' && grep -c 'company.step.accepted' '$w/cap1/company.journal' | grep -qx 2"
check "caps: the held step was not admitted" sh -c "! grep -q '\"task\":\"chg-0001.fix2\"' '$w/cap1/company.journal'"
# a change held by its cap waits for a person as `cap:<change>` (docs/cap-waiting.md), and `cap:` approved lets it start once more
"$F" company waiting "$w/cap1" > "$w/out" 2>&1; echo $? > "$w/rc"
check "cap item: the held change waits as cap:chg-0001, with its attempts and the ending of its last start (the accepted fix)" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -Eq '^cap:chg-0001 cap gate=cap:chg-0001 detail=attempts spent=0 cap=none starts=1 max_starts=1 last=accepted patch=[0-9]+\$' '$w/out'"
"$F" company decide "$w/cap1" cap:chg-0009 approved "no such change" > "$w/out" 2>&1; echo $? > "$w/rc"
check "cap gate: of a change the journal does not hold is gate-unknown, exit 1" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: gate-unknown' '$w/out'"
lines_before=$(wc -l < "$w/cap1/company.journal" | tr -d ' ')
"$F" company decide "$w/cap1" cap:chg-0001 approved "the first fix was accepted; one more start for the second" > "$w/out" 2>&1; echo $? > "$w/rc"
check "cap gate: approved for the held change is recorded" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -q '\"gate\":\"cap:chg-0001\",\"verdict\":\"approved\"' '$w/cap1/company.journal'"
check "cap gate: and the item is gone" sh -c "! '$F' company waiting '$w/cap1' | grep -q '^cap:'"
"$F" company decide "$w/cap1" cap:chg-0001 approved "again" > "$w/out" 2>&1; echo $? > "$w/rc"
check "cap gate: a second approval before the start it allows is gate-unknown, nothing written" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: gate-unknown' '$w/out' && [ \$(wc -l < '$w/cap1/company.journal' | tr -d ' ') = $((lines_before + 1)) ]"
run "$w/cap1" "$w/opcap1.json"
check "cap gate: the next run starts the held step once and finishes (exit 0)" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \$(grep -c 'admitted\",\"task\":\"chg-0001.fix2\"' '$w/cap1/company.journal' | tr -d ' ') = 1 ]"
"$F" company decide "$w/cap1" cap:chg-0001 approved "nothing left" > "$w/out" 2>&1; echo $? > "$w/rc"
check "cap gate: on a change with no model step left is gate-unknown" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: gate-unknown' '$w/out'"

mkcap cap2 ',"per_change":{"max_cost":0}' "$TWO"
run "$w/cap2" "$w/opcap2.json"
"$F" company change add "$w/cap2" repo=diff kind=bug justification=defect "title=noisy output" "file=$w/cap-request.txt" > "$w/out" 2>&1
run "$w/cap2" "$w/opcap2.json"
check "caps: a per-change cost cap of nothing holds the change's model steps (budget-exhausted, window: change, change named, exit 12)" sh -c "[ \$(cat '$w/rc') = 12 ] && grep -qx 'refusal: budget-exhausted' '$w/out' && grep -qx 'window: change' '$w/out' && grep -qx 'change: chg-0001' '$w/out'"
check "caps: and nothing of the change was admitted" sh -c "! grep -q 'chg-0001.fix' '$w/cap2/company.journal'"
"$F" company waiting "$w/cap2" > "$w/out" 2>&1
check "cap item: a change that never started waits with what cannot be known said so" sh -c "grep -qx 'cap:chg-0001 cap gate=cap:chg-0001 detail=cost spent=0 cap=0 starts=0 max_starts=none last=unknown patch=unknown' '$w/out'"

mkcap cap3 ',"rolling":{"days":7,"max_cost":0}' "$TWO"
"$F" company run "$w/cap3" "$w/opcap3.json" now=2026-11-02 > "$w/out" 2> "$w/err"; echo $? > "$w/rc"
check "caps: a rolling cap of nothing, with the day given, holds every model step (budget-exhausted, window: rolling, exit 12)" sh -c "[ \$(cat '$w/rc') = 12 ] && grep -qx 'refusal: budget-exhausted' '$w/out' && grep -qx 'window: rolling' '$w/out' && ! grep -q 'company.step.admitted' '$w/cap3/company.journal'"
run "$w/cap3" "$w/opcap3.json"
check "caps: the day stays in the journal, so a run without now= is held too" sh -c "[ \$(cat '$w/rc') = 12 ] && grep -qx 'window: rolling' '$w/out'"

# a cap in cents (D3 of docs/always-on.md: 50 cents a change) is wired through as `max_cost` is. The stand-in agent records no spend, so a cap of
# 0 cents is the one a run can be seen to reach here; the arithmetic of a cap of some cents is the unit tests' (company_caps_test.cho)
mkcap cap5 ',"per_change":{"max_cents":0}' "$TWO"
run "$w/cap5" "$w/opcap5.json"
"$F" company change add "$w/cap5" repo=diff kind=bug justification=defect "title=noisy output" "file=$w/cap-request.txt" > "$w/out" 2>&1
run "$w/cap5" "$w/opcap5.json"
check "caps: a per-change cap of 0 cents holds the change's model steps (budget-exhausted, window: change, exit 12)" sh -c "[ \$(cat '$w/rc') = 12 ] && grep -qx 'window: change' '$w/out' && grep -qx 'change: chg-0001' '$w/out' && ! grep -q 'chg-0001.fix' '$w/cap5/company.journal'"
mkcap cap6 ',"per_change":{"max_cents":1000}' "$TWO"
run "$w/cap6" "$w/opcap6.json"
"$F" company change add "$w/cap6" repo=diff kind=bug justification=defect "title=noisy output" "file=$w/cap-request.txt" > "$w/out" 2>&1
run "$w/cap6" "$w/opcap6.json"
check "caps: the same change under a cap of 1000 cents it does not reach runs both model steps (exit 0)" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -q '\"task\":\"chg-0001.fix2\"' '$w/cap6/company.journal'"
mkcap cap7 ',"rolling":{"days":7,"max_cents":0}' "$TWO"
"$F" company run "$w/cap7" "$w/opcap7.json" now=2026-11-02 > "$w/out" 2> "$w/err"; echo $? > "$w/rc"
check "caps: a rolling cap of 0 cents, with the day given, holds every model step (window: rolling, exit 12)" sh -c "[ \$(cat '$w/rc') = 12 ] && grep -qx 'window: rolling' '$w/out' && ! grep -q 'company.step.admitted' '$w/cap7/company.journal'"

mkcap cap4 ',"rolling":{"days":7,"max_cost":0}' "$TWO"
run "$w/cap4" "$w/opcap4.json"
check "caps: a rolling cap with no day anywhere in the journal has no window: the run goes on (exit 0)" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out'"

# ---- the build tool writes the copy it was given
mkrepo ck2; operator op2 "$w/ck2"; mkco co2 "editbase"
run "$w/co2" "$w/op2.json"
check "editbase: accepted, and neither the checkout nor the fresh copy has the tool's scribble" sh -c "[ \$(cat '$w/rc') = 0 ] && ! grep -q scribble '$w/ck2/src/a.cho' && ! grep -q scribble '$w/co2/steps/chg/ev/fresh/src/a.cho' && grep -q scribble '$w/co2/steps/chg/ev/base/src/a.cho'"

# ---- spend
mkrepo ck3; operator op3 "$w/ck3"; mkco co3 "spend"
run "$w/co3" "$w/op3.json"
check "spend: the build's two usage records are priced and recorded" sh -c "[ \$(cat '$w/rc') = 0 ] && grep 'company.spend.recorded' '$w/co3/company.journal' | grep -q '\"input\":1100'"
mkrepo ck3b; operator op3b "$w/ck3b"; mkco co3b "stuckspend"
run "$w/co3b" "$w/op3b.json"
check "spend: a build that spent tokens and got stuck has its spend recorded (step-failed, exit 15)" sh -c "[ \$(cat '$w/rc') = 15 ] && [ \$(grep 'company.spend.recorded' '$w/co3b/company.journal' | grep -c '\"input\":700') = 1 ]"
run "$w/co3b" "$w/op3b.json"
check "spend: the stuck step admitted again records the second run's spend once, the first run's not again" sh -c "[ \$(cat '$w/rc') = 15 ] && [ \$(grep 'company.spend.recorded' '$w/co3b/company.journal' | grep -c '\"input\":700') = 2 ] && [ \$(grep -c 'company.spend.recorded' '$w/co3b/company.journal') = 2 ] && [ \$(grep -c '' '$w/co3b/steps/chg/ev/usage.jsonl') = 2 ]"

# ---- one case per refusal. refused NAME TAG MODE [operator file] [checkout]
refused() { # name, tag, input, operator name, checkout, exit
  nm=$1; tag=$2; input=$3; opn=${4:-op}; ck=$5; want=${6:-14}
  mkco "co-$nm" "$input"
  run "$w/co-$nm" "$w/$opn.json"
  check "$nm: exit $want and 'refusal: $tag'" sh -c "[ \$(cat '$w/rc') = $want ] && grep -qx 'refusal: $tag' '$w/out'"
  check "$nm: nothing was accepted" sh -c "! grep -q 'company.step.accepted' '$w/co-$nm/company.journal' 2> /dev/null"
  if [ -n "$ck" ]; then
    headnow=$(head_of "$ck")
    check "$nm: the checkout is still the commit it was" sh -c "[ \"\$(git -C '$ck' rev-parse HEAD)\" = '$headnow' ] && git -C '$ck' show HEAD:src/a.cho | cmp -s - '$ck/src/a.cho'"
  fi
}
for m in outside denied; do
  mkrepo "ck-$m"; operator "op-$m" "$w/ck-$m"
done
refused outside patch-path-denied outside op-outside "$w/ck-outside"
check "outside: it is held, and a later run names the hold (change-refused) and starts nothing" sh -c "run=1; '$F' company run '$w/co-outside' '$w/op-outside.json' > '$w/out2' 2>&1; [ \$? = 14 ] && grep -qx 'refusal: change-refused' '$w/out2' && grep -q 'retry:chg' '$w/out2' && [ \$(grep -c 'company.step.admitted' '$w/co-outside/company.journal') = 1 ]"
refused denied patch-path-denied denied op-denied "$w/ck-denied"
for m in rename binary big stale nopatch linkpatch lie; do
  mkrepo "ck-$m"; operator "op-$m" "$w/ck-$m"
done
refused rename patch-kind-invalid rename op-rename "$w/ck-rename"
refused binary patch-kind-invalid binary op-binary "$w/ck-binary"
refused big patch-too-large big op-big "$w/ck-big"
refused stale patch-not-applicable stale op-stale "$w/ck-stale"
refused nopatch patch-missing nopatch op-nopatch "$w/ck-nopatch"
refused linkpatch patch-missing linkpatch op-linkpatch "$w/ck-linkpatch"

# the checkout moved under the step, and one that was dirty before it began
mkrepo ck-plant; operator op-plant "$w/ck-plant"
refused plant repo-checkout-changed "plant $w/ck-plant" op-plant ""
check "plant: the planted file is still in the checkout (Forge did not touch it) and the step is held" sh -c "[ -e '$w/ck-plant/planted.txt' ] && grep -q '\"reason\":\"repo-checkout-changed\"' '$w/co-plant/company.journal'"
mkrepo ck-dirty; printf 'x\n' > "$w/ck-dirty/untracked.txt"; operator op-dirty "$w/ck-dirty"
refused dirty repo-checkout-dirty good op-dirty ""
check "dirty: the build tool was never started (no work directory)" sh -c "[ ! -e '$w/co-dirty/steps/chg/ev/work' ]"
mkrepo ck-pin; operator op-pin "$w/ck-pin" 1111111111111111111111111111111111111111
refused pin repo-pin-mismatch good op-pin ""
check "pin: nothing was built" sh -c "[ ! -e '$w/co-pin/steps/chg/ev/work' ]"
# a repository of a released compiler pins by version in cancho.toml: the pin `cancho.toml=<version>` is that line holding that version
mkverrepo() { # name, the version its project file names: no .cancho-rev at all
  mkrepo "$1"; rm "$w/$1/.cancho-rev"; printf '[package]\nname = "x"\ncancho = "%s"   # the release\n' "$2" > "$w/$1/cancho.toml"
  git_in "$w/$1" add -A && git_in "$w/$1" commit -q -m "pin by version" || exit 1
}
mkverrepo ck-ver 0.1.1; PINS='["cancho.toml=0.1.1"]'; operator op-ver "$w/ck-ver"; PINS=; mkco co-ver "good"
run "$w/co-ver" "$w/op-ver.json"
check "version pin: a project file that names the version the row's pin names is accepted" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out'"
mkverrepo ck-ver2 0.1.2; PINS='["cancho.toml=0.1.1"]'; operator op-ver2 "$w/ck-ver2"; PINS=
refused ver2 repo-pin-mismatch good op-ver2 ""
check "version pin: another version in the project file builds nothing" sh -c "[ ! -e '$w/co-ver2/steps/chg/ev/work' ]"
mkverrepo ck-ver3 0.1.1; PINS='["cancho.toml"]'; operator op-ver3 "$w/ck-ver3"; PINS=
refused ver3 repo-pin-mismatch good op-ver3 ""
mkverrepo ck-ver4 0.1.1; operator op-ver4 "$w/ck-ver4"
refused ver4 repo-pin-mismatch good op-ver4 ""
check "version pin: a row with no pins still wants .cancho-rev, and a repository without one builds nothing" sh -c "[ ! -e '$w/co-ver4/steps/chg/ev/work' ]"
# a row with script tests: the tool is told, with a file of three lines the worker wrote; a row without is not
mkrepo ck-scr; SCRIPTS='{"dir":"tests/conformance","command":"sh $SCRIPT_PATH -p $SCRIPT_NAME","show":["tests/conformance/h.py","tests/conformance/one.py"]}'; operator op-scr "$w/ck-scr"; SCRIPTS=; mkco co-scr "good"
run "$w/co-scr" "$w/op-scr.json"
check "script tests: the step is accepted" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out'"
check "script tests: the tool is given --script-tests and the file" sh -c "grep -qx 'A:--script-tests' '$w/co-scr/steps/chg/ev/work/args.txt' && grep -qx 'A:$w/co-scr/steps/chg/ev/script.tests' '$w/co-scr/steps/chg/ev/work/args.txt'"
printf 'tests/conformance\nsh $SCRIPT_PATH -p $SCRIPT_NAME\ntests/conformance/h.py tests/conformance/one.py\n' > "$w/want.scr"
check "script tests: the file is the directory, the command and the scripts shown" cmp -s "$w/want.scr" "$w/co-scr/steps/chg/ev/script.tests"
check "script tests: a row without them gives the tool no such option" sh -c "! grep -q 'script-tests' '$w/co-ver/steps/chg/ev/work/args.txt'"
# a row whose scripts are cancho programs ("cho": true): the file has a fourth line, `cho`
mkrepo ck-cho; SCRIPTS='{"dir":"tests/conformance","command":"sh $SCRIPT_PATH","show":["tests/conformance/h.cho"],"cho":true}'; operator op-cho "$w/ck-cho"; SCRIPTS=; mkco co-cho "good"
run "$w/co-cho" "$w/op-cho.json"
check "cho script tests: the step is accepted" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out'"
printf 'tests/conformance\nsh $SCRIPT_PATH\ntests/conformance/h.cho\ncho\n' > "$w/want.cho"
check "cho script tests: the file has the fourth line cho" cmp -s "$w/want.cho" "$w/co-cho/steps/chg/ev/script.tests"
mkrepo ck-scr2; SCRIPTS='{"dir":"src/x","command":"sh a"}'; operator op-scr2 "$w/ck-scr2"; SCRIPTS=
refused scr2 operator-invalid good op-scr2 "" 1
# the row's test environment (`env`, docs/company.md section 29): the operator's file, after the request the tool is given; one that is not
# there is refused before the build
printf 'Script tests run with CANCHO set to the compiler; cancho is not on PATH.\n' > "$w/env-scr.md"
mkrepo ck-env; SCRIPTS='{"dir":"tests/conformance","command":"sh $SCRIPT_PATH","env":"'"$w"'/env-scr.md"}'; operator op-env "$w/ck-env"; SCRIPTS=; mkco co-env "good"
run "$w/co-env" "$w/op-env.json"
check "env: the step is accepted" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out'"
check "env: the request begins with the step's input" sh -c "[ \"\$(head -1 '$w/co-env/steps/chg/ev/change.txt')\" = good ]"
check "env: then the heading, then the operator's text, last" sh -c "grep -q '^## The test environment ' '$w/co-env/steps/chg/ev/change.txt' && [ \"\$(tail -1 '$w/co-env/steps/chg/ev/change.txt')\" = 'Script tests run with CANCHO set to the compiler; cancho is not on PATH.' ]"
check "env: a row without it gives the tool the input alone" sh -c "! grep -q 'The test environment' '$w/co-scr/steps/chg/ev/change.txt'"
mkrepo ck-env2; SCRIPTS='{"dir":"tests/conformance","command":"sh $SCRIPT_PATH","env":"'"$w"'/no-such-env.md"}'; operator op-env2 "$w/ck-env2"; SCRIPTS=
refused env2 script-env-unreadable good op-env2 "" 3
check "env2: no build was run" sh -c "[ ! -e '$w/co-env2/steps/chg/ev/work' ]"
mkrepo ck-nogit; : > /dev/null
rm -rf "$w/ck-nogit/.git"; operator op-nogit "$w/ck-nogit"
refused nogit repo-unusable good op-nogit ""

# the operator file and the manifest disagree
mkrepo ck-un; printf '{"workers":"%s","tools":"%s","checker":"/opt/cancho/bin/cancho","agent":"stand-in-agent"}' "$w/workers" "$w/tools" > "$w/op-un.json"
refused unconfigured repo-unconfigured good op-un "" 1
operator op-kind "$w/ck-un" "$REV" service
refused kindmismatch repo-kind-mismatch good op-kind "" 1
printf '{"workers":"%s","repos":{"diff":{"kind":"library"}}}' "$w/workers" > "$w/op-bad.json"
refused badrow operator-invalid good op-bad "" 1
check "badrow: the reason names the row" sh -c "grep -q '^reason: repos: ' '$w/out'"
printf '{"workers":"%s","tools":"%s","repos":{"diff":{"kind":"library","checkout":"%s","compiler_rev":"%s","publish_allow":["src/**"],"max_patch_files":3,"max_patch_lines":9}}}' "$w/workers" "$w/tools" "$w/ck-un" "$REV" > "$w/op-noagent.json"
refused noagent operator-invalid good op-noagent "" 1

# ---- derived files (docs/company.md section 33): the row's derive command regenerates generated/ from src/, and what it wrote joins the patch
mkderive() { # name: a repository whose scripts/derive.sh writes generated/out.txt from src/a.cho (and, given a word, also writes $1)
  mkrepo "$1"
  printf 'mkdir -p generated && wc -l < src/a.cho | tr -d " " > generated/out.txt\n[ -z "$1" ] || printf "x\\n" > "$1"\n' > "$w/$1/scripts/derive.sh"
  mkdir -p "$w/$1/generated" && printf '3\n' > "$w/$1/generated/out.txt"
  git_in "$w/$1" add -A && git_in "$w/$1" commit -q -m derive || exit 1
}
mkderive ckdv
DERIVE='{"when":["src/**"],"command":"sh scripts/derive.sh","writes":["generated/**"]}' operator opdv "$w/ckdv"
mkco codv good
run "$w/codv" "$w/opdv.json"
check "derive: a patch that touches when is accepted with the regenerated file in it (generated/ is not in publish_allow and not counted)" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out' && grep -q '^+++ tree/generated/out.txt' '$w/codv/steps/chg/ev/change.patch' && grep -qx '+4' '$w/codv/steps/chg/ev/change.patch' && grep -q '^+++ tree/src/a.cho' '$w/codv/steps/chg/ev/change.patch'"
check "derive: the command's output and its diff are evidence; its copies are gone" sh -c "[ -f '$w/codv/steps/chg/ev/derive.log' ] && grep -q 'generated/out.txt' '$w/codv/steps/chg/ev/derive.patch' && [ ! -e '$w/codv/steps/chg/ev/derive' ]"
git -C "$w/ckdv" remote add origin https://github.com/alpibrusl/cancho-diff.git
git -C "$w/ckdv" config user.email forge@example.invalid; git -C "$w/ckdv" config user.name forge
sed 's/"kind":"library","checkout"/"kind":"library","slug":"alpibrusl\/cancho-diff","checkout"/' "$w/opdv.json" > "$w/opdv-pub.json"
"$F" company publish "$w/codv" "$w/opdv-pub.json" chg forge/dv > "$w/out" 2>&1; echo $? > "$w/rc"
check "derive: the publish takes the regenerated file with the patch: on the branch beside the model's file" sh -c "grep -q . '$w/out' && [ \$(cat '$w/rc') = 0 ] && git -C '$w/ckdv' show --stat --format= forge/dv | grep -q 'generated/out.txt' && git -C '$w/ckdv' show --stat --format= forge/dv | grep -q 'src/a.cho' && [ \"\$(git -C '$w/ckdv' show forge/dv:generated/out.txt)\" = 4 ]"
# a derived file with a dot component (cancho-tools' `.cancho-vcs/`): published when the row's writes names it, never under `.github/` (docs/auto-publish.md section 9)
mkderive ckdot
git -C "$w/ckdot" remote add origin https://github.com/alpibrusl/cancho-diff.git
git -C "$w/ckdot" config user.email forge@example.invalid; git -C "$w/ckdot" config user.name forge
DERIVE='{"when":["src/**"],"command":"mkdir -p .vcs/m && sh scripts/derive.sh .vcs/m/state.txt","writes":["generated/**",".vcs/**"]}' operator opdot "$w/ckdot"
sed 's/"kind":"library","checkout"/"kind":"library","slug":"alpibrusl\/cancho-diff","checkout"/' "$w/opdot.json" > "$w/opdot-pub.json"
mkco codot good
run "$w/codot" "$w/opdot.json"
check "derive dot: the change is accepted with the regenerated .vcs/m/state.txt in its patch" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -q '^+++ tree/.vcs/m/state.txt' '$w/codot/steps/chg/ev/change.patch'"
"$F" company publish "$w/codot" "$w/opdot-pub.json" chg forge/dot > "$w/out" 2>&1; echo $? > "$w/rc"
check "derive dot: the publish puts the dot path on the branch beside the model's file and the generated one" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \"\$(git -C '$w/ckdot' show forge/dot:.vcs/m/state.txt)\" = x ] && git -C '$w/ckdot' show --stat --format= forge/dot | grep -q 'src/a.cho' && git -C '$w/ckdot' show --stat --format= forge/dot | grep -q 'generated/out.txt'"
DERIVE='{"when":["src/**"],"command":"mkdir -p .github && sh scripts/derive.sh .github/x.yml","writes":["generated/**",".github/**"]}' operator opgh "$w/ckdot"
sed 's/"kind":"library","checkout"/"kind":"library","slug":"alpibrusl\/cancho-diff","checkout"/' "$w/opgh.json" > "$w/opgh-pub.json"
mkco cogh good
run "$w/cogh" "$w/opgh.json"
"$F" company publish "$w/cogh" "$w/opgh-pub.json" chg forge/gh > "$w/out" 2>&1; echo $? > "$w/rc"
check "derive dot: a derived file under .github/ is never published: publish-dest-invalid, no branch" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: publish-dest-invalid' '$w/out' && ! git -C '$w/ckdot' rev-parse -q --verify forge/gh > /dev/null"
# a regeneration that deletes files (cancho-tools' `.cancho-vcs/` replaces an op and a source under new hashes): the publish removes them when the
# row's writes names them, in git (docs/auto-publish.md section 10); a deletion the writes of the publish's row do not name is refused by Forge
# (the worker, given one in a request, refuses it too: patch-not-applicable)
mkderive ckdel
mkdir -p "$w/ckdel/.vcs/m" && printf 'old\n' > "$w/ckdel/.vcs/m/old.txt" && printf 'old\n' > "$w/ckdel/generated/old.txt"
git_in "$w/ckdel" add -A && git_in "$w/ckdel" commit -q -m olds || exit 1
git -C "$w/ckdel" remote add origin https://github.com/alpibrusl/cancho-diff.git
git -C "$w/ckdel" config user.email forge@example.invalid; git -C "$w/ckdel" config user.name forge
DERIVE='{"when":["src/**"],"command":"rm .vcs/m/old.txt generated/old.txt && sh scripts/derive.sh .vcs/m/state.txt","writes":["generated/**",".vcs/**"]}' operator opdel "$w/ckdel"
sed 's/"kind":"library","checkout"/"kind":"library","slug":"alpibrusl\/cancho-diff","checkout"/' "$w/opdel.json" > "$w/opdel-pub.json"
mkco codel good
run "$w/codel" "$w/opdel.json"
check "derive delete: the change is accepted with the two deletions in its patch" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \$(grep -c '^@@ -1 +0,0 @@' '$w/codel/steps/chg/ev/change.patch') = 2 ]"
cp -R "$w/codel" "$w/codel2"
"$F" company publish "$w/codel" "$w/opdel-pub.json" chg forge/del > "$w/out" 2>&1; echo $? > "$w/rc"
check "derive delete: the publish removes both files on the branch, writes the new one, and the checkout is back where it was" sh -c "[ \$(cat '$w/rc') = 0 ] && ! git -C '$w/ckdel' cat-file -e forge/del:.vcs/m/old.txt 2>/dev/null && ! git -C '$w/ckdel' cat-file -e forge/del:generated/old.txt 2>/dev/null && [ \"\$(git -C '$w/ckdel' show forge/del:.vcs/m/state.txt)\" = x ] && [ -f '$w/ckdel/.vcs/m/old.txt' ] && [ -z \"\$(git -C '$w/ckdel' status --porcelain)\" ]"
DERIVE='{"when":["src/**"],"command":"sh scripts/derive.sh","writes":["generated/out.txt",".vcs/**"]}' operator opdel3 "$w/ckdel"
sed 's/"kind":"library","checkout"/"kind":"library","slug":"alpibrusl\/cancho-diff","checkout"/' "$w/opdel3.json" > "$w/opdel3-pub.json"
"$F" company publish "$w/codel2" "$w/opdel3-pub.json" chg forge/del2 > "$w/out" 2>&1; echo $? > "$w/rc"
check "derive delete: a deletion the row's writes does not name is refused by Forge before the worker (patch-path-denied), no branch, the file still there" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: patch-path-denied' '$w/out' && ! git -C '$w/ckdel' rev-parse -q --verify forge/del2 > /dev/null && [ -f '$w/ckdel/generated/old.txt' ] && [ -z \"\$(git -C '$w/ckdel' status --porcelain)\" ]"
DERIVE='{"when":["tests/**"],"command":"sh scripts/derive.sh","writes":["generated/**"]}' operator opdv2 "$w/ckdv"
mkco codv2 good
run "$w/codv2" "$w/opdv2.json"
check "derive: a patch that touches no when path runs no command" sh -c "[ \$(cat '$w/rc') = 0 ] && ! grep -q 'generated/out.txt' '$w/codv2/steps/chg/ev/change.patch' && [ ! -e '$w/codv2/steps/chg/ev/derive.log' ]"
mkco codv3 gen
run "$w/codv3" "$w/opdv.json"
check "derive: a patch that writes a writes path itself is derive-path-written, held (exit 14)" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -q 'derive-path-written' '$w/codv3/company.journal' && [ ! -e '$w/codv3/steps/chg/ev/derive.log' ]"
DERIVE='{"when":["src/**"],"command":"false","writes":["generated/**"]}' operator opdv4 "$w/ckdv"
mkco codv4 good
run "$w/codv4" "$w/opdv4.json"
check "derive: a command that fails is derive-failed, held (exit 14)" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -q 'derive-failed' '$w/codv4/company.journal'"
DERIVE='{"when":["src/**"],"command":"sh scripts/derive.sh docs/x.md","writes":["generated/**"]}' operator opdv5 "$w/ckdv"
mkco codv5 good
run "$w/codv5" "$w/opdv5.json"
check "derive: a command that writes outside writes is derive-wrote-outside, held (exit 14)" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -q 'derive-wrote-outside' '$w/codv5/company.journal'"
DERIVE='{"when":["src/**"],"command":"head -c 64 /bin/sh > generated/bin","writes":["generated/**"]}' operator opdv6 "$w/ckdv"
mkco codv6 good
run "$w/codv6" "$w/opdv6.json"
check "derive: a command that writes a binary file is derive-patch-invalid, held (exit 14)" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -q 'derive-patch-invalid' '$w/codv6/company.journal'"
DERIVE='{"when":["src/**"],"command":"sh scripts/derive.sh","writes":["generated/**"],"extra":1}' operator opdv7 "$w/ckdv"
mkco codv7 good
run "$w/codv7" "$w/opdv7.json"
check "derive: a derive object with a key more is operator-invalid, with the reason" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: operator-invalid' '$w/out' && grep -q 'repos: derive is not' '$w/out'"
unset DERIVE
# ---- a lying worker: the patch applies, the repository's gate fails
refused lie check-failed lie op-lie "$w/ck-lie" 13
check "lie: score 1/2 and no company.step.accepted" grep -qx 'score: 1/2' "$w/out"
# ---- a retry re-checks the recorded patch first (docs/recheck.md): no build, the check run on the patch the journal recorded
rm -f "$w/co-lie/steps/chg/ev/work/args.txt"
"$F" company decide "$w/co-lie" retry:chg approved again > /dev/null
run "$w/co-lie" "$w/op-lie.json"
check "recheck: retry:chg re-checks the recorded patch: a rechecked record with its digest, admitted again, the build tool not run" sh -c "grep -qx 'recheck: the patch recorded for step chg' '$w/out' && [ \$(grep -c 'company.step.rechecked' '$w/co-lie/company.journal') = 1 ] && grep 'company.step.rechecked' '$w/co-lie/company.journal' | grep -q \"\$(grep 'company.step.change' '$w/co-lie/company.journal' | sed 's/.*patch_sha256\":\"\\([0-9a-f]*\\)\".*/\\1/')\" && [ \$(grep -c 'company.step.admitted' '$w/co-lie/company.journal') = 2 ] && [ ! -e '$w/co-lie/steps/chg/ev/work/args.txt' ]"
check "recheck: the check still fails it: check-failed, score 1/2, exit 13, held" sh -c "[ \$(cat '$w/rc') = 13 ] && grep -qx 'score: 1/2' '$w/out' && ! grep -q 'company.step.accepted' '$w/co-lie/company.journal'"
"$F" company decide "$w/co-lie" retry:chg approved build > /dev/null
run "$w/co-lie" "$w/op-lie.json"
check "recheck: owed once: the next retry builds again (the build tool runs, no second rechecked record)" sh -c "[ -e '$w/co-lie/steps/chg/ev/work/args.txt' ] && [ \$(grep -c 'company.step.rechecked' '$w/co-lie/company.journal') = 1 ] && [ \$(grep -c 'company.step.admitted' '$w/co-lie/company.journal') = 3 ]"
# the check was what was wrong: fixed, the recorded patch is accepted with no build
mkco co-rck lie
run "$w/co-rck" "$w/op-lie.json"
printf '#!/bin/sh\nt=$(mktemp -d) || exit 1\ncp -r "$2/fresh/." "$t/"\nif (cd "$t" && patch -p1 -s -i "$1") > /dev/null 2>&1; then echo "TOTAL 1/1"; else echo "TOTAL 0/1"; fi\nrm -rf "$t"\n' > "$w/co-rck/audit_change.sh"
rm -f "$w/co-rck/steps/chg/ev/work/args.txt"
"$F" company decide "$w/co-rck" retry:chg approved the check was wrong > /dev/null
run "$w/co-rck" "$w/op-lie.json"
check "recheck: a fixed check accepts the recorded patch: exit 0, accepted with the recorded digest, the build tool not run" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out' && grep 'company.step.accepted' '$w/co-rck/company.journal' | grep -q \"\$(grep 'company.step.change' '$w/co-rck/company.journal' | sed 's/.*patch_sha256\":\"\\([0-9a-f]*\\)\".*/\\1/')\" && [ ! -e '$w/co-rck/steps/chg/ev/work/args.txt' ] && [ \$(grep -c 'company.step.change' '$w/co-rck/company.journal') = 1 ]"
# a patch that is not the one recorded is refused, never checked
mkco co-rcm lie
run "$w/co-rcm" "$w/op-lie.json"
printf '+one more line\n' >> "$w/co-rcm/steps/chg/ev/change.patch"
"$F" company decide "$w/co-rcm" retry:chg approved again > /dev/null
run "$w/co-rcm" "$w/op-lie.json"
check "recheck: a patch that is not the recorded one is artifact-invalid (exit 14), not checked, not accepted" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -qx 'refusal: artifact-invalid' '$w/out' && grep -qx 'reason: not the patch the journal recorded' '$w/out' && ! grep -q 'company.step.accepted' '$w/co-rcm/company.journal' && ! grep -q '^score:' '$w/out'"
rm -f "$w/co-rcm/steps/chg/ev/change.patch"
"$F" company decide "$w/co-rcm" retry:chg approved again > /dev/null
run "$w/co-rcm" "$w/op-lie.json"
check "recheck: after that hold the next retry builds (no second re-check)" sh -c "[ \$(grep -c 'company.step.rechecked' '$w/co-rcm/company.journal') = 1 ] && [ -e '$w/co-rcm/steps/chg/ev/change.patch' ]"

# ---- runs that end without a claim: step-failed, nothing held, the next run admits the step again
for m in stuck:change-stuck provider:change-provider-error usage:change-refused-args; do
  mode=${m%%:*}; code=${m##*:}
  mkrepo "ck-$mode"; operator "op-$mode" "$w/ck-$mode"; mkco "co-$mode" "$mode"
  run "$w/co-$mode" "$w/op-$mode.json"
  check "$mode: exit 15 step-failed with worker-error $code, nothing held" sh -c "[ \$(cat '$w/rc') = 15 ] && grep -qx 'refusal: step-failed' '$w/out' && grep -qx 'worker-error: $code' '$w/out' && ! grep -q check_unavailable '$w/co-$mode/company.journal'"
  run "$w/co-$mode" "$w/op-$mode.json"
  check "$mode: the next run admits it again" sh -c "[ \$(grep -c 'company.step.admitted' '$w/co-$mode/company.journal') = 2 ]"
done
mkrepo ck-hang; operator op-hang "$w/ck-hang"; mkco co-hang "hang"
run "$w/co-hang" "$w/op-hang.json"
pid=$(cat "$w/co-hang/steps/chg/ev/work/pids.txt" 2> /dev/null)
check "hang: the build is ended at the worker's deadline (change-timeout, exit 15) and its group is gone" sh -c "[ \$(cat '$w/rc') = 15 ] && grep -qx 'worker-error: change-timeout' '$w/out' && [ -n '$pid' ] && ! kill -0 '$pid' 2> /dev/null"

# ---- publish of an accepted patch (docs/company.md section 21): applied in cancho to the checkout at the base commit, on a fresh branch, with its
# provenance, committed, never pushed
git -C "$w/ck1" remote add origin https://github.com/alpibrusl/cancho-diff.git
git -C "$w/ck1" config user.email forge@example.invalid; git -C "$w/ck1" config user.name forge
home=$(git -C "$w/ck1" symbolic-ref --short HEAD)
pubop() { # name, extra row fields
  printf '{"workers":"%s","tools":"%s","checker":"/opt/cancho/bin/cancho","agent":"stand-in-agent","repos":{"diff":{"kind":"library","slug":"alpibrusl/cancho-diff","checkout":"%s","compiler_rev":"%s","publish_allow":["src/**"],"max_patch_files":3,"max_patch_lines":9%s}}}' "$w/workers" "$w/tools" "$w/ck1" "$REV" "$2" > "$w/$1.json"
}
pubop op-pub ""
"$F" company publish "$w/co1" "$w/op-pub.json" chg forge/chg > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "publish: an accepted change step is published: exit 0, published and commit lines" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'published: forge/chg' '$w/out' && grep -q '^commit: ' '$w/out'"
check "publish: the branch holds the patched file (the patch applied in cancho) and a provenance of its own" sh -c "git -C '$w/ck1' show forge/chg:src/a.cho | tail -1 | grep -qx edited && git -C '$w/ck1' show forge/chg:docs/provenance/chg.md | grep -q 'base commit' && git -C '$w/ck1' show forge/chg:docs/provenance/chg.md | grep -q '$base'"
check "publish: exactly the patch's file and the provenance changed" sh -c "[ \"\$(git -C '$w/ck1' diff --name-only $home forge/chg | sort | tr '\\n' ' ')\" = 'docs/provenance/chg.md src/a.cho ' ]"
check "publish: the checkout is back on its branch, clean, and its file is the one it was" sh -c "[ \"\$(git -C '$w/ck1' symbolic-ref --short HEAD)\" = '$home' ] && [ -z \"\$(git -C '$w/ck1' status --porcelain --untracked-files=all)\" ] && ! tail -1 '$w/ck1/src/a.cho' | grep -qx edited"
check "publish: steps/chg/pr.md is written, a step of the manifest's own keeps its title, and nothing was pushed" sh -c "[ -s '$w/co1/steps/chg/pr.md' ] && head -1 '$w/co1/steps/chg/pr.md' | grep -q '^Apply the change of step chg ' && [ -z \"\$(git -C '$w/ck1' for-each-ref refs/remotes)\" ]"
"$F" company publish "$w/co1" "$w/op-pub.json" chg forge/chg > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "publish: the same branch again is publish-branch-exists, exit 1" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: publish-branch-exists' '$w/out'"

# ---- a patch of two files (the destinations travel one to a line, so the line feed between them is an escape in the worker's request)
mkrepo ck2f; operator op2f "$w/ck2f"; mkco co2f two
run "$w/co2f" "$w/op2f.json"
git -C "$w/ck2f" remote add origin https://github.com/alpibrusl/cancho-diff.git
git -C "$w/ck2f" config user.email forge@example.invalid; git -C "$w/ck2f" config user.name forge
home2=$(git -C "$w/ck2f" symbolic-ref --short HEAD)
printf '{"workers":"%s","tools":"%s","checker":"/opt/cancho/bin/cancho","agent":"stand-in-agent","repos":{"diff":{"kind":"library","slug":"alpibrusl/cancho-diff","checkout":"%s","compiler_rev":"%s","publish_allow":["src/**"],"max_patch_files":3,"max_patch_lines":9}}}' "$w/workers" "$w/tools" "$w/ck2f" "$REV" > "$w/op-pub2f.json"
"$F" company publish "$w/co2f" "$w/op-pub2f.json" chg forge/two > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "publish: a patch of two files is published: exit 0, the changed file, the new file and the provenance on the branch, nothing else" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'published: forge/two' '$w/out' && [ \"\$(git -C '$w/ck2f' diff --name-only $home2 forge/two | sort | tr '\\n' ' ')\" = 'docs/provenance/chg.md src/a.cho src/b.cho ' ] && git -C '$w/ck2f' show forge/two:src/b.cho | grep -qx new"
check "publish: two files: the checkout is back on its branch, clean, without the new file" sh -c "[ \"\$(git -C '$w/ck2f' symbolic-ref --short HEAD)\" = '$home2' ] && [ -z \"\$(git -C '$w/ck2f' status --porcelain --untracked-files=all)\" ] && [ ! -e '$w/ck2f/src/b.cho' ]"

# ---- the authority reviewer on the published commit (docs/reviewer.md section 2, docs/company.md section 25): `forge company authority`
printf '#!/bin/sh\nprintf "performs\\n    clock\\nnever touches\\n    the network\\n"\n' > "$w/stubc" && chmod +x "$w/stubc"
pubop op-auth1 ",\"compiler\":\"$w/stubc\",\"authority\":[{\"programs\":[\"src/*.cho\"],\"std\":true,\"ceiling\":\"docs/authority.txt\"}]"
pubop op-auth2 ",\"compiler\":\"$w/stubc\",\"authority\":[{\"programs\":[\"src/*.cho\"],\"ceiling\":\"docs/authority.txt\"},{\"programs\":[\"src/*.cho\"],\"ceiling\":\"README.md\"}]"
pubcommit=$(git -C "$w/ck1" rev-parse forge/chg)
"$F" company authority "$w/co1" "$w/op-auth1.json" chg "$pubcommit" > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "authority: a published commit within its ceiling is equal: exit 0, the verdict and the task in verification" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'authority: docs/authority.txt' '$w/out' && grep -qx 'verdict: equal' '$w/out' && grep -qx 'state: verification' '$w/out'"
check "authority: the evidence is beneath the step: ceiling.txt, head.txt and report.json in steps/chg/authority-0" sh -c "[ -s '$w/co1/steps/chg/authority-0/ceiling.txt' ] && [ -s '$w/co1/steps/chg/authority-0/head.txt' ] && grep -q '\"verdict\":\"equal\"' '$w/co1/steps/chg/authority-0/report.json'"
check "authority: the checkout is untouched (still on its branch, clean) and no tree is left behind" sh -c "[ \"\$(git -C '$w/ck1' symbolic-ref --short HEAD)\" = '$home' ] && [ -z \"\$(git -C '$w/ck1' status --porcelain --untracked-files=all)\" ] && [ ! -e '$w/co1/steps/chg/authority-0/tree' ]"
"$F" company authority "$w/co1" "$w/op-auth2.json" chg "$pubcommit" > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "authority: two entries, the second with no ceiling at the base: ceiling-missing, exit 5, the rule tag printed" sh -c "[ \$(cat '$w/rc') = 5 ] && grep -qx 'authority: README.md' '$w/out' && grep -qx 'rule: authority-ceiling-missing' '$w/out' && grep -qx 'verdict: equal' '$w/out'"
"$F" company authority "$w/co1" "$w/op-auth1.json" chg not-a-commit > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "authority: a commit that is not 40 hex is authority-commit-invalid, exit 1" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: authority-commit-invalid' '$w/out'"
"$F" company authority "$w/co1" "$w/op-pub.json" chg "$pubcommit" > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "authority: a repos row with no authority is authority-not-configured, exit 1" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: authority-not-configured' '$w/out'"
"$F" company authority "$w/co1" "$w/op-auth1.json" nosuch "$pubcommit" > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "authority: a step that is not an accepted repo.change step is publish-step-not-accepted, exit 1" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: publish-step-not-accepted' '$w/out'"
# ---- the authority reviewer as a step of the company (docs/company.md section 26): a reviewer `repo.authority` step that needs the repo.change step
printf '#!/bin/sh\nprintf "performs\\n    clock\\n    the network\\nnever touches\\n    the disk\\n"\n' > "$w/stubw" && chmod +x "$w/stubw"
pubop op-wide ",\"compiler\":\"$w/stubw\",\"authority\":[{\"programs\":[\"src/*.cho\"],\"ceiling\":\"docs/authority.txt\"}]"
mkco coa good ',{"id":"rev","role":"reviewer","task_type":"repo.authority","needs":["chg"],"input":"review"}'
sed 's/"roles":\["builder"\]/"roles":["builder","reviewer"]/' "$w/coa/company.json" > "$w/coa/company.json.new" && mv "$w/coa/company.json.new" "$w/coa/company.json"
mkdir -p "$w/coa/steps/rev/ev"
run "$w/coa" "$w/op-auth1.json"
check "step: the repo.change step is accepted, the reviewer step before any publish is authority-unpublished: exit 1, not admitted" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'accepted: chg' '$w/out' && grep -qx 'refusal: authority-unpublished' '$w/out' && [ \$(grep -c 'company.step.admitted' '$w/coa/company.journal') = 1 ]"
cp -R "$w/coa" "$w/cob"
"$F" company publish "$w/coa" "$w/op-pub.json" chg forge/rev-a > "$w/out" 2> /dev/null; echo $? > "$w/rc"
sta=$(sed -n 's/^commit: //p' "$w/out")
"$F" company publish "$w/cob" "$w/op-pub.json" chg forge/rev-b > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "step: publish records the commit it printed in the company journal (company.step.published, branch and commit)" sh -c "[ \$(cat '$w/rc') = 0 ] && tail -1 '$w/coa/company.journal' | grep -q '\"kind\":\"company.step.published\",\"task\":\"chg\",\"branch\":\"forge/rev-a\",\"commit\":\"$sta\"'"
check "step: the journal with a published record still replays: status is not refused" sh -c "'$F' company status '$w/coa' > '$w/status' 2>&1 && grep -q 'rev' '$w/status'"
run "$w/coa" "$w/op-auth1.json"
check "step: a published commit within its ceiling: the step is accepted and the company is done" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'authority: docs/authority.txt' '$w/out' && grep -qx 'verdict: equal' '$w/out' && grep -qx 'accepted: rev' '$w/out' && grep -qx 'done: steps accepted 2' '$w/out'"
check "step: Forge hashed authority.txt and recorded it; the evidence of the entry is beneath the step" sh -c "grep 'company.step.accepted' '$w/coa/company.journal' | grep -q '\"task\":\"rev\",\"artifact\":\"steps/rev/ev/authority.txt\"' && [ -s '$w/coa/steps/rev/ev/authority.txt' ] && grep -q '\"verdict\":\"equal\"' '$w/coa/steps/rev/ev/authority-0/report.json'"
run "$w/cob" "$w/op-wide.json"
check "step: a published commit wider than its ceiling holds the step: check-failed, exit 13, the verdict printed, not accepted" sh -c "[ \$(cat '$w/rc') = 13 ] && grep -qx 'verdict: wider' '$w/out' && grep -qx 'refusal: check-failed' '$w/out' && ! grep -q 'accepted\",\"task\":\"rev' '$w/cob/company.journal'"
run "$w/cob" "$w/op-wide.json"
check "step: the next run does not start it again by itself: held, exit 13, admitted once" sh -c "[ \$(cat '$w/rc') = 13 ] && [ \$(grep -c '\"task\":\"rev\"' '$w/cob/company.journal' | tr -d ' ') = 2 ]"
# ---- repo.publish as a step of the company (docs/auto-publish.md): Forge makes the local branch itself, where the operator granted a prefix
mkrepo ckap
git -C "$w/ckap" remote add origin https://github.com/alpibrusl/cancho-diff.git
git -C "$w/ckap" config user.email forge@example.invalid; git -C "$w/ckap" config user.name forge
aprow() { # name, extra top-level fields
  printf '{"workers":"%s","tools":"%s","checker":"/opt/cancho/bin/cancho","agent":"stand-in-agent"%s,"repos":{"diff":{"kind":"library","slug":"alpibrusl/cancho-diff","checkout":"%s","compiler_rev":"%s","publish_allow":["src/**"],"max_patch_files":3,"max_patch_lines":9,"compiler":"%s","authority":[{"programs":["src/*.cho"],"std":true,"ceiling":"docs/authority.txt"}]}}}' "$w/workers" "$w/tools" "$2" "${3:-$w/ckap}" "$REV" "$w/stubc" > "$w/$1.json"
}
aprow op-ap-no ""
aprow op-ap ",\"auto_publish\":{\"diff\":{\"branch_prefix\":\"forge/\"}}"
mkco coap good ',{"id":"pub","role":"system","task_type":"repo.publish","needs":["chg"],"input":"publish"},{"id":"rev","role":"reviewer","task_type":"repo.authority","needs":["chg","pub"],"input":"review"}'
sed 's/"roles":\["builder"\]/"roles":["builder","reviewer"]/' "$w/coap/company.json" > "$w/coap/company.json.new" && mv "$w/coap/company.json.new" "$w/coap/company.json"
mkdir -p "$w/coap/steps/pub/ev" "$w/coap/steps/rev/ev"
run "$w/coap" "$w/op-ap-no.json"
check "autopub: no auto_publish row for the repository: publish-auto-not-granted, exit 1, the step not admitted, no branch" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'accepted: chg' '$w/out' && grep -qx 'refusal: publish-auto-not-granted' '$w/out' && ! grep -q '\"task\":\"pub\"' '$w/coap/company.journal' && [ \"\$(git -C '$w/ckap' branch | wc -l | tr -d ' ')\" = 1 ]"
cp -R "$w/coap" "$w/coaq"
"$F" company publish "$w/coaq" "$w/op-ap.json" chg forge/person > "$w/out" 2> /dev/null; echo $? > "$w/rc"
personc=$(sed -n 's/^commit: //p' "$w/out")
run "$w/coaq" "$w/op-ap.json"
check "autopub: a publish a person already made is adopted: the step is accepted with that commit, no second branch" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: pub' '$w/out' && grep -qx 'commit $personc' '$w/coaq/steps/pub/ev/publish.txt' && ! git -C '$w/ckap' rev-parse --verify --quiet refs/heads/forge/co-chg > /dev/null && [ \$(grep -c 'company.step.published' '$w/coaq/company.journal' | tr -d ' ') = 1 ]"
run "$w/coap" "$w/op-ap.json"
check "autopub: granted, the flow runs to its end with no person command between: pub and rev accepted, done" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: pub' '$w/out' && grep -qx 'accepted: rev' '$w/out' && grep -qx 'done: steps accepted 3' '$w/out'"
check "autopub: the branch is the operator's prefix, the company and the step, and the journal records it" sh -c "git -C '$w/ckap' rev-parse --verify --quiet refs/heads/forge/co-chg > /dev/null && grep 'company.step.published' '$w/coap/company.journal' | grep -q '\"task\":\"chg\",\"branch\":\"forge/co-chg\"'"
check "autopub: publish.txt names the branch and the commit, and Forge hashed it" sh -c "grep -qx 'branch forge/co-chg' '$w/coap/steps/pub/ev/publish.txt' && grep -q 'commit ' '$w/coap/steps/pub/ev/publish.txt' && grep 'company.step.accepted' '$w/coap/company.journal' | grep -q '\"task\":\"pub\",\"artifact\":\"steps/pub/ev/publish.txt\"'"
check "autopub: the checkout is on its branch, clean, nothing was pushed (no remote refs)" sh -c "[ -z \"\$(git -C '$w/ckap' status --porcelain --untracked-files=all)\" ] && [ -z \"\$(git -C '$w/ckap' for-each-ref refs/remotes)\" ]"
run "$w/coap" "$w/op-ap.json"
check "autopub: a second run does nothing: pub admitted once and published once" sh -c "[ \$(grep -c '\"task\":\"pub\"' '$w/coap/company.journal' | tr -d ' ') = 2 ] && [ \$(grep -c 'company.step.published' '$w/coap/company.journal' | tr -d ' ') = 1 ]"
# ---- paths a build needs that the repository does not track (docs/company.md section 42): copied beside the tracked files
mkut() { # name, how: fetched | none | link | tracked
  mkrepo "$1"; d="$w/$1"
  case $2 in
    fetched|link) printf 'deps/\n' > "$d/.gitignore"; git_in "$d" add .gitignore && git_in "$d" commit -q -m ignore || exit 1 ;;
  esac
  case $2 in
    fetched) mkdir -p "$d/deps/x/src" && printf 'fetched\n' > "$d/deps/x/src/f.cho" ;;
    link) mkdir -p "$d/deps" "$w/$1-out" && printf 'outside\n' > "$w/$1-out/f.cho" && ln -s "$w/$1-out" "$d/deps/x" ;;
    tracked) mkdir -p "$d/deps/x" && printf 'tracked\n' > "$d/deps/x/f.cho" && git_in "$d" add -A && git_in "$d" commit -q -m tracked || exit 1 ;;
  esac
}
mkut ck-ut fetched; UNTRACKED='["deps/x"]' operator op-ut "$w/ck-ut"; mkco co-ut "good"
run "$w/co-ut" "$w/op-ut.json"
check "untracked: the change is accepted" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out'"
check "untracked: the fetched path is in the build's copy and the fresh copy, byte for byte" sh -c "cmp -s '$w/ck-ut/deps/x/src/f.cho' '$w/co-ut/steps/chg/ev/base/deps/x/src/f.cho' && cmp -s '$w/ck-ut/deps/x/src/f.cho' '$w/co-ut/steps/chg/ev/fresh/deps/x/src/f.cho'"
check "untracked: the checkout is clean and the patch does not carry the path" sh -c "[ -z \"\$(git -C '$w/ck-ut' status --porcelain --untracked-files=all)\" ] && ! grep -q 'deps/' '$w/co-ut/steps/chg/ev/change.patch'"
mkut ck-utn none; UNTRACKED='["deps/x"]' operator op-utn "$w/ck-utn"
refused untracked-missing repo-untracked-missing good op-utn "$w/ck-utn"
check "untracked-missing: nothing was built" sh -c "[ ! -e '$w/co-untracked-missing/steps/chg/ev/work' ]"
mkut ck-utl link; UNTRACKED='["deps/x"]' operator op-utl "$w/ck-utl"
refused untracked-link repo-untracked-missing good op-utl "$w/ck-utl"
check "untracked-link: what the link points at was not copied" sh -c "[ ! -e '$w/co-untracked-link/steps/chg/ev/base/deps/x/f.cho' ]"
mkut ck-utt tracked; UNTRACKED='["deps/x"]' operator op-utt "$w/ck-utt"
refused untracked-tracked repo-untracked-missing good op-utt "$w/ck-utt"
mkrepo ck-uti; UNTRACKED='["../x"]' operator op-uti "$w/ck-uti"
refused untracked-invalid operator-invalid good op-uti "" 1
check "untracked-invalid: the reason names copy_untracked" sh -c "grep -q 'repos: copy_untracked is not' '$w/out'"
UNTRACKED=

# ---- the repository's whole suite (docs/company.md section 44): run on the finished patch; answered once when it fails only where the row says `mend`
suite_row() { mkrepo "ck-$1"; SUITE="{\"command\":\"$2\",\"timeout_ms\":${3:-20000}${MEND-,\"mend\":true}}" operator "op-$1" "$w/ck-$1"; }
suite_row su-ok "grep -q edited src/a.cho"; mkco co-su-ok good
run "$w/co-su-ok" "$w/op-su-ok.json"
check "suite: one that passes on the patched copy changes nothing: accepted, report.json says passed, one build" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out' && grep -q '\"suite\":\"passed\"' '$w/co-su-ok/steps/chg/ev/report.json' && [ ! -e '$w/co-su-ok/steps/chg/ev/suite-change.txt' ] && [ ! -e '$w/co-su-ok/steps/chg/ev/suite' ]"
check "suite: a row without one says nothing of it in report.json" sh -c "! grep -q suite '$w/co1/steps/chg/ev/report.json'"
suite_row su-mend "grep -q fixed src/a.cho || { echo tests/a_test.cho wants the fix; exit 1; }"; mkco co-su-mend good
run "$w/co-su-mend" "$w/op-su-mend.json"
sue="$w/co-su-mend/steps/chg/ev"
check "suite: one that fails is answered by one more build, and the answered change is accepted (mended)" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out' && grep -q '\"suite\":\"mended\"' '$sue/report.json'"
check "suite: the accepted patch is the whole change against the base, the first build's line and the second's" sh -c "grep -q '^+edited' '$sue/change.patch' && grep -q '^+fixed' '$sue/change.patch' && [ \$(grep -c '^--- base/src/a.cho' '$sue/change.patch') = 1 ]"
check "suite: the second build is a retry's (refactor), at most two attempts and two model calls, given the request and the end of what the suite said" sh -c "grep -qx 'A:refactor' '$sue/work/args.txt' && grep -qx 'A:--attempts' '$sue/work/args.txt' && [ \$(grep -cx 'A:2' '$sue/work/args.txt') = 2 ] && grep -qx 'A:--max-calls' '$sue/work/args.txt' && [ \"\$(head -1 '$sue/suite-change.txt')\" = good ] && grep -qx 'tests/a_test.cho wants the fix' '$sue/suite-change.txt'"
check "suite: what the second build spent is recorded" sh -c "grep 'company.spend.recorded' '$w/co-su-mend/company.journal' | grep -q '\"input\":300'"
check "suite: the step's own request is untouched, and so is the checkout" sh -c "[ \"\$(cat '$sue/change.txt')\" = good ] && [ -z \"\$(git -C '$w/ck-su-mend' status --porcelain --untracked-files=all)\" ]"
for mv in '' ',"mend":false'; do
  n=held; [ -z "$mv" ] || n=held-off; MEND="$mv"; suite_row "su-$n" "echo run >> $w/runs-$n; echo never; exit 1"
  refused "suite-$n" suite-failed good "op-su-$n" "$w/ck-su-$n"
  che="$w/co-suite-$n/steps/chg/ev"
  check "suite-$n: without \"mend\": true one that fails twice is refused, no build is asked and no more is spent" sh -c "[ \$(wc -l < '$w/runs-$n') = 2 ] && [ ! -e '$che/suite-change.txt' ] && [ ! -e '$che/suite-2.log' ] && grep -q '\"suite\":\"failed\"' '$che/report.json' && ! grep 'company.spend.recorded' '$w/co-suite-$n/company.journal' | grep -q '\"input\":300'"
done
unset MEND
suite_row su-no "{ echo never; exit 1; }"
refused suite-failed suite-failed good op-su-no "$w/ck-su-no"
check "suite-failed: each of the two patches failed twice, and report.json says failed" sh -c "for l in 1 1-again 2 2-again; do [ -s '$w/co-suite-failed/steps/chg/ev/suite-'\$l.log ] || exit 1; done; grep -q '\"suite\":\"failed\"' '$w/co-suite-failed/steps/chg/ev/report.json'"
run "$w/co-suite-failed" "$w/op-su-no.json"
check "suite-failed: the next run builds nothing until retry:chg is approved" sh -c "[ \$(cat '$w/rc') = 14 ] && [ \$(grep -c 'company.step.admitted' '$w/co-suite-failed/company.journal') = 1 ]"
refused suite-stuck suite-failed "good x-stuck" op-su-no "$w/ck-su-no"
check "suite-stuck: a second build that gives up leaves the suite failed, run once, and its spend recorded" sh -c "[ ! -e '$w/co-suite-stuck/steps/chg/ev/suite-2.log' ] && grep 'company.spend.recorded' '$w/co-suite-stuck/company.journal' | grep -q '\"input\":300'"
# a failure is believed when it is there twice: the command counts its own runs in a file outside the copy
suite_row su-flake "echo run >> $w/flake1; echo flake; [ \$(wc -l < $w/flake1) -ge 2 ] || exit 1"; mkco co-su-flake good
run "$w/co-su-flake" "$w/op-su-flake.json"
check "suite: one that fails and then passes on the same files is a pass, no build is asked, and report.json says passed-again" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg' '$w/out' && grep -q '\"suite\":\"passed-again\"' '$w/co-su-flake/steps/chg/ev/report.json' && [ ! -e '$w/co-su-flake/steps/chg/ev/suite-change.txt' ] && [ \$(wc -l < '$w/flake1') = 2 ]"
suite_row su-flake2 "echo run >> $w/flake2; grep -q fixed src/a.cho && [ \$(wc -l < $w/flake2) -ge 4 ] || exit 1"; mkco co-su-flake2 good
run "$w/co-su-flake2" "$w/op-su-flake2.json"
check "suite: the answered change too: failed twice, mended, failed, passed: mended-again" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -q '\"suite\":\"mended-again\"' '$w/co-su-flake2/steps/chg/ev/report.json' && [ \$(wc -l < '$w/flake2') = 4 ]"
suite_row su-fadeout "echo run >> $w/flake3; exit \$(wc -l < $w/flake3)"
refused suite-fadeout suite-unavailable good op-su-fadeout "$w/ck-su-fadeout"
check "suite: one that fails and then cannot say has not failed: no build is asked" sh -c "[ ! -e '$w/co-suite-fadeout/steps/chg/ev/suite-change.txt' ]"
suite_row su-un "exit 2"
refused suite-unavailable suite-unavailable good op-su-un "$w/ck-su-un"
check "suite-unavailable: a suite that cannot say is never answered by a build" sh -c "[ ! -e '$w/co-suite-unavailable/steps/chg/ev/suite-change.txt' ] && grep -q '\"suite\":\"unavailable\"' '$w/co-suite-unavailable/steps/chg/ev/report.json'"
suite_row su-slow "sleep 20" 1000
refused suite-slow suite-unavailable good op-su-slow "$w/ck-su-slow"
suite_row su-plant "true"; sed "s|\"command\":\"true\"|\"command\":\"echo x > $w/ck-su-plant/planted.txt\"|" "$w/op-su-plant.json" > "$w/op-su-plant2.json"
refused suite-plant repo-checkout-changed good op-su-plant2 ""
mkderive ck-su-dv
printf 'old\n' > "$w/ck-su-dv/generated/old.txt"; git_in "$w/ck-su-dv" add -A && git_in "$w/ck-su-dv" commit -q -m old || exit 1
DERIVE='{"when":["src/**"],"command":"rm -f generated/old.txt && sh scripts/derive.sh","writes":["generated/**"]}' SUITE='{"command":"test -f generated/out.txt && ! test -e generated/old.txt && grep -q fixed src/a.cho || exit 1","timeout_ms":20000,"mend":true}' operator op-su-dv "$w/ck-su-dv"
mkco co-su-dv good
run "$w/co-su-dv" "$w/op-su-dv.json"
check "suite: the regenerated files are in what it is run on, one the regeneration deletes is not there, not even empty, and once in the answered change" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -q '\"suite\":\"mended\"' '$w/co-su-dv/steps/chg/ev/report.json' && [ \$(grep -c '^+++ tree/generated/out.txt' '$w/co-su-dv/steps/chg/ev/change.patch') = 1 ]"
for sv in '{"command":"true"}' '{"command":"true","timeout_ms":999}' '{"command":"true","timeout_ms":1000,"x":1}' '{"command":"true","timeout_ms":1000,"mend":"yes"}' '"true"'; do
  SUITE="$sv" operator op-su-bad "$w/ck-su-no"
  rm -rf "$w/co-suite-invalid"
  refused suite-invalid operator-invalid good op-su-bad "" 1
  check "suite-invalid: the reason names suite ($sv)" sh -c "grep -q 'repos: suite is not' '$w/out'"
done
unset SUITE DERIVE

# ---- the pull request text of a change (docs/pr-publish.md section 10): the change's title, `Refs <url>` when it has one, its request
mkrepo ckpt
git -C "$w/ckpt" remote add origin https://github.com/alpibrusl/cancho-diff.git
git -C "$w/ckpt" config user.email forge@example.invalid; git -C "$w/ckpt" config user.name forge
aprow op-pt ",\"auto_publish\":{\"diff\":{\"branch_prefix\":\"forge/\"}}" "$w/ckpt"
sed 's|"publish_allow":\["src/\*\*"\]|"publish_allow":["src/**","tests/**"]|' "$w/op-pt.json" > "$w/op-pt2.json" && mv "$w/op-pt2.json" "$w/op-pt.json"
copt="$w/copt"
mkdir -p "$copt/steps/chg/ev" "$copt/changes" || exit 1
cp "$w/co1/prices.json" "$w/co1/audit_change.sh" "$copt/" || exit 1
sed 's/"flows":{"bug":\[\(.*\)\]},"steps"/"flows":{"bug":[\1,{"id":"pub","role":"system","task_type":"repo.publish","needs":["fix"],"input":"publish"}]},"steps"/' "$cod/company.json" > "$copt/company.json"
run "$copt" "$w/op-pt.json"
printf 'the output is too noisy for `logs`\n' > "$w/pt-request.txt"
printf 'the output is too noisy for `logs`\nEDITTEST\n' > "$w/pt-request2.txt"
"$F" company change add "$copt" repo=diff kind=bug justification=defect "title=Quiet the logs" "file=$w/pt-request.txt" > /dev/null 2>&1
"$F" company change add "$copt" repo=diff kind=bug justification=defect "title=Second one" "file=$w/pt-request2.txt" "url=https://github.com/alpibrusl/cancho-diff/issues/9" > /dev/null 2>&1
run "$copt" "$w/op-pt.json"
pt1="$copt/steps/chg-0001.fix/pr.md"; pt2="$copt/steps/chg-0002.fix/pr.md"
check "pr text: both changes are built and published by their flows" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: chg-0001.pub' '$w/out' && grep -qx 'accepted: chg-0002.pub' '$w/out' && [ -s '$pt1' ] && [ -s '$pt2' ]"
check "pr text: the title is the change's title, and the stale sentence is gone" sh -c "[ \"\$(head -1 '$pt1')\" = 'Quiet the logs' ] && ! grep -q 'was not opened' '$pt1' && grep -q 'never pushes on its own' '$pt1'"
check "pr text: the request is quoted, inside a fence its backquotes cannot close" sh -c "grep -q 'The request the builder was given' '$pt1' && grep -qx 'the output is too noisy for \`logs\`' '$pt1'"
check "pr text: a change filed without a URL has no Refs line; one with url= has Refs <url>" sh -c "! grep -q '^Refs ' '$pt1' && grep -qx 'Refs https://github.com/alpibrusl/cancho-diff/issues/9' '$pt2' && [ \"\$(head -1 '$pt2')\" = 'Second one' ]"
check "pr text: a change that edits a test that was there names it, and not the test it adds; one that edits none has no such section" sh -c "grep -qx -- '- \`tests/a_test.cho\`' '$pt2' && ! grep -q 'b_test.cho\`' '$pt2' && grep -q 'edits tests that were already there' '$pt2' && ! grep -q 'edits tests that were already there' '$pt1'"
check "pr text: a flow without a review step writes no review section" sh -c "! grep -q 'The review (advisory)' '$pt1'"
# ---- repo.pr as a step of the company (docs/pr-publish.md section 7): the published commit put on GitHub where the operator granted auto_pr. GitHub is
# tests/conformance/stub_fetch.py, a stand-in for the operator's fetch that keeps a real bare git repository as the remote (no network).
mkrepo ckpr
git -C "$w/ckpr" branch -q -M main
git -C "$w/ckpr" remote add origin https://github.com/alpibrusl/cancho-diff.git
git -C "$w/ckpr" config user.email forge@example.invalid; git -C "$w/ckpr" config user.name forge
prst="$w/prstate"
mkdir "$prst" && git clone -q --bare "$w/ckpr" "$prst/remote.git" && printf '{}' > "$prst/knobs.json" && : > "$prst/log" || exit 1
printf '#!/bin/sh\nPATH=%s:/usr/bin:/bin\nexport PATH\nexec %s %s %s "$@"\n' "$(dirname "$(command -v git)")" "$(command -v python3)" "$(pwd)/tests/conformance/stub_fetch.py" "$prst" > "$w/prfetch"
chmod +x "$w/prfetch"
PRGH=",\"github\":{\"fetch\":\"$w/prfetch\",\"author_name\":\"An Operator\",\"author_email\":\"operator@example.org\",\"base\":\"main\"}"
PRAP=",\"auto_publish\":{\"diff\":{\"branch_prefix\":\"forge/\"}}"
aprow op-pr-no "$PRAP$PRGH" "$w/ckpr"
aprow op-pr "$PRAP$PRGH,\"auto_pr\":{\"diff\":{}}" "$w/ckpr"
aprow op-pr-nogh "$PRAP,\"auto_pr\":{\"diff\":{}}" "$w/ckpr"
aprow op-pr-bad "$PRAP$PRGH,\"auto_pr\":{\"diff\":{\"x\":1}}" "$w/ckpr"
prsteps=',{"id":"pub","role":"system","task_type":"repo.publish","needs":["chg"],"input":"publish"},{"id":"opr","role":"system","task_type":"repo.pr","needs":["pub"],"input":"pull request"}'
mkco copr good "$prsteps"
mkdir -p "$w/copr/steps/pub/ev" "$w/copr/steps/opr/ev"
run "$w/copr" "$w/op-pr-nogh.json"
check "prstep: auto_pr without a github object is operator-invalid, exit 1, nothing admitted" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: operator-invalid' '$w/out' && grep -q 'auto_pr: needs the github object' '$w/out' && [ ! -s '$w/copr/company.journal' ]"
run "$w/copr" "$w/op-pr-bad.json"
check "prstep: an auto_pr entry that is not an empty object is operator-invalid" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: operator-invalid' '$w/out' && grep -q 'auto_pr: each entry' '$w/out'"
run "$w/copr" "$w/op-pr-no.json"
check "prstep: no auto_pr entry for the repository: chg and pub accepted, pr-auto-not-granted, exit 1, the step not admitted, nothing sent" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'accepted: chg' '$w/out' && grep -qx 'accepted: pub' '$w/out' && grep -qx 'refusal: pr-auto-not-granted' '$w/out' && ! grep -q '\"task\":\"opr\"' '$w/copr/company.journal' && [ ! -s '$prst/log' ]"
printf '{"status":{"post /repos/alpibrusl/cancho-diff/pulls":[500,1]}}' > "$prst/knobs.json"
run "$w/copr" "$w/op-pr.json"
check "prstep: a refused pull request holds the step: check-unavailable, exit 14, the reason pr-refused" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -qx 'refusal: pr-http-status' '$w/out' && grep -q '\"kind\":\"company.step.check_unavailable\",\"task\":\"opr\",\"reason\":\"pr-refused\"' '$w/copr/company.journal' && ! grep -q company.pr.opened '$w/copr/company.journal'"
"$F" company decide "$w/copr" retry:opr approved "the remote answered 500 once" > /dev/null 2>&1
run "$w/copr" "$w/op-pr.json"
check "prstep: retried, the flow runs to its end with no person command between: opr accepted, done" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: opr' '$w/out' && grep -qx 'done: steps accepted 3' '$w/out'"
check "prstep: the journal records the pull request of the change step, once" sh -c "[ \$(grep -c company.pr.opened '$w/copr/company.journal' | tr -d ' ') = 1 ] && grep company.pr.opened '$w/copr/company.journal' | grep -q '\"task\":\"chg\"'"
check "prstep: its shadow verdict is recorded beside it (section 37)" sh -c "grep company.pr.verdict '$w/copr/company.journal' | grep -q '\"task\":\"chg\".*\"would\":\"no\",\"held\":\"merge-evidence-missing: gate\"'"
check "prstep: pr.txt names the pull request and the published commit, and Forge hashed it" sh -c "grep -q '^pr https://github.com/alpibrusl/cancho-diff/pull/' '$w/copr/steps/opr/ev/pr.txt' && grep -qx \"commit \$(git -C '$w/ckpr' rev-parse refs/heads/forge/co-chg)\" '$w/copr/steps/opr/ev/pr.txt' && grep 'company.step.accepted' '$w/copr/company.journal' | grep -q '\"task\":\"opr\",\"artifact\":\"steps/opr/ev/pr.txt\"'"
check "prstep: the remote branch holds the local commit's tree" sh -c "[ \"\$(git -C '$prst/remote.git' rev-parse 'refs/heads/forge/co-chg^{tree}')\" = \"\$(git -C '$w/ckpr' rev-parse 'refs/heads/forge/co-chg^{tree}')\" ]"
lines=$(wc -l < "$prst/log" | tr -d ' ')
run "$w/copr" "$w/op-pr.json"
check "prstep: a run after success starts nothing: opr admitted twice (once held), nothing sent" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \$(grep -c 'admitted\",\"task\":\"opr\"' '$w/copr/company.journal' | tr -d ' ') = 2 ] && [ \"\$(wc -l < '$prst/log' | tr -d ' ')\" = '$lines' ]"
mkco copr2 good ',{"id":"opr","role":"system","task_type":"repo.pr","needs":["chg"],"input":"pull request"}'
mkdir -p "$w/copr2/steps/opr/ev"
run "$w/copr2" "$w/op-pr.json"
check "prstep: a repo.pr step that needs the change step and no publish is pr-step-invalid, exit 1, not admitted" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: pr-step-invalid' '$w/out' && ! grep -q '\"task\":\"opr\"' '$w/copr2/company.journal'"
# ---- a crash between the commit and the journal record (docs/auto-publish.md section 4): the branch is adopted when it is what the publish would make
apsteps=',{"id":"pub","role":"system","task_type":"repo.publish","needs":["chg"],"input":"publish"},{"id":"rev","role":"reviewer","task_type":"repo.authority","needs":["chg","pub"],"input":"review"}'
mkcr() { # n: checkout ckar<n> and company coar<n>, the change accepted, the publish refused for want of a grant
  mkrepo ckar$1
  git -C "$w/ckar$1" remote add origin https://github.com/alpibrusl/cancho-diff.git
  git -C "$w/ckar$1" config user.email forge@example.invalid; git -C "$w/ckar$1" config user.name forge
  aprow op-ar$1 ",\"auto_publish\":{\"diff\":{\"branch_prefix\":\"forge/\"}}" "$w/ckar$1"
  aprow op-arno$1 "" "$w/ckar$1"
  mkco coar$1 good "$apsteps"
  sed 's/"roles":\["builder"\]/"roles":["builder","reviewer"]/' "$w/coar$1/company.json" > "$w/coar$1/company.json.new" && mv "$w/coar$1/company.json.new" "$w/coar$1/company.json"
  mkdir -p "$w/coar$1/steps/pub/ev" "$w/coar$1/steps/rev/ev"
  run "$w/coar$1" "$w/op-arno$1.json"
  home=$(git -C "$w/ckar$1" symbolic-ref --short HEAD)
}
lose_record() { sed '$d' "$w/$1/company.journal" > "$w/j.tmp" && mv "$w/j.tmp" "$w/$1/company.journal"; }
mkcr 1
"$F" company publish "$w/coar1" "$w/op-ar1.json" chg forge/co-chg > "$w/out" 2> /dev/null
crashc=$(sed -n 's/^commit: //p' "$w/out")
lose_record coar1
check "crash: the branch has the commit and the journal has lost its published record" sh -c "[ \"\$(git -C '$w/ckar1' rev-parse refs/heads/forge/co-chg)\" = '$crashc' ] && ! grep -q company.step.published '$w/coar1/company.journal'"
run "$w/coar1" "$w/op-ar1.json"
check "crash: a branch that is what the publish would make is adopted: pub and rev accepted, done" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: pub' '$w/out' && grep -qx 'accepted: rev' '$w/out' && grep -qx 'done: steps accepted 3' '$w/out'"
check "crash: the journal records the branch and the commit it already had, once; publish.txt names them" sh -c "[ \$(grep -c company.step.published '$w/coar1/company.journal' | tr -d ' ') = 1 ] && grep company.step.published '$w/coar1/company.journal' | grep -q '\"branch\":\"forge/co-chg\",\"commit\":\"$crashc\"' && grep -qx 'commit $crashc' '$w/coar1/steps/pub/ev/publish.txt'"
check "crash: no second commit and no second branch; the checkout is where it was and clean" sh -c "[ \"\$(git -C '$w/ckar1' rev-parse refs/heads/forge/co-chg)\" = '$crashc' ] && [ \"\$(git -C '$w/ckar1' branch | wc -l | tr -d ' ')\" = 2 ] && [ \"\$(git -C '$w/ckar1' symbolic-ref --short HEAD)\" = '$home' ] && [ -z \"\$(git -C '$w/ckar1' status --porcelain --untracked-files=all)\" ]"
mkcr 2
git_in "$w/ckar2" checkout -q -b forge/co-chg; printf 'other\n' >> "$w/ckar2/README.md"; git_in "$w/ckar2" commit -q -a -m other; git_in "$w/ckar2" checkout -q "$home"
strangec=$(git -C "$w/ckar2" rev-parse refs/heads/forge/co-chg)
run "$w/coar2" "$w/op-ar2.json"
check "crash: a branch of the same name that is not ours is not adopted: held, exit 14, publish-refused" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -qx 'refusal: publish-branch-exists' '$w/out' && grep -q '\"kind\":\"company.step.check_unavailable\",\"task\":\"pub\",\"reason\":\"publish-refused\"' '$w/coar2/company.journal' && ! grep -q company.step.published '$w/coar2/company.journal'"
check "crash: and it is left alone: same tip, checkout where it was, clean" sh -c "[ \"\$(git -C '$w/ckar2' rev-parse refs/heads/forge/co-chg)\" = '$strangec' ] && [ \"\$(git -C '$w/ckar2' symbolic-ref --short HEAD)\" = '$home' ] && [ -z \"\$(git -C '$w/ckar2' status --porcelain --untracked-files=all)\" ]"
mkcr 3
"$F" company publish "$w/coar3" "$w/op-ar3.json" chg forge/co-chg > "$w/out" 2> /dev/null
lose_record coar3
git_in "$w/ckar3" checkout -q forge/co-chg; git_in "$w/ckar3" commit -q --amend -m "a message of someone else's"; git_in "$w/ckar3" checkout -q "$home"
strange3=$(git -C "$w/ckar3" rev-parse refs/heads/forge/co-chg)
run "$w/coar3" "$w/op-ar3.json"
check "crash: the right tree under another message is not adopted: held, exit 14, the branch untouched" sh -c "[ \$(cat '$w/rc') = 14 ] && [ \"\$(git -C '$w/ckar3' rev-parse refs/heads/forge/co-chg)\" = '$strange3' ] && ! grep -q company.step.published '$w/coar3/company.journal' && [ -z \"\$(git -C '$w/ckar3' status --porcelain --untracked-files=all)\" ]"
pubop op-noslug ""
sed 's/"slug":"alpibrusl\/cancho-diff",//' "$w/op-noslug.json" > "$w/op-noslug2.json"
"$F" company publish "$w/co1" "$w/op-noslug2.json" chg forge/other > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "publish: a repos row without a slug is publish-not-configured" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: publish-not-configured' '$w/out'"
printf 'moved\n' > "$w/ck1/README.md"; git_in "$w/ck1" add README.md; git_in "$w/ck1" commit -q -m moved
"$F" company publish "$w/co1" "$w/op-pub.json" chg forge/stale > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "publish: the checkout moved since the patch was made: patch-base-stale, exit 1, no branch" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: patch-base-stale' '$w/out' && ! git -C '$w/ck1' rev-parse --verify --quiet refs/heads/forge/stale > /dev/null"
git_in "$w/ck1" reset -q --hard "$base"
cp "$w/co1/steps/chg/ev/change.patch" "$w/kept.patch"
printf '\n' >> "$w/co1/steps/chg/ev/change.patch"
"$F" company publish "$w/co1" "$w/op-pub.json" chg forge/tampered > "$w/out" 2> /dev/null; echo $? > "$w/rc"
check "publish: a patch edited after acceptance is publish-artifact-changed, exit 1, no branch" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: publish-artifact-changed' '$w/out' && ! git -C '$w/ck1' rev-parse --verify --quiet refs/heads/forge/tampered > /dev/null"
cp "$w/kept.patch" "$w/co1/steps/chg/ev/change.patch"

# ---- a patch edited after acceptance: the next step that needs it is refused
mkrepo ck4; operator op4 "$w/ck4"
mkco co4 "good" ',{"id":"chg2","role":"builder","task_type":"repo.change","needs":["chg"],"input":"good","check":"audit_change.sh","repo":"diff","gate":"go"}'
run "$w/co4" "$w/op4.json"
check "needs: the first change is accepted and the second waits at its gate (exit 10)" sh -c "[ \$(cat '$w/rc') = 10 ] && grep -qx 'gate: go' '$w/out' && [ \$(grep -c 'company.step.accepted' '$w/co4/company.journal') = 1 ]"
printf 'tampered\n' >> "$w/co4/steps/chg/ev/change.patch"
"$F" company decide "$w/co4" go approved ok > /dev/null
run "$w/co4" "$w/op4.json"
check "needs: an edited patch is a need that changed: artifact-invalid, needs-changed, exit 14, the second step never admitted" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -qx 'refusal: artifact-invalid' '$w/out' && grep -qx 'reason: needs-changed' '$w/out' && ! grep -q '\"task\":\"chg2\"' '$w/co4/company.journal'"

# ---- a Forge killed in the middle of a change: the step is admitted again, once more, and accepted once
mkrepo ck6; operator op6 "$w/ck6"; mkco co6 "slow $w/release6"
"$F" company run "$w/co6" "$w/op6.json" > /dev/null 2>&1 &
fpid=$!
n=0; while [ ! -e "$w/co6/steps/chg/ev/work/building" ] && [ $n -lt 100 ]; do sleep 0.2; n=$((n + 1)); done
kill -9 "$fpid" 2> /dev/null
pkill -9 -f "$w/tools/cancho-build" 2> /dev/null
pkill -9 -f "$w/workers/repo_change" 2> /dev/null
sleep 0.5
check "kill: Forge died with the step admitted and not accepted" sh -c "[ \$(grep -c 'company.step.admitted' '$w/co6/company.journal') = 1 ] && ! grep -q 'company.step.accepted' '$w/co6/company.journal'"
: > "$w/release6"
run "$w/co6" "$w/op6.json"
check "kill: the next run admits it again and accepts it once" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \$(grep -c 'company.step.admitted' '$w/co6/company.journal') = 2 ] && [ \$(grep -c 'company.step.accepted' '$w/co6/company.journal') = 1 ]"
run "$w/co6" "$w/op6.json"
check "kill: and a third run does nothing" sh -c "[ \$(grep -c 'company.step.admitted' '$w/co6/company.journal') = 2 ]"

exit "$fail"
