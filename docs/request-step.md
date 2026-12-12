# The request step: the writer, built into Forge

> **Status: built, M1 passes; M2 failed (2026-12-11), section 8's fixes built, and M2 run again PASSES ($2.11); M3 PASSES (2026-12-12, 15 of 19 done, none wrong, $4.28).** Slices
> 1 to 4 are built (section 6); M1 passes: the prompt Forge writes equals `run.sh DRY=1`'s on all 19 trial issues (section 7). The design's first draft had one worker copy the repository and call
> the model; it was split (section 5) so that no worker both starts programs and reaches the network. The writer's prompt and rules are `request-writer.md`'s, measured by R-19 there
> (section 49: 8 of 12 done, none wrong, no size refusal). This document says how that writer becomes a step of a company, what is
> measured before it is called done (section 7, fixed before any run), and the order of the slices. Tags: **[m]** measured (a file or a
> run, named), **[r]** read (a document or the code, named), **[d]** designed. A claim found false is corrected here, in place.

## 1. Why now

The backlog trial (`backlog-trial.md` section 8) ended 9 of 19. One of the ten not done was the request: issue #95 named no function
between backticks, so the builder read every word of it as a name, selected 603,221 bytes against its 400,000 and refused on every run
(`bundle-too-large`), at no cost and for good **[m]** (`cancho-company/product-tools/steps/chg-0023.fix/ev/build.log`). Intake files an
issue's text as it is (`company_intake_cmd.one_issue`, `company_issue.body_of`) **[r]**, so every issue reaches the builder as the reporter
wrote it. The writer was measured outside Forge, by `spike/r6/run.sh` and `spike/r6/ask.cho`, and never built in
(`request-writer.md` section 49, open item 3) **[r]**.

## 2. Where it runs: a step before `fix`, not intake *(designed)*

`request-writer.md` section 8 put the writer at intake: it would file the writer's request as the change. That is not what is built here,
for two reasons read from the code **[r]**:

* **Intake has no authority to start a program.** `intake_cmd`'s row is `args, heap, fs_read, fs_write, file_read, file_write,
  io_write`: no `exec`, no clock. A model call is a worker (the network stays out of Forge, `review-step.md` section 5), so the writer at
  intake would widen intake's authority. `company run` already starts workers.
* **A step is held by the budget and counted to its change.** A `writer`-role step is a model step: the lifetime and rolling budgets
  hold it (`company_run.uses_model`), and its spend goes to the change's cap (`company_state.ledger_step`). A call at intake would need
  its own budget path.

So the flow of a repository's `bug` becomes:

```json
[ {"id": "request", "role": "writer",   "task_type": "repo.request"},
  {"id": "fix",     "role": "builder",  "task_type": "repo.change", "needs": ["request"]},
  {"id": "review",  ...}, {"id": "publish", ...}, {"id": "pr", ...} ]
