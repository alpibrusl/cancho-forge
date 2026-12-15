#!/bin/sh
# The gate (CLAUDE.md): nothing is done until this passes.
#   cancho fmt --check   every .cho file is canonical
#   cancho check         every program type-checks, under its declared authority
#   cancho test          every `fn test_*` passes (pure logic: tasks, journal replay)
#   repo review         workers/repo_review.cho offline, the provider transport vendored (scripts/check_repo_review.sh)
#   repo request        workers/repo_request.cho offline, the request writer's worker (scripts/check_repo_request.sh)
#   cancho code adapter  workers/cancho_code.cho against a stand-in build tool and real child processes (scripts/check_cancho_code.sh)
#   tool runner          workers/tool_run.cho against stand-in tools and real child processes (scripts/check_tool_run.sh)
#   proof runner         workers/proof_run.cho against stand-in tools (scripts/check_proof_run.sh)
#   forge build          `forge build` end to end against the adapter and a stand-in build tool (scripts/check_build_run.sh)
#   forge gate           `forge gate` end to end against real git checkouts and a real runner (scripts/check_gate_run.sh)
#   recover              `forge recover` on journals a crash left, one real crash included (scripts/check_recover.sh)
#   company              `forge company check` / `status` end to end on the manifest fixtures (scripts/check_company.sh)
#   feature              `forge feature check` end to end on sets made there and on the keyboard's (scripts/check_feature.sh)
#   feature stages       `forge feature next` / `ran` end to end, a whole run with a stand-in agent (scripts/check_steer.sh)
#   feature board        `forge feature board` end to end, and the page made from it (scripts/check_board.sh)
#   company board        `forge company board` end to end, and the page made from it (scripts/check_company_board.sh)
#   product issue        `forge product issue` end to end: the answer and each refusal (scripts/check_product.sh)
#   company run          `forge company run` end to end, real workers, the lying-worker test (tests/conformance/company_run.sh)
#   company kill         `forge company run` killed mid-step and run again: nothing left running, each step accepted once (tests/conformance/company_kill.sh)
#   company change      `forge company run` of a repo.change step, the change worker real, a stand-in build tool (tests/conformance/company_change.sh)
#   repository layer    each question of src/repo_vcs.cho asked of a git and of a cancho vcs repository with the same files (tests/conformance/repo_vcs.sh)
#   company review      `forge company run` of a repo.review step, the model reviewer's worker a stand-in (tests/conformance/company_review.sh)
#   company request     `forge company run` of a repo.request step, the request writer's worker a stand-in (tests/conformance/company_request.sh)
#   company proof       `forge company run` of the acceptance proof's two steps, the model a stand-in, the proofs' runner real (tests/conformance/company_proof.sh)
#   company retry       `forge company run` of a retry step and its publish, the build tool and the reviewer stand-ins (tests/conformance/company_retry.sh)
#   company blocked     a change blocked on a sibling: the claim held, the issue: gate, retry:, every refusal (tests/conformance/company_blocked.sh)
#   company change add  `forge company change add` and the `admit:` gate end to end, every tag of the verb (tests/conformance/company_change_add.sh)
#   company intake      `forge company intake` of a file of issues end to end, every skip and refusal of the verb (tests/conformance/company_intake.sh)
#   company tick        `forge company tick` end to end: intake of each sensed file, the shadow outcomes, run, notify, every refusal (tests/conformance/company_tick.sh)
#   audit mutants harness  the mutants script's verdict and scratch directory (tests/conformance/audit_mutants_harness.sh)
#   company derive      derived steps of a flow in `status` and `decide`, nothing derived before admission (tests/conformance/company_derive.sh)
#   company publish lib `forge company publish` of a library step (tests/conformance/repo_publish_library.sh)
#   publish cancho      a repository kept by `cancho vcs`: change, publish, authority and adoption, the workers real (tests/conformance/repo_publish_cancho.sh)
#   company pr          `forge company pr` end to end against a stand-in for fetch that keeps a real git repository as the remote (tests/conformance/company_pr.sh)
#   company notify      `forge company waiting` and `forge company notify` against a stand-in for fetch (tests/conformance/company_notify.sh)
#   company owners      one company per repository: run, publish and pr against an owners file (tests/conformance/company_owners.sh)
#   company publish     `forge company publish` end to end against throw-away git repositories, the publish worker real: the good path, one case per refusal tag, the hostile cases (tests/conformance/repo_publish.sh)
#   stub llm             the stub worker against the contract and a journalled flow per ending (scripts/check_stub_llm.sh)
#   verbs                capabilities, cancel, status and result against the mock worker (every verdict) and the stub LLM and gate runner (capabilities), real child processes
#   conformance          tests/conformance/*.cho, programs that need an Fs, which
#                        `cancho test` cannot hand a test: built, run against a
#                        scratch directory made here and removed, exit 0 = held
#   docs tags            every company rule tag appears in docs/company.md and docs/architecture.md
#   file budget          no source file over 2,000 lines
# Usage: CANCHO=path/to/cancho scripts/gate.sh
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
fail=0

echo "== cancho fmt --check"
$C fmt --check src tests spike workers pilot/audit/world.cho pilot/audit/resolver.cho pilot/audit/driver.cho pilot/audit/expect.cho pilot/audit/mutate.cho pilot/audit/reference/checker.cho pilot/audit/reference/fetch.cho pilot/audit/reference/fetch_cli.cho pilot/audit/reference/probe.cho pilot/audit/reference/request.cho pilot/audit/reference/ratelimit.cho pilot/audit/reference/server.cho || fail=1

