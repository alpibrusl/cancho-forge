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

*(none yet)*