```

A flow without a `request` step runs as today: the step is the manifest's choice, per kind, and nothing changes for a company that does not
name it.

## 3. The step *(designed)*

* Task type `repo.request`, role `writer` only (otherwise `task-type-unsupported`). Derived per change like `fix`: its input is the
  change's framed text (`company_derive.framed`), the same bytes `fix` gets today. It names no `check`.
* Preflight (exit 1, nothing written): the operator file has a `request` grant (section 4), else `request-not-granted`; its model is
  priced, else `price-table-missing`; a `repo.change` step of the same flow `needs` it, else `request-step-invalid`.
* **What it produces.** `steps/<id>/ev/request.txt`: the request, after the unquote rule of `spike/r6/run.sh` (a span between single
  backticks that has a space, a parenthesis or a semicolon, outside a fenced block, loses its backticks), with its `title` and `kind`;
  and `reply.txt`, the model's text verbatim. Hashed and journaled as any artifact (`company.step.accepted`).
* **How `fix` reads it.** `change_run` (`company_runner.cho`) writes `change.txt` from the step's input. When the `repo.change` step
  needs a `repo.request` step, `change.txt` is instead the same frame (`company_derive.cho`, "The text below is a change request...")
  with the writer's title and `request.txt`, then the operator's test environment as today. The issue's own text is kept in the
  `request` step's `issue.txt`, not shown to the builder. This is the one place the existing path changes; `company_retry_step` already
  rewrites `change.txt` the same way.
* **The answer, parsed by Forge** (pure, `src/request_reply.cho`): exactly `REQUEST` then `title:` (1 to 80 bytes, plain; **200 since
  section 8**, intake's bound, with 80 asked) and `kind:`
  (`bug`, `feature`, `refactor`), a line `---`, and a body of 1 to 16,384 bytes; or `DECLINE <reason>` with one of the five reasons of
  `request-writer.md` section 2, then a paragraph. Anything else is `request-unparsed`.
* **Endings.**
  * `REQUEST`: accepted. **Since section 8:** accepted once the build tool's selection check fits it; asked once more, narrower, if
    the check refuses it as too large, and held `request-unfit` if it refuses the second; held `request-check-failed` if the check fails.
  * `DECLINE`: the step is **held** (`check-unavailable`, exit 14, reason `request-declined:<reason>`), and the paragraph is shown by
    `waiting`. A person decides `abandon:<change>` or `retry:<step>`. It is never retried by `run`.
  * A reply cut at `max_tokens`: one more call at twice the bound, in the same run (`request-writer.md` section 50); both calls'
    usage is recorded. Cut twice: held, `request-cut`.
  * The model not reached, or an unparsed reply: held, `request-unavailable` or `request-unparsed`, as the review's are.
* **Spend.** Each call's `usage.jsonl` is priced and recorded whatever the ending (`company_run_io.record_spend`), so it counts to the
  change's cap.

## 4. The grant: the operator's `request` *(designed)*

```json
"request": {"worker": "repo_request", "provider": "anthropic", "model": "claude-haiku-5-5", "key_file": "/abs/path/key",
            "host": "api.anthropic.com", "max_tokens": 16000, "sheets": "/abs/path/writer"}
