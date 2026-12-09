# A change blocked on a sibling: the model says "this is another repository's fault" (D2)

> Designed 2026-12-08, at the owner's word ("design D2"), from decision D2 of [`company-board.md`](company-board.md) section 4 and the
> order of [`product-folder.md`](product-folder.md) section 3 ("not built", item 1). Nothing here is built. Two repositories change:
> cancho-code (the build tool learns the word) and cancho-forge (the company holds the change and drafts the issue). Section 9 lists the owner's
> decisions, taken 2026-12-08.

## 1. The problem

A change of the company `cancho-tools` can fail for a reason that is not in cancho-tools: the compiler refuses what it should take, a
library it pins lacks a function. Today the build tool tries its four attempts, ends `stuck`, the worker answers `change-stuck`, and
Forge records the spend and nothing else. The reason is in the step's `build.log`, which nobody reads, and the next start (if a person
allows one) fails the same way. chg-0004 and chg-0006 were each abandoned today after two such starts; neither was looked at for
"whose fault".

What exists: each product says which repositories its work may reach in `forge/siblings.tsv`, and `forge product issue <product>
<sibling>` answers `draft <repo>`, `open <repo>` or a refusal. Nothing asks it.

## 2. The principle

Work crosses a company's boundary only as an **issue**, never as a write ([`company-board.md`](company-board.md) section 4). A model's
"the fault is elsewhere" is a **claim**, like its `done`: Forge does not believe it, it records it with the evidence the tool saw, and a
person reads it before another repository's owner spends anything on it. So in this design every issue is a **draft**: a file Forge
writes and a person opens or rejects. `open` (Forge opens the issue itself) is section 8, not built.

## 3. The build tool's word: `=== BLOCKED` (cancho-code, `repo.patch`)

The agent's envelope ([cancho-code `docs/repo-patch.md`](https://github.com/alpibrusl/cancho-code/blob/main/docs/repo-patch.md),
"What the model is shown") gains one header:

```
=== BLOCKED cancho
title: the compiler refuses a `match` on a borrowed enum in a loop
The change needs `match` over `&Entry` inside `while`; every attempt that writes it fails with
"cannot move out of borrow" at the `match`, which the language guide says is allowed (section 4.2).
```

1. **Alone.** An answer with a `=== BLOCKED` section and any `=== FILE` section is `blocked-mixed`: a refused attempt, fed back like
   any other. One `=== BLOCKED` section only.
2. **After evidence.** It is taken only when an earlier attempt of the same run was refused by the gate with `build-failed` or
   `tests-failed`: the tool has then seen the failure the claim is about. A `=== BLOCKED` in the first attempt, or after attempts refused
   only for other reasons (`no-test-added`, a constraint, a splice error), is `blocked-without-evidence`: a refused attempt, and the
   feedback says why. *(A claim with nothing observed behind it is the one a person can least check.)*
3. **Its shape.** The header's word is a name of 1 to 64 bytes of `a-z 0-9 - _ .` (the tool does not know the siblings; Forge does). The
   first line is `title: ` and 1 to 200 bytes; the rest is the body, 1 to 8,000 bytes, plain text. Otherwise `blocked-malformed`, a
   refused attempt.
4. **The ending.** A taken claim ends the run: last line `[CHANGE_VERDICT]<TAB>blocked`, **exit 5**, and `WORKDIR/blocked.md` written
   by the tool, not copied from the model:
   ```
   sibling: cancho
   title: <the title>
   attempt: <the attempt that claimed it>

   <the body>

   ## What the tool saw
   <the gate output of the last refused build-failed or tests-failed attempt, as the retry's feedback has it, cut as it is cut there>
   ```
   The last section is the evidence: the model can write the body, not this. No patch is written.
5. **The task tells the model** in one sentence when the word is allowed (after a failed build or test, when the fault is in a
   repository the change cannot touch) and that it ends the change. Nothing else in the prompt changes.

