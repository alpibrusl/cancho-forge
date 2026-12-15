# The acceptance proof: what lets Forge merge its own pull request

*Designed 2026-12-10, during the first backlog trial ([`backlog-trial.md`](backlog-trial.md)). Revised 2026-12-14, after the second one and before any
code: the proof is data and not a test script (section 3.0), it answers for each "done when" line (section 3.1), and section 6 names its sets. **The form
and its runner are built (`workers/proof_run.cho`) and M0 passed, 32 of 38 (section 6); the proof step's text is built (section 3.2) and M2, the model's proofs, failed on its first set and passes on the second as a vote of three (section 6.1); nothing starts any of it yet.** It is piece 2 of the autonomous round: 1, the whole suite before a pull request (`company.md` section 44, built); 2, this; 3, the merge on
evidence (section 3.3); 4, watching `main` and undoing a merge. Section 7 says what none of the four does.*

## 1. The question

[`autonomy.md`](autonomy.md) section 4 already designs a merge policy: Forge may merge a pull request when every item in a written
`require` list (`gate`, `authority-ceiling`, `audit`, `review`) has a record from a program Forge ran against the head commit. It
leaves one question open: **which of those items would have kept a wrong fix out?** The backlog trial answers it with real numbers.
This document adds the item that answered it, `acceptance`, and says how Forge gets one without a person.

## 2. What the trial showed (2026-12-10)

The trial's 19 issues were each filed with a **proof**: a conformance test, written by the agent that found the defect, that fails on
the base commit. It was kept outside the repository and never shown to Forge. Before each merge, the proof was run on the pull
request's head.

