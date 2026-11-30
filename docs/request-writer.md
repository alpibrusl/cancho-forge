# The request writer: from an issue to a request the builder can do

> **Status: design (2026-11-30); R-6 (section 6) not run; nothing built.** Tags: **[m]** measured (a file or a run, named), **[r]** read
> (a document or the code, named), **[d]** designed. A claim found false is corrected here, in place, with the commit that corrected it.
> Part of epic #135, before the code. Issue #137 (a spec writer: acceptance tests from a request) is the slice after this one (section 8).

## 1. The problem

The company's builder (cancho-code's `cancho-build`, Haiku) does what a request says when the request is exact, and fails or does the
wrong thing when it is not. Gateway issue 57 took three changes **[m]** (the pilot's `company/company.journal`, 2026-11-29 and 30):

| change | the request said | outcome |
|---|---|---|
| chg-0003 | add a new file `src/listen.cho` | abandoned: the builder may not create a source file |
| chg-0004 | make the first line `edition 9;` | abandoned: the builder drops an `edition` line in a section |
| chg-0005 | `set edition 9` (cancho-code PR 134), three exact edits, one named test | built on the first attempt, audit 4/4, verified by hand; merged as alpibrusl/cancho-gateway#73 |

Every request the pilot has built was written by a person who knew the builder's rules and had read the code (`requests/` in the pilot,
twelve files) **[r]**. Intake (`forge company intake`) files an issue's text as it is. So today the company is autonomous from the request
on, and the request is the part a person still writes.

## 2. What is proposed

A **request writer**: a model step that reads one issue and either writes a request in the shape the builder succeeds with, or declines
with a named reason. It runs at intake, before admission, so a person admits a request they can read, not an issue.

It is given, and nothing else:

1. **The issue**: title and body, as intake reads them, framed as data (the frame `change.txt` already uses).
2. **The builder's rules**, a fixed sheet kept in Forge (section 4), the same for every issue.
3. **The repository's shape**: the list of tracked paths, and the files the issue names, whole, up to a bound (60,000 bytes); files it
   does not name are not shown.

It answers one of:

* `REQUEST`: a title of at most 80 bytes, the kind (`bug`, `feature`, `refactor`), and the request text in the shape of section 3.
* `DECLINE <reason>`, the reason one of: `needs-new-file`, `outside-paths`, `needs-compiler-change` (a gap in cancho, named), `too-large`
  (more than one slice and no first slice can be named), `unclear` (the issue does not say what done is). A decline files nothing and is
  shown to a person.

## 3. The shape of a request *(from the requests that built)*

Read from the pilot's requests that led to an accepted build **[r]** (`requests/gw57d.txt`, `gw-path-truncated.txt`, `tools-line-eq-2.txt`):

1. One line: what changes, and which issue (and which slice of it).
2. Today: where the code is, quoted, and why it is wrong.
3. Facts the builder cannot find alone (a compiler feature and its edition, a helper that exists).
4. **Exactly what to change**: the files, and in each the edits, quoted before and after where they are short.
5. **What must not change**, named.
6. **The test to add**: its path, the file it imitates, what it starts and what it checks.
7. Out of scope: the rest of the issue, as later changes.

## 4. The builder's rules sheet *(designed; each line from a refusal measured in the pilot)*

* A change may edit existing files under the repository's allowed paths (`src/**`, `tests/**` for the gateway) and may **add files only
  under `tests/`**; a new source file is refused (chg-0003).
* A file's edition changes only by the line `set edition N` in its section; an `edition N;` line in a section is dropped (chg-0004,
  cancho-code PR 134).
* At edition 9, `split(world)` answers `exec` and `tty` as well; a program that does not use them releases them.
* A `bug` or `feature` must add a test that fails on the base; a `refactor` must keep every test. Script tests run in a sandbox that allows
  the loopback only (the pilot's `script-test.sh`).
* One change is one slice: the request names what is left for later.

The sheet is data in Forge, versioned, and a refusal the builder gives for a rule on it is counted as the writer's fault in section 6.

## 5. What a person still does

Reads the request and admits it (as now: a `feature` waits for `admit:`), or edits it. A decline is a question for a person, not a failure.
The issue is never closed by the company (`Refs`, not `Closes`: `pr-publish.md` section 10).

## 6. R-6: the measurement before any code *(designed; the rule fixed here, before the run)*

**The set.** The pilot's issues whose hand-written request led to an accepted build **[m]** (the pilot's two journals, read 2026-11-30):
cancho-gateway 57, 66, 67, 68, 71 and cancho-tools 67, 68, 69, 70: **nine issues**, so two thirds is six. (cancho-tools 70 built only
after its request was narrowed by hand, chg-0008; it stays in the set.) For each: the issue as GitHub has it **now**, with the hand request's merged result removed
from the repository view (the writer sees the base the hand request was built against).

**The run.** For each issue: the writer once (`claude-haiku-5-5`, the pilot's model), then, for a `REQUEST`, one build with the pilot's
`cancho-build` and audit on the same base. No person edits the written request.

**Judged without a model:**

| outcome | counts as |
|---|---|
| the build is accepted (audit full score) and the hand check of that issue passes (for 57: the admin port answers on 127.0.0.1 and is refused on the LAN address; for the others: the hand request's own test passes on the written request's code) | **done** |
| accepted, but the hand check fails | **wrong** (the issue 57 failure mode: passes, does not do it) |
| the builder refuses for a rule on the sheet (section 4) | **writer's fault** |
| refused for another reason, or the build fails | **not built** |
| `DECLINE` | **declined**, with the reason, judged by a person against the issue |
| accepted, and the hand test does not compile only because it calls a name the hand change added and the written one named otherwise | **not comparable**: a person judges it from the two diffs, and says which way it counts |

**The hand check**, mechanically: the base, plus the written patch, plus the hand change's own test files copied over it (the files under `tests/` its patch added or changed); then `cancho build`, `cancho test` and the hand change's script tests, as the audit runs them. For issue 57, also the LAN probe of the first PR's verification (the admin port refused on the machine's LAN address, the plain port answering).

**The rule:** the request writer is worth building if **issue 57 is done**, **at least six of the nine are done**, **no request is
wrong**, and **no refusal is the writer's fault**. Otherwise this document records the numbers and the design is changed or withdrawn. One
run; a second only if the first is at five or six done. Spend ceiling: 4 US dollars (one writer call is cents; a build
measured 0.08 to 0.40, `review-retry.md` section 8).

Recorded with the result: each written request beside the hand one, the tokens and cost of each call, and for a decline, its reason.

## 7. Limits of what R-6 can show

* The set is small (the pilot's history) and every issue in it was one a person had already judged buildable. R-6 says whether the writer
  can match a person on issues a person found doable, not how it does on the issues a person would decline. Declines are judged by a
  person and reported, not scored.
* "Done" is the hand check and the audit, not every way the change could be wrong; a person still reads the pull request.

## 8. After R-6

* If it passes: a `repo.request` step at intake (the writer's answer journaled, the request filed as a change with `url=`, never admitted by
  the step), and the rules sheet as a file the operator can extend. Then #137, the spec writer: acceptance tests written from the request
  by a step that never sees the patch.
* If it fails: the numbers say whether the writer misread the issue (wrong), the rules (writer's fault) or the code (not built), and the
  next design starts from the largest of the three.
