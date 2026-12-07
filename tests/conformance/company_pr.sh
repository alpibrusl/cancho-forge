#!/bin/sh
# `forge company pr` end to end (docs/pr-publish.md; docs/company.md section 31). The programs under test are the forge binary and the worker
# `workers/repo_pr.cho`; this script and tests/conformance/stub_fetch.py (a stand-in for the operator's fetch that keeps a real bare git
# repository as GitHub's side, so ids are git's own) are the oracle. Nothing here has a network.
#
# The good path, with a resume: a commit that modifies, deletes and adds files (an executable, a link, one over 64 KiB) is put on the remote
# as a branch whose tree is the local commit's, on the same parent, with the operator's author; the pull request is opened with the title and
# the body whose "Not done" paragraph is replaced; the record is in the journal. A first run whose POST /pulls answers 500 is pr-http-status;
# the rerun reuses the branch (no blob, tree or commit sent again) and opens the pull request; a third run starts nothing; a company that has
# no record finds the pull request that is there. And one case per tag.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or a build failed.
# Usage: CANCHO=path/to/cancho tests/conformance/company_pr.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/../.." || exit 1
here=$(pwd)
scratch=$1
fail=0
libs=$(ls src/*.cho | grep -v '/main\.cho$')
w="$scratch/cpr"
mkdir "$w" "$w/workers" "$w/noworkers" || exit 1
if ! { $C build src/*.cho --std -o "$w/forge" && $C build workers/repo_pr.cho $libs --std -o "$w/workers/repo_pr"; }; then
  echo "FAIL company pr: a program did not build"
  exit 1
fi
F="$w/forge"
PY=$(command -v python3)
GITDIR=$(dirname "$(command -v git)")
ok() { echo "ok   company pr: $1"; }
bad() { echo "FAIL company pr: $1"; fail=1; }
check() { # name, command...
  name=$1; shift
  if "$@"; then ok "$name"; else bad "$name"; fi
}
expect() { # name, status, text
  if [ "$(cat "$w/rc")" = "$2" ] && { [ -z "$3" ] || grep -qF -- "$3" "$w/out"; }; then ok "$1"; else bad "$1 (status $(cat "$w/rc"): $(cat "$w/out"))"; fi
}
g() { d=$1; shift; git -C "$d" -c user.email=fallback@host.invalid -c user.name=fallback -c commit.gpgsign=false "$@"; }

# ---- the checkout: a base commit B on main, then the published commit C on forge/co-s
ck="$w/ck"
mkdir "$ck" && git init -q -b main "$ck" || exit 1
printf 'one\n' > "$ck/a.txt"; printf 'two\n' > "$ck/b.txt"; printf 'keep\n' > "$ck/keep.txt"
g "$ck" add -A && g "$ck" commit -q -m base || exit 1
git -C "$ck" remote add origin https://github.com/alpibrusl/cancho-diff.git
B=$(git -C "$ck" rev-parse HEAD)
git clone -q --bare "$ck" "$w/remote0.git" || exit 1
g "$ck" checkout -q -b forge/co-s
printf 'one, changed\n' > "$ck/a.txt"; git -C "$ck" rm -q b.txt
mkdir "$ck/dir"; printf 'new\n' > "$ck/dir/c.txt"
printf '#!/bin/sh\necho hi\n' > "$ck/run.sh"; chmod +x "$ck/run.sh"
ln -s a.txt "$ck/link"
head -c 100000 /dev/zero | tr '\0' 'z' > "$ck/big.txt"
g "$ck" add -A && g "$ck" commit -q -m "Apply the change of step s" -m "Co-Authored-By: Forge Test <forge@example.invalid>" || exit 1
CM=$(git -C "$ck" rev-parse HEAD)
T=$(git -C "$ck" rev-parse "HEAD^{tree}")
g "$ck" checkout -q main
# a merge commit, a commit with a file too large for one request, on branches of their own
g "$ck" checkout -q -b side; printf 'side\n' > "$ck/side.txt"; g "$ck" add -A; g "$ck" commit -q -m side
g "$ck" checkout -q main; g "$ck" merge -q --no-ff -m merge side; MERGE=$(git -C "$ck" rev-parse HEAD); g "$ck" reset -q --hard "$B"
g "$ck" checkout -q -b huge; head -c 900000 /dev/zero | tr '\0' 'h' > "$ck/huge.txt"; g "$ck" add -A; g "$ck" commit -q -m huge; HUGE=$(git -C "$ck" rev-parse HEAD)
g "$ck" checkout -q main

# ---- the fetch stand-in, one state directory per case
state="$w/state"
mkstate() { # knobs json
  rm -rf "$state" && mkdir "$state" && cp -R "$w/remote0.git" "$state/remote.git" && printf '%s' "$1" > "$state/knobs.json" && : > "$state/log"
}
printf '#!/bin/sh\nPATH=%s:/usr/bin:/bin\nexport PATH\nexec %s %s %s "$@"\n' "$GITDIR" "$PY" "$here/tests/conformance/stub_fetch.py" "$state" > "$w/fetch"
chmod +x "$w/fetch"

# ---- the company: one repo.change step `s`, published as C on forge/co-s
step='{"id":"s","role":"builder","task_type":"repo.change","needs":[],"input":"x","check":"c.sh","repo":"diff","change_kind":"bug"}'
head='"model":{"provider":"stand","name":"m1"},"budget":{"input":1,"output":1,"cache_write":1,"cache_read":1,"max_cost":1,"price_table":"prices.json"},"human_gates":["go"],"roles":["builder"]'
mkco() { # dir, commit, branch: a company whose journal says step s was published as that commit
  rm -rf "$1" && mkdir -p "$1/steps/s" || exit 1
  printf '{"id":"co","mission":"m",%s,"repos":[{"id":"diff","kind":"library"}],"steps":[%s]}' "$head" "$step" > "$1/company.json"
  printf '{"v":1,"seq":1,"kind":"company.step.published","task":"s","branch":"%s","commit":"%s"}\n' "$3" "$2" > "$1/company.journal"
  printf 'Apply the change of step s (company co)\n\nThe patch of an accepted step.\n\nNot done: the branch was not pushed and this pull request was not opened; both are a person'"'"'s act. If anyone changed the patch, Forge would have refused.\n\nThe end.\n' > "$1/steps/s/pr.md"
}
row() { # slug, checkout, extra
  printf '{"kind":"library","slug":"%s","checkout":"%s","compiler_rev":"0123456789abcdef0123456789abcdef01234567","publish_allow":["**"],"max_patch_files":9,"max_patch_lines":99%s}' "$1" "$2" "${3:-}"
}
GH='"github":{"fetch":"'"$w/fetch"'","author_name":"An Operator","author_email":"operator@example.org","base":"main"}'
op() { # file, row json, github json (or ""), workers dir
  if [ -n "$3" ]; then printf '{"workers":"%s","repos":{"diff":%s},%s}' "$4" "$2" "$3" > "$1"; else printf '{"workers":"%s","repos":{"diff":%s}}' "$4" "$2" > "$1"; fi
}
run() { "$F" company pr "$@" > "$w/out" 2>&1; echo $? > "$w/rc"; }
co="$w/co"
O="$w/op.json"
op "$O" "$(row alpibrusl/cancho-diff "$ck")" "$GH" "$w/workers"

# ---- refusals of forge
mkco "$co" "$CM" forge/co-s; mkstate '{}'
"$F" company pr "$co" "$O" > "$w/out" 2>&1; echo $? > "$w/rc"; expect "missing arguments are usage, exit 2" 2 ""
run "$co" "relative.json" s;                                           expect "a relative operator file is path-invalid, exit 2" 2 "refusal: path-invalid"
op "$w/op-nogh.json" "$(row alpibrusl/cancho-diff "$ck")" "" "$w/workers"
run "$co" "$w/op-nogh.json" s;                                         expect "no github object is pr-not-configured" 1 "refusal: pr-not-configured"
op "$w/op-badgh.json" "$(row alpibrusl/cancho-diff "$ck")" '"github":{"fetch":"'"$w/fetch"'","author_name":"A","author_email":"no-at","base":"main"}' "$w/workers"
run "$co" "$w/op-badgh.json" s;                                        expect "an author_email with no @ is operator-invalid" 1 "refusal: operator-invalid"
check "the reason names github.author_email" grep -q "github.author_email" "$w/out"
op "$w/op-extra.json" "$(row alpibrusl/cancho-diff "$ck")" '"github":{"fetch":"'"$w/fetch"'","author_name":"A","author_email":"a@b.c","base":"main","token":"x"}' "$w/workers"
run "$co" "$w/op-extra.json" s;                                        expect "a github object with a key more is operator-invalid" 1 "refusal: operator-invalid"
printf '{"workers":"%s","checker":"/opt/bin/cancho","repos":{"diff":%s},%s}' "$w/workers" "$(row alpibrusl/cancho-diff "$ck" ',"vcs":"cancho"')" "$GH" > "$w/op-cancho.json"
run "$co" "$w/op-cancho.json" s;                                       expect "a repository kept by cancho vcs is pr-not-configured" 1 "refusal: pr-not-configured"
check "the reason says cancho vcs has no remote" grep -q "cancho vcs" "$w/out"
op "$w/op-other.json" "$(row alpibrusl/not-on-the-list "$ck")" "$GH" "$w/workers"
run "$co" "$w/op-other.json" s;                                        expect "a slug off the allow-list is pr-not-configured" 1 "refusal: pr-not-configured"
run "$co" "$O" nope;                                                   expect "a step the manifest does not have is pr-not-published" 1 "refusal: pr-not-published"
mkco "$w/co-unpub" "$CM" forge/co-s; : > "$w/co-unpub/company.journal"
run "$w/co-unpub" "$O" s;                                              expect "a step with no publish record is pr-not-published" 1 "refusal: pr-not-published"
mkco "$w/co-notext" "$CM" forge/co-s; rm "$w/co-notext/steps/s/pr.md"
run "$w/co-notext" "$O" s;                                             expect "no pr.md is pr-text-missing" 1 "refusal: pr-text-missing"
op "$w/op-nowk.json" "$(row alpibrusl/cancho-diff "$ck")" "$GH" "$w/noworkers"
run "$co" "$w/op-nowk.json" s;                                         expect "no repo_pr worker is pr-worker-failed" 1 "refusal: pr-worker-failed"
check "no refusal of forge reached the stand-in" [ ! -s "$state/log" ]

# ---- refusals of the worker
op "$w/op-origin.json" "$(row alpibrusl/cancho-tools "$ck")" "$GH" "$w/workers"
run "$co" "$w/op-origin.json" s;                                       expect "a checkout whose origin is another repository is pr-checkout-invalid" 1 "refusal: pr-checkout-invalid"
mkco "$w/co-gone" 0123456789abcdef0123456789abcdef01234567 forge/co-s
run "$w/co-gone" "$O" s;                                               expect "a commit the checkout does not hold is pr-commit-missing" 1 "refusal: pr-commit-missing"
mkco "$w/co-merge" "$MERGE" forge/co-m
run "$w/co-merge" "$O" s;                                              expect "a merge commit is pr-commit-unsupported" 1 "refusal: pr-commit-unsupported"
check "no worker refusal so far reached the stand-in" [ ! -s "$state/log" ]
mkco "$w/co-huge" "$HUGE" forge/co-h; mkstate '{}'
run "$w/co-huge" "$O" s;                                               expect "a file over one request is pr-file-too-large" 1 "refusal: pr-file-too-large"
check "nothing was posted for the too-large file" sh -c "! grep -q '^post' '$state/log'"
mkstate '{}'; moved=$(g "$state/remote.git" commit-tree "$B^{tree}" -p "$B" -m moved); g "$state/remote.git" update-ref refs/heads/main "$moved"
run "$co" "$O" s;                                                      expect "a base branch that moved is pr-base-moved" 1 "refusal: pr-base-moved"
mkstate '{}'; g "$state/remote.git" update-ref refs/heads/forge/co-s "$B"
run "$co" "$O" s;                                                      expect "a branch on GitHub with another commit is pr-branch-exists" 1 "refusal: pr-branch-exists"
mkstate '{"tree_sha":"1111111111111111111111111111111111111111"}'
run "$co" "$O" s;                                                      expect "a tree GitHub made that is not the commit's is pr-tree-mismatch" 1 "refusal: pr-tree-mismatch"
check "no branch was made after the mismatch" sh -c "! git -C '$state/remote.git' rev-parse --verify --quiet refs/heads/forge/co-s"
mkstate '{"refuse":"get /repos/alpibrusl/cancho-diff/git/ref/heads/forge"}'
run "$co" "$O" s;                                                      expect "a refusal of fetch is pr-fetch-failed" 1 "refusal: pr-fetch-failed"
check "the detail is fetch's rule" grep -q "detail: fetch.timeout" "$w/out"
mkstate '{"status":{"get /repos/alpibrusl/cancho-diff/git/ref/heads/forge":[403,-1]}}'
run "$co" "$O" s;                                                      expect "an unexpected status is pr-http-status" 1 "refusal: pr-http-status"
check "the detail names the method, the path and the status" grep -q "detail: get /repos/alpibrusl/cancho-diff/git/ref/heads/forge/co-s 403" "$w/out"
mkstate '{"garbage":"get /repos"}'
run "$co" "$O" s;                                                      expect "an answer that is not an envelope is pr-answer-malformed" 1 "refusal: pr-answer-malformed"
check "no refusal wrote a record" sh -c "! grep -q company.pr.opened '$co/company.journal'"

# ---- the good path, with a resume
mkstate '{"status":{"post /repos/alpibrusl/cancho-diff/pulls":[500,1]}}'
run "$co" "$O" s;                                                      expect "a 500 on the pull request is pr-http-status" 1 "refusal: pr-http-status"
check "the first run made the branch" sh -c "git -C '$state/remote.git' rev-parse --verify --quiet refs/heads/forge/co-s >/dev/null"
check "a blob over 64 KiB was sent with --max-request-bytes" grep -q "^post /repos/alpibrusl/cancho-diff/git/blobs max-request" "$state/log"
: > "$state/log"
run "$co" "$O" s;                                                      expect "the rerun opens the pull request, exit 0" 0 "pr: https://github.com/alpibrusl/cancho-diff/pull/1"
check "the rerun sent no blob, tree or commit" sh -c "! grep -q 'git/blobs\|git/trees\|post /repos/alpibrusl/cancho-diff/git/commits' '$state/log'"
RT=$(git -C "$state/remote.git" rev-parse "refs/heads/forge/co-s^{tree}")
check "the remote branch's tree is the local commit's ($T)" [ "$RT" = "$T" ]
check "the remote commit's parent is the base" [ "$(git -C "$state/remote.git" rev-parse "refs/heads/forge/co-s^1")" = "$B" ]
check "the remote commit's author is the operator's" [ "$(git -C "$state/remote.git" log -1 --format='%an <%ae>' refs/heads/forge/co-s)" = "An Operator <operator@example.org>" ]
check "the remote commit's message is the local one" [ "$(git -C "$state/remote.git" log -1 --format=%B refs/heads/forge/co-s)" = "$(git -C "$ck" log -1 --format=%B "$CM")" ]
check "the executable and the link kept their modes" sh -c "git -C '$state/remote.git' ls-tree refs/heads/forge/co-s | grep -q '^100755 blob .*	run.sh' && git -C '$state/remote.git' ls-tree refs/heads/forge/co-s | grep -q '^120000 blob .*	link'"
check "the deleted file is gone" sh -c "! git -C '$state/remote.git' ls-tree refs/heads/forge/co-s | grep -q '	b.txt'"
check "the pull request has the title, the head and the base" sh -c "$PY -c 'import json,sys; p=json.load(open(sys.argv[1]))[0]; sys.exit(0 if (p[\"title\"],p[\"head\"],p[\"base\"])==(\"Apply the change of step s (company co)\",\"forge/co-s\",\"main\") else 1)' '$state/pulls.json'"
check "the body's Not done paragraph is replaced" sh -c "$PY -c 'import json,sys; b=json.load(open(sys.argv[1]))[0][\"body\"]; sys.exit(0 if \"Not done\" not in b and \"Pushed by \`forge company pr\`\" in b and b.startswith(\"The patch of an accepted step.\") and \"The end.\\n\\n## Shadow verdict\\n\\nwould merge: no (merge-evidence-missing: gate)\\n\" in b and b.endswith(\"recorded against this line.\\n\") else 1)' '$state/pulls.json'"
check "the journal records the pull request" grep -q '"kind":"company.pr.opened","task":"s","number":1,"url":"https://github.com/alpibrusl/cancho-diff/pull/1"' "$co/company.journal"
check "the journal records the shadow verdict after it (section 37)" grep -q '"kind":"company.pr.verdict","task":"s","url":"https://github.com/alpibrusl/cancho-diff/pull/1","would":"no","held":"merge-evidence-missing: gate"' "$co/company.journal"
check "the verb prints the verdict" grep -q "^would merge: no (merge-evidence-missing: gate)" "$w/out"
"$F" company status "$co" > "$w/status" 2>&1
check "the journal with the record replays (status exits 0)" [ $? -eq 0 ]
: > "$state/log"
run "$co" "$O" s;                                                      expect "a third run starts nothing" 0 "already:"
check "the third run sent nothing" [ ! -s "$state/log" ]
mkco "$w/co-again" "$CM" forge/co-s
run "$w/co-again" "$O" s;                                              expect "a company with no record finds the pull request" 0 "found:"
check "the found pull request is recorded, number 1" grep -q '"number":1' "$w/co-again/company.journal"
check "the found pull request has its verdict" grep -q '"kind":"company.pr.verdict","task":"s"' "$w/co-again/company.journal"
check "no second pull request was opened" sh -c "[ \$($PY -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' '$state/pulls.json') = 1 ]"

exit "$fail"