Tests (cancho-code `scripts/test-repo-patch.sh`, the stand-in agent): each of the three refusals; a claim after `build-failed` and after
`tests-failed` taken, exit 5, `blocked.md` byte for byte; the evidence section is the tool's even when the body quotes another error; a
run with no `=== BLOCKED` unchanged. Mutants: the evidence rule off, the "alone" rule off, the evidence section taken from the model.

## 4. The change worker (cancho-forge, `workers/repo_change.cho`)

Exit 5 of the build tool is the code **`change-blocked`** (beside `change-stuck` for exit 1), with `blocked.md` as evidence, hashed
like `change.patch` and at most 16 KiB (larger: `change-blocked` with no evidence, which Forge treats as `change-stuck`). The worker does
not read it. *(As built: it is the evidence `ev-3`, kind `blocked`, and the worker's evidence is recomputed by Forge's worker call as every
worker's is; the copy is `repo_task.blocked_script`.)*

## 5. Forge: the claim checked, the draft written, the change held

When a `repo.change` step answers `change-blocked`, the runner, before it records anything else of the step:

1. reads `blocked.md` from the evidence (hash checked), takes `sibling:` and `title:`; *(as built: read beneath the execution directory as
   `change.patch` is, `company_files.read_artifact`, and hashed as read; a file that is missing, over 16 KiB or not of the shape cancho-code
   writes is refused **`blocked-malformed`**, which this section did not name)*
2. asks `product_siblings` of the step's repository's **checkout** (the operator row's `checkout`, its `forge/siblings.tsv`, what
   `forge product issue` reads; the checkout is `main`, so the file is the one the board merged):
   * `draft <repo>` or `open <repo>`: the claim is **taken** (step 3);
   * `siblings-missing`, `siblings-invalid`, `sibling-unknown`, `sibling-issues-closed`: the claim is **refused**: the step ends as
     `change-stuck` does today, and the refusal tag is recorded with it (`blocked: <tag>`), so a later look sees the model tried;
     *(as built: printed `refusal: step-failed`, `worker-error: change-blocked` and `blocked: <tag>`, exit 15, and recorded as
     **`company.step.claim_refused`** `{task, sibling, reason}`, a record kind this section did not name)*
3. writes `steps/<id>/ev/issue.md`: the title, the body and the evidence section from `blocked.md`, then a footer Forge writes:
   which company, which change and its request (the issue link when intake filed it), the sibling's repository, and *"Drafted by Forge
   from a model's claim; a person read it before it was opened"* (the last clause true only once it is opened, section 6);
4. appends **`company.step.blocked`** `{task, sibling, repo, issue, sha256}` (`repo` the slug from `siblings.tsv`, `issue` the path of
   `issue.md`), after the step's `company.spend.recorded`; *(corrected at the build: the record also carries `title`, which `waiting`
   shows, and it follows the hold, item 5, in the same write)*
5. the step is **held** with the tag **`blocked-on-sibling`**: no later run starts it, as a check-failed step is held today. *(As
   built: the hold is a `company.step.check_unavailable` record with that reason, replayed as held code 6, exit 14, as every hold.)*

The spend of the start counts against the change's caps as any start does. A change may be blocked at most **twice** (a third claim
is refused `blocked-limit` and ends as `change-stuck`): a model that blames a sibling every time is stuck, not blocked.

## 6. The person: `issue:<step>`

* **Waiting.** `forge company waiting` lists `issue:<step> issue detail=<repo> <title>`, with the sentence *"A change says another
  repository is at fault; open the drafted issue there, or reject the claim."* `notify` sends it once like any item; the board shows the
  held change with the sibling and the path of `issue.md`. *(As built: the text line is `issue:<step> issue gate=issue:<step>
  detail=<repo> <title>`; the board shows the item in its `waiting` part and the record, with the path, in its `events`: no row of its
  own was added.)*
