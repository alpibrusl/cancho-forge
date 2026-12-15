#!/bin/sh
# `forge company run` of the acceptance proof's two steps, `repo.proof` and `repo.prove`, in a flow with the steps around them (docs/company.md
# section 45). The programs under test are the forge binary, the change worker, the publish worker, the check guard and the proofs' runner
# (workers/proof_run.cho); the model is the stand-in scripts/standin_proof_writer.sh, the build tool scripts/standin_cancho_change.sh, and the pull
# request's worker a script that keeps what it was sent: no network, no key, no model. The operator's `proof` command builds one tool from the copy
# (`atool <word>`: exit 0 when src/a.cho holds the word) and runs a proof on it. This script is the oracle only.
# The cases: three proofs that hold; the proof nowhere but in its own two steps; a change that does not do it; proofs given back once, for their form
# and for the base; fewer than two usable; the model failing; the tools not built, on the base and on the change; a list changed after it was accepted;
# a step killed and run again; a change begun before its flow had the steps; and each refusal.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or a build failed.
# Usage: CANCHO=path/to/cancho tests/conformance/company_proof.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/../.." || exit 1
scratch=$1
fail=0
libs=$(ls src/*.cho | grep -v '/main\.cho$')
w="$scratch/ap"
mkdir "$w" "$w/workers" "$w/tools" || exit 1
cp scripts/standin_cancho_change.sh "$w/tools/cancho-build" && chmod +x "$w/tools/cancho-build" || exit 1
cp scripts/standin_proof_writer.sh "$w/workers/proof_writer" && chmod +x "$w/workers/proof_writer" || exit 1
if ! { $C build src/*.cho --std -o "$w/forge" && $C build workers/repo_change.cho $libs --std -o "$w/workers/repo_change" && $C build workers/check_guard.cho $libs --std -o "$w/workers/check_guard" && $C build workers/repo_publish.cho $libs --std -o "$w/workers/repo_publish" && $C build workers/proof_run.cho $libs --std -o "$w/proof_run"; }; then
  echo "FAIL company proof: a program did not build"
  exit 1
fi
cat > "$w/workers/repo_pr" <<'EOT'
#!/bin/sh
req=$(cat); printf '%s\n' "$req" > "$(dirname "$0")/../pr-request.json"
printf '{"ok":true,"number":7,"url":"https://github.com/alpibrusl/cancho-diff/pull/7","commit":"%s","found":false}\n' "$(printf '%s' "$req" | sed -n 's/.*"commit":"\([0-9a-f]*\)".*/\1/p')"
EOT
chmod +x "$w/workers/repo_pr"
# the operator's command: a copy whose src/a.cho holds NOBUILD does not build; `broken` in its place cannot say
cat > "$w/proof.sh" <<EOT
#!/bin/sh
printf '%s %s\n' "\$1" "\${3:-}" >> "$w/proof.calls"
case \$1 in
  build) grep -q NOBUILD src/a.cho && { echo 'it does not build'; exit 1; }
    cp src/a.cho "\$2/built/a.txt"; { echo '#!/bin/sh'; echo "grep -q \"\\\$1\" '\$2/built/a.txt'"; } > "\$2/built/atool"; chmod +x "\$2/built/atool"
    echo atool > "\$2/texts/tools.txt"; echo 'atool <word>: exit 0 when the list holds the word' > "\$2/texts/atool.txt" ;;
  run) exec "$w/proof_run" "\$2/proof.json" "\$2/built" "\$2/out" "\$3" ;;
