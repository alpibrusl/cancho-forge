#!/bin/sh
# A change blocked on a sibling (docs/blocked-on-sibling.md) end to end through the built forge: the change worker real, the build tool the
# stand-in scripts/standin_cancho_change.sh in its `blocked` modes (no model, no network, no key). The checkout's forge/siblings.tsv names the
# sibling. A claim taken (held, issue.md, the records, `waiting` lists it, a later run holds it); `decide issue:` approved with a bad URL
# (issue-url-invalid, nothing written) and a good one (the retry item carries it), a second decision and a step with no claim (gate-unknown);
# `retry:` releasing it; the third claim of a change (blocked-limit); a rejection lifting the hold and a new claim on the same sibling
# (blocked-rejected); each sibling refusal (siblings-missing, siblings-invalid, sibling-unknown, sibling-issues-closed) and a blocked.md that is
# malformed or over 16 KiB (blocked-malformed): each ends as a stuck build, exit 15, nothing held, its reason recorded.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or a build failed.
# Usage: CANCHO=path/to/cancho tests/conformance/company_blocked.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/../.." || exit 1
scratch=$1
fail=0
libs=$(ls src/*.cho | grep -v '/main\.cho$')
w="$scratch/cb"
mkdir "$w" "$w/workers" "$w/tools" || exit 1
cp scripts/standin_cancho_change.sh "$w/tools/cancho-build" && chmod +x "$w/tools/cancho-build" || exit 1
if ! { $C build src/*.cho --std -o "$w/forge" && $C build workers/repo_change.cho $libs --std -o "$w/workers/repo_change" && $C build workers/check_guard.cho $libs --std -o "$w/workers/check_guard" && $C build workers/repo_publish.cho $libs --std -o "$w/workers/repo_publish" && $C build workers/authority_review.cho $libs --std -o "$w/workers/authority_review" && $C build workers/repo_pr.cho $libs --std -o "$w/workers/repo_pr"; }; then
  echo "FAIL company blocked: a program did not build"
  exit 1
fi
F="$w/forge"
ok() { echo "ok   company blocked: $1"; }
bad() { echo "FAIL company blocked: $1"; fail=1; }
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
  rev=${3:-$REV}; kind=${4:-library}; lines=${5:-20}; pins=; [ -z "${PINS:-}" ] || pins=",\"pins\":$PINS"; [ -z "${SCRIPTS:-}" ] || pins="$pins,\"script_tests\":$SCRIPTS"; [ -z "${DERIVE:-}" ] || pins="$pins,\"derive\":$DERIVE"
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

check_e() { # name, a command line run by eval in this shell (its helpers in reach)
  if eval "$2"; then ok "$1"; else bad "$1"; fi
}
J() { cat "$1/company.journal"; }
# a checkout with forge/siblings.tsv (its text, printf's format; empty: no file), committed so the checkout is clean
sibs() { # repo name, siblings text or -
  mkrepo "$1"
  if [ "$2" != - ]; then mkdir -p "$w/$1/forge" && printf "$2" > "$w/$1/forge/siblings.tsv" && git_in "$w/$1" add -A && git_in "$w/$1" commit -q -m sibs || exit 1; fi
}
SIB='cancho\talpibrusl/cancho\tneeds\tdraft\ncancho-db\talpibrusl/cancho-db\tneeds\tnone\n'
URL=https://github.com/alpibrusl/cancho/issues/916

# ---- a claim taken
sibs ckt "$SIB"; operator opt "$w/ckt"; mkco cot "blocked cancho"
run "$w/cot" "$w/opt.json"
check_e "taken: exit 14, refusal blocked-on-sibling, the sibling's repository and the drafted issue's path" "rc_is 14 && out_has 'refusal: blocked-on-sibling' && out_has 'sibling: alpibrusl/cancho' && out_has 'issue: steps/chg/ev/issue.md'"
check_e "taken: issue.md is the claim's title, its words and the tool's evidence, and Forge's footer" "head -1 '$w/cot/steps/chg/ev/issue.md' | grep -qx '# the compiler refuses a match' && grep -q 'tests-failed' '$w/cot/steps/chg/ev/issue.md' && grep -qx 'The repository the change.s model says is at fault: alpibrusl/cancho.' '$w/cot/steps/chg/ev/issue.md' && tail -1 '$w/cot/steps/chg/ev/issue.md' | grep -q '^Drafted by Forge from a model'"
sha=$(sha256sum "$w/cot/steps/chg/ev/blocked.md" | cut -c1-64)
check_e "taken: the hold, then company.step.blocked with the sibling, its repository, the issue's path, blocked.md's digest and the title" "J '$w/cot' | grep 'company.step.check_unavailable' | grep -q '\"reason\":\"blocked-on-sibling\"' && J '$w/cot' | tail -1 | grep -q '\"kind\":\"company.step.blocked\",\"task\":\"chg\",\"sibling\":\"cancho\",\"repo\":\"alpibrusl/cancho\",\"issue\":\"steps/chg/ev/issue.md\",\"sha256\":\"$sha\",\"title\":\"the compiler refuses a match\"'"
check_e "taken: the spend of the start is recorded" "[ \$(count '$w/cot' company.spend.recorded) = 1 ]"
"$F" company waiting "$w/cot" format=json > "$w/wait" 2>&1
check_e "taken: waiting lists issue:chg with the repository and the title, and no retry:chg" "grep -q '\"id\":\"issue:chg\",\"kind\":\"issue\",\"gate\":\"issue:chg\",\"detail\":\"alpibrusl/cancho the compiler refuses a match\"' '$w/wait' && ! grep -q 'retry:chg' '$w/wait'"
run "$w/cot" "$w/opt.json"
check_e "taken: a later run starts nothing (held: blocked-on-sibling, exit 14)" "rc_is 14 && out_has 'refusal: blocked-on-sibling' && [ \$(count '$w/cot' company.step.admitted) = 1 ]"

# ---- the issue gate
cp "$w/cot/company.journal" "$w/j0"
"$F" company decide "$w/cot" issue:chg approved https://github.com/alpibrusl/cancho-tools/issues/916 > "$w/out" 2>&1; echo $? > "$w/rc"
check_e "issue: approved with an issue of another repository is issue-url-invalid, nothing written" "! rc_is 0 && grep -qx 'refusal: issue-url-invalid' '$w/out' && cmp -s '$w/j0' '$w/cot/company.journal'"
"$F" company decide "$w/cot" issue:chg approved "$URL/x" > "$w/out" 2>&1; echo $? > "$w/rc"
check_e "issue: a URL with more after the number is issue-url-invalid" "! rc_is 0 && grep -qx 'refusal: issue-url-invalid' '$w/out' && cmp -s '$w/j0' '$w/cot/company.journal'"
"$F" company decide "$w/cot" issue:chg2 approved "$URL" > "$w/out" 2>&1; echo $? > "$w/rc"
check_e "issue: a step that made no claim is gate-unknown" "! rc_is 0 && grep -qx 'refusal: gate-unknown' '$w/out' && cmp -s '$w/j0' '$w/cot/company.journal'"
"$F" company decide "$w/cot" issue:chg approved "$URL" > "$w/out" 2>&1; echo $? > "$w/rc"
check_e "issue: approved with the claim's repository's issue is recorded" "rc_is 0 && J '$w/cot' | tail -1 | grep -q '\"gate\":\"issue:chg\",\"verdict\":\"approved\"' && J '$w/cot' | tail -1 | grep -q '$URL'"
"$F" company decide "$w/cot" issue:chg rejected late > "$w/out" 2>&1; echo $? > "$w/rc"
check_e "issue: a second decision is gate-unknown" "! rc_is 0 && grep -qx 'refusal: gate-unknown' '$w/out'"
"$F" company waiting "$w/cot" format=json > "$w/wait" 2>&1
check_e "issue: approved, waiting lists retry:chg with the issue's link and no issue:chg" "grep -q '\"id\":\"retry:chg\",\"kind\":\"held\",\"gate\":\"retry:chg\",\"detail\":\"blocked-on-sibling $URL\"' '$w/wait' && ! grep -q 'issue:chg' '$w/wait'"
run "$w/cot" "$w/opt.json"
check_e "issue: approved, the step is still held" "rc_is 14 && [ \$(count '$w/cot' company.step.admitted) = 1 ]"

# ---- released by retry:, a second claim taken, the third refused
"$F" company decide "$w/cot" retry:chg approved "the compiler is fixed" > /dev/null 2>&1
run "$w/cot" "$w/opt.json"
check_e "retry: the step is admitted again and its second claim is taken" "rc_is 14 && out_has 'refusal: blocked-on-sibling' && [ \$(count '$w/cot' company.step.admitted) = 2 ] && [ \$(count '$w/cot' company.step.blocked) = 2 ]"
"$F" company decide "$w/cot" issue:chg approved "$URL" > /dev/null 2>&1
"$F" company decide "$w/cot" retry:chg approved again > /dev/null 2>&1
run "$w/cot" "$w/opt.json"
check_e "limit: a third claim of the change is blocked-limit, ends as a stuck build (exit 15), nothing held, the reason recorded" "rc_is 15 && out_has 'refusal: step-failed' && out_has 'worker-error: change-blocked' && out_has 'blocked: blocked-limit' && J '$w/cot' | tail -1 | grep -q '\"kind\":\"company.step.claim_refused\",\"task\":\"chg\",\"sibling\":\"cancho\",\"reason\":\"blocked-limit\"' && [ \$(count '$w/cot' company.step.blocked) = 2 ]"
run "$w/cot" "$w/opt.json"
check_e "limit: nothing held, the next run admits the step again" "[ \$(count '$w/cot' company.step.admitted) = 4 ]"

# ---- rejected: the hold lifted, the same sibling refused for this change
sibs ckr "$SIB"; operator opr "$w/ckr"; mkco cor "blocked cancho"
run "$w/cor" "$w/opr.json"
"$F" company decide "$w/cor" issue:chg rejected "the match is wrong, not the compiler" > "$w/out" 2>&1; echo $? > "$w/rc"
check_e "rejected: recorded" "rc_is 0 && J '$w/cor' | tail -1 | grep -q '\"gate\":\"issue:chg\",\"verdict\":\"rejected\"'"
"$F" company waiting "$w/cor" format=json > "$w/wait" 2>&1
check_e "rejected: neither issue:chg nor retry:chg waits" "! grep -q 'issue:chg' '$w/wait' && ! grep -q 'retry:chg' '$w/wait'"
run "$w/cor" "$w/opr.json"
check_e "rejected: the hold is lifted (admitted again) and a claim on the same sibling is blocked-rejected, exit 15" "rc_is 15 && [ \$(count '$w/cor' company.step.admitted) = 2 ] && out_has 'blocked: blocked-rejected' && [ \$(count '$w/cor' company.step.blocked) = 1 ]"

# ---- the sibling refusals and a malformed claim: each a stuck build, its reason recorded
refused() { # name, siblings text or -, mode, tag
  sibs "ck$1" "$2"; operator "op$1" "$w/ck$1"; mkco "co$1" "$3"
  run "$w/co$1" "$w/op$1.json"
  check_e "$1: $4, exit 15, nothing held, the reason recorded" "rc_is 15 && out_has 'refusal: step-failed' && out_has 'blocked: $4' && J '$w/co$1' | tail -1 | grep -q '\"kind\":\"company.step.claim_refused\".*\"reason\":\"$4\"' && ! grep -q 'company.step.check_unavailable' '$w/co$1/company.journal' && [ ! -e '$w/co$1/steps/chg/ev/issue.md' ]"
}
refused missing - "blocked cancho" siblings-missing
refused invalid 'cancho alpibrusl/cancho needs draft\n' "blocked cancho" siblings-invalid
refused unknown "$SIB" "blocked cancho-ssh" sibling-unknown
refused closed "$SIB" "blocked cancho-db" sibling-issues-closed
refused bad "$SIB" blockedbad blocked-malformed
refused big "$SIB" blockedbig blocked-malformed
check_e "big: the worker gave no evidence for a blocked.md over 16 KiB" "[ ! -e '$w/cobig/steps/chg/ev/blocked.md' ]"

[ "$fail" = 0 ] && echo "company blocked: all ok"
exit "$fail"