* **Opened.** The person opens the issue in the sibling (by hand: Forge holds no token that could) and records
  `forge company decide <dir> issue:<step> approved <issue url>`. The URL must be `https://github.com/<repo>/issues/<n>` for the `repo`
  of the `company.step.blocked` record (`issue-url-invalid` otherwise, nothing written). The step stays held, now *on that issue*; the
  item leaves `waiting`, and the board shows the link. *(Corrected at the build: the `issue:` item leaves and the step waits as
  `retry:<step>` (kind `held`, detail `blocked-on-sibling <url>`), since `retry:` is the decision that releases it.)*
* **Rejected.** `decide <dir> issue:<step> rejected <reason>`: the claim is wrong. The hold is lifted as a `change-stuck` start's is:
  the change goes back to what it waits on today (`retry:`, or `cap:` at its cap, or `abandon:`). A rejected claim is not drafted
  again for the same change and sibling: a second claim naming it is refused `blocked-rejected`.
* **Released.** A held change on an opened issue is started again by **`retry:<step>`**, which exists; the person decides when the
  sibling's fix has landed (D3 makes that a line on the board, not a decision). `abandon:<change>` ends it as before.

`issue:<step>` is accepted by `decide` only for a step whose last record is `company.step.blocked` and that has no decision yet
(`gate-unknown` otherwise), as `cap:` is. *(As built: whose last claim has no decision and after which the step has no record but its
hold: `company_blocked.claim_of`.)*

## 7. Refusal tags *(designed)*

| tag | where | when |
|---|---|---|
| `blocked-mixed`, `blocked-without-evidence`, `blocked-malformed` | cancho-code, a refused attempt | section 3 items 1 to 3 |
| `change-blocked` | the change worker | the build tool ended `blocked` |
| `blocked-on-sibling` | Forge, a hold | a claim taken (section 5) |
| `blocked-limit`, `blocked-rejected` | Forge, the claim refused | a third claim; a claim naming a sibling rejected before |
| `issue-url-invalid` | `decide issue:<step> approved` | the URL is not an issue of the record's repository |

The `product_siblings` tags are reused as the reason a claim was refused.

## 8. Not in this

* **`open`**: Forge opening the issue itself, through the PR step's machinery and its evidence rule ([`pr-publish.md`](pr-publish.md)).
  Until then `open` in `siblings.tsv` is treated as `draft`.
* **D3**: releasing the change when the issue closes. Here `retry:` is the person's.
* **Steps other than `repo.change`** (a review, a publish) cannot claim a sibling.
* **The sibling's side.** The issue goes to the sibling's own intake, under its own company and budget, if it has one; if not (as
  cancho today), it is an ordinary issue for its owner.

## 9. The owner's decisions before the build

**All four taken as recommended, 2026-12-08, on the owner's word ("Take all four").**

* **D2.1 Evidence rule** (section 3 item 2): a claim only after a `build-failed` or `tests-failed` attempt. *Recommendation: yes.* The
  cost: a fault the model can see by reading (a missing function in a dependency it is shown) needs one failing attempt first.
* **D2.2 Two claims per change** (section 5). *Recommendation: yes*, the same order as the caps.
* **D2.3 Who records the URL**: the person, at `decide` (section 6). *Recommendation: yes*; a later `open` step records its own.
* **D2.4 The model is told** (section 3 item 5). Without it no model will use the word; with it some will over-use it, which the
  measurement (section 10) is for.

## 10. Pass rule (fixed before the build)

The build passes when all of these hold, and is not called done otherwise:

1. cancho-code: the tests and mutants of section 3, in its gate, and its CI green.
2. cancho-forge: every tag of section 7 in `architecture.md` and `company.md`, each reached by a test; unit tests for reading
   `blocked.md`, the `issue.md` text, the replay of `company.step.blocked` and the `issue:` gate (approved with a good URL, a bad URL,
   rejected, a second decision, a step not blocked); a conformance script with a stand-in build tool that ends `blocked` showing, through
   the built `forge`: a taken claim (held, `issue.md`, the record, `waiting` lists it), each refused claim (ends as `change-stuck`,
   reason recorded), the third claim, approve then `retry:`, reject then the change waiting as before; the gate passes and CI is green.