esac
EOT
printf '#!/bin/sh\n[ "$1" = run ] && { echo not a verdict; exit 0; }\nexec sh %s "$@"\n' "$w/proof.sh" > "$w/mute.sh"
F="$w/forge"
ok() { echo "ok   company proof: $1"; }
bad() { echo "FAIL company proof: $1"; fail=1; }
check() { name=$1; shift; if "$@"; then ok "$name"; else bad "$name"; fi; }
REV=f4ead824f33b291a0ad7620a34a0c1346a7abe4f
KEY=TOPSECRET-KEY-MARKER-0123456789
printf '%s\n' "$KEY" > "$w/key"
mkrepo() {
  d="$w/$1"
  mkdir -p "$d/src" "$d/tests" "$d/docs" "$d/scripts" || exit 1
  printf 'one\ntwo\nthree\n' > "$d/src/a.cho"; printf 'test\n' > "$d/tests/a_test.cho"
  printf 'performs\n    clock\nnever touches\n    the network\n' > "$d/docs/authority.txt"; printf '%s\n' "$REV" > "$d/.cancho-rev"
  printf '#!/bin/sh\nexit 0\n' > "$d/scripts/gate.sh"; chmod +x "$d/scripts/gate.sh"
  [ -z "${2:-}" ] || printf '%s\n' "$2" >> "$d/src/a.cho"
  git init -q "$d" && git -C "$d" config user.email forge@example.invalid && git -C "$d" config user.name forge && git -C "$d" config commit.gpgsign false && git -C "$d" add -A && git -C "$d" commit -q -m first && git -C "$d" remote add origin https://github.com/alpibrusl/cancho-diff.git || exit 1
}
# the operator file: <name> <checkout> [the row's proof command, or no] [grant: yes|no] [model]
operator() {
  rp=",\"proof\":{\"command\":\"sh ${3:-$w/proof.sh}\",\"timeout_ms\":60000}"; [ "${3:-}" = no ] && rp=""
  gr=",\"proof\":{\"worker\":\"proof_writer\",\"provider\":\"stand\",\"model\":\"${5:-m1}\",\"key_file\":\"$w/key\",\"host\":\"example.invalid\",\"max_tokens\":16000,\"sheets\":\"$PWD/prover\"}"; [ "${4:-yes}" = no ] && gr=""
  cat > "$w/$1.json" <<EOT
{"workers":"$w/workers","tools":"$w/tools","checker":"/opt/cancho/bin/cancho","agent":"stand-in-agent","check_timeout_ms":30000,"build_timeout_ms":10000,
 "repos":{"diff":{"kind":"library","slug":"alpibrusl/cancho-diff","checkout":"$2","compiler_rev":"$REV","publish_allow":["src/**","tests/**"],"max_patch_files":3,"max_patch_lines":20$rp}},
 "github":{"fetch":"/usr/bin/true","author_name":"An Operator","author_email":"operator@example.org","base":"main"},"auto_publish":{"diff":{"branch_prefix":"forge/"}},"auto_pr":{"diff":{}}$gr}
EOT
}
FIX='{"id":"fix","role":"builder","task_type":"repo.change","needs":["proof"],"input":"unused","check":"audit_change.sh"}'
PROOF='{"id":"proof","role":"writer","task_type":"repo.proof","needs":[],"input":"-"}'
PROVE='{"id":"prove","role":"reviewer","task_type":"repo.prove","needs":["fix","proof"],"input":"-"}'
PUB='{"id":"pub","role":"system","task_type":"repo.publish","needs":["fix"],"input":"-"}'
PR='{"id":"pr","role":"system","task_type":"repo.pr","needs":["pub","prove"],"input":"-"}'
# the manifest of company <dir> with the flow <steps>
manifest() { printf '{"id":"co","mission":"m","model":{"provider":"stand","name":"m1"},"budget":{"input":1000000,"output":1000000,"cache_write":100000,"cache_read":100000,"max_cost":10,"price_table":"prices.json"},"human_gates":["go"],"roles":["builder","writer","reviewer","product"],"repos":[{"id":"diff","kind":"library"}],"flows":{"bug":[%s]},"steps":[{"id":"ship","role":"product","task_type":"none","needs":[],"input":"x","gate":"go"}]}' "$2" > "$1/company.json"; }
# a company: <name> <the words of the stand-in writer> [its flow]
mkco() {
  co="$w/$1"; mkdir -p "$co/changes" "$co/steps" || exit 1
  manifest "$co" "${3:-$PROOF,$FIX,$PROVE,$PUB,$PR}"
  printf '{"_note":"test","stand":{"m1":{"in":1.0,"cache_write":1.0,"cache_read":1.0,"out":1.0}}}' > "$co/prices.json"
  printf '#!/bin/sh\necho "TOTAL 2/2"\n' > "$co/audit_change.sh"; chmod +x "$co/audit_change.sh"
  change "$1" "$2"
}
change() {
  printf 'The tool does not know a line.\n\n```\n$ atool edited\n```\nPROOFS=%s\n\n## Done when\n\n- `atool edited` exits 0.\n- `atool one` still exits 0.\n' "$2" > "$w/$1.issue"
  "$F" company change add "$w/$1" repo=diff kind=bug justification=defect "title=atool does not know a line" "file=$w/$1.issue" "url=https://github.com/o/diff/issues/${3:-7}" > "$w/out" 2>&1 || { cat "$w/out"; exit 1; }
}
run() { "$F" company run "$1" "$2" > "$w/out" 2> "$w/err"; echo $? > "$w/rc"; }
# a whole case: <name> <words> [proof command] [a line more in the repository]
whole() { mkrepo "ck-$1" "${4:-}"; operator "op-$1" "$w/ck-$1" "${3:-}"; mkco "co-$1" "$2"; : > "$w/proof.calls"; rm -f "$w/pr-request.json"; run "$w/co-$1" "$w/op-$1.json"; s="$w/co-$1/steps/chg-0001"; j="$w/co-$1/company.journal"; }
digest() { { sha256sum "$1" 2> /dev/null || shasum -a 256 "$1"; } | cut -c1-64; }
acc() { grep 'company.pr.verdict' "$j" | sed 's/.*"acceptance":"\([a-z]*\)".*/\1/'; }
has() { grep -qF -- "$2" "$1"; }

