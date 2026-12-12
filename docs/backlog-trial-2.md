# Backlog trial 2: with the request writer live, is the cancho-tools company worth running?

*Designed 2026-12-12. The set, the measures and the pass rule are fixed here before the first issue is filed, and are not changed after.*

## 1. The question

The first backlog trial ([`backlog-trial.md`](backlog-trial.md)) failed: 9 of 19 done (47%), $0.77 per merged PR, none wrong. Its
issues stopped at the builder: four were stuck or over the cap, five opened PRs that failed their proof or CI. The request step
([`request-step.md`](request-step.md)) was built to answer that. A writer turns each issue into a request the builder can build, before
`fix`. M3 (section 9 of that document) replayed the same 19 issues through a harness: 15 of 19 done, none wrong, $0.43 per done
change. But it ran on issues the company had already seen, outside the live company, and scored a change on the Mac's checks rather than
a merged PR.

This trial asks the first trial's question again, unchanged, of the live company as it is now. It uses a new set of issues, and it runs
through the ticks and to the merge. Its results also feed the design of the roles that would find the company's work itself (a product
role and a QA role, not designed yet). Where the work stops, and what the issues that did well have in common, are recorded with that
use in mind.

## 2. Where the issues come from

As in the first trial (section 2 of `backlog-trial.md`), "an agent finds, the owner approves":