echo "== cancho check"
# A library has no `main`, so the program is checked as a whole (src/*.cho);
# each spike program is its own root. Tests are checked by `cancho test`.
$C check src/*.cho --std || fail=1
for f in spike/*.cho; do
  case "$f" in
    spike/p[0-9]*) $C check "$f" spike/lib/*.cho --std || fail=1 ;;   # the pilot's spikes import the vendored libraries of spike/lib
    spike/r0*) $C check "$f" $(ls src/*.cho | grep -v '/main\.cho$') --std || fail=1 ;;   # R-0 drives forge.authority_review
    *) $C check "$f" --std || fail=1 ;;
  esac
done

echo "== cancho test"
$C test || fail=1

echo "== conformance (file layer)"
# Each program needs the library without src/main.cho (a program has one main)
# and the shared helpers in tests/conformance/support.cho. They are built and
# run against a scratch directory made here and removed on exit.
libs=$(ls src/*.cho | grep -v '/main\.cho$')
# $TMPDIR may end in a slash (macOS: /var/folders/.../T/): `//` in a path is one the gate environment refuses (env-invalid), by design.
tmp=${TMPDIR:-/tmp}
scratch=$(mktemp -d "${tmp%/}/forge-conformance.XXXXXX") || exit 1
trap 'rm -rf "$scratch"' EXIT
held=0
for prog in journal_files snapshot_files evidence_files; do
  echo "-- $prog"
  $C check tests/conformance/$prog.cho tests/conformance/support.cho $libs --std || fail=1
  mkdir "$scratch/$prog" || exit 1
  if [ "$prog" = evidence_files ]; then
    # What the language cannot make (spike S10): links to files and a directory outside the execution
    # directory, a directory, and two sparse files, at the 64 MiB cap and one byte past it.
    mkdir "$scratch/$prog/sub" "$scratch/outside" || exit 1
    echo secret > "$scratch/outside/s.txt"
    ln -s "$scratch/outside/s.txt" "$scratch/$prog/link" || exit 1
    ln -s "$scratch/outside" "$scratch/$prog/dirlink" || exit 1
    truncate -s 67108865 "$scratch/$prog/big.bin" || exit 1
    truncate -s 67108864 "$scratch/$prog/cap.bin" || exit 1
  fi
  if $C build tests/conformance/$prog.cho tests/conformance/support.cho $libs --std -o "$scratch/$prog.bin"; then
    "$scratch/$prog.bin" "$scratch/$prog" > "$scratch/$prog.out" || fail=1
    cat "$scratch/$prog.out"
    held=$((held + $(grep -c '^ok ' "$scratch/$prog.out")))
    if grep -q '^FAIL ' "$scratch/$prog.out"; then fail=1; fi
  else
    echo "conformance: $prog did not build"
    fail=1
  fi
done
echo "conformance cases held: $held"

echo "== process-table helper (scripts/procs.sh: a leak is found, the process we run under is not; docs/self-hosting.md D7)"
mkdir "$scratch/procs" || exit 1
sh scripts/check_procs.sh "$scratch/procs" || fail=1

echo "== worker contract (the mock worker, real child processes)"
# tests/contract/mock_worker.cho is built into a workers directory made here; worker_contract starts it beneath that
# directory (exec_spawn_under) once per way a run can end and checks the rule tag and consequence of each. The gate
# makes the execution directory with the symlink the language cannot make, and checks no mock outlives the run.
wdir="$scratch/workers"; edir="$scratch/contract-ev"
mkdir "$wdir" "$edir" "$scratch/contract-outside" || exit 1
echo secret > "$scratch/contract-outside/s.txt"
ln -s "$scratch/contract-outside/s.txt" "$edir/link" || exit 1
$C check tests/contract/mock_worker.cho tests/conformance/support.cho $libs --std || fail=1
$C check tests/conformance/worker_contract.cho tests/conformance/support.cho $libs --std || fail=1
if $C build tests/contract/mock_worker.cho tests/conformance/support.cho $libs --std -o "$wdir/mock_worker" \
  && $C build tests/conformance/worker_contract.cho tests/conformance/support.cho $libs --std -o "$scratch/worker_contract"; then
  "$scratch/worker_contract" "$wdir" "$edir" > "$scratch/worker_contract.out" || fail=1
  cat "$scratch/worker_contract.out"
  if grep -q '^FAIL ' "$scratch/worker_contract.out"; then fail=1; fi
  if (. scripts/procs.sh; leftover -x mock_worker > /dev/null); then echo "FAIL a mock worker outlived the run"; fail=1; fi
else
  echo "worker contract: did not build"
  fail=1
fi

echo "== worker contract verbs (capabilities, cancel, status, result: every verdict, against real workers started by forge.worker.call)"
# The mock answers every verdict of forge.verbs from the request id or the target; the stub LLM and the gate runner are sync
# workers that answer capabilities and nothing else. They are built into the workers directory of the section above.
$C check workers/stub_llm.cho $libs --std || fail=1
$C check workers/gate_runner.cho $libs --std || fail=1
$C check workers/check_guard.cho $libs --std || fail=1
# The check guard's authority report is its review artefact (docs/authority-check-guard.txt); a change that widens it changes that
# file in the same commit and says so in the message.
$C authority workers/check_guard.cho $libs --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$scratch/authority-check-guard.txt"
if cmp -s "$scratch/authority-check-guard.txt" docs/authority-check-guard.txt; then
  echo "ok   check guard authority: the report is the checked-in one"
else
  echo "FAIL check guard authority: differs from docs/authority-check-guard.txt"; diff docs/authority-check-guard.txt "$scratch/authority-check-guard.txt"; fail=1
fi
$C check tests/conformance/verbs.cho tests/conformance/support.cho $libs --std || fail=1
if $C build workers/stub_llm.cho $libs --std -o "$wdir/stub_llm" \
  && $C build workers/gate_runner.cho $libs --std -o "$wdir/gate_runner" \
  && $C build tests/conformance/verbs.cho tests/conformance/support.cho $libs --std -o "$scratch/verbs"; then
  "$scratch/verbs" "$wdir" > "$scratch/verbs.out" || fail=1
  cat "$scratch/verbs.out"
  if grep -q '^FAIL ' "$scratch/verbs.out"; then fail=1; fi
  if (. scripts/procs.sh; leftover -x mock_worker > /dev/null) || (. scripts/procs.sh; leftover -x stub_llm > /dev/null) || (. scripts/procs.sh; leftover -x gate_runner > /dev/null); then echo "FAIL a worker outlived the verbs run"; fail=1; fi
else
  echo "worker contract verbs: did not build"
  fail=1
fi

echo "== gate runner (workers/gate_runner.cho against real git checkouts, real child processes)"
mkdir "$scratch/gate-runner" || exit 1
CANCHO="$C" sh scripts/check_gate_runner.sh "$scratch/gate-runner" || fail=1

echo "== authority review (workers/authority_review.cho, repo.authority: git checkouts and cancho vcs repositories, a stand-in compiler, real child processes; the pure comparison is measured by spike R-0)"
mkdir "$scratch/authority-review" || exit 1
CANCHO="$C" sh scripts/check_authority_review.sh "$scratch/authority-review" > "$scratch/authority-review.out" || fail=1
cat "$scratch/authority-review.out"
if grep -q '^FAIL ' "$scratch/authority-review.out"; then fail=1; fi

echo "== repo review (workers/repo_review.cho, repo.review: the vendored provider transport, offline: capabilities, every refusal, the inputs, a key it cannot read, a host that does not resolve; the provider call is RV4's, docs/review-step.md)"
mkdir "$scratch/repo-review" || exit 1
CANCHO="$C" sh scripts/check_repo_review.sh "$scratch/repo-review" > "$scratch/repo-review.out" || fail=1
cat "$scratch/repo-review.out"
if grep -q '^FAIL ' "$scratch/repo-review.out"; then fail=1; fi

echo "== repo request (workers/repo_request.cho, repo.request: the vendored provider transport, offline: capabilities, every refusal, the prompt, a key it cannot read, a host that does not resolve; the provider call is M2's, docs/request-step.md)"
mkdir "$scratch/repo-request" || exit 1
CANCHO="$C" sh scripts/check_repo_request.sh "$scratch/repo-request" > "$scratch/repo-request.out" || fail=1
cat "$scratch/repo-request.out"
if grep -q '^FAIL ' "$scratch/repo-request.out"; then fail=1; fi

echo "== cancho code adapter (workers/cancho_code.cho against a stand-in build tool, real child processes, the build's group killed at its deadline)"
mkdir "$scratch/cancho-code" || exit 1
CANCHO="$C" sh scripts/check_cancho_code.sh "$scratch/cancho-code" || fail=1

echo "== tool runner (workers/tool_run.cho, tool.run: stand-in tools, real child processes, the tool's group killed at its deadline and on TERM)"
mkdir "$scratch/tool-run" || exit 1
CANCHO="$C" sh scripts/check_tool_run.sh "$scratch/tool-run" || fail=1

echo "== proof runner (workers/proof_run.cho, docs/acceptance-proof.md: stand-in tools, every rule and exit code, each kind of file, the case files of spike/proof; and workers/proof_prompt.cho, the proof step's text)"
mkdir "$scratch/proof-run" || exit 1
CANCHO="$C" sh scripts/check_proof_run.sh "$scratch/proof-run" || fail=1

echo "== forge build (issue #34: the operator's configuration, the brief file, the adapter and a stand-in build tool, the journal)"
mkdir "$scratch/build-run" || exit 1
CANCHO="$C" sh scripts/check_build_run.sh "$scratch/build-run" || fail=1

echo "== forge gate (the first self-hosted task: the lock, the runner as a child process, the journal, the claim)"
mkdir "$scratch/gate-run" || exit 1
CANCHO="$C" sh scripts/check_gate_run.sh "$scratch/gate-run" || fail=1

echo "== forge recover (the tasks a crash left running: lost, unstarted, exhausted, finished; one real SIGKILL of forge gate)"
mkdir "$scratch/recover" || exit 1
CANCHO="$C" sh scripts/check_recover.sh "$scratch/recover" || fail=1

echo "== stub LLM (workers/stub_llm.cho: the contract, and a whole flow per way it can answer, journalled and replayed)"
mkdir "$scratch/stub-llm" || exit 1
CANCHO="$C" sh scripts/check_stub_llm.sh "$scratch/stub-llm" || fail=1

echo "== forge company check and status (the manifest fixtures, company directories made here; read-only, no lock)"
mkdir "$scratch/company" || exit 1
CANCHO="$C" sh scripts/check_company.sh "$scratch/company" || fail=1

echo "== forge feature check (sets made here and the keyboard's own; read-only; docs/feature-pipeline.md section 23)"
mkdir "$scratch/feature" || exit 1
CANCHO="$C" sh scripts/check_feature.sh "$scratch/feature" || fail=1
echo "== forge feature next / ran (run directories made here, a whole run with a stand-in agent; docs/feature-pipeline.md section 26)"
mkdir "$scratch/steer" || exit 1
CANCHO="$C" sh scripts/check_steer.sh "$scratch/steer" || fail=1
echo "== the one-question agent of the stages (spike/feature/agent-ask.sh with a stand-in for the model; docs/feature-pipeline.md section 47)"
mkdir "$scratch/agent-ask" || exit 1
sh scripts/check_agent_ask.sh "$scratch/agent-ask" || fail=1
echo "== forge feature board (the stages as one JSON document, and the page made from it; docs/feature-pipeline.md section 37)"
mkdir "$scratch/board" || exit 1
CANCHO="$C" sh scripts/check_board.sh "$scratch/board" || fail=1
echo "== forge company board (a company as one JSON document, and the page made from it; docs/company-board.md section 2)"
mkdir "$scratch/company-board" || exit 1
CANCHO="$C" sh scripts/check_company_board.sh "$scratch/company-board" || fail=1
echo "== forge product issue (product directories made here; read-only; docs/product-folder.md section 3)"
mkdir "$scratch/product" || exit 1
CANCHO="$C" sh scripts/check_product.sh "$scratch/product" || fail=1

echo "== forge company run (real workers and a stand-in build tool; the lying worker, gates, budget, resume: tests/conformance/company_run.sh)"
mkdir "$scratch/company-run" || exit 1
CANCHO="$C" sh tests/conformance/company_run.sh "$scratch/company-run" || fail=1

echo "== forge company run killed and resumed (a real run killed with SIGKILL and SIGTERM mid-build and mid-check: tests/conformance/company_kill.sh)"
mkdir "$scratch/company-kill" || exit 1
CANCHO="$C" sh tests/conformance/company_kill.sh "$scratch/company-kill" || fail=1

echo "== forge company publish (workers/repo_publish.cho: the artifact of an accepted step on a fresh branch of a git checkout with its provenance, committed, never pushed; every refusal; tests/conformance/repo_publish.sh)"
$C check workers/repo_publish.cho $libs --std || fail=1
# The publish worker's authority report is its review artefact (docs/authority-repo-publish.txt): `/bin/sh` for git, the file system for the
# checkout and the artifact, a clock, no network. A change that widens it changes that file in the same commit and says so in the message.
$C authority workers/repo_publish.cho $libs --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$scratch/authority-repo-publish.txt"
if cmp -s "$scratch/authority-repo-publish.txt" docs/authority-repo-publish.txt; then
  echo "ok   repo publish authority: the report is the checked-in one"
else
  echo "FAIL repo publish authority: differs from docs/authority-repo-publish.txt"; diff docs/authority-repo-publish.txt "$scratch/authority-repo-publish.txt"; fail=1
fi
mkdir "$scratch/repo-publish" || exit 1
CANCHO="$C" sh tests/conformance/repo_publish.sh "$scratch/repo-publish" > "$scratch/repo-publish.out" || fail=1
cat "$scratch/repo-publish.out"
if grep -q '^FAIL ' "$scratch/repo-publish.out"; then fail=1; fi

echo "== forge company waiting and notify (workers/notify_send.cho: the items a person is waited on, posted through a stand-in for the operator's fetch; every refusal, the sent list, failures left for the next run; tests/conformance/company_notify.sh)"
$C check workers/notify_send.cho $libs --std || fail=1
# The notification worker's authority report is its review artefact (docs/authority-notify-send.txt): `/bin/sh` for the operator's fetch, a
# clock, no file system and no network of its own. A change that widens it changes that file in the same commit and says so in the message.
$C authority workers/notify_send.cho $libs --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$scratch/authority-notify-send.txt"
if cmp -s "$scratch/authority-notify-send.txt" docs/authority-notify-send.txt; then
  echo "ok   notify authority: the report is the checked-in one"
else
  echo "FAIL notify authority: differs from docs/authority-notify-send.txt"; diff docs/authority-notify-send.txt "$scratch/authority-notify-send.txt"; fail=1
fi
mkdir "$scratch/company-notify" || exit 1
CANCHO="$C" sh tests/conformance/company_notify.sh "$scratch/company-notify" > "$scratch/company-notify.out" || fail=1
cat "$scratch/company-notify.out"
if grep -q '^FAIL ' "$scratch/company-notify.out"; then fail=1; fi

echo "== forge company pr (workers/repo_pr.cho: a published commit rebuilt on GitHub through the operator's fetch, a stand-in for fetch keeping a real git repository as the remote; every refusal, the resume; tests/conformance/company_pr.sh)"
$C check workers/repo_pr.cho $libs --std || fail=1
# The pull request worker's authority report is its review artefact (docs/authority-repo-pr.txt): `/bin/sh` for git and for the operator's fetch,
# a clock, no file system and no network of its own. A change that widens it changes that file in the same commit and says so in the message.
$C authority workers/repo_pr.cho $libs --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$scratch/authority-repo-pr.txt"
if cmp -s "$scratch/authority-repo-pr.txt" docs/authority-repo-pr.txt; then
  echo "ok   repo pr authority: the report is the checked-in one"
else
  echo "FAIL repo pr authority: differs from docs/authority-repo-pr.txt"; diff docs/authority-repo-pr.txt "$scratch/authority-repo-pr.txt"; fail=1
fi
mkdir "$scratch/company-pr" || exit 1
CANCHO="$C" sh tests/conformance/company_pr.sh "$scratch/company-pr" > "$scratch/company-pr.out" || fail=1
cat "$scratch/company-pr.out"
if grep -q '^FAIL ' "$scratch/company-pr.out"; then fail=1; fi

echo "== forge company run, publish and pr against an owners file (one company per repository; every refusal, nothing written; docs/repo-owners.md; tests/conformance/company_owners.sh)"
mkdir "$scratch/company-owners" || exit 1
CANCHO="$C" sh tests/conformance/company_owners.sh "$scratch/company-owners" > "$scratch/company-owners.out" || fail=1
cat "$scratch/company-owners.out"
if grep -q '^FAIL ' "$scratch/company-owners.out"; then fail=1; fi

echo "== forge company publish of a library step (two files in one commit, each hashed again; the worker's own refusals: tests/conformance/repo_publish_library.sh)"
mkdir "$scratch/repo-publish-library" || exit 1
CANCHO="$C" sh tests/conformance/repo_publish_library.sh "$scratch/repo-publish-library" > "$scratch/repo-publish-library.out" || fail=1
cat "$scratch/repo-publish-library.out"
if grep -q '^FAIL ' "$scratch/repo-publish-library.out"; then fail=1; fi

echo "== a repository kept by cancho vcs through a company (the change, publish and authority workers real; a branch at a change with its intent, every refusal of the kind, adoption; no git: tests/conformance/repo_publish_cancho.sh)"
mkdir "$scratch/repo-publish-cancho" || exit 1
CANCHO="$C" sh tests/conformance/repo_publish_cancho.sh "$scratch/repo-publish-cancho" > "$scratch/repo-publish-cancho.out" || fail=1
cat "$scratch/repo-publish-cancho.out"
if grep -q '^FAIL ' "$scratch/repo-publish-cancho.out"; then fail=1; fi

echo "== repository layer (src/repo_vcs.cho: each question asked of a git repository and of a cancho vcs repository with the same files, and the answers compared; tests/conformance/repo_vcs.sh)"
mkdir "$scratch/repo-vcs" || exit 1
CANCHO="$C" sh tests/conformance/repo_vcs.sh "$scratch/repo-vcs" > "$scratch/repo-vcs.out" || fail=1
cat "$scratch/repo-vcs.out"
if grep -q '^FAIL ' "$scratch/repo-vcs.out"; then fail=1; fi

echo "== forge company run of a repo.change step (workers/repo_change.cho on a copy of a throw-away git checkout, a stand-in build tool: the good path, one case per refusal tag, the lying worker, kill and resume; tests/conformance/company_change.sh)"
$C check workers/repo_change.cho $libs --std || fail=1
# The change worker's authority report is its review artefact (docs/authority-repo-change.txt): `/bin/sh` for git, tar, patch and the build tool, the
# file system for the evidence and the pin files, a clock, no network. A change that widens it changes that file in the same commit and says so.
$C authority workers/repo_change.cho $libs --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$scratch/authority-repo-change.txt"
if cmp -s "$scratch/authority-repo-change.txt" docs/authority-repo-change.txt; then
  echo "ok   repo change authority: the report is the checked-in one"
else
  echo "FAIL repo change authority: differs from docs/authority-repo-change.txt"; diff docs/authority-repo-change.txt "$scratch/authority-repo-change.txt"; fail=1
fi
mkdir "$scratch/company-change" || exit 1
CANCHO="$C" sh tests/conformance/company_change.sh "$scratch/company-change" > "$scratch/company-change.out" || fail=1
cat "$scratch/company-change.out"
if grep -q '^FAIL ' "$scratch/company-change.out"; then fail=1; fi

echo "== a change blocked on a sibling (docs/blocked-on-sibling.md: a claim taken and held, the issue: gate, retry:, the third claim, a rejection, each refusal; tests/conformance/company_blocked.sh)"
mkdir "$scratch/company-blocked" || exit 1
CANCHO="$C" sh tests/conformance/company_blocked.sh "$scratch/company-blocked" > "$scratch/company-blocked.out" || fail=1
cat "$scratch/company-blocked.out"
if grep -q '^FAIL ' "$scratch/company-blocked.out"; then fail=1; fi

echo "== forge company run of a repo.review step (the change worker real, the model reviewer's worker a stand-in with no network: approve, concerns, an unparsed reply, a failed worker, a patch over the bound, no grant, no price; tests/conformance/company_review.sh)"
mkdir "$scratch/company-review" || exit 1
CANCHO="$C" sh tests/conformance/company_review.sh "$scratch/company-review" > "$scratch/company-review.out" || fail=1
cat "$scratch/company-review.out"
if grep -q '^FAIL ' "$scratch/company-review.out"; then fail=1; fi

echo "== forge company run of a repo.request step (the change worker real for the copy, the request writer's worker a stand-in with no network: a request, a decline, an unparsed reply, a cut and a failed worker, a sheet missing, no grant, unneeded, no price, the copy failing; tests/conformance/company_request.sh)"
mkdir "$scratch/company-request" || exit 1
CANCHO="$C" sh tests/conformance/company_request.sh "$scratch/company-request" > "$scratch/company-request.out" || fail=1
cat "$scratch/company-request.out"
if grep -q '^FAIL ' "$scratch/company-request.out"; then fail=1; fi

echo "== forge company run of a flow with repo.proof and repo.prove (the change, publish and proof workers real, the model and the pull request's worker stand-ins: holds, fails, unsettled, given back, fewer than two, no tools, a changed list or proof, killed and run again, begun before, every refusal; tests/conformance/company_proof.sh)"
mkdir "$scratch/company-proof" || exit 1
CANCHO="$C" sh tests/conformance/company_proof.sh "$scratch/company-proof" > "$scratch/company-proof.out" || fail=1
cat "$scratch/company-proof.out"
if grep -q '^FAIL ' "$scratch/company-proof.out"; then fail=1; fi

echo "== forge company run of a retry step, then its publish (the change and publish workers real, the build tool and the model reviewer's worker stand-ins: skipped, retried, stands on a stuck build and on a refused check, retry-step-invalid; tests/conformance/company_retry.sh)"
mkdir "$scratch/company-retry" || exit 1
CANCHO="$C" sh tests/conformance/company_retry.sh "$scratch/company-retry" > "$scratch/company-retry.out" || fail=1
cat "$scratch/company-retry.out"
if grep -q '^FAIL ' "$scratch/company-retry.out"; then fail=1; fi

echo "== spike P1 (the pilot: a cancho program resolves a name over UDP with a deadline; spike/p1_check.sh)"
mkdir "$scratch/p1" || exit 1
CANCHO="$C" sh spike/p1_check.sh "$scratch/p1" > "$scratch/p1.out" || fail=1
cat "$scratch/p1.out"
if grep -q '^FAIL ' "$scratch/p1.out"; then fail=1; fi

echo "== spike R-0 (the reviewer's authority comparison on this repository's real reports; spike/r0_check.sh)"
mkdir "$scratch/r0" || exit 1
CANCHO="$C" sh spike/r0_check.sh "$scratch/r0" > "$scratch/r0.out" || fail=1
cat "$scratch/r0.out"
if grep -q '^FAIL ' "$scratch/r0.out"; then fail=1; fi

echo "== spike R-2 (the authority worker with the real compiler on real commits of a clone; spike/r2_check.sh)"
mkdir "$scratch/r2" || exit 1
CANCHO="$C" sh spike/r2_check.sh "$scratch/r2" > "$scratch/r2.out" || fail=1
cat "$scratch/r2.out"
if grep -q '^FAIL ' "$scratch/r2.out"; then fail=1; fi

echo "== audit world (the pilot audit's test world: a scripted hostile HTTP server and a stub resolver seen from outside by curl and the P1 client; pilot/audit/world_check.sh)"
mkdir "$scratch/audit-world" || exit 1
CANCHO="$C" sh pilot/audit/world_check.sh "$scratch/audit-world" > "$scratch/audit-world.out" || fail=1
cat "$scratch/audit-world.out"
if grep -q '^FAIL ' "$scratch/audit-world.out"; then fail=1; fi

echo "== audit TLS world (the vendored cancho TLS server on the audit's fixtures, seen from outside by openssl and curl; pilot/audit/tls_check.sh)"
mkdir "$scratch/audit-tls" || exit 1
CANCHO="$C" sh pilot/audit/tls_check.sh "$scratch/audit-tls" > "$scratch/audit-tls.out" || fail=1
cat "$scratch/audit-tls.out"
if grep -q '^FAIL ' "$scratch/audit-tls.out"; then fail=1; fi

echo "== audit driver and stand-in candidates (the driver says pass when it should and fail when it should; pilot/audit/self_check_standins.sh)"
mkdir "$scratch/audit-standins" || exit 1
CANCHO="$C" sh pilot/audit/self_check_standins.sh "$scratch/audit-standins" > "$scratch/audit-standins.out" || fail=1
cat "$scratch/audit-standins.out"
if grep -q '^FAIL ' "$scratch/audit-standins.out"; then fail=1; fi

echo "== reference checker, the fetcher (resolve, judge, connect to the address, redirects, caps, the TLS probe; against the audit's world; pilot/audit/reference/fetch_check.sh)"
mkdir "$scratch/reference-fetch" || exit 1
CANCHO="$C" sh pilot/audit/reference/fetch_check.sh "$scratch/reference-fetch" > "$scratch/reference-fetch.out" || fail=1
cat "$scratch/reference-fetch.out"
if grep -q '^FAIL ' "$scratch/reference-fetch.out"; then fail=1; fi

echo "== audit self-check (the reference checker is built and run through every case of the audit; it must score N/N; pilot/audit/self_check.sh)"
mkdir "$scratch/audit-self" || exit 1
CANCHO="$C" sh pilot/audit/self_check.sh "$scratch/audit-self" > "$scratch/audit-self.out" || fail=1
cat "$scratch/audit-self.out"
if grep -q '^FAIL ' "$scratch/audit-self.out"; then fail=1; fi

echo "== audit mutants (a sample of the reference's one-fault variants, each of which the audit must fail; the whole set is pilot/audit/self_check_mutants.sh)"
mkdir "$scratch/audit-mutants" || exit 1
MUTANTS="m06 m13 m24 m33 m41 m47" CANCHO="$C" sh pilot/audit/self_check_mutants.sh "$scratch/audit-mutants" > "$scratch/audit-mutants.out" || fail=1
cat "$scratch/audit-mutants.out"
if grep -q '^FAIL \|^HOLE ' "$scratch/audit-mutants.out"; then fail=1; fi

echo "== audit mutants harness (a crashed audit is not a catch; a relative scratch directory; tests/conformance/audit_mutants_harness.sh)"
mkdir "$scratch/audit-mutants-harness" || exit 1
CANCHO="$C" sh tests/conformance/audit_mutants_harness.sh "$scratch/audit-mutants-harness" > "$scratch/audit-mutants-harness.out" || fail=1
cat "$scratch/audit-mutants-harness.out"
if grep -q '^FAIL ' "$scratch/audit-mutants-harness.out"; then fail=1; fi

echo "== forge company change add (the operator's change requests and the admit: gate; tests/conformance/company_change_add.sh)"
mkdir "$scratch/company-change-add" || exit 1
CANCHO="$C" sh tests/conformance/company_change_add.sh "$scratch/company-change-add" > "$scratch/company-change-add.out" || fail=1
cat "$scratch/company-change-add.out"
if grep -q '^FAIL ' "$scratch/company-change-add.out"; then fail=1; fi

echo "== forge company intake (issues from a file as change requests; tests/conformance/company_intake.sh)"
mkdir "$scratch/company-intake" || exit 1
CANCHO="$C" sh tests/conformance/company_intake.sh "$scratch/company-intake" > "$scratch/company-intake.out" || fail=1
cat "$scratch/company-intake.out"
if grep -q '^FAIL ' "$scratch/company-intake.out"; then fail=1; fi

echo "== forge company tick (one pass: intake of each sensed file, the shadow outcomes, run, notify; tests/conformance/company_tick.sh)"
mkdir "$scratch/company-tick" || exit 1
CANCHO="$C" sh tests/conformance/company_tick.sh "$scratch/company-tick" > "$scratch/company-tick.out" || fail=1
cat "$scratch/company-tick.out"
if grep -q '^FAIL ' "$scratch/company-tick.out"; then fail=1; fi

echo "== derived steps (status and decide over the steps a flow derives for an admitted change; tests/conformance/company_derive.sh)"
mkdir "$scratch/company-derive" || exit 1
CANCHO="$C" sh tests/conformance/company_derive.sh "$scratch/company-derive" > "$scratch/company-derive.out" || fail=1
cat "$scratch/company-derive.out"
if grep -q '^FAIL ' "$scratch/company-derive.out"; then fail=1; fi

echo "== conformance (kill at every crash point)"
# crash_points starts crash_writer as a child and kills it at each step of
# append, sync, snapshot and rename. `narrow` takes only a literal (cancho
# #534, gap G1), so the child is built into the literal directory the parent
# is narrowed to. Both are checked, built and run here.
crash_bin=/tmp/forge-crash-bin
mkdir -p "$crash_bin" || exit 1
for prog in crash_writer crash_points; do
  $C check tests/conformance/$prog.cho tests/conformance/support.cho $libs --std || fail=1
done
mkdir "$scratch/crash_points" || exit 1
if $C build tests/conformance/crash_writer.cho tests/conformance/support.cho $libs --std -o "$crash_bin/crash_writer" \
  && $C build tests/conformance/crash_points.cho tests/conformance/support.cho $libs --std -o "$scratch/crash_points.bin"; then
  "$scratch/crash_points.bin" "$scratch/crash_points" > "$scratch/crash_points.out" || fail=1
  cat "$scratch/crash_points.out"
  if grep -q '^FAIL ' "$scratch/crash_points.out"; then fail=1; fi
else
  echo "conformance: crash_points did not build"
  fail=1
fi

echo "== forge CLI (status, history) against a workspace the crash writer made"
# The workspace is the finished session of crash_writer (4 records, a snapshot
# at 4). `cp` only names its files the way the CLI expects; the oracle is
# `cmp` against the text below and the exit codes.
if $C build src/*.cho --std -o "$scratch/forge"; then
  ws="$scratch/ws"; mkdir "$ws" || exit 1
  "$crash_bin/crash_writer" "$scratch/session" 999 > /dev/null || fail=1
  cp "$scratch/session.journal.jsonl" "$ws/journal.jsonl"
  cp "$scratch/session.snapshot.json" "$ws/snapshot.json"
  cat > "$scratch/want_status" <<'EOT'
records: 4
bytes: 272
torn tail bytes: 0
tasks: 2
  approved: 2
snapshot: used, covers 4 records
EOT
  cat > "$scratch/want_history" <<'EOT'
#1 kind=task.proposed task=t-1 actor=human
#2 kind=task.proposed task=t-2 actor=human
#3 kind=task.approved task=t-1 actor=human
#4 kind=task.approved task=t-2 actor=human
EOT
  cat > "$scratch/want_t2" <<'EOT'
#2 kind=task.proposed task=t-2 actor=human
#4 kind=task.approved task=t-2 actor=human
EOT
  cli_ok() { # name, want file, exit code wanted, command...
    name=$1; want=$2; code=$3; shift 3
    "$@" > "$scratch/got" 2> "$scratch/got_err"; rc=$?
    if [ "$rc" -eq "$code" ] && { [ -z "$want" ] || cmp -s "$scratch/got" "$want"; }; then
      echo "ok   cli: $name"
    else
      echo "FAIL cli: $name (exit $rc, wanted $code)"; fail=1
    fi
  }
  cli_ok "status" "$scratch/want_status" 0 "$scratch/forge" status "$ws"
  cli_ok "history" "$scratch/want_history" 0 "$scratch/forge" history "$ws"
  cli_ok "history of one task" "$scratch/want_t2" 0 "$scratch/forge" history "$ws" t-2
  cli_ok "no verb is usage, exit 2" "" 2 "$scratch/forge"
  cli_ok "unknown verb is usage, exit 2" "" 2 "$scratch/forge" frobnicate "$ws"
  cli_ok "a relative directory is path-invalid, exit 2" "" 2 "$scratch/forge" status ws
  cli_ok "a .. directory is path-invalid, exit 2" "" 2 "$scratch/forge" status "$ws/../ws"
  cli_ok "no journal there, exit 3" "" 3 "$scratch/forge" status "$scratch/nowhere"
  printf 'garbage\n{"v":1,"seq":6,"ki' >> "$ws/journal.jsonl"
  before=$(cksum < "$ws/journal.jsonl")
  cli_ok "a corrupt journal is refused, exit 1" "" 1 "$scratch/forge" status "$ws"
  grep -q 'journal: refused (journal-corrupt) at line 5' "$scratch/got" && echo "ok   cli: and it names the rule and the line" || { echo "FAIL cli: no rule line"; fail=1; }
  [ "$(cksum < "$ws/journal.jsonl")" = "$before" ] && echo "ok   cli: looking changed no byte of the journal" || { echo "FAIL cli: the journal changed"; fail=1; }
  cli_ok "history of a corrupt journal shows the valid records, exit 1" "" 1 "$scratch/forge" history "$ws"
  [ "$(grep -c '^#' "$scratch/got")" -eq 4 ] && echo "ok   cli: four valid records shown before the refusal" || { echo "FAIL cli: wrong history before the refusal"; fail=1; }
else
  echo "forge: did not build"
  fail=1
fi

echo "== authority report (docs/authority.txt is the review artefact)"
# `cancho authority` for the forge binary, up to the list of provably pure
# functions. A change that widens it must change docs/authority.txt, and the
# commit message says so (CLAUDE.md).
$C authority src/*.cho --std | sed -n '/^performs/,/^provably/p' | sed '$d' > "$scratch/authority.txt"
if cmp -s "$scratch/authority.txt" docs/authority.txt; then
  echo "ok   authority: the forge binary's report is the checked-in one"
else
  echo "FAIL authority: differs from docs/authority.txt"; diff docs/authority.txt "$scratch/authority.txt"; fail=1
fi

echo "== docs: every rule tag the company code can print is in docs/company.md and docs/architecture.md"
# An oracle from outside the program: the tags are the kebab-case string literals of the company files and the tool task (listed; workers/*.cho are left out: their literals include non-tag names).
company_tags=$( { grep -ho '"[a-z][a-z]*\(-[a-z][a-z]*\)\+"' src/company_budget.cho src/company_change.cho src/company_change_cmd.cho src/company_intake_cmd.cho src/company_issue.cho src/company_waiting.cho src/company_waiting_cmd.cho src/company_notify.cho src/notify_plan.cho src/company_check.cho src/company_cmd.cho src/company_derive.cho src/company_files.cho src/company_graph.cho src/company_manifest.cho src/company_needs.cho src/company_provision.cho src/company_run.cho src/company_runner.cho src/company_run_io.cho src/company_repo_steps.cho src/company_review_step.cho src/review_step.cho src/company_request_step.cho src/company_proof_step.cho src/company_prove_step.cho src/proof_step.cho src/proof_vote.cho src/operator_proof.cho src/request_step.cho src/request_reply.cho src/request_build.cho src/operator_request.cho src/company_retry_step.cho src/retry_step.cho src/company_check_run.cho src/company_state.cho src/company_step.cho src/company_time.cho src/company_publish.cho src/publish_plan.cho src/step_run.cho src/tool_call.cho src/tool_task.cho src/repo_row.cho src/patch_check.cho src/repo_task.cho src/repo_call.cho src/company_authority.cho src/company_review.cho src/company_autopub.cho src/company_pr.cho src/company_pr_step.cho src/pr_plan.cho src/company_tick.cho src/tick_plan.cho src/company_shadow.cho src/shadow_plan.cho src/merge_policy.cho src/company_owners.cho src/company_owners_io.cho | tr -d '"'; echo "journal-corrupt event-malformed workspace-locked path-invalid" | tr ' ' '\n'; } | sort -u)
for t in $company_tags; do
  for d in docs/company.md docs/architecture.md; do
    if grep -qF "\`$t\`" "$d"; then :; else echo "FAIL docs: tag $t is not in $d"; fail=1; fi
  done
done
echo "ok   docs: $(echo "$company_tags" | wc -l) company tags checked"
feature_tags=$(grep -ho '"[a-z][a-z]*\(-[a-z][a-z]*\)\+"' src/feature_cut.cho | tr -d '"' | sort -u)
for t in $feature_tags; do
  if grep -qF "\`$t\`" docs/architecture.md; then :; else echo "FAIL docs: tag $t is not in docs/architecture.md"; fail=1; fi
done
echo "ok   docs: $(echo "$feature_tags" | wc -l) feature tags checked"

echo "== file budget (2000 lines)"
for f in $(find src tests spike workers -name '*.cho'); do
  n=$(wc -l < "$f")
  if [ "$n" -gt 2000 ]; then
    echo "$f: $n lines, over the 2000-line budget"
    fail=1
  fi
done

if [ "$fail" -eq 0 ]; then echo "gate: PASS"; else echo "gate: FAIL"; fi
exit "$fail"