# ---- three proofs, and a change that does what the issue asks
whole good 'good other good'
p="$s.proof/ev"; v="$s.prove/ev"
check "holds: the proofs, the change, the verdict, the branch and the pull request, in order" sh -c "[ \$(cat '$w/rc') = 10 ] && case \"\$(sed -n 's/^accepted: chg-0001.//p' '$w/out' | tr '\n' ' ')\" in 'proof fix prove pub pr '|'proof fix pub prove pr ') true ;; *) false ;; esac"
check "holds: three calls, each given the issue, its numbered lines and the tool's text, and none another's answer" sh -c "[ \$(wc -l < '$p/requests.log' | tr -d ' ') = 3 ] && cmp -s '$p/sent-1.txt' '$p/sent-2.txt' && cmp -s '$p/sent-1.txt' '$p/sent-3.txt' && grep -q 'atool <word>: exit 0' '$p/sent-1.txt' && grep -q '^1. .atool edited. exits 0' '$p/sent-1.txt' && ! grep -q 'YOUR FIRST ANSWER' '$p/sent-3.txt'"
check "holds: proofs.json names three that ended ok, each with the digest of its file" sh -c "[ \$(grep -o '\"ending\":\"ok\"' '$p/proofs.json' | wc -l) -eq 3 ]"
for n in 1 2 3; do check "holds: the digest of proof $n" has "$p/proofs.json" "$(digest "$p/proof-$n.json")"; done
check "holds: the proofs' step was accepted before the change's was admitted" sh -c "a=\$(grep -n 'company.step.accepted.*chg-0001.proof' '$j' | cut -d: -f1); b=\$(grep -n 'company.step.admitted.*chg-0001.fix' '$j' | cut -d: -f1); [ -n \"\$a\" ] && [ -n \"\$b\" ] && [ \$a -lt \$b ]"
check "holds: the tools were built once for the base and once for the change, and each proof run on both" sh -c "[ \"\$(sort '$w/proof.calls' | uniq -c | tr -s ' ' | sed 's/^ //; s/ \$//' | tr '\n' ',')\" = '2 build,3 run base,3 run change,' ]"
check "holds: the spend of the three calls is recorded, call by call" sh -c "[ \$(grep 'company.spend.recorded' '$j' | grep -c 'chg-0001.proof') = 3 ] && [ \$(grep 'company.spend.recorded' '$j' | grep 'chg-0001.proof' | grep -c '\"input\":3000,\"output\":400') = 3 ] && ! grep 'company.spend.recorded' '$j' | grep -q 'chg-0001.prove'"
check "holds: acceptance.json and the journal's record say so, and the record of the pull request still does not merge" sh -c "grep -q '\"verdict\":\"holds\"' '$v/acceptance.json' && grep 'company.pr.verdict' '$j' | grep -q '\"would\":\"no\",\"held\":\"merge-evidence-missing: gate\",\"acceptance\":\"holds\"'"
check "holds: the pull request has the verdict and its proofs under the shadow heading, before the line on merging" sh -c "grep -qF '## Shadow verdict\n\nacceptance proof: holds (3 of 3 proofs pass)\n\n- proof 1 passes\n- proof 2 passes\n- proof 3 passes\n\nwould merge: no (merge-evidence-missing: gate)' '$w/pr-request.json'"
check "secret: no word of the proofs is in the change's step, the pull request, or any file but the two steps'" sh -c "[ -z \"\$(grep -rl 'MARKER-IN-THE-PROOF' '$w/co-good' '$w/pr-request.json' | grep -v '/steps/chg-0001.proof/\|/steps/chg-0001.prove/')\" ] && grep -rq 'MARKER-IN-THE-PROOF' '$w/co-good/steps/chg-0001.proof' && ! ls '$s.fix/ev' | grep -q '^needs'"
check "holds: the checkout is as it was, but for the published branch" sh -c "[ -z \"\$(git -C '$w/ck-good' status --porcelain)\" ]"
n=$(wc -l < "$j"); run "$w/co-good" "$w/op-good.json"
check "holds: a second run admits nothing and asks the model nothing" sh -c "[ \$(wc -l < '$j') = $n ] && [ \$(wc -l < '$p/requests.log' | tr -d ' ') = 3 ]"