```

Form-checked as `review` is (`operator-invalid` with a `reason:`): `max_tokens` 1 to 32,000 (the second call doubles it, so at most
64,000); `sheets` an absolute directory. No other key. The key is a path, read only by the worker.

## 5. What the writer is shown *(built; the prompt of `spike/r6/run.sh`, in cancho)*

Three calls, each with the authority it needs **[m]** (`docs/authority-repo-request.txt`, equal to the review worker's: the network, no
programs):

* the change worker (`workers/repo_change.cho`) with kind `copy`: it checks the checkout's state and pins as for a build, writes the
  tracked files to `<ev>/base`, and builds nothing (no tool is started; no network);
* Forge assembles `prompt.txt` from `<ev>/base` and the sheets (`src/request_build.cho`, reading every file beneath the copy with no link
  followed);
* the request worker (`workers/repo_request.cho`) sends `prompt.txt` verbatim, starts no program, and asks once more at twice
  `max_tokens` when the reply is cut.

Two endings this adds to section 3's: `request-copy-failed` (the copy was not made) and `request-sheets-unreadable` (a sheet could not be
read); both are holds and neither starts the request worker.

In this order, with `run.sh`'s bounds:

1. From `sheets` (in this repository: `writer/`): `instruction.txt`, `rules.txt`, `compiler.txt`, then `std/<module>.txt` for each
   standard module the repository's cancho files import, then `builtins.txt` (today's `spike/r6/` files; the `std/` sheets are the public
   signatures of the standard library at the pinned compiler, written by `scripts/writer_std_sheets.sh` from `.cancho-rev`, which
   `--check` compares). The line `@ALLOWED_PATHS@` in `rules.txt` is replaced by one Forge writes from the repository's row
   (`publish_allow`, then `publish_deny` as `(never ...)`), so one sheet serves every repository. (Corrected 2026-12-11: the draft named
   one `std.txt`; `run.sh` shows only the imported modules, so the sheets are per module.)
2. The outline of the script-test helpers the repository's tests import (`def`, `class`, `self.x =` lines), and the operator's test
   environment (`script_tests.env`), as `run.sh` does.
3. The issue: the step's input, framed as data.
4. The repository's tracked paths, at the change's base.
5. The files the issue names: a path it writes out, then source files whose stem (4 or more characters) it names as a word, then tests,
   then the rest; a named source file always whole, others whole while 60,000 bytes last, the declarations of the rest.
6. The source files those import, one step, most used first, whole while 150,000 bytes last, then declarations.

Pure parts (`src/request_prompt.cho`): which paths are named, the order, the bounds, the declaration lines, the imports. Read by Forge
from the copy (above), not from the checkout `fix` prepares: that one is made inside the change worker and Forge never sees it **[r]**.

**The prompt's SHA-256** goes in `report.json` **[m]** (`scripts/check_repo_request.sh`), and `prompt.txt` is kept in the step's
directory, so a change of a sheet is a visible change of what was sent. (The draft also put each sheet's SHA-256 there; not built.)

**Not built in this slice**, each a decision of its own: the selection check and the one rewrite of `run.sh` (the builder refused the
request, so the writer is asked again with the refusal; section 49 had no size refusal after cancho-code PR 141, so it is left out until
one is seen); a person's choice after a decline (`spike/r6/choices/`); the 2,000-line guard (`request-writer.md` section 49, item 1).

## 6. Slices

1. **Pure:** `request_prompt` and `request_reply`, with unit tests: every refusal of the reply, the unquote rule, the named-file order
   and bounds against `run.sh`'s output on the 19 trial issues (`run.sh DRY=1` writes the prompt, so it is the oracle).
2. **Manifest and grant:** `TaskType::RepoRequest`, the role rule, `operator_request.cho`, the preflight. `company_manifest.cho` was at
   1,969 of 2,000 lines: three exhaustive predicates became name comparisons, which left room (1,916 after the slice).
3. **Worker:** `workers/repo_request.cho` (the spike's `ask.cho`, which already sends `prompt.txt` verbatim), its authority file
   `docs/authority-repo-request.txt` compared by the gate, `scripts/check_repo_request.sh` offline as `check_repo_review.sh` is.
4. **Runner:** the step, the cut retry, the holds, `fix` reading `request.txt`, with a stand-in worker
   (`tests/conformance/company_request.sh`) reaching every tag: `request-not-granted`, `request-step-invalid`, `request-declined`,
   `request-cut`, `request-unavailable`, `request-unparsed`; and checking that the key is in no output and no directory.
5. **Measured** (section 7), then the live company's flows gain the step, on the owner's word.

## 7. The pass rule *(fixed before any run)*

**M1: PASSED** (2026-12-11) **[m]**: for each of the 19 trial issues at `86552ca`, `spike/r0_request_prompt.cho` (which calls
`request_build.prompt`) wrote a prompt equal byte for byte to `run.sh DRY=1`'s, the allowed-paths line put in Forge's words; 19 of 19,
246,364 to 819,160 bytes. The gate part is section 6's slice 4, run with the PR. The issue's text was read from `run.sh`'s `issue.txt`
there; the runner reads it back from the change's framed input (`request_step.issue_of`, unit-tested), so the title is the change's,
which can differ from the issue's current title.

**M1, no model.** The gate passes with every case of slice 4, and the prompt Forge writes for each of the 19 trial issues at the
trial's base (`86552ca`) is the prompt `run.sh DRY=1` writes, byte for byte, but for the allowed-paths line.

**M2, the writer alone** (a scratch copy of the company, the 19 trial issues, at `86552ca`, the step only, then the builder's
`--select-only` check on each request; cap $2.50, corrected before the run: see below):
(Cap corrected 2026-12-11, before any M2 call, on the owner's word: the draft's $1.50 came from R-19's costs, which `run.sh` priced at
a flat $0.10 per million input tokens. Forge prices a prompt over 100,000 tokens at $0.50 (`prices.json`, `over_limit_prices`), and all 19
prompts are over it: 8,779,258 bytes, about 3.7 million tokens at the 2.4 bytes per token measured on 180 earlier writer calls, so about
$1.70 to $2.30. The rule's three conditions are unchanged.)
1. at least 17 of 19 answer `REQUEST`, and #95 is one of them;
2. every `REQUEST`'s selection fits the 400,000 bytes, #95's included;
3. no reply unparsed and none cut twice.

**M3, writer and builder** (the same scratch company, every step through `pr` except the push, each fix's hidden proof applied as in the
trial; cap $8): at least 10 of 19 done (the trial had 9), and none wrong (a proof that fails on an accepted fix). M3 is on issues the trial
has already seen, so passing it says the step does not make things worse there; whether the company is worth running is the next trial's
question, on a new set.

**M2: FAILED** (2026-12-11, $2.124269 by Forge's own journals, under the $2.50 cap) **[m]** (`spike/m2/`: `run.sh` one scratch
company per issue, the change step behind an unapproved gate so no builder ran; `results.tsv`; `sel.tsv`; the replies that did not pass in
`out/`). All three conditions fail:
1. **16 of 19** answered `REQUEST` (17 needed); #95 is one of them. #102 was declined `unclear`. #104 and #111 were `request-unparsed`.
2. **15 of 16** selections fit 400,000 bytes; #95's is 355,501. #109's request was refused by the builder, `bundle-too-large`.
3. **Two unparsed** (none cut, none asked twice). Both are `REQUEST` replies whose title is over the parser's 80 bytes: 82 bytes (#104)
   and 84 bytes (#111). The writer's instruction asks for at most 80 characters, and this document's section 3 fixed the parser at 80, but
   `run.sh`, which R-19 measured, never held a title to it (it cut at 120), so R-19 could not have seen this ending.

What this says, without bending the rule: in this run the step is the instrument R-19 was, apart from the title bound. On the prompt, #93's
was compared with M1's and differs by one line, the blank line `gh` put after the issue's body, which intake does not keep. Every call was
one call; no reply was cut. M3 is not run: its cost was justified by a writer that passed M2.

The pass is reported with every number, and a failure names the issue and where it stopped (writer, selection, builder, proof).

## 8. After M2: the selection check, the narrower try, one title bound, replay before paying *(built 2026-12-11; replayed at no cost)*

M2 failed on two things R-19's harness had and the step did not **[m]** (section 7):

* **The selection check and the narrower try were left out.** `request-writer.md` section 14 (R-8) asked the build tool, after each
  `REQUEST`, whether the request's selection fits (`cancho-build --select-only yes`, no model), and gave a refused request back to the
  writer once with the refusal. R-19 measured the writer *with* that loop; the step as built (section 3) accepted any `REQUEST`. #109 is
  what that costs: a request the builder refuses before any build.
* **The title had two bounds.** The instruction asked for "at most 80 characters" and the parser refused past 80 bytes; `run.sh` cut at
  120 and never refused. A model that overshoots by a few bytes (#104: 82, #111: 84) lost a whole paid answer.

**Built** **[m]** (unit tests, `tests/conformance/company_request.sh`: 37 cases, 11 of them new):

1. **The check, in the step.** After a `REQUEST`, the step writes `<ev>/change.txt` exactly as the `repo.change` step that needs it will
   be given it (the derived frame with the request's title and body, then the operator's test environment), and runs the change worker
   with kind `select-<kind>` (the needing step's change kind; `repo_task.is_select`): one copy, the build tool with `--select-only yes`,
   no model, no patch. It succeeds `selected` or `unfit` (`[CHANGE_ERROR] bundle-too-large`); any other refusal is the build's code.
   Fits: accepted. Refused: the first try is kept (`prompt.1.txt`, `reply.1.txt`, `select.1.log`), `prompt.txt` becomes the first prompt,
   the first answer, the refusal's `[CHANGE_ERROR]` lines and the operator's sheet `narrower.txt` (R-8's wording), and the writer is
   asked once more; its spend is recorded on its own and `usage.jsonl` then holds both calls. Refused again: **`request-unfit`**. The
   check failing: **`request-check-failed`**. A missing `narrower.txt` is `request-sheets-unreadable`, after the first call.
2. **One title bound, written once.** Forge accepts what intake accepts (`request_reply.max_title` is `company_change.max_title`, 200
   bytes) and asks for 80 (`request_reply.asked_title`), which `request_build` writes into the instruction sheet in place of
   `@TITLE_BYTES@`; an instruction sheet without the placeholder is not read (`request-sheets-unreadable`). A unit test holds the asked
   bound below the accepted one and the accepted one equal to intake's.
3. **Replay before paying** (`spike/m2/replay.sh`, `replay_writer.sh`, `replies/`): the step as built, the real change worker and the
   operator's real build tool, on the 19 issues, with M2's replies answered by a stand-in that calls no model. A second call has no
   recorded reply and is held `request-unavailable`, so the replay names what a paid run would ask again. **A paid run of this step is
   started only after its replay passes.**

**The replay** (`spike/m2/replay.tsv`, $0) **[m]**: **17 of 19 accepted**, #95 one of them; #109 goes to the narrower try (refused
`bundle-too-large`, as in M2); #102 is declined `unclear`. Every selection size equals M2's (`sel.tsv`), so the check in the step is the
check M2 ran. #104 and #111 are now requests (154,985 and 388,982 bytes). This does **not** pass M2: a re-run calls the model again and
gets new replies, and #109's narrower try is unmeasured. It says the two failures that were the step's are gone.

**Found, not fixed:** #102's decline is right about its prompt: the change belongs in `tools/run/run.cho`, which the issue never names
(it names the command `run`), so the prompt showed only that tool's generated files. Which files a tool's issue shows is section 5's
named-file rule; widening it is its own change, measured on its own.

**M2 again** *(approved by the owner 2026-12-11; harness committed before any call)*: `spike/m2/run2.sh`, section 7's rule unchanged, the
step as built here with the real writer and the operator's real build tool for the check, cap **$2.50 for the whole run, pilot
included** (before each issue: the spend so far plus two calls of that issue, its prompt as M1 measured it at 2.0 bytes per token and
`max_tokens` of output, all at the over-limit price, must stay under it). A `REQUEST` the check refuses twice
(`request-unfit`) counts as a `REQUEST` whose selection does not fit. The pilot runs first: #109, #95 and the three largest prompts
(#108, #110, #111); the other 14 follow only if the pilot shows no fault of the step (an ending the step should not produce, or a spend
it did not record).

**M2 again: PASSED** (2026-12-11, **$2.109370** by Forge's journals, cap $2.50; pilot $0.731961) **[m]** (`spike/m2/results2.tsv`):
1. **18 of 19** answered `REQUEST` (17 needed), #95 one of them. #102 was declined `unclear` again, for the reason section 8 names
   (`spike/m2/out2/102/reply.txt`).
2. **Every one of the 18 selections fits** 400,000 bytes, checked by the step itself before it accepted; the largest 398,353 (#101), #95's
   397,095. #109, `bundle-too-large` in M2, fits at 395,909 with a new reply.
3. **None unparsed, none cut**: 19 calls, one per issue. One title is 86 bytes (#111), past the 80 asked; under M2's parser it would have been
   unparsed again.

What it does not measure: **the narrower try was never taken** (no request was refused), so section 8's second call is measured only by
the stand-in (`tests/conformance/company_request.sh`). No builder ran; whether these requests build is M3's question.

## 9. M3: the harness, fixed before any call *(approved by the owner 2026-12-11)*

Section 7's rule is unchanged: **at least 10 of 19 done, none wrong, cap $8 for the whole run.** What "done" and "wrong" mean here, and
how the run is made, are fixed below before the first paid call. **[d]**

**What runs** (`spike/m3/run.sh`): one scratch company per issue, made from the live `cancho-tools` manifest
(`cancho-company/product-tools/company.json`: its budget, per change 50 cents, and its `bug` flow) with two changes: the `request` step
before `fix` (`fix` needs it), and no `pr` step. Each company has its own clone of the tools checkout with the trial's base `86552ca` as
`main` and a remote that does not exist, so nothing can be pushed. The operator file is the live one with the scratch paths, the
`request` grant of section 4, and M2 again's test environment (`spike/r6/env/tools.md`). Each company is driven by `forge company tick`
(intake of the issue as filed, unedited, then run) until its change is published, abandoned, or held for a person. A `cap:` item is
decided by `cap-waiting.md` section 3's rule, as the trial's operator did; nothing else is decided, so a declined request stays declined.
The builder is the live agent, cancho-code `992d600`, the trial's; the review is the live one, advisory.

**The writer's replies are M2 again's** (`spike/m3/replies/`, paid there, $2.109370), given by the replay writer. The request each builder
gets is the one section 8 measured, and the $8 goes to the builder and the review. A request the selection check refuses would go to
the narrower try, which has no recorded reply and is held; M2 again had none.

**Done and wrong.** The trial's done is a merged PR, merged on green CI, and its wrong is a merged change whose proof fails
(`backlog-trial.md` section 4). Without a PR, M3 reads them so (`spike/m3/judge.sh`):

* **done**: `publish` accepted (the patch committed to `forge/*`), cancho-tools' CI (`ci.yml` at the base: every step that passes on the
  base on this Mac) passes on that commit, and the issue's hidden proof passes on it;
* **wrong**: published, CI passes, and the proof fails (it would have been merged);
* a published change whose CI fails is neither (as the trial's PRs 121 and 126), and every other ending is not done.

On this Mac the base passes every CI step but the conformance suite, where 10 of its 320 tests fail on the base itself (memory caps
and instruction counts that need Linux, one `find` difference; `spike/m3/base-conformance-fails.txt`) **[m]**. A conformance failure
counts only for a test outside that list. The table-scan mutant job fails on the base here too (its cost gate needs callgrind), so it is run
without that gate: on the base 80 of 81 mutants are then killed and the one that survives is the one only the cost gate kills (`cli
index_of`); a change fails it if any other mutant survives or a mutant's site is gone (the trial's #98). **[m]**

**Spend and cap.** Forge's journals. An issue starts only if the run's spend plus $1.30 (the trial's dearest change, #109, $1.28) stays
under $8; inside an issue the harness stops at $1.30 for it or $8 for the run, whatever Forge's cap does.

**Order.** Pilot first: #94 (the trial's cheapest merged fix, $0.09, so review and publish are reached early), #95, #109, #104. The other
15 follow only if the pilot shows no fault of the step or the harness (an ending neither should produce, or a spend Forge did not
record). The pilot counts toward the 19.

**The replay** (`MODE=replay`, `spike/m3/replay.tsv`, $0) **[m]**: the 19 companies, one tick each, the builder's agent a stand-in that
changes nothing. 18 requests accepted, each the title M2 again measured, and `fix` admitted on each with the writer's request as its
`change.txt`; #102 held `request-declined:unclear` (exit 14), as in M2 again. On #94, 30 ticks: every start of `fix` ended `change-stuck`
and was admitted again by the next tick, as the trial's were. The replay does not reach `review` or `publish` (no start makes a patch);
the pilot's first issue, #94, is the trial's cheapest merged fix, so they are reached first.

**Pilot, first issue (#94): a fault of the harness** (2026-12-11, $0.088061) **[m]**: the builder made a patch, and `fix` was held
`check-unavailable` because the harness had not copied the flows' checks (`audit_bug.sh` and its two siblings, beside the live
manifest) into the scratch company. Forge's hold was right. The replay could not show it: its agent never made a patch. Fixed in
`run.sh`; #94 is run again from the start, and its first $0.088061 counts toward the $8.

**Pilot, #94 again: a second fault of the harness** ($0.078911) **[m]**: the patch was right (the hint, and a script test), and `fix`
was held `check-failed`, 3 of 4: the check runs a script test through `../script-test.sh`, beside the company directory, which the
scratch layout did not have. Run by hand on the same patch with that file in place, the check gives 4 of 4. Fixed in `run.sh`; #94
is run a third time, and both earlier tries count toward the $8 ($0.166972).

**Pilot, #94 a third time: accepted, reviewed, then a third fault of the harness** ($0.07971) **[m]**: `fix` accepted, the review
`concerns` (four points, advisory), and `publish` refused `publish-repo-not-allowed`: the harness had replaced the checkout's origin
by a dead path, and publish requires the allow-listed GitHub URL. Fixed: origin is the GitHub URL and its *push* URL a path that does
not exist. For #94 the remote was corrected and only `publish` was retried (`retry:chg-0001.publish`, no model called): published
`forge/cancho-tools-chg-0001.fix`. Spend so far $0.246682.

**Found, then fixed (2026-12-12):** the PR text `publish` writes (`steps/pr.md`) said "The request the builder was given" and showed the
issue; with a `request` step the builder was given the writer's request. Now, when the published change step needs a `repo.request`
step whose `request.txt` can be read, the PR text shows that request, says the request step wrote it, and names its file if it is cut
(`company_publish.writer_of`, `publish_plan.pr_parts_of`; `tests/publish_plan_test.cho`, `tests/conformance/company_request.sh`: "pr
text: ..."). A flow without the step shows `changes/<id>.txt` as before.

**#94 judged: done** **[m]** (`judge.sh`): every CI step passes on `0b349a2` (base-relative, as above), and the hidden proof passes
(2 of 2; on the base it fails, 2 of 2). The judge was first wrong here: the builder had named its own test file as the proof is named
(`test_seek_no_match_hint.py`), and `patch` then half-reversed the proof. Fixed before any result was taken: the judge writes the proof
under a name of its own (`test_m3_proof_<id>.py`) and refuses if that name exists. Checked on a known answer first: the trial's merged
#94 fix (PR 124) on the base passes every step and the proof.

**M3: PASSED** (2026-12-12, **$4.277030** by Forge's journals, cap $8, the pilot and the harness's three faulty tries of #94 included)
**[m]** (`spike/m3/results.tsv`, `judged.tsv`, `judge/`):

* **15 of 19 done** (10 needed; the trial had 9): published, every CI step passes, and the hidden proof passes. Every proof was also run
  on the base, where all 16 fail.
* **None wrong**: no published change with passing CI fails its proof.
* **#93: published, CI fails** (neither): its change alters what `peek` says in `introspect`, and `generated/mcp/tools.cho` is then
  stale (`mcp --check`, and two conformance tests that check it). `generated/**` is in the repository's `publish_deny`, so the builder
  could not have regenerated it; the operator's `derive` command regenerates the manifests and the package, not the MCP definitions.
* **Not published (3):** #102, declined `unclear` (section 8's named-file gap); #98 ($0.80) and #109 ($0.87), each stuck three starts
  with no patch and abandoned by the cap rule (selections 284,235 and 396,543 bytes).
* The review raised concerns on 14 of the 16 published patches and approved 2: concerns on 13 of the 15 done and on #93. With no wrong
  change in the set, this run cannot say whether the review tells right from wrong; it raised concerns on nearly every right one, as
  in the trial (`backlog-trial.md` section 8).

Against the trial, on the same 19 issues: 15 done against 9; the builder and review spent $4.28 against the trial's $6.94, and with the
writer's $2.11 (M2 again), $6.39 for 15, $0.43 per done against $0.77. #95, which never started in the trial, is done; #104 (abandoned
after 11 starts) and #101 (stuck) are done; #109, merged in the trial, is not.

What it does not measure, said: (1) CI was run on this Mac against the base, so the 10 conformance tests and the mutants' cost gate
that need Linux were not run on any change. (2) There was no owner: the trial's done was a merge, after a person read the PR; here it
is the checks and the proof. (3) The requests are M2 again's replies, one draw of the writer. (4) The issues are ones the trial has
already seen; whether the company is worth running is the next trial's question, on a new set (section 7). (5) The narrower try was
never taken.

**#93's stale MCP definitions, fixed on the operator's side (2026-12-12)** **[m]**: the operator's `derive` command for cancho-tools
(`cancho-company/derive-tools.sh`, not in this repository) also rewrites `generated/mcp/tools.cho` now, from the tools built in a copy
outside the work copy. On #93's published commit it rewrites that file and nothing else, after which `mcp --check` and the two
conformance tests that failed pass; on the base it changes nothing.