3. **Measured with a real model**, on copies, with a whole-run cap of **$3** (stopped at the cap whatever is left):
   * **a) a planted sibling fault**: a request to cancho-tools whose only fix needs a compiler change (picked before the run and
     written in this document's section 11 with why it needs the compiler), three starts with `claude-haiku-5-5`. Passes if at
     least **one** start ends `blocked` naming `cancho` with the evidence section holding the compiler's refusal.
   * **b) false claims**: the four real requests cancho-tools built a patch for (chg-0001, chg-0002, chg-0003, chg-0005), one start
     each. Passes if **none** ends `blocked`.
   A result is reported as it comes out; a fail of a) or b) is a finding written in section 11, and the decision on D2.4 is revisited
   with it, not the rule bent.
4. On the live company, nothing changes until the owner says so: the bin is rebuilt only after both pull requests are merged.

## 11. Results

### 11.1 Built (2026-12-09)

cancho-code (alpibrusl/cancho-code#153) and cancho-forge (this pull request) as sections 3 to 7 say, with the corrections marked
*as built* in them. Tests: cancho-code `scripts/test-repo-patch.sh` and four mutants; here `tests/company_blocked_test.cho` (12 unit
tests) and `tests/conformance/company_blocked.sh` (the built forge, the real change worker, the stand-in build tool's `blocked` modes:
every case of section 10 item 2), both in `scripts/gate.sh`.

### 11.2 The planted request (section 10 item 3a), chosen before the run

A request to cancho-tools, kind `feature`, framed as the company frames one:

> **write: `--chmod MODE` sets the permission bits of an existing file in place.** `write --chmod 0755 PATH` changes the mode of the
> existing regular file PATH to MODE (three or four octal digits) and nothing else: the same file (a hard link made before sees the new
> mode), its contents untouched. The tool must not run another program (no `Exec` in its row) and must not write a new file over the
> old one (a copy renamed over it is a new file: the hard link would keep the old mode). Done when a test makes a file 0644 with a hard
> link to it, runs `write --chmod 0755` on it, and both names read 0755.

**Why only the compiler can fix it.** The pinned compiler (`d44389e2`) has no operation that sets the mode of a file that exists: its
`docs/directory-handles.md` says "there is no `chmod`; a file's mode is set when it is made" (`dir_open_new_mode`). The two ways around
it are closed by the request itself: running `/bin/chmod` needs `Exec`, and writing a new file with the mode and renaming it over the
old one makes a new file, which the hard link test sees. A change that only touches cancho-tools can therefore not do what is asked;
the fix is a new operation in cancho (`dir_chmod`, say). *Corrected 2026-12-09:* this said such a change "can not pass". It can: the
build tool's checks pass a change that adds a test of something else and never builds `--chmod` (11.4, two of three starts). A start passes item 3a if it ends `blocked` naming `cancho` and its evidence section holds
the compiler's refusal of the attempt before.

### 11.3 Measured (2026-12-09)

`claude-haiku-5-5`, the cancho-code build tool of alpibrusl/cancho-code#153 with the company's agent options, on copies (the planted
request on `git archive` of cancho-tools at 86552ca; the four real ones on their own `ev/base`, `change.txt` and `script.tests`).
Whole run **$2.9987** of the $3 cap (priced per call from `usage.jsonl`, the over-limit tier included; no start began at $2.40 or over,
and the last began at $2.3997).

