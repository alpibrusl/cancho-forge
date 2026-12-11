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

## 7. The set (filed 2026-12-09T21:11Z)

Four finders (jsonq/peek/seek; write/move/replace; list/tally/hash/run; the archive codecs and `contract/`) returned 21 defects. Each
test was applied alone to a clean, built copy at `86552ca` and run with `script-test.sh conformance`: all 21 fail. The owner approved 19;
a-04 and a-05 were left out (the two each finder named its weakest that no finder could tie to an explicit rule). Filed unedited, label
`bug`, by `alpibrupa`. The proofs are kept outside the repository (`cancho-bin/scratch/backlog/found/`, not filed).

| id | issue | title |
|---|---|---|
| a-01 | #93 | peek: `--count-lines` is silently ignored with `--bytes` |
| a-02 | #94 | seek: the `precondition.no-match` error has no hint (`"hint": null`) |
| a-03 | #95 | jsonq: an `args.*` error replaces argument bytes that are not UTF-8 with U+FFFD |
| b-01 | #96 | write: `--create --parents` under a missing `--root` answers success and writes nothing |
| b-02 | #97 | replace: a retried replace changes the file again when `--new` contains `--old` |
| b-03 | #98 | write: a mistyped `--parent` gets a repair that adds `--parents`, a flag that makes directories |
| b-04 | #99 | move: renames a file's lock sidecar, so a lock that is held stops holding |
| b-05 | #100 | move: `--remove` refuses a 226 to 243 byte name, saying names "of up to 243 bytes" can be moved |
| b-06 | #101 | replace: a file with a long but valid name (227 to 255 bytes) is refused as an OS write failure, exit 1 |
| c-01 | #102 | run: a program whose interpreter is missing is reported as `run.program-not-found` |
| c-02 | #103 | list: answers `io.read-failed` (exit 1), a rule and an exit code its own table does not have |
| c-03 | #104 | run: a `--root` the operating system refuses is `io.read-failed` (exit 1), which run's table does not have |
| c-04 | #105 | tally: `--delim` without `--field` is accepted and silently ignored |
| c-05 | #106 | list: `list /` names every entry with two leading slashes (`//etc`) |
| d-01 | #107 | archive: `create` refuses a 256-byte name that fits a ustar header (155-byte prefix + 100-byte name) |
| d-02 | #108 | archive: `introspect` and `skill` say it is read-only and "never writes" |
| d-03 | #109 | archive: `list` refuses a valid gzip whose header is over 64 KiB (a long FCOMMENT) as `archive.bad-gzip`, while `extract` reads it |
| d-04 | #110 | archive: a V7 tar's directory (type `0`/NUL, name ending in `/`) is listed as a file, and the extract fails with `archive.duplicate-entry` |
| d-05 | #111 | archive: a GNU-format header's atime field (offset 345) is read as a ustar prefix, so entries of `tar -G` archives get a made-up directory |

Noted before the run, not changed: a-03, c-02, c-03 and d-02 need a fix in the shared `contract/`; c-05's test lists the real `/`, so it
depends on the machine.

## 8. Results

*Scored 2026-12-11. Events outside the agent's run, with times: `cancho-company/trial/events.md`.*

**Verdict: not worth running as it is.** It fails on done and on cost; the owner's time was not measured. It is not wrong: every
merged change passes its proof.

**The trial was closed early**, on the owner's word, on 2026-12-11, two days into the 14-day window (section 3 says 14 days). From 03:50Z
no change ran: the four left were over the per-change cap with no patch, or could not start at all (below). None of them could end as a
merged PR without a person's act. The other way to reach 60% was for a person to edit the five open PRs that fail CI or their proof and
merge them, which section 4 would count ("merged after edits"); the owner chose not to.

| measure | rule | result | |
|---|---|---|---|
| done | at least 60% of 19 (12) | 9 of 19, 47% | **fails** |
| not wrong | no merged change wrong | 0 of 9: all nine proofs pass on `main` at `1918809`; none reverted | passes |
| cost | at most $0.50 per merged PR | $6.94 / 9 = $0.77 | **fails** |
| owner's time | median at most 10 minutes | not logged (`trial/minutes.tsv` is empty); the PRs were reviewed by Claude, not the owner | not measured |

Model spend on the 19 changes: **$6.94** of the $10 cap (the company's lifetime spend is $9.53, $2.59 of it before the trial).

**Where each issue stopped.**

| end | issues (change, PR, spend) |
|---|---|
| merged (9) | #94 (chg-0024, PR 124, $0.09); #96 (chg-0022, PR 123, $0.20); #97 (chg-0021, PR 122, $0.18); #99 (chg-0019, PR 120, $0.30); #105 (chg-0013, PR 118, $0.72); #106 (chg-0012, PR 116, $0.15); #107 (chg-0011, PR 115, $0.10); #108 (chg-0010, PR 114, $0.22); #109 (chg-0009, PR 117, $1.28) |
| builder: PR opened, proof fails (3) | #110 (chg-0008, PR 113, $0.09): `list` still calls the V7 directory a file; #100 (chg-0018, PR 119, $0.19): the message still says "up to 243 bytes"; #93 (chg-0025, PR 125, $0.12): refuses correctly but writes `"data":{}` against `schemas/peek.v1.json`, and CI fails |
| builder: PR opened, CI fails (2) | #98 (chg-0020, PR 121, $0.24): proof passes, `table-scan-mutants` fails on a mutant site the change removed; #103 (chg-0015, PR 126, $0.20): `gate` and `table-scan-mutants` fail, proof not run |
| builder: stuck, over the cap, abandoned (4) | #111 (chg-0007, $0.54); #104 (chg-0014, $0.52, 11 starts: its own test failed); #102 (chg-0016, $0.89: stuck with a selection of 389,278 of 400,000 bytes); #101 (chg-0017, $0.89: its patch did not compile, a `res` value not consumed on every path) |
| request: never started, abandoned (1) | #95 (chg-0023, $0): `bundle-too-large` on every run, 603,221 of 400,000 bytes; the issue names no function between backticks, so every word was read as a name |

Outside the agent: #106's PR was opened by hand after `repo.pr` refused it with `pr-base-moved`, caused by our merge of a docs PR during
a tick. The company was stopped for about 19 hours by its $5 lifetime ceiling until the owner raised it to $13 (rolling 7 days 500 to
1,000 cents). chg-0009 got one more start under the cap rule (2026-12-08) and was merged. The review step said "concerns" on 12 of 13 PRs,
right fixes and wrong ones alike, so it told the owner nothing (`acceptance-proof.md` section 2). Section 6: PRs 88 and 90 are still open.

**What the result points to.** Of the 10 not done:
- one is the request: the issue named no function, and no step turns an issue into a request the builder can read (`request-writer.md`;
  the writer is not built into Forge);
- nine are the builder: a fix that misses the issue's own "done when" (3), a change that breaks the repository's checks (2), and stuck
  starts that never made a patch (4).

Cost per merged PR fails mostly because of those stuck starts: the four abandoned changes spent $2.84, 41% of the trial's money, for
nothing merged.

Next, in order: build the request writer into Forge; give a new start the reason the last one failed, if it does not already have it (not checked) (its failing test, its compile
error); build the acceptance proof (`acceptance-proof.md`) so a merge rests on a check and not on a person's review; then a second trial
on a new set, with its pass rule fixed first.
