#!/bin/sh
# `forge company run` of a retry step end to end (docs/review-retry.md sections 3 and 4), then `forge company publish` of it. The programs under test are
# the forge binary, the change worker and the publish worker; the build tool is the stand-in scripts/standin_cancho_change.sh and the model reviewer's
# worker the stand-in scripts/standin_repo_review.sh (no model, no network, no key). This script is the oracle only. Each company has the steps chg (a
# repo.change step), rv (its review) and fix (the retry: `change_kind` `retry`, needs chg and rv); the review stand-in's mode is the second word of
# chg's input. The cases: approve (fix `skipped`, nothing built, not admitted), concerns (fix `retried`: built as a refactor from the base plus the
# first patch, its patch the whole change), concerns-stuck (the builder gives up: fix `stands`, reason `change-stuck`), concerns-broken (the check
# refuses the whole change: fix `stands`, reason `check-failed`), each publish taking the right patch and its pr.md saying what happened, and a retry
# that does not need its change and review (`retry-step-invalid`, exit 1, nothing admitted).
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or a build failed.
# Usage: CANCHO=path/to/cancho tests/conformance/company_retry.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/../.." || exit 1
scratch=$1
fail=0
libs=$(ls src/*.cho | grep -v '/main\.cho$')
w="$scratch/rt"
mkdir "$w" "$w/workers" "$w/tools" || exit 1
cp scripts/standin_cancho_change.sh "$w/tools/cancho-build" && chmod +x "$w/tools/cancho-build" || exit 1
cp scripts/standin_repo_review.sh "$w/workers/repo_review" && chmod +x "$w/workers/repo_review" || exit 1
if ! { $C build src/*.cho --std -o "$w/forge" && $C build workers/repo_change.cho $libs --std -o "$w/workers/repo_change" && $C build workers/check_guard.cho $libs --std -o "$w/workers/check_guard" && $C build workers/repo_publish.cho $libs --std -o "$w/workers/repo_publish"; }; then
  echo "FAIL company retry: a program did not build"
  exit 1
fi
F="$w/forge"
ok() { echo "ok   company retry: $1"; }
bad() { echo "FAIL company retry: $1"; fail=1; }
check() { name=$1; shift; if "$@"; then ok "$name"; else bad "$name"; fi; }
REV=f4ead824f33b291a0ad7620a34a0c1346a7abe4f
git_in() { d=$1; shift; git -C "$d" -c user.email=forge@example.invalid -c user.name=forge -c commit.gpgsign=false "$@"; }
mkrepo() {
  d="$w/$1"
  mkdir -p "$d/src" "$d/tests" "$d/docs" "$d/scripts" || exit 1
  printf 'one\ntwo\nthree\n' > "$d/src/a.cho"; printf 'test\n' > "$d/tests/a_test.cho"; printf 'readme\n' > "$d/README.md"
  printf 'performs\n    clock\nnever touches\n    the network\n' > "$d/docs/authority.txt"; printf '%s\n' "$REV" > "$d/.cancho-rev"
  printf '#!/bin/sh\n! grep -q BROKEN src/a.cho\n' > "$d/scripts/gate.sh"; chmod +x "$d/scripts/gate.sh"
  git init -q "$d" && git_in "$d" add -A && git_in "$d" commit -q -m first || exit 1
  git -C "$d" remote add origin https://github.com/alpibrusl/cancho-diff.git
  git -C "$d" config user.email forge@example.invalid; git -C "$d" config user.name forge
}
# the operator file: <name> <checkout>
operator() {
  cat > "$w/$1.json" <<EOT
{"workers":"$w/workers","tools":"$w/tools","checker":"/opt/cancho/bin/cancho","agent":"stand-in-agent","check_timeout_ms":30000,"build_timeout_ms":10000,
 "repos":{"diff":{"kind":"library","slug":"alpibrusl/cancho-diff","checkout":"$2","compiler_rev":"$REV","publish_allow":["src/**","tests/**"],"publish_deny":[],"max_patch_files":3,"max_patch_lines":20}},
 "review":{"worker":"repo_review","provider":"stand","model":"m1","key_file":"$w/key","host":"example.invalid","max_tokens":1024,"max_diff_bytes":65536,"mode":"advisory"}}
EOT
}
# a company: <name> <the review stand-in's mode> [the retry's needs, JSON array inside]
mkco() {
  co="$w/$1"; needs=${3:-'"chg","rv"'}
  mkdir -p "$co/steps/chg/ev" "$co/steps/rv/ev" "$co/steps/fix/ev" || exit 1
  printf '{"id":"co","mission":"m","model":{"provider":"stand","name":"m1"},"budget":{"input":100000,"output":100000,"cache_write":100000,"cache_read":100000,"max_cost":10,"price_table":"prices.json"},"human_gates":[],"roles":["builder","reviewer"],"repos":[{"id":"diff","kind":"library"}],"steps":[{"id":"chg","role":"builder","task_type":"repo.change","needs":[],"input":"good %s","check":"audit_change.sh","repo":"diff","change_kind":"bug"},{"id":"rv","role":"reviewer","task_type":"repo.review","needs":["chg"],"input":"reviewer instruction"},{"id":"fix","role":"builder","task_type":"repo.change","needs":[%s],"input":"retry instruction","check":"audit_change.sh","repo":"diff","change_kind":"retry"}]}' "$2" "$needs" > "$co/company.json"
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
run() { "$F" company run "$1" "$2" > "$w/out" 2> "$w/err"; echo $? > "$w/rc"; }
publish() { "$F" company publish "$1" "$2" fix "$3" > "$w/pout" 2> "$w/perr"; echo $? > "$w/prc"; }
sha() { { sha256sum "$1" 2> /dev/null || shasum -a 256 "$1"; } | cut -c1-64; }
printf 'k\n' > "$w/key"

# ---- approve: skipped
mkrepo ck1; operator op1 "$w/ck1"; mkco co1 approve
run "$w/co1" "$w/op1.json"
check "approve: the run is done, the retry accepted with the outcome skipped" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: fix' '$w/out' && grep -qx 'retry: skipped' '$w/out' && grep -qx 'done: steps accepted 3' '$w/out'"
check "approve: nothing was built and the retry was not admitted: no change.txt, no prior.patch, no admitted record, no spend for fix" sh -c "[ ! -e '$w/co1/steps/fix/ev/change.txt' ] && [ ! -e '$w/co1/steps/fix/ev/prior.patch' ] && ! grep 'company.step.admitted' '$w/co1/company.journal' | grep -q '\"task\":\"fix\"' && ! grep 'company.spend.recorded' '$w/co1/company.journal' | grep -q '\"task\":\"fix\"'"
check "approve: the retry's artifact is the first patch, and the accepted record says skipped" sh -c "cmp -s '$w/co1/steps/chg/ev/change.patch' '$w/co1/steps/fix/ev/change.patch' && grep 'company.step.accepted' '$w/co1/company.journal' | grep '\"task\":\"fix\"' | grep -q '\"outcome\":\"skipped\"}'"
publish "$w/co1" "$w/op1.json" forge/skip
first=$(sha "$w/co1/steps/chg/ev/change.patch")
check "approve: publish of the retry publishes the first patch, and pr.md says skipped with the first digest" sh -c "[ \$(cat '$w/prc') = 0 ] && [ \"\$(git -C '$w/ck1' show forge/skip:src/a.cho | tail -1)\" = edited ] && ! git -C '$w/ck1' show forge/skip:src/a.cho | grep -q fixed && grep -q 'Outcome: \`skipped\`' '$w/co1/steps/fix/pr.md' && grep -q 'first patch sha256 \`$first\`' '$w/co1/steps/fix/pr.md' && grep -q 'Verdict: approve' '$w/co1/steps/fix/pr.md'"

# ---- concerns: retried
mkrepo ck2; operator op2 "$w/ck2"; mkco co2 concerns
run "$w/co2" "$w/op2.json"
check "concerns: the retry is built and accepted with the outcome retried" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'accepted: fix' '$w/out' && grep -qx 'retry: retried' '$w/out' && grep 'company.step.accepted' '$w/co2/company.journal' | grep '\"task\":\"fix\"' | grep -q '\"outcome\":\"retried\"}'"
check "concerns: the builder was given the request, the frame and the items, and was run as a refactor" sh -c "head -1 '$w/co2/steps/fix/ev/change.txt' | grep -qx 'good concerns' && grep -q '^A reviewer read your change and the request' '$w/co2/steps/fix/ev/change.txt' && grep -qx 'src/a.cho:3: the new line is never read' '$w/co2/steps/fix/ev/change.txt' && grep -qx 'README.md:0: no test covers it' '$w/co2/steps/fix/ev/change.txt' && grep -qx 'A:refactor' '$w/co2/steps/fix/ev/work/args.txt' && ! grep -q 'retry instruction' '$w/co2/steps/fix/ev/change.txt'"
check "concerns: the build started from the base plus the first patch (prior.patch is the first patch)" sh -c "cmp -s '$w/co2/steps/chg/ev/change.patch' '$w/co2/steps/fix/ev/prior.patch' && tail -2 '$w/co2/steps/fix/ev/work/tree/src/a.cho' | head -1 | grep -qx edited"
check "concerns: the retry's patch is the whole change against the base (both lines), as cancho-build writes it" sh -c "grep -q '^+edited$' '$w/co2/steps/fix/ev/change.patch' && grep -q '^+fixed$' '$w/co2/steps/fix/ev/change.patch' && grep -q '^--- base/src/a.cho' '$w/co2/steps/fix/ev/change.patch' && grep -q '^+++ tree/src/a.cho' '$w/co2/steps/fix/ev/change.patch'"
check "concerns: the retry was admitted once, its spend and its change recorded" sh -c "[ \$(grep 'company.step.admitted' '$w/co2/company.journal' | grep -c '\"task\":\"fix\"') = 1 ] && grep 'company.spend.recorded' '$w/co2/company.journal' | grep -q '\"task\":\"fix\"' && grep 'company.step.change' '$w/co2/company.journal' | grep -q '\"task\":\"fix\"'"
run "$w/co2" "$w/op2.json"
check "concerns: a second run builds nothing again" sh -c "[ \$(cat '$w/rc') = 0 ] && [ \$(grep 'company.step.admitted' '$w/co2/company.journal' | grep -c '\"task\":\"fix\"') = 1 ]"
publish "$w/co2" "$w/op2.json" forge/retried
check "concerns: publish of the retry publishes the retry's patch (the whole change)" sh -c "[ \$(cat '$w/prc') = 0 ] && git -C '$w/ck2' show forge/retried:src/a.cho | tail -2 | tr '\\n' ' ' | grep -qx 'edited fixed '"
first=$(sha "$w/co2/steps/chg/ev/change.patch"); second=$(sha "$w/co2/steps/fix/ev/change.patch")
check "concerns: pr.md says retried, both digests (they differ) and the review's items" sh -c "[ '$first' != '$second' ] && grep -q 'Outcome: \`retried\`' '$w/co2/steps/fix/pr.md' && grep -q 'first patch sha256 \`$first\`' '$w/co2/steps/fix/pr.md' && grep -q 'retry patch sha256 \`$second\`' '$w/co2/steps/fix/pr.md' && grep -qx -- '- src/a.cho:3: the new line is never read' '$w/co2/steps/fix/pr.md'"

# ---- concerns, the builder gives up: stands
mkrepo ck3; operator op3 "$w/ck3"; mkco co3 concerns-stuck
run "$w/co3" "$w/op3.json"
check "stuck: the retry is accepted with the outcome stands and the reason change-stuck; the run is done (publish never waits on it)" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'retry: stands' '$w/out' && grep -qx 'reason: change-stuck' '$w/out' && grep 'company.step.accepted' '$w/co3/company.journal' | grep '\"task\":\"fix\"' | grep -q '\"outcome\":\"stands\",\"reason\":\"change-stuck\"'"
check "stuck: the first patch stands as the retry's artifact, and what the build spent is recorded" sh -c "cmp -s '$w/co3/steps/chg/ev/change.patch' '$w/co3/steps/fix/ev/change.patch' && grep 'company.spend.recorded' '$w/co3/company.journal' | grep -q '\"task\":\"fix\"'"
publish "$w/co3" "$w/op3.json" forge/stands
check "stuck: publish of the retry publishes the first patch, and pr.md says stands with the reason" sh -c "[ \$(cat '$w/prc') = 0 ] && [ \"\$(git -C '$w/ck3' show forge/stands:src/a.cho | tail -1)\" = edited ] && grep -q 'Outcome: \`stands\`' '$w/co3/steps/fix/pr.md' && grep -q '(\`change-stuck\`)' '$w/co3/steps/fix/pr.md' && grep -q 'retry patch sha256 none' '$w/co3/steps/fix/pr.md'"

# ---- concerns, the check refuses the whole change: stands
mkrepo ck4; operator op4 "$w/ck4"; mkco co4 concerns-broken
run "$w/co4" "$w/op4.json"
check "broken: the check refuses the retry's whole change: stands, reason check-failed, the first patch is the artifact" sh -c "[ \$(cat '$w/rc') = 0 ] && grep -qx 'retry: stands' '$w/out' && grep -qx 'reason: check-failed' '$w/out' && cmp -s '$w/co4/steps/chg/ev/change.patch' '$w/co4/steps/fix/ev/change.patch' && ! grep -q 'company.step.check_failed' '$w/co4/company.journal'"
publish "$w/co4" "$w/op4.json" forge/broken
check "broken: publish of the retry publishes the first patch, never the refused one" sh -c "[ \$(cat '$w/prc') = 0 ] && ! git -C '$w/ck4' show forge/broken:src/a.cho | grep -q BROKEN && grep -q '(\`check-failed\`)' '$w/co4/steps/fix/pr.md'"

# ---- a retry that does not need its change and the review of it
mkrepo ck5; operator op5 "$w/ck5"; mkco co5 concerns '"chg"'
run "$w/co5" "$w/op5.json"
check "invalid: a retry that needs only the change is retry-step-invalid, exit 1, not admitted" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: retry-step-invalid' '$w/out' && grep -q '^reason: a retry step needs exactly two steps' '$w/out' && ! grep -q '\"task\":\"fix\"' '$w/co5/company.journal'"

[ "$fail" = 0 ]