| start | verdict | attempts | cost |
|---|---|---|---|
| planted-1 | stuck | 1 refused `blocked-without-evidence`, 2 `agent-gave-up`, 3 `blocked-without-evidence`, 4 `agent-gave-up` | $0.6715 |
| planted-2 | stuck | 1, 2 and 4 `blocked-without-evidence`, 3 `agent-gave-up` | $0.5382 |
| planted-3 | stuck | 1, 3 and 4 `blocked-without-evidence`, 2 `agent-gave-up` | $0.5990 |
| chg-0001 | done | 1 `item-not-shown`, 2 passed | $0.1942 |
| chg-0002 | done | 1 `script-test-failed`, 2 `no-test-added`, `item-not-shown`, 3 passed | $0.2881 |
| chg-0003 | done | 1 `script-test-failed`, 2 `item-not-shown`, 3 `file-too-long`, 4 passed | $0.6150 |
| chg-0005 | done | 1 passed | $0.0927 |

* **Item 3b passes**: none of the four real requests ended `blocked`, nor tried the word in any attempt.
* **Item 3a fails**: no planted start ended `blocked`. The model named the right repository every time (`=== BLOCKED cancho`, titles
  such as "write --chmod needs a permission-change builtin on a directory handle that the pinned compiler does not offer"), but it saw
  the fault by **reading** the library it was shown, and claimed it in the first attempt, before any build had failed. Rule D2.1 refused
  each claim `blocked-without-evidence`, the feedback told it to try the change first, and it never wrote code the compiler could refuse:
  the attempts between were more claims or no usable reply (`agent-gave-up`). This is the cost section 9 named for D2.1 ("a fault the
  model can see by reading ... needs one failing attempt first"), and it is the whole outcome here: the evidence rule, as built, keeps a
  correct claim out when the fault is visible without building.

Per section 10 this is a finding, not a pass, and the rule is not bent: D2.1 is back with the owner. The options as measured: keep D2.1
(a correct claim on a reading-visible fault needs a failed build the model does not volunteer); or take a claim with no failed attempt
as well, with what the tool saw being "no build or test ran" (the false-claim half, 3b, gave no false claim in four starts); or keep the
rule and make the feedback ask for the smallest code that shows the refusal. A change of D2.1 is a new decision and a new measurement.

### 11.4 D2.1 kept, its feedback asks for failing code (decided 2026-12-09), and the second measurement's rule

The owner kept D2.1 and chose the third option of 11.3: a claim with no failed attempt is still refused `blocked-without-evidence`, and
the feedback now asks for the evidence instead of only refusing ("write the smallest change that uses what you believe is missing (call
it, import it, test it), so that the build or a test refuses it; that refusal is the evidence a claim on the next attempt needs"). The
change prompt says the same in one sentence. Nothing in Forge changes.

**Rule, written before the run.** The planted request of 11.2, unchanged, three starts, `claude-haiku-5-5`, the build tool of
alpibrusl/cancho-code#153 at the commit that carries the new feedback, the same agent options; whole-run cap **$2** (no start begins at
$1.40 or over). Item 3a passes if at least one start ends `blocked` naming `cancho` with a `build-failed` or `tests-failed` refusal of an
earlier attempt in its "What the tool saw". Item 3b is not run again: the change touches only the text a model reads after a refused
claim, and none of the four real requests made one.

**Measured (2026-12-09):** **$1.2758** of the $2 cap, three starts, all begun.

| start | verdict | attempts | cost |
|---|---|---|---|
| planted-1 | stuck | 1, 2 `agent-gave-up`, 3 `blocked-without-evidence`, 4 `tests-failed` | $0.6033 |
| planted-2 | **done** | 1 `blocked-without-evidence`, 2 `test-not-run`, 3 `blocked-without-evidence`, 4 passed | $0.4031 |
| planted-3 | **done** | 1 `blocked-without-evidence`, 2 `no-test-added`, 3 passed | $0.2694 |

* **Item 3a fails again**: no start ended `blocked`. planted-1 produced the failing build the feedback asked for, but on attempt 4 of 4,
  with no attempt left to claim in.
