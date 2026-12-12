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
* The budget in `product-tools/company.json`: 50 cents per change, 500 cents over a rolling 7 days.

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

## 7. The set

*To be filled in when the issues are filed: the finders' count, the tests run alone, what the owner approved, and the issue numbers.*

## 8. Results

*To be filled in when the trial ends.*