# ---- a change that does not do it: the proofs ask for a word no change adds
whole bad 'never never good'
check "fails: two of three fail, the pull request is opened all the same, and says which case, as code" sh -c "[ \$(cat '$w/rc') = 10 ] && grep -q '\"verdict\":\"fails\",\"why\":\"\",\"passed\":1,\"failed\":2' '$s.prove/ev/acceptance.json' && grep -qF 'acceptance proof: fails (1 of 3 proofs pass)\n\n- proof 1 fails: \`knows @everyone\`' '$w/pr-request.json' && grep -qF '(command 1, exit 1)' '$w/pr-request.json'"
check "fails: the journal's record says so" [ "$(acc)" = fails ]
whole split 'good never open'
check "unsettled: one passes, one fails, one cannot say" sh -c "grep -q '\"verdict\":\"unsettled\",\"why\":\"\",\"passed\":1,\"failed\":1' '$s.prove/ev/acceptance.json' && grep -qF -- '- proof 3 was not used: it cannot say whether every line is done; cannot say: line 2' '$w/pr-request.json'"
check "unsettled: the journal's record says so, and the proof that cannot say was not run on the change" sh -c "[ $(acc) = unsettled ] && [ \$(grep -c 'run change' '$w/proof.calls') = 2 ]"

# ---- what is given back once
whole back 'holds good text noline today test'
p="$s.proof/ev"
check "given back: one for the base, one for its form twice (the second time is the end), one for the base" sh -c "grep -q '\"n\":1,\"ending\":\"ok\",\"tries\":2' '$p/proofs.json' && grep -q '\"n\":2,\"ending\":\"proof-line-missing\",\"tries\":2' '$p/proofs.json' && grep -q '\"n\":3,\"ending\":\"ok\",\"tries\":2' '$p/proofs.json'"
check "given back: the second prompt is the first, the answer, the sheet, the verdict and what the tool printed" sh -c "head -c \$(wc -c < '$p/sent-1.txt' | tr -d ' ') '$p/sent-2.txt' | cmp -s - '$p/sent-1.txt' && grep -qx '=== YOUR FIRST ANSWER ===' '$p/sent-2.txt' && grep -q 'The verdict: .*proof-passes-on-base' '$p/sent-2.txt' && grep -q 'How each case ended on the tools as they are today' '$p/sent-2.txt' && grep -q 'standard output of that command' '$p/sent-2.txt'"
check "given back: the next proof's prompt has nothing of it" cmp -s "$p/sent-1.txt" "$p/sent-3.txt"
check "given back: every answer and what was said of it is kept" sh -c "for f in 1.1 1.2 2.1 2.2 3.1 3.2; do [ -s '$p'/reply-\$f.txt ] && [ -s '$p'/verdict-\$f.txt ] || exit 1; done"
check "two usable proofs that pass are enough, and a line left to a test is named" sh -c "[ $(acc) = holds ] && grep -qF -- '- proof 2 was not used: proof-line-missing' '$w/pr-request.json' && grep -qF -- '- proof 3 passes; leaves to a test of the change: line 2' '$w/pr-request.json'"
whole three 'text today good'
check "three calls: a fault of each kind, then a proof" has "$s.proof/ev/proofs.json" '"n":1,"ending":"ok","tries":3'