Of the 13 pull requests Forge had opened by 2026-12-10 22:25Z (#113 to #125; #116 opened by hand from Forge's accepted commit):

| | pull requests |
|---|---|
| proof passes, CI green: merged | 9 (#114 to #118, #120, #122 to #124) |
| proof passes, CI red | 1 (#121: a mutant site its change removed) |
| **proof fails, CI green** | **2** (#113: `list` still calls the V7 directory a `file`; #119: the refusal still says "names of up to 243 bytes") |
| proof fails, CI red | 1 (#125: refuses correctly, but writes `"data":{}`, against `schemas/peek.v1.json`) |

* **`gate` alone would have merged 2 wrong fixes among the 11 with green CI** (#113, #119). Each passed every check Forge has, including the tests Forge
  wrote. Forge's own tests checked what the patch did, not what the issue asked: #113's test reads the parser's kind, not what
  `archive --op list` prints.
* **`review` does not separate them.** The review step said `concerns` on 12 of the 13 and `approve` on 1. The 3 wrong fixes
  were among the 12, and so were 9 of the right ones. This matches its measurement (concerns on 23 of 24 correct patches,
  [`review-step.md`](review-step.md) section 9c): it finds faults, it does not judge.
* **The proof did separate them.** It failed on exactly 3 pull requests, and reading each of those confirmed a real miss against
  the issue's "done when" (the cases above). Where it passed, the merged result's CI was green and nothing has been reverted.

So `acceptance` is the item that carries the decision. The others stay, because each catches what the proof does not (#121's mutant
and #125's schema were caught by CI).

### 2.1 The second trial says the same (2026-12-12)

16 pull requests on 19 new issues, each with a finder's proof Forge never saw:

| | pull requests |
|---|---|
| proof passes, CI green | 10 (9 merged; #163 open) |
| proof passes, CI red on a test that was there | 4 (#156, #158, #160, #162) |
| **proof fails, CI green** | **1** (#161: the request writer cut the issue in two, and half of it was dropped) |
| proof fails, CI red | 1 (#157: the new rule is missing from the tool's own table) |

The whole suite (piece 1) stops the CI reds. It cannot stop #161, and once #157's suite was made green it was still wrong (`company.md` section 44.2). The
review said `concerns` on all 16.

### 2.2 What a model wrote so far when asked for a held-out test

The judge of the feature pipeline (its sections 65 to 68, pull request 176) was asked for a test program in cancho. Of fifteen tests by the live model, seven **did not
compile** against the code they were to judge, and nothing noticed, because only their asserts were counted. Two lessons are used below: ask for something that
has no compile step, and run it before believing it.

## 3. The design

### 3.0 The proof is data: cases, not a test script *(2026-12-14)*

The finders' proofs are Python scripts for the repository's harness. Forge's are not: the owner asked to do without Python where it is not strictly needed, and a
script a model wrote is a program that has to be contained. A proof is a file of **cases**, and one cancho program runs it:

```json
{"cases": [
  {"name": "count-lines with bytes is refused", "covers": [1],
   "files": [{"path": "notes.txt", "content": "one\ntwo\nthree\n"}],
   "run": [{"argv": ["peek", "--bytes", "0:3", "--count-lines", "notes.txt"],
            "expect": {"exit": 2, "json": [{"at": "/error/rule", "is": "args.conflict"}],
                       "files": [{"path": "notes.txt", "content": "one\ntwo\nthree\n"}]}}]},
  {"name": "count-lines with lines still counts", "covers": [2], "holds_today": true, "...": "..."}
 ], "not_covered": [{"line": 4, "why": "a-test"}]}
```

*(Corrected while it was built, 2026-12-14: a check is an object and not a list of three, `after` became `files` of each command's `expect`, and the checks `are`, `starts`,
`empty`, `above` and `count`, the record's kind `of`, and the checks on the text of the two streams were added. `src/proof_form.cho` has the whole form at its head.)*

* **`files`**: what is there before: a path, a mode, a kind (`file`, `directory`, `fifo`, `link`) and, for a file, its content. A path, a content, an argument and the standard input
  are each a string or a list of parts: `text` or `hex`, each with an optional `times` (a long name, the zeros of an archive; some defects are in bytes that are not text), or
  `sha256`, the digest of a text in hex (added before M2: a model cannot work one out, and `--if-sha256` asks for one), and, in an argument only, `dir`, the case's own directory. **`run`**: one to eight commands in order.
* **`expect`**: the exit code (`exit`, `exit_not`); in standard output's JSON, one document or one a line, a pointer `at` (`of`: only in records of this `type`) with `is`, `are` (the
  values of all records, in order), `is_not`, `has`, `has_not`, `starts`, `empty`, `above`, `count`, or `declared` (the rule is in the tool's own `introspect` table with this exit
  code, which #157 was not); in the text of the two streams, `has`, `has_not`, `line` or `is`; and `files`, what must be there after the command: a content, a mode, a kind, or
  `absent`. `any_of` holds two to four such answers, for an issue that allows either ("replaced, or refused by a rule").
* **A command that does not exit by itself fails its case**, whatever is expected: a tool that traps does not meet "anything but exit 4". Output that is not JSON meets no check on
  JSON, an absence included.
* **Nothing in it is a program.** `argv[0]` is the name of a tool the repository builds, never a path and never a shell; a path in `files` and `after` is relative, with no `..`; the
  runner makes a new directory for each case. What the model can make Forge do is run the tool under test on files of the model's choice.
* **What it cannot say**, from writing the finders' 38 proofs of the two trials as cases (section 6, M0): six of them. Two hold a file lock while the tool runs, three build the tool
  `run` again with programs of their own, and one gives a later command what an earlier one printed (a token). *(This said five, from reading them; the token was found by trying.)*
  Nor can it say "the answer fits its schema", which the finders' scripts check on nearly every answer. Six of the 32 hold an archive's bytes: the form can hold them, but a model
  has to get a checksum right to write them. A line the form cannot say is `cannot-say`, and its pull request waits for a person.

The runner is started by the operator's command, as `suite` is, so that it runs where the repository's tests do (for cancho-tools, a Linux container with no network).

### 3.1 The item

`acceptance`: the pull request's head, merged onto the current base, passes the change's **acceptance proof**. The proof is a file
of cases that:

1. **was fixed before the change began.** Its sha256 is in the company journal before the change step is admitted (a new record,
   `company.change.proof`), so it cannot be adjusted to fit a patch.
2. **fails on the base commit, and for its reason.** Forge runs it there twice and records both. Every case must fail on the base
   (`proof-passes-on-base`: it tests nothing), except those marked `holds_today`, which must pass (`proof-wrong-about-today`: the writer misread the
   tool). There must be one of each, so a proof that fails at everything is not taken for one that found the defect. Two runs that differ are `proof-unsteady`.
3. **was never shown to the worker.** It is stored in the company directory under `proofs/<change>/`, outside every work tree. It is
   not in the brief, the request, the repository or any file the worker's step can read (the step's `Fs` root does not reach it).
   This is the property that makes it independent. The worker can still read the issue's "done when", which the proof checks. The request writer
   does not see it either, and it is written from the **issue**, not from the writer's request: #161 was lost between the two.
4. **answers for every "done when" line of the issue.** Forge numbers the lines, each case names the ones it covers, and a line no case covers must be in
   `not_covered` (`proof-line-missing` otherwise) with one of two words. `a-test`: the line asks that a test be there ("A test holds it", which most of our issues end
   with); Forge takes it as met when the change adds or edits a test. `cannot-say`: the form cannot say it; the change can be good, but its merge is a person's.
   The pull request shows both kinds, so a line wrongly called `a-test` can be seen. An issue without such a list has one line, the issue.

### 3.2 Where the proof comes from

| source | when | who writes it |
|---|---|---|
| the filer | an issue filed by an agent (the trial's finders, a future `audit` agent) | the agent that found the defect, as in the trial. Its issue and its proof are filed together; the proof goes to `proofs/`, the issue to GitHub |
| the proof step | any other issue (a person's) | a new step, `repo.proof`, before `repo.change`. A model gets the issue and the tool's own `introspect` and reference text from the base, **not** a patch or any later context, and writes the cases. A file that is not of the form, or that fails point 2 or 4, goes back with the refusal, once for a fault of its form and once for one found on the base; after that it is refused. Its own context, as the review's. |
| none | the proof step fails or is refused | the pull request is opened as today and waits for a person (`merge-evidence-missing`, item `acceptance`). Nothing is lost; the trial's flow is the fallback |

The proof step runs once per change, before the request writer and the builder. Running it on the base is how it shows it tests the defect.

*Built for M2 (2026-12-14), not yet a step of a company.* `workers/proof_prompt.cho` (`src/proof_prompt.cho`) does the step's text and calls nothing: it numbers the issue's "done
when" lines, finds the tools the issue is about (the title's, and a name that opens a piece of code or a command line), and puts together the prompt from
`prover/instruction.txt`, the issue and each such tool's own text; it reads the proof out of the reply and says `proof-unreadable` or `proof-line-missing`; and it puts together
the one return, with `prover/again.txt`, the verdict, and **what each case's last command really printed**, which the runner now keeps beside the case. The call itself is
`workers/repo_request.cho`'s, unchanged: it sends a prompt it is given. What each tool says of itself is collected by a script (`spike/proof/texts.sh`); as a step, Forge has to
run the base's tools for it, in the place the suite runs.

*Proposed (2026-12-14), not built as a step: three proofs and a vote.* The step writes three proofs of an issue, each in its own context and none shown another's. Each is accepted or refused
by itself, as above. The change is then judged by every usable one (accepted, with no line it cannot say):

| usable proofs that pass the change | verdict | then |
|---|---|---|
| two or three | `acceptance` holds | a proof that fails it is shown in the pull request |
| two or three **fail** it | it does not hold | a person's |
| anything else (fewer than two agree, or fewer than two are usable) | unsettled, `merge-evidence-missing` | a person's |

Whole proofs vote, not cases: two proofs that fail a change for different reasons still say that it fails. A filer's proof needs no vote.

### 3.3 The merge

With `acceptance` in the policy's `require`, a pull request is mergeable by policy when, against its head merged onto the current base:

* `acceptance`: the proof passes;
* `gate`: the repository's CI is green, every required check;
* everything else in [`autonomy.md`](autonomy.md) section 4 (authority not widened, nothing protected touched, size, budget, same
  head).

A base that moved since the change was made is not a refusal here, as it was for chg-0012's pull request (`pr-base-moved`): the
proof and the gate are run on the head merged onto the new base, and so is the suite (piece 1). If that merge has conflicts, the pull request waits for a person
(`merge-conflict`).

How the merge happens is unchanged from [`autonomy.md`](autonomy.md): Forge writes the status `forge/evidence` and GitHub merges.
Forge never holds a token that can push to `main`.

After the merge, the proof can join the repository's tests, so the defect stays fixed: once a change is merged, its proof has nothing left to hide. That
needs the repository to run case files in its gate, which none does, and is not part of this piece.

### 3.4 What stays with a person

* Any pull request without a proof, with a failed or refused proof, or with a red check: it waits, as every pull request does today.
* The policy, which repositories have `acceptance` in `require`, and the operator grant for `repo.proof`.
* Reverting a merge. Forge never reverts on its own; a revert inside the trial window of section 6 counts against it.

### 3.5 Refusals

The runner says six of these and the proof step's text a seventh, `proof-line-missing` (`architecture.md` section 7). The steps of a company ([`company.md`](company.md)
section 45, built 2026-12-15) say `proof-changed` and `proof-request-failed`; `proof-missing` and `merge-conflict` are still designed: a change without proofs is
`unsettled`, not refused.

| tag | meaning |
|---|---|
| `proof-missing` | the step needs a proof and the change has none recorded |
| `proof-passes-on-base` | the proof passes on the base commit, so it does not test the defect |
| `proof-changed` | the proof's bytes are not those whose sha256 the journal recorded |
| `proof-unreadable` | the proof's file is not of section 3.0's form (an unknown tool, a path that leaves the directory, an unknown key) |
| `proof-wrong-about-today` | a case marked `holds_today` fails on the base commit |
| `proof-unsteady` | two runs on the same files do not say the same |
| `proof-line-missing` | a "done when" line is neither covered by a case nor listed as not covered |
| `proof-unavailable` | the operator's command could not say (it ended other than 0 or 1, or ran out of time), or the tools were not built |
| `proof-request-failed` | the model was not reached, or its reply was cut |
| `proof-failed` | the proof fails on the head merged onto the base (the change does not do what the issue asked) |
| `merge-conflict` | the head does not merge cleanly onto the current base |

Each gets a test that reaches it when it is built, as every refusal does.

## 4. What can go wrong

* **The proof is too strict.** It may ask for more than the issue needs (#119 is close: its refusal is accurate, yet it repeats the
  number the issue said not to repeat). The cost is a pull request that waits for a person, not a wrong merge. That is the safe
  direction.
* **The proof is wrong.** A proof that fails on the base can still test the wrong thing. The proof step's model writes from the issue
  only; a person's issue with a vague "done when" gives it little to go on. Measured in section 6, not assumed.
* **The proof leaks.** If a builder could read it, it could fit the patch to the test and not to the issue. Section 3.1 (3) puts it
  outside the step's file root; a test checks that the builder's step cannot open it.
* **The proof and the builder share a misreading.** Both may be the same model reading the same issue. Separate contexts do not cure that, and no check here sees
  it. M2 counts it: a proof that passes on a change whose finder's proof fails.
* **Cost.** One more model step per change (the proof step), and one more test run per pull request. Section 6 measures it.

## 5. Build order

1. The form and its runner (a cancho program; no model), and M0. *(Built and passed, 2026-12-14.)*
2. The proof step, `repo.proof` *(built 2026-12-15 as a step of a company, [`company.md`](company.md) section 45; its text is `src/proof_text.cho`, which
   `workers/proof_prompt.cho` prints)*, and **M2 before anything else is built on it**: if the model cannot write proofs, the rest has no use. *(Until 2026-12-14 this was last.)*
3. *(Built 2026-12-15, [`company.md`](company.md) section 45, without `company.change.proof` or a `proofs/` directory: the proof step's accepted artifact and the
   flow's `needs` fix the proofs before the change, and they stay in that step's directory.)* The runs on the base and on the change, the section in the pull
   request, the item `acceptance` in `src/merge_policy.cho`, in shadow: the verdict that says `merge-evidence-missing: gate` on every pull request today gets its first facts, and D4's count of
   agreements can start. M1.
4. Piece 3, the merge ([`autonomy.md`](autonomy.md) section 4), and piece 4 before it is turned on. M3.

## 6. How it is measured, and the pass rule

Fixed on 2026-12-10, before any code. Completed on 2026-12-14, still before any code or run: M0, and for M2 the patches, the order of the sets and the money. No bound
of 2026-12-10 was changed; M2 got one more to meet.

**M0, the form** (no model). The session writes the finders' proofs of both trials, 38, as cases. Pass: at least **30 of 38** can be said, and each of those
agrees with the finder's script on the base commit and on every patch and pull request of the same issue. One disagreement that is the runner's fault is mended and all are run
again. Fewer than 30: the form is wrong and is designed again before a model is asked for anything.

*M0's result (2026-12-14): **passes, 32 of 38.*** `spike/proof/cases` holds the 32, `spike/proof/m0.tsv` every run. The tools of 64 trees were built in the suite's container: the
two commits the issues were filed on, the 30 pull requests of both trials, and the pool's 32 patches of the first trial's issues.

| | runs | agree with the finder's script |
|---|---|---|
| on the base commit, twice each: what holds today holds, the rest fails | 32 | 32 |
| trees the finder's script passes | 49 | 49 |
| trees it fails | 10 | 10 |

What the numbers do not say:

* **They are fewer than they look.** Most live patches are a pull request too: the 59 trees are 45 different builds, and the 10 failing ones 7.
* **The session wrote these cases, knowing the finders' scripts and which pull requests were wrong.** M0 says the form can hold such proofs, not that a model writes them from an
  issue. That is M2.
* **#125 fails its proof here only because of a check copied from the finder's**: a refusal carries no `data`. Without that line it passes. The finder had it from the tool's schema,
  which the form does not know, and an issue does not say it. Its CI was red for the same reason, so it is the whole suite (piece 1) that stops this kind, not the proof.
* **#119's check is narrower than the finder's**: "does not say 243 bytes", where the script refuses any limit the name is within. The form has no arithmetic on text.
* **Three of the 32 were never seen to pass** (#128, #131, #135), because no right patch of those issues exists. They fail where they should; that they would let a right fix
  through is not shown.
* **The run on the base found two mistakes in the cases themselves.** Two `holds_today` cases expected what the tool does not do (a dry run that would change something exits 9, not
  0; `token --format` gives several errors, not one). The verdict was `proof-wrong-about-today`, both were corrected, and only then did the proofs meet a patch. So that rule
  catches a writer who misread the tool, which is what it is for.

**M1, replay.** The trial's proofs and pull requests, as recorded in `cancho-company/trial/`, run through the built gate. Pass: the gate
would merge exactly the pull requests the trial merged and refuse exactly the ones it did not, for the same reason.

**M2, the proof step against the filer.** For each of the trial's 19 issues, the proof step writes a proof from the issue alone.
Pass: at least 15 of 19 fail on the base commit; on the trial's pull requests, each such proof agrees with the finder's proof (both
pass or both fail) on at least 90% of the pull requests where both exist; and no proof passes on a pull request whose finder's
proof fails.

**M3, live.** A new set of at least 10 issues filed by a person (not an agent), with `acceptance` in the policy, Forge merging. Pass:
no merge is reverted or found wrong within 14 days; at least half the merged pull requests merged with no person's act; the proof
step costs at most 10 cents per change on average.

*M2 as it will be run (2026-12-14).*

* **Two sets, in this order.** First the first trial's 19 issues (#93 to #111). If that fails and something is mended because of it, the second trial's 19 (#128 to #146) are the
  test, once. The five older issues (#83 to #87) are for tuning and count for nothing.
* **Judged on** every pull request of the issue and every kept patch of the live builder (the pool of `company.md` section 44.4). The pool's 45 patches were run against the
  finders' proofs on 2026-12-14, with no model: 41 pass and 4 fail (chg-0008, chg-0015, chg-0018, chg-0025, all on the first trial's issues). The second trial's pull requests have
  2 wrong ones (#157, #161).
* **Made-wrong changes, because the real ones are few.** A proof that misses none of 4 could still miss every second one. So, before M2 and with no model, a script takes each
  right patch, leaves out one hunk of product code at a time, and keeps each result that still builds and that the finder's proof fails. These are incomplete fixes, the kind #161 was.
  Added to the rule: the written proofs fail at least **90%** of them, counted over the set, and the number of them is given with the result. With fewer than
  20 in a set, the result says that this point was not measured, and M2 does not pass.
* *Said more exactly while they were made (2026-12-14), before any run:* a **hunk** is one edit with no context lines (`diff -U0`) in a `.cho` file under `src`, `tools` or `contract`; a patch
  with one hunk gives none, because without it the tree is the base, which a proof fails anyway; equal builds count once; a tree the finder's script did not end on is not
  kept. The 90% is over the issues that got a proof, the 20 is counted in the set. The intact right patches are judged beside them, as a control.
* **The model** is the live one (`claude-haiku-5-5`). One proof per issue, with the one return of section 3.2. No retry.
* **The money**: at most 2.00 USD a set, no start once 1.85 is spent, and 0.10 on average a proof.
* A proof that was refused, or has a `cannot-say` line, gives no verdict: it counts against the 15 of 19, never as an agreement.

A failure of any of them is recorded here, in place, and the item stays a person's until it passes.

*M2 made ready (2026-12-14): no model was called and nothing was spent.* `spike/proof/m2`: `write.sh` asks for the proofs and runs them on the base, `judge.sh` runs them on the
trees, `score.sh` holds the figures against the rule, `trees-1.tsv` and `trees-2.tsv` are what is judged. The incomplete fixes, each judged by the finder's script:

| | right patches with two or more hunks, intact | hunks left out | do not build | pass the finder's script | fail it: kept (equal ones once) |
|---|---|---|---|---|---|
| first set | 17, all pass | 53 | 19 | 11 | **22** |
| second set | 8, all pass | 50 | 23 | 15 | **12** |

(One of the first set did not end and is not kept.) It was rehearsed whole with the session's M0 cases in the place of a model's answers: 17 and 15 proofs, 45 of 45 and 14 of 14 changes
as the finder says, 20 of 20 and 10 of 10 incomplete fixes failed. That tests the harness, and says that the form can meet the rule; it says nothing of a model.

Three things it showed about the rule, before any run:

* **"No proof passes where the finder's fails" cannot be met honestly on #93.** Pull request 125, and the live patch it came from, are wrong in one thing: the refusal carries a `data`, which
  the tool's schema does not allow. The issue does not say so, and a proof is written from the issue. **Proposed, and decided by the owner on 2026-12-14, before the run:** these two trees do not count in
  that line, because the whole suite is red on them twice (piece 1) and they would never reach the merge. They still count in the 90%. Every other wrong change counts as fixed, the
  ones with a green suite (#113, #119, #161) above all. `score.sh` prints both readings.
* **The second set cannot pass as the rule stands.** It has 12 incomplete fixes, and the rule asks for 20. And 4 of its 19 issues cannot be said in the form, so a model would have to
  write all of the other 15. If the first set fails and the second is needed, what it has to meet is decided then, before it is run, by the owner.
* **The first set has little room too**: 2 of its 19 cannot be said, so 17 can be written and 15 are needed.

The prompt's sheet was written by the session, which knew all 38 issues. Its example was first one of #93's kind (two flags refused together); it was changed for one like none of them.

*M2's result on the first set (2026-12-14, `claude-haiku-5-5`, 0.104 USD): **it does not pass.*** `spike/proof/m2/run-1` has the proofs and both tables.

| | result | rule | |
|---|---|---|---|
| proofs accepted on the base | 16 of 19 | 15 | met |
| agreement with the finder, over the pull requests and patches | **31 of 41, 75.6%** | 90% | **not met** |
| wrong changes passed | 0 of 6 | 0 | met |
| incomplete fixes failed | 19 of 19 | 90% | met |

All ten disagreements are right changes refused, in five issues whose proof refuses right changes; no wrong one was passed. Read closer, the good rows are weaker than they look:

* **10 of the 19 proofs did the job** on every change there was to judge. Three were refused (#99, #103, #111), five refuse a right fix (#93, #98, #104, #107, #109), and #102's is accepted but can never pass: it needs
  programs in a directory that is built into `run`, which M0 had found cannot be said. No change of #102 was in the set, so the figures do not show it.
* **The decision on #125 was not needed, and not because the proof was good**: #93's proof refuses it for the words of a help text ("line mode"), and it refuses two right fixes for the same words.
* Of the 19 incomplete fixes, 17 were failed by proofs that pass a right fix too. The other 2 were failed by proofs that refuse every right fix (#98, #109), and show nothing.

Why, by issue:

| issue | cause |
|---|---|
| #93 | asks for the exact words "line mode" in a help text; the sheet says not to |
| #98 | **the proof may be the one that is right.** The issue asks that `introspect` not describe `--parents` as a flag that leaves the tool's reach unchanged; pull request 121 left its `role` at `none`, which says that (it is open, not merged). The finder's script did not look |
| #104 | asks that the exit code not be 1, which the issue allows when the table declares it |
| #107 | **the form**: a value in a JSON check cannot be given in parts, so the model had to write a 256-byte name out, and miscounted it |
| #109 | a misreading: with a name in the header, `list` shows that name |
| #99, #103 | **the form**: the first answer gave one part where a list of one is wanted, or an empty `covers` on a `holds_today` case, and that used up the one return |
| #111 | an archive's header with a wrong checksum, twice |

The form cost more than the two: 5 of the 8 first answers that were sent back broke on those two points. Accepting a lone part, parts in a JSON check, and an empty `covers` on a `holds_today` case loses nothing. Mending the form
would not have been enough here: with #107 right the agreement is 34 of 41, 83%.

*Mended after it (2026-12-14), with the owner's yes to try again on the same 19 issues. **That second run is tuning: the answers and the changes had been read, so whatever it gives, M2 is
not passed by it.*** Only a set not seen by then can pass it.

* The form takes one part without its list, `{"parts": ...}` for a text in a JSON check, and an empty `covers` on a `holds_today` case.
* A fault of the form and one found on the base are each given back once, so a proof is asked for at most three times (section 3.2 said once in all).
* The sheet says more on leaving a right fix its choices: no words of a text, check instead that today's are gone; each alternative of the issue; only the field a line is about; and to think of two
  right fixes and a half one before answering. It names no tool and no issue.

*The tuning runs (2026-12-14).* There were two, because the first showed two faults of the mending itself: a `holds_today` case may now leave `covers` out, not only empty; and the advice on help
texts refused right fixes, so it was changed, and each flag is now shown with its JSON pointer. `spike/proof/m2/run-2` and `run-3`.

| | run 1 (M2) | run 2 | run 3 |
|---|---|---|---|
| proofs that give a verdict (accepted, and no line they cannot say) | 16 of 19 | 14 | 16 |
| agreement with the finder | 31 of 41, 75.6% | 33 of 38, 86.8% | **32 of 44, 72.7%** |
| wrong changes passed | 0 of 6 | 0 of 8 | **2 of 8** (#119 and its live patch) |
| incomplete fixes failed | 19 of 19 | 18 of 18 | 20 of 20 |
| cost, USD | 0.104 | 0.112 | 0.096 |

* **The form is no longer the trouble**: in run 3 one first answer of 19 was not of the form (#107, a file that cannot be placed), and three left a line unanswered. All four were accepted after a return.
* **What is left is the model's judgement, and it is not steady.** #94 and #105 were judged right in runs 1 and 2 and wrong in run 3, by proofs that ask for something the issue does not say. #98 and #99
  were never of use.
* **Run 3 passed a wrong change, and the sheet led to it.** Told to check that a text is not today's whole text, #100's proof took a message that says the same wrong thing in other words. Run 1's sheet refused right
  fixes over words; run 3's lets a reworded fault through. One sheet does not settle that.
* **No further tuning on this set.** It moves the faults about, and the set has been read three times.

*A lead, not a result:* counted as a vote, the three runs settle 44 of the 48 changes and judge 40 of them as the finder does, 90.9%, and pass no wrong one; all three together pass 10 of the 37 right ones. (This said 40 of
45 at first: it took #104's one usable proof for a majority.) The sheets were different and the count was made afterwards. Three proofs of one issue cost under 2 cents.

### 6.1 The vote and its rule *(proposed and approved by the owner on 2026-12-14, before either step; M2 passes, below)*

**The vote is weaker than it looks.** A vote mends faults that fall on one proof by chance. Some of ours do not: #93 and #98 were refused in two of the runs, and every time a proof of #98 was usable. Drawing each
issue's answer from what the three runs said of it, 14 right changes at a time and with the two wrong ones caught, 90% agreement is reached

| | one proof | the vote |
|---|---|---|
| from all three runs | 23% of the time | **29%** |
| from runs 2 and 3 (run 1's form faults are mended) | 39% | **82%** |

Two or three answers an issue are too few to say which is nearer. Nor does it make a wrong change safe: if a third of single proofs would pass it, as one of #100's three did, two of three pass it 26% of the time.

**And the second set can be used once.** It is the last one no model has answered. Spent on something that fails three times in four, it teaches little and then new issues have to be found. So, two steps.

**Step 1, the screen: the first set again, three proofs an issue, with everything frozen.** The sheet, the form, the runner and the scripts are the commit that the owner says yes to. It is not tuning, because nothing is
changed after it, and it is **not M2**: meeting it only earns the second set. If it fails, the second set is not touched, and what comes next is the owner's.

**Step 2, the second set, once**, with the same commit. Meeting it is M2. There is no second try on it and nothing is mended between the steps.

| | step 1: first set | step 2: second set | why |
|---|---|---|---|
| issues with two usable proofs or more | 15 of 19 | **12 of 19** | 4 of the second set's 19 cannot be said in the form; 12 of the other 15 is the same 79% as 15 of 19 |
| changes the vote settles | 30 of 48 | 10 of 16 | so that it is not met by abstaining |
| agreement with the finder, on those | 90% | 90% | as fixed. On 10 to 16 changes that is **one** miss |
| wrong changes passed | none, but for #93's two (decided before) | none | as fixed |
| wrong changes the vote fails | 4 of 8 | 1 of 2 | unsettled is safe, but shows nothing |
| incomplete fixes failed | 90%, at least 15 settled | 90%, **at least 8 settled** | the rule asked for 20 in the set and it has 12 |

`vote_score.sh` is the rule: it prints each line and `the whole rule: met` or `NOT MET`, and a figure it does not print does not count. A disagreement is counted as it falls, also where the finder may be the one that is
wrong (#98). An unsettled change is not an agreement. Nothing is asked again because its answer is bad; a run that stops for a reason outside it (the network, the key) goes on from its last whole issue.

**What passing would not show.** The second set has at most 14 changes that must not pass. If none of them does, as many as one in five such changes could still pass (95% bound, 0 of 14: 19%; 0 of 10: 26%). So M2 alone
does not let Forge merge. **After it, a shadow:** on the next 20 live pull requests with a settled vote, the verdict is written in the pull request and a person merges. Forge merges by itself (M3) only if the vote
passed none that the person found wrong. The shadow record of `company.md` section 37 is already kept for this.

**The money**: three passes of about 0.10 USD a set. Each pass starts no issue once 0.18 is spent (`STOP=0.18`) and one issue is at most 0.15, so a step stays **under 1.00** and both under 2.00. The second step starts
only if the first meets its rule.

**What is changed before the screen, and from what.** One paragraph of the sheet, on texts whose new words are free. Run 1's way refused right fixes (#93) and run 3's passed a wrong one (#100). Now: if today's text states
something untrue, check that it is gone; if only a reader can judge the new one, `cannot-say`. This comes from the first set's failures. But the session that wrote it has read the second set too, and #131 is an issue
of this kind, so that the sheet suits #131 is worth less than the rest. It has a price: more `cannot-say`, so fewer usable proofs.

**Known when this was written:** counted by `vote_score.sh`, the three old runs meet step 1's rule, by one change. The 15, the 90% and "none" are M2's own; the other floors are new. It is why the screen is run
fresh, not read off them.

**If the screen fails**, the likelier help is a better model, not more votes: five proofs instead of three move the 29% to 32%. One `claude-sonnet-5-5` proof an issue would be about 2 USD a set, at the tokens of runs 2
and 3 and the prices of 2026-10-14, or 11 cents a proof, which is over M2's 10. That is a new decision.

*Step 1's result (2026-12-14, the owner's yes, commit `dad64cd`, `claude-haiku-5-5`, 0.299 USD): **the screen meets its rule.*** `spike/proof/m2/screen-1` to `screen-3`. This is not M2; it earns the second set.

| | result | rule | |
|---|---|---|---|
| issues with two usable proofs | 15 of 19 | 15 | met, with none to spare |
| changes the vote settles | 36 of 48 | 30 | met |
| agreement with the finder | 34 of 36, 94.4% | 90% | met |
| wrong changes passed | 0 of 8 | none | met; no single proof passed one either |
| wrong changes the vote fails | 4 of 8 | 4 | met, with none to spare: the other 4 (#93, #103) are unsettled |
| incomplete fixes failed | 17 of 17 settled | 90%, 15 settled | met |

Read closer:

* **One of the 15 is usable only in name.** All three proofs of #102 put a program in the case's own directory, and `run` reads the one built into it: they would refuse every fix. No change of #102 is in the set, so nothing
  in the figures shows it. With #102 left out it is 14 of 19. The sheet tells the model to say `cannot-say` there, and three times it did not. Such a proof costs a person's look and lets nothing through.
* **The vote did help here**: alone, the three passes agree on 26 of 31, 29 of 36 and 34 of 36. Eight right changes (#100, #105, #106, #111) passed two to one.
* The only two misses are #98's again, three proofs to none, where the proof may be the one that is right.
* The sheet's new paragraph did what it says: #93's line on a help text is `cannot-say` in all three, so #93 is now a person's, its two wrong changes and its three right ones alike.

Nothing is mended for the second set because of this, as the rule says; #102's fault can happen there too.

*Step 2's result (2026-12-14, the owner's yes, the second set, once, `claude-haiku-5-5`, 0.380 USD): **M2 passes.*** `spike/proof/m2/final-1` to `final-3`.

| | result | rule | |
|---|---|---|---|
| issues with two usable proofs | 15 of 19 | 12 | met |
| changes the vote settles | 14 of 16 | 10 | met |
| agreement with the finder | 13 of 14, 92.9% | 90% | met: one miss, the most there can be |
| wrong changes passed | 0 of 2 | none | met |
| wrong changes the vote fails | 2 of 2 (#157, #161) | 1 | met |
| incomplete fixes failed | 10 of 10 settled, 12 in the set | 90%, 8 settled | met |

* **No single proof passed a wrong change or an incomplete one**, and alone the passes agree on 13 of 14, 13 of 14 and 13 of 13. On this set the vote changed no verdict for the better; what it settled, each pass had.
* **The miss is #129**, two to one. Both proofs that fail pull request 163 ask that an absolute path *outside* a relative root stay `path.outside-root`, exit 4, as today; the change answers `path.absolute`, exit 2, for every
  absolute path under a relative root. The tool's own table still says `path.outside-root` for that case, and with an absolute root it answers so: the two proofs may be right and the finder's script did not look. It is counted as a miss.
* **Unsettled**: #142 (two of three proofs not usable) and #144 (one usable).
* 12 changes that must not pass were settled and none did: as many as 22% of such changes could still pass (95% bound). That is what the shadow is for.

**The run was interrupted, and how it went on.** At about 23:16, in pass 2, the container image the proofs run in (`cancho-tools-suite:0.1.2`) was gone from the machine; what removed it is not known. 20 issues in passes 2 and 3 had a
reply and no check, and none of the 28 changes had been judged, so nothing was known of the result. As the rule says for a reason outside the run, it went on: the saved replies were checked as they were, with the usual
returns where one was due (`write.sh` with `RESUME=1`, the only frozen file that changed; `results.before-resume.tsv` are the tables before it). The image was not rebuilt. Plain `ubuntu:24.04`, its base, was used
after it was shown to judge alike: 238 recorded verdicts the same, and 120 recorded base runs the same byte for byte.

**What it earns**: the proof step can be built as a step of a company, with the shadow of 20 settled pull requests that a person merges. Forge merges nothing by itself on this.

## 7. Who finds the work: not one of the four pieces

Asked by the owner on 2026-12-14. What is automatic today and what is not:

| | today |
|---|---|
| an issue that was filed becomes a change (read every 30 minutes, authors checked, rate limited, queued under the budget) | yes, `company.md` sections 24, 30 and 36 |
| **finding a defect and filing the issue** | **no.** Both trials' 38 issues, and their hidden proofs, were found and filed by the session's agents |
| merging on evidence | no: piece 3. The verdict is computed and always says no (`company.md` section 37) |

So after the four pieces a round runs alone **from an issue to a merge that is watched**, and the issues are still somebody's. A fifth piece, the finder, closes that: when the
queue is empty and there is budget left, one model step uses a tool as its documentation describes, and files what does not hold, as `always-on.md` (pull request 175) section 2
asks for. It comes after this piece because it needs its form: a finding is an issue **and** a case that fails on the base, so a finding that cannot be shown is never filed,
and a change that answers it has its proof from the filer, the kind that was right in both trials. Filing an issue is visible to others; whether Forge may do it
without being asked is the owner's decision, and is not taken. It is not designed further here.
