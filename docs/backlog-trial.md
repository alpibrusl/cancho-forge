# Backlog trial: is the cancho-tools company worth running?

*Designed 2026-12-09. The set, the measures and the pass rule are fixed here before the first issue is filed, and are not changed after.*

## 1. The question

Every measurement so far asked whether one mechanism behaves: the writer, the narrowing, the cap, the blocked claim. None asked whether
the company as a whole does work the owner wants, at a cost in money and in the owner's time worth paying. This trial asks that, on the
live company `cancho-tools` (`cancho-company/product-tools`, ticked every 30 minutes by `tick.sh`), with nothing new built for it.

## 2. Where the issues come from (the owner's choice)

The owner chose "an agent finds, the owner approves". As in `request-writer.md` section 48:

* Agents (the assistant's model, one per group of tools) read the code and the documents of cancho-tools at the live checkout's head
  (`86552ca`), each on its own copy, and are asked for small defects. Each defect comes with a test that fails for the reason claimed and
  a report "as an outside reporter would write it": what happens, how to see it, what the documents say, done when. They are not shown
  this document or any earlier request, and are told not to write the fix and not to name their test in the report.
* The assistant runs each test alone on the base, and drops a defect whose test does not fail. It drops nothing else.
* **Left out, before the search: `tools/archive/archive.cho`** (2,449 lines). The builder refuses to grow a file over 2,000 lines
  (`request-writer.md` section 49, tools 05 and 06), so a defect there measures that guard, which is known, and not the company.
* The owner reads each report and approves it or not. An approved report is filed on alpibrusl/cancho-tools by `alpibrupa` with the
  label `bug`, unedited; that is the only way an issue is admitted (`admit_authors`). The proof's test is kept by the assistant and is
  never filed.

**Size.** At least 15 approved issues, at most 20. Fewer than 15 approved means the trial is not run, and that is reported.

**What this set cannot show.** The issues are written by a model that read the code: they are more precise than many a person files, and
they are all of one kind, a contradiction between the code and its documents. No feature and no refactor is measured.

## 3. What runs

The live company as it is on 2026-12-09: Forge `5bb1477`, cancho-code `992d600`, `claude-haiku-5-5`, the review step advisory, the
budget in `product-tools/company.json` (per change 50 cents; rolling 7 days, 500 cents). **Whole-trial cap: $10 of model spend**,
read from the journal; if it is reached the trial stops and is scored on what was done. Nothing in Forge or cancho-code is changed for
the trial. A fix made to either during it is recorded with its date, and the issues after it are reported apart.

**Window.** 14 days from the first filing, or until every issue has an end, whichever comes first. An issue still open at the end of the
window is scored as not done.

## 4. What is counted, per issue

| measure | from |
|---|---|
| the company's end: PR opened, stuck, blocked, cap, declined, or none | the journal and `forge company status` |
| model spend in dollars | the journal's usage, priced by `prices.json` |
| the owner's end of the PR: merged unchanged, merged after edits, closed | GitHub |
| the owner's minutes on it: reading the PR, editing, merging | the owner, one line per PR in `cancho-company/trial/minutes.tsv` (`PR<TAB>minutes<TAB>note`) |
| whether the proof's test passes on the merged change | the assistant, after merge, the proof applied to main |

A merged change whose proof fails, or that is reverted inside the window, is **wrong**.

## 5. The pass rule

The company is **worth running** when all four hold:

1. **Done:** at least 60% of the filed issues end as a merged PR (unchanged or after edits).
2. **Not wrong:** no merged change is wrong (section 4).
3. **Cheap in money:** the model spend divided by merged PRs is at most **$0.50**.
4. **Cheap in time:** the median of the owner's minutes over merged PRs is at most **10**.

Each is reported with its number whatever the verdict. A failure names which measure failed and, issue by issue, where the work stopped
(the issue, the builder, the review, the owner).

## 6. Before the trial

PRs 88 and 90 (two of the five earlier issues) are open, waiting for the owner. They are not in the trial's set; their outcome is
reported beside it.

## 7. Results

*(none yet)*