# ---- fewer than two usable, and a model that does not answer: never in the change's way
whole few 'good down cut'
check "few: one usable proof settles nothing, nothing is built for the change, and the pull request is opened" sh -c "[ \$(cat '$w/rc') = 10 ] && [ $(acc) = unsettled ] && ! grep -q 'run change' '$w/proof.calls' && [ \$(grep -c build '$w/proof.calls') = 1 ] && grep -qF 'acceptance proof: unsettled (fewer than two proofs could be used)' '$w/pr-request.json' && grep -qF -- '- proof 2 was not used: proof-request-failed' '$w/pr-request.json'"
check "few: what the cut call spent is recorded" sh -c "grep 'company.spend.recorded' '$j' | grep -q '\"input\":6000,\"output\":16400'"

# ---- the tools do not build, or the command cannot say
whole nobase good '' NOBUILD
check "no tools of the base: no model is called, three proof-unavailable, the change goes on, unsettled" sh -c "[ \$(cat '$w/rc') = 10 ] && [ ! -e '$s.proof/ev/requests.log' ] && [ \$(grep -o '\"ending\":\"proof-unavailable\"' '$s.proof/ev/proofs.json' | wc -l) -eq 3 ] && [ $(acc) = unsettled ]"
whole mute good "$w/mute.sh"
check "a command that says no verdict is proof-unavailable, not given back, whatever its exit code" sh -c "[ \$(grep -o '\"ending\":\"proof-unavailable\",\"tries\":1' '$s.proof/ev/proofs.json' | wc -l) -eq 3 ] && [ $(acc) = unsettled ]"
printf '#!/bin/sh\n[ "$1" = build ] && grep -q edited src/a.cho && exit 1\nexec sh %s "$@"\n' "$w/proof.sh" > "$w/nochange.sh"
whole nochange good "$w/nochange.sh"
check "no tools of the change: unsettled, with why, and the pull request is opened" sh -c "[ \$(cat '$w/rc') = 10 ] && [ $(acc) = unsettled ] && grep -qF 'acceptance proof: unsettled (the tools of the change were not built)' '$w/pr-request.json'"