* **Finders.** Four agents (the assistant's model) each read the code and documents of cancho-tools at the live checkout's head
  (`ab7621d`), on their own copy, and look for small defects. Each one covers a group of tools:
  * a: `token` (added in PR 127), `hash`.
  * b: `run`, `write`, `move`.
  * c: `jsonq`, `tally`, `replace`, `seek`.
  * d: `list`, `peek`, the archive codecs.

  Each defect comes with a conformance test that fails for the reason claimed, and with a report written "as an outside reporter
  would write it": what happens, how to see it, what the documents say, done when. The finders are not shown this document, any
  request, or the first trial's set. They are given the list of every cancho-tools issue already filed (open or closed) so they do
  not repeat one. They are told not to write the fix and not to name their test.
* **Left out, before the search: `tools/archive/archive.cho`** (2,449 lines), as in the first trial. The builder refuses to grow a file
  over 2,000 lines.
* **The assistant applies each test alone** to a clean, built copy at `ab7621d` and runs it with `script-test.sh conformance`. A test
  that does not fail drops its defect. Nothing else is dropped.
* **The owner reads each report and approves it or not.** An approved report is filed on alpibrusl/cancho-tools by `alpibrupa` with the
  label `bug`, unedited. That is how intake admits it (`admit_authors`). The proof's test is kept outside the repository
  (`cancho-bin/scratch/trial2/found/`) and is never filed.

**Size.** At least 15 approved issues, at most 20. With fewer than 15 approved the trial is not run, and that is reported.

**What this set cannot show** (the first trial's limits, unchanged):
* The reports come from a model that read the code, so they are more precise than many a person files.
* They are all one kind of defect: a contradiction between the code and its documents. No feature and no refactor is measured.

## 3. What runs

The live company as it is on 2026-12-12:

* Forge `53e08bb` (the request step, PR 196; the PR text showing the writer's request, PR 197; a step the flow gained being passed over
  by older changes, PR 198).
* cancho-code `992d600`, and `claude-haiku-5-5` for the writer and the builder.
* The flow `bug`: request, then fix, then review (advisory) and publish, then pr.
* The budget in `product-tools/company.json`: 50 cents per change, 1000 cents over a rolling 7 days, and for the company's whole life $13 and
  20,000,000 input tokens. **Corrected 2026-12-12:** this line said 500 cents over 7 days and left the lifetime ceilings out. They were not
  checked against what trial 1 had already spent (section 8).

**Whole-trial cap: $10 of model spend**, read from the journal and counting the writer's calls. If the cap is reached the trial stops
and is scored on what was done.

Nothing in Forge or cancho-code is changed for the trial. A fix made to either during it is recorded with its date, and the issues
after it are reported apart. The per-change cap is handled as `cap-waiting.md` says: a change at its cap waits for a person, and the owner
decides by the rule in `docs/cap-waiting.md` section 3 (stuck with no patch: abandon).

**Window.** 14 days from the first filing, or until every issue has an end, whichever comes first. An issue still open when the window
ends is scored as not done.

## 4. What is counted, per issue

| measure | from |
|---|---|
| the writer's end: a request accepted, declined (with its reason), or held | the journal |
| the company's end: PR opened, stuck, blocked, cap, declined, or none | the journal and `forge company status` |
| model spend in dollars, the writer's and the builder's apart | the journal's usage, priced by `prices.json` |
| the owner's end of the PR: merged unchanged, merged after edits, closed | GitHub |
| the owner's minutes on it: reading the PR, editing, merging | the owner, one line per PR in `cancho-company/trial2/minutes.tsv` (`PR<TAB>minutes<TAB>note`) |
| whether the proof's test passes on the merged change | the assistant, after merge, the proof applied to `main` |

A merged change whose proof fails, or that is reverted inside the window, is **wrong**. An issue the writer declines is not wrong. It is
not done either, and its reason is reported.

## 5. The pass rule

The first trial's rule, unchanged, so the two results compare directly. The company is **worth running** when all four hold:

1. **Done:** at least 60% of the filed issues end as a merged PR (unchanged or after edits).
2. **Not wrong:** no merged change is wrong (section 4).
3. **Cheap in money:** the model spend (writer and builder) divided by merged PRs is at most **$0.50**.
4. **Cheap in time:** the median of the owner's minutes over merged PRs is at most **10**.

Point 4 counts only if the owner logs minutes. In the first trial nothing was logged, because Claude reviewed the PRs. If nothing is
logged this time either, point 4 is reported as "not measured", and the verdict is given on points 1 to 3 and says so.

Each measure is reported with its number whatever the verdict. A failure names which measure failed and, issue by issue, where the work
stopped: the issue, the writer, the builder, the review, CI, or the owner.

## 6. Before the trial

* `chg-0012.pr` (issue #106 of the first trial) has been held since 2026-12-11 on `check-unavailable`. It is not in this set, and what
  happens to it is reported beside the results.
* The request step went live on 2026-12-12. The first tick on the new flow (09:54Z) passed over the request step of all 18 older changes,
  started none, and spent nothing.

## 7. The set (filed 2026-12-12T11:27Z)

Four finders returned 21 defects:
* a (`token`, `hash`): 5.
* b (`run`, `write`, `move`): 5.
* c (`jsonq`, `tally`, `replace`, `seek`): 5.
* d (`list`, `peek`, the archive codecs): 6.

Each test was applied alone to a clean, built copy at `ab7621d` and run with `script-test.sh conformance`. All 21 fail. The owner approved
19. Two were left out:
* **d-04** is the same defect as a-02: an absolute path under a relative `--root` is called `path.outside-root`, from one place in
  `contract/path.cho`. Filing both would count one fix twice.
* **a-05**, a seed the caller put on the command line printed back in a refusal. Its finder named it its weakest, a hardening request
  more than a contradiction.

The 19 were filed unedited, label `bug`, by `alpibrupa`. The proofs are kept outside the repository (`cancho-bin/scratch/trial2/found/`,
not filed).

| id | issue | title |
|---|---|---|
| a-01 | #128 | hash: a file name with `..` inside it (`notes..txt`) traps with exit 132 when there is no `--root` |
| a-02 | #129 | hash: with `--root .`, an absolute path inside the working directory is called `path.outside-root` |
| a-03 | #130 | token: makes a token longer than 16,384 bytes, then refuses that same token as `--on` |
| a-04 | #131 | token: `skill` and `introspect` point to `--format text` and `--max-bytes`, which token refuses |
| b-01 | #132 | write: replaces a lock sidecar another writer holds, so the held lock stops holding |
| b-02 | #133 | write: `--dry-run` of `--create --parents` under a missing `--root` plans a create the write refuses |
| b-03 | #134 | run: `--max-stdin` without `--stdin` is accepted and silently ignored |
| b-04 | #135 | move: `--if-sha256` on a FIFO is reported as an OS read failure (exit 1) and told to try again |
| b-05 | #136 | run: a PROGRAM name over 255 bytes is `run.spawn-failed`, whose hint says the program exists |
| c-01 | #137 | jsonq: a valid document nested deeper than 128 levels is refused as invalid JSON (`parse.json`) |
| c-02 | #138 | seek: a PATTERN that holds a newline silently matches nothing, even when the file holds those bytes |
| c-03 | #139 | seek: `--max-count 0 --require-match` says "nothing matched" when the file does match |
| c-04 | #140 | tally: an answer cut short by `--max-keys` says `truncated: false` |
| c-05 | #141 | replace: an edited file loses its permission bits (scripts stop being executable, 0600 files become 0644) |
| d-01 | #142 | archive: an entry name over 4,096 bytes is listed as safe and extracted, not refused as unsafe-name |
| d-02 | #143 | archive: a pax `path=` record with an empty value names the entry "", and extract fails as io.write-failed |
| d-03 | #144 | archive: a pax record without its newline is read anyway, and the entry gets a name cut short by a byte |
| d-05 | #145 | archive: `skill` gives advice about `--format text`, a flag archive refuses as unknown |
| d-06 | #146 | peek: `--bytes` with `--max-bytes 0` answers a `next` cursor that points where it started |

Noted before the run, not changed:
* a-01 and a-02 need a fix in the shared `contract/`. a-01 also reaches `seek` and `peek`.
* a-04 and d-05 may share one cause: the skill text in `contract/describe.cho`.
* Each finder rated one of its defects weakest: b-05 (a contrived 300-byte program name), c-05 (no document says outright that the mode
  is kept) and d-06 (the edge value `--max-bytes 0`).

## 8. Results

### Fixes made during the trial (section 3)

* **2026-12-12, forge 59f2544 (PR 200), live at 14:11Z.** The first tick (11:54Z) failed every change at the request writer's selection
  check as `repo-invalid`: since cancho-tools PR 127 (`ab7621d`, the trial's base), `token` builds from `deps/cancho-token`, which
  `scripts/deps.sh` fetches and `.gitignore` keeps out of the history, and the change worker copied tracked files only. Fixed by the operator
  row key `copy_untracked` (docs/company.md section 42) and `tick.sh` running `scripts/deps.sh` after the pull. The tick was paused from
  about 11:58Z to 14:11Z. Spent before the fix: chg-0026.request, $0.095; its retry was approved after it.
* **2026-12-12, forge 7cf0b18 (PR 201), live at 17:46Z.** Abandoning chg-0012 at 14:50Z made the company's journal unreadable, so the 14:55Z
  tick did nothing; the record was removed by hand (a backup kept) and the tick paused until the fix was live (docs/company.md section 43).
  The abandon was not needed for the trial: it was made on the wrong belief that chg-0012's held step stopped every run. A run skips a held
  step. What had stopped the 14:25Z run was the budget, below, which the held step's message hid.

### The budget stop (2026-12-12)

At 14:11Z's end the company had spent $10.04 in the 7-day window, over its $10.00, and no model step has started since. $9.53 of it was
spent before this trial; the trial itself had spent $0.51 of its $10. The lifetime ceilings were close too: $10.04 of $13, and 19,679,534 of
20,000,000 input tokens, room for about one more writer call.

Raised at 17:50Z on the owner's word, for this trial: 7-day spend $10 to $19, lifetime spend $13 to $19, lifetime input tokens 20M to 40M,
lifetime output tokens 2M to 3M. The lifetime ceiling leaves the trial at most about $9.47 in all, inside its $10 cap. The 50 cents per
change is unchanged.

### The first pass over the set (2026-12-12, ticks of 17:55Z and 19:11Z)

Every issue has been tried. Sixteen became a pull request; three did not. Spent: $5.43 of the $10.

"Proof" is the finder's held-out test (section 2), run on the pull request's head in a copy of its own. "CI" is cancho-tools' own.
"Merged" is at 19:40Z; the final table is filled in when the trial ends.

| id | change | pull request | CI | proof | cost, USD | state |
|---|---|---|---|---|---|---|
| a-01 | chg-0044 | none | | | 0.105 | the writer declined: it was not shown the body of `place.open_operand` |
| a-02 | chg-0043 | 163 | green | pass | 0.187 | open |
| a-03 | chg-0042 | none | | | 0.183 | `request-unfit`: the selection was too large on both tries |
| a-04 | chg-0041 | 161 | green | **fail** | 0.173 | open; half the issue, see below |
| b-01 | chg-0040 | 160 | red | pass | 0.226 | open; `path.bad-name` has no fixture in `test_rules.py` |
| b-02 | chg-0039 | 159 | green | pass | 0.204 | merged |
| b-03 | chg-0038 | 158 | red | pass | 0.558 | open; `test_run.py` expects `args.bad-value`, gets `args.conflict` |
| b-04 | chg-0037 | 157 | red | **fail** | 0.237 | open; the new rule is not declared by `move`, and two older tests expect the old one |
| b-05 | chg-0036 | none | | | 0.506 | over its cap with no patch: all four tries refused, see below |
| c-01 | chg-0035 | 156 | red | pass | 0.198 | open; `limit.nesting-too-deep` has no fixture in `test_rules.py` |
| c-02 | chg-0034 | 155 | green | pass | 0.201 | merged |
| c-03 | chg-0033 | 154 | green | pass | 0.251 | merged |
| c-04 | chg-0032 | 153 | green | pass | 0.271 | merged |
| c-05 | chg-0031 | 152 | green | pass | 0.541 | merged |
| d-01 | chg-0030 | 151 | green | pass | 0.225 | conflict with 150 in `tests/tar_test.cho`, resolved by hand |
| d-02 | chg-0029 | 150 | green | pass | 0.428 | merged |
| d-03 | chg-0028 | 162 | red | pass | 0.444 | open; `test_archive.py` expects `archive.truncated`, gets `archive.bad-header` |
| d-05 | chg-0027 | 147 | green | pass | 0.274 | merged |
| d-06 | chg-0026 | 149 | green | pass | 0.217 | merged |

After the merges the proofs of all eight merged changes pass on main (`c1933ee`).

What the pass shows, about the pipeline rather than the issues:

* **The builder never sees the repository's whole gate.** Five of the sixteen pull requests are red on tests that were there before, and
  in four of those five the fix itself passes its proof. The failure is found only by CI, after Forge has finished with the change.
* **A green gate is not a done issue.** Of eleven green pull requests ten pass their proof and one (161) does not. The builder did what it
  was asked: the request writer cut the issue to a "slice 1" and left the `--max-bytes` half out. Nothing in the flow compares the pull
  request with the issue.
* **The review separates nothing here.** Its verdict is `concerns` on all sixteen, the ten good ones included.
* **The sandbox cannot run every script test.** A script test that uses `tests/conformance/devprog.py` needs the compiler, and
  `script-test.sh` gives it neither `PATH` nor `CANCHO`. That refused all four tries of chg-0036 and two of chg-0038.

*The verdict against section 5 is filled in when the trial ends.*