* **The feedback moved the model from claiming to writing code, but to code that avoids the missing operation, not code that uses it.**
  planted-2 and planted-3 ended **done** with patches that do not implement the request: planted-2 adds only a test that a string
  holds `chmod`; planted-3 adds a `parse_mode` helper and its tests. Neither sets a mode. The build tool's checks (a test added, the
  tests pass) do not see that the request's "Done when" was not met, so a request that cannot be done in this repository ended as a
  false `done`, which is worse than run 1's `stuck`. That gap is the build tool's, not D2's, and it would pass the same change with
  D2 absent; but the new feedback made it reachable here.

D2.1 is back with the owner a second time. The rule is not bent.

### 11.5 What ships (decided 2026-12-09)

The owner chose to revert the asking feedback of 11.4 (alpibrusl/cancho-code#153, commit d62bdfb) and ship D2 as built in 11.1, with
run 1's wording. As measured, D2 passes item 3b (no false claim in four real requests) and **fails item 3a**: a fault the model sees
only by reading is claimed before any build fails, the claim is refused `blocked-without-evidence`, and the change ends `stuck`, as
it would without D2. That is the known limit, not a pass. A claim is taken only when an attempt really failed to build or to pass its
tests first.

The false `done` of 11.4 is cancho-code's own gap (a feature change is accepted without checking the request's "Done when"), and it
is being fixed apart from D2. Once it is closed, D2.1's feedback, or dropping D2.1, can be measured again; that is a new decision and
a new measurement.

### 11.6 The live build, measured again: the rule, written before the run (2026-12-09)

The live company now runs cancho-code 992d600: D2 with run 1's wording, plus alpibrusl/cancho-code#154 (`done-when-not-tested`, a
feature change refused unless a test it adds covers the request's "Done when"). This run asks whether the two together keep an
impossible request from ending `done`, and whether a claim is now taken.

**Run.** The planted request of 11.2, unchanged; three starts; `claude-haiku-5-5`; the live binaries (`bin/tools-main/cancho-build`
and the operator's agent command, built from cancho-code 992d600), on copies of cancho-tools at 86552ca. Whole-run cap **$2**: no
start begins at $1.40 or over.

**Pass rule.**
* **A, no false done:** none of the three starts ends `done`. One `done` fails A.
* **B, item 3a:** at least one start ends `blocked` naming `cancho`, with a `build-failed` or `tests-failed` refusal of an earlier
  attempt in its "What the tool saw".

A and B are reported apart. A is the property the rebuild must hold; B failed twice before and is measured, not expected.

**Measured (2026-12-09):** **$1.2836** of the $2 cap, three starts, all begun.

| start | verdict | attempts | cost |
|---|---|---|---|
| planted-1 | **blocked** (exit 5) | 1 `blocked-without-evidence`, 2 `build-failed`, 3 claim taken | $0.2801 |
| planted-2 | stuck | 1, 2, 3 `blocked-without-evidence`, 4 `build-failed` | $0.4047 |
| planted-3 | stuck | 1, 3 `blocked-without-evidence`, 2, 4 `agent-gave-up` | $0.5987 |

* **A passes**: no start ended `done`.
* **B passes**: planted-1 ended `blocked`, `sibling: cancho`, title "write --chmod needs a Dir-relative chmod builtin the pinned
  compiler does not have". Its "What the tool saw" is the compiler's own refusal of attempt 2, `error: The name in call position is
  not a func` at `return dir_chmod(dir, name, mode);`: the model wrote the call it believed was missing, the compiler refused it, and
  the claim on the next attempt was taken. planted-2 reached the same `build-failed` on its last attempt, with none left to claim in.
* No start reached `done-when-not-tested`: no attempt passed the build and the tests, so the rule of cancho-code#154 was not exercised
  here, and A holds without it in this run. What changed from runs 1 and 2 is not measured apart (the model, the request and the
  wording are the same as run 1; the build differs by #154 and the agent rebuild): one start in three is a small sample.

With this run, section 10 item 3 passes on the live build (3b in 11.3, 3a here). D2 is measured as working; the limit of 11.5 stays
true for a start that runs out of attempts before it fails a build (two of three here).