# ---- the proofs changed after they were accepted: the fix is held at its first need that changed, and a changed proof file is never used
mkrepo ck-late; operator op-late "$w/ck-late"; mkco co-late good "$PROOF"; run "$w/co-late" "$w/op-late.json"
check "unread: proofs that no repo.prove step reads are proof-step-invalid, exit 1, nothing admitted" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: proof-step-invalid' '$w/out' && ! grep -q 'company.step.admitted' '$w/co-late/company.journal'"
# a check that changes the list, as anything with the user's rights could, between the two steps
mkrepo ck-list; operator op-list "$w/ck-list"; mkco co-list good; : > "$w/proof.calls"
printf '#!/bin/sh\necho " " >> %s/steps/chg-0001.proof/ev/proofs.json\necho "TOTAL 2/2"\n' "$w/co-list" > "$w/co-list/audit_change.sh"; run "$w/co-list" "$w/op-list.json"
check "changed: a list of proofs that is not the accepted one holds the verdict, artifact-invalid, exit 14, and no pull request" sh -c "[ \$(cat '$w/rc') = 14 ] && grep -qx 'refusal: artifact-invalid' '$w/out' && ! grep -q 'company.pr.opened' '$w/co-list/company.journal' && ! grep -q 'run change' '$w/proof.calls'"
mkrepo ck-file; operator op-file "$w/ck-file"; mkco co-file good; rm -f "$w/pr-request.json"; j="$w/co-file/company.journal"
printf '#!/bin/sh\necho " " >> %s/steps/chg-0001.proof/ev/proof-2.json\necho "TOTAL 2/2"\n' "$w/co-file" > "$w/co-file/audit_change.sh"; run "$w/co-file" "$w/op-file.json"
check "changed: a proof that is not the one listed is not used" sh -c "grep -qF -- '- proof 2 was not used: proof-changed' '$w/pr-request.json' && [ $(acc) = holds ]"

# ---- killed in the second call, and run again: the proofs are asked for anew and what was spent stays counted
mkrepo ck-kill; operator op-kill "$w/ck-kill"; mkco co-kill good
p="$w/co-kill/steps/chg-0001.proof/ev"; mkdir -p "$p" && : > "$p/hold-2"
"$F" company run "$w/co-kill" "$w/op-kill.json" > "$w/out" 2> "$w/err" & pid=$!
i=0; while [ ! -e "$p/held-2" ] && [ $i -lt 300 ]; do sleep 0.1; i=$((i + 1)); done
kill -9 $pid; wait $pid 2> /dev/null; rm -f "$p/hold-2"; sleep 1
j="$w/co-kill/company.journal"
check "killed: the first call's spend is in the journal, and the step is not accepted" sh -c "[ \$(grep -c 'company.spend.recorded' '$j') = 1 ] && ! grep -q 'company.step.accepted' '$j'"
run "$w/co-kill" "$w/op-kill.json"
check "killed: the next run writes three proofs and ends as any other" sh -c "[ \$(cat '$w/rc') = 10 ] && [ $(acc) = holds ] && [ \$(grep 'company.spend.recorded' '$j' | grep -c 'chg-0001.proof') = 4 ] && [ \$(wc -l < '$p/usage.jsonl' | tr -d ' ') = 4 ]"

