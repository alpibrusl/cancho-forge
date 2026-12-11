# The request step: the writer, built into Forge

> **Status: built, M1 passes, M2 FAILS (2026-12-11); M3 not run.** Slices 1 to 4 are built (section 6); M1 passes: the prompt Forge
> writes equals `run.sh DRY=1`'s on all 19 trial issues (section 7). The design's first draft had one worker copy the repository and call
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
* **The answer, parsed by Forge** (pure, `src/request_reply.cho`): exactly `REQUEST` then `title:` (1 to 80 bytes, plain) and `kind:`
  (`bug`, `feature`, `refactor`), a line `---`, and a body of 1 to 16,384 bytes; or `DECLINE <reason>` with one of the five reasons of
  `request-writer.md` section 2, then a paragraph. Anything else is `request-unparsed`.
* **Endings.**
  * `REQUEST`: accepted.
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