# ---- a change that began before its flow had the steps (section 41)
mkrepo ck-old; operator op-old "$w/ck-old"
mkco co-old good '{"id":"fix","role":"builder","task_type":"repo.change","needs":[],"input":"unused","check":"audit_change.sh"}'
run "$w/co-old" "$w/op-old.json"; manifest "$w/co-old" "$PROOF,$FIX,$PROVE,$PUB,$PR"; rm -f "$w/pr-request.json"; run "$w/co-old" "$w/op-old.json"; j="$w/co-old/company.journal"
check "begun before: its proofs are passed over, the verdict says why, and the pull request is opened" sh -c "! grep -q 'admitted.*chg-0001.proof' '$j' && [ \$(cat '$w/rc') = 10 ] && [ $(acc) = unsettled ] && grep -qF 'acceptance proof: unsettled (the change began before its flow had proofs)' '$w/pr-request.json'"
change co-old good 8; run "$w/co-old" "$w/op-old.json"
check "begun before: the next change has both steps" sh -c "grep -qx 'accepted: chg-0002.proof' '$w/out' && grep -qx 'accepted: chg-0002.prove' '$w/out'"
# a flow with no such step says nothing of it
mkrepo ck-none; operator op-none "$w/ck-none" no no; mkco co-none good '{"id":"fix","role":"builder","task_type":"repo.change","needs":[],"input":"unused","check":"audit_change.sh"},{"id":"pub","role":"system","task_type":"repo.publish","needs":["fix"],"input":"-"},{"id":"pr","role":"system","task_type":"repo.pr","needs":["pub"],"input":"-"}'
rm -f "$w/pr-request.json"; run "$w/co-none" "$w/op-none.json"; j="$w/co-none/company.journal"
check "no such steps: the pull request is as it was, and the record says none" sh -c "[ $(acc) = none ] && grep -q 'Shadow verdict' '$w/pr-request.json' && ! grep -q 'acceptance proof' '$w/pr-request.json'"

# ---- refused before admission
refused() { # <name> <flow> <tag> <the step that is refused> [operator arguments]
  mkrepo "ck-$1"; operator "op-$1" "$w/ck-$1" "${5:-}" "${6:-yes}" "${7:-m1}"; mkco "co-$1" good "$2"; run "$w/co-$1" "$w/op-$1.json"
  check "refused: $1 is $3, exit 1, the step not admitted" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: $3' '$w/out' && ! grep -q 'admitted.*chg-0001.$4\"' '$w/co-$1/company.journal'"
}
refused no-grant "$PROOF,$FIX,$PROVE" proof-not-granted proof '' no
refused no-row "$PROOF,$FIX,$PROVE" proof-not-granted proof no
refused no-price "$PROOF,$FIX,$PROVE" price-table-missing proof '' yes m9
EARLY='{"id":"fix","role":"builder","task_type":"repo.change","needs":[],"input":"unused","check":"audit_change.sh"}'
refused not-waited "$EARLY,$PROVE,$PROOF" proof-step-invalid proof
mkrepo ck-alone; operator op-alone "$w/ck-alone"; mkco co-alone good "$EARLY,{\"id\":\"prove\",\"role\":\"reviewer\",\"task_type\":\"repo.prove\",\"needs\":[\"fix\"],\"input\":\"-\"}"; run "$w/co-alone" "$w/op-alone.json"
check "refused: a prove step without its proof step is prove-step-invalid, exit 1" sh -c "[ \$(cat '$w/rc') = 1 ] && grep -qx 'refusal: prove-step-invalid' '$w/out' && ! grep -q 'admitted.*chg-0001.prove' '$w/co-alone/company.journal'"
refused two-needs "$PROOF,$FIX,$PROVE,$PUB,{\"id\":\"pr\",\"role\":\"system\",\"task_type\":\"repo.pr\",\"needs\":[\"pub\",\"fix\"],\"input\":\"-\"}" pr-step-invalid pr
sed 's/"max_tokens":16000/"max_tokens":0/' "$w/op-good.json" > "$w/op-form.json"; run "$w/co-none" "$w/op-form.json"
check "refused: a grant of another shape is operator-invalid" sh -c "grep -qx 'refusal: operator-invalid' '$w/out' && grep -q 'proof.max_tokens' '$w/out'"

if grep -rq -- "$KEY" "$w"/co*; then bad "the key's contents reached a company directory"; else ok "the key's contents are in no company directory"; fi
exit "$fail"
