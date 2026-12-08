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
not read it.

## 5. Forge: the claim checked, the draft written, the change held

When a `repo.change` step answers `change-blocked`, the runner, before it records anything else of the step:

1. reads `blocked.md` from the evidence (hash checked), takes `sibling:` and `title:`;
2. asks `product_siblings` of the step's repository's **checkout** (the operator row's `checkout`, its `forge/siblings.tsv`, what
   `forge product issue` reads; the checkout is `main`, so the file is the one the board merged):
   * `draft <repo>` or `open <repo>`: the claim is **taken** (step 3);
   * `siblings-missing`, `siblings-invalid`, `sibling-unknown`, `sibling-issues-closed`: the claim is **refused**: the step ends as
     `change-stuck` does today, and the refusal tag is recorded with it (`blocked: <tag>`), so a later look sees the model tried;
3. writes `steps/<id>/ev/issue.md`: the title, the body and the evidence section from `blocked.md`, then a footer Forge writes:
   which company, which change and its request (the issue link when intake filed it), the sibling's repository, and *"Drafted by Forge
   from a model's claim; a person read it before it was opened"* (the last clause true only once it is opened, section 6);
4. appends **`company.step.blocked`** `{task, sibling, repo, issue, sha256}` (`repo` the slug from `siblings.tsv`, `issue` the path of
   `issue.md`), after the step's `company.spend.recorded`;
5. the step is **held** with the tag **`blocked-on-sibling`**: no later run starts it, as a check-failed step is held today.

The spend of the start counts against the change's caps as any start does. A change may be blocked at most **twice** (a third claim
is refused `blocked-limit` and ends as `change-stuck`): a model that blames a sibling every time is stuck, not blocked.

## 6. The person: `issue:<step>`

* **Waiting.** `forge company waiting` lists `issue:<step> issue detail=<repo> <title>`, with the sentence *"A change says another
  repository is at fault; open the drafted issue there, or reject the claim."* `notify` sends it once like any item; the board shows the
  held change with the sibling and the path of `issue.md`.
* **Opened.** The person opens the issue in the sibling (by hand: Forge holds no token that could) and records
  `forge company decide <dir> issue:<step> approved <issue url>`. The URL must be `https://github.com/<repo>/issues/<n>` for the `repo`
  of the `company.step.blocked` record (`issue-url-invalid` otherwise, nothing written). The step stays held, now *on that issue*; the
  item leaves `waiting`, and the board shows the link.
* **Rejected.** `decide <dir> issue:<step> rejected <reason>`: the claim is wrong. The hold is lifted as a `change-stuck` start's is:
  the change goes back to what it waits on today (`retry:`, or `cap:` at its cap, or `abandon:`). A rejected claim is not drafted
  again for the same change and sibling: a second claim naming it is refused `blocked-rejected`.
* **Released.** A held change on an opened issue is started again by **`retry:<step>`**, which exists; the person decides when the
  sibling's fix has landed (D3 makes that a line on the board, not a decision). `abandon:<change>` ends it as before.

`issue:<step>` is accepted by `decide` only for a step whose last record is `company.step.blocked` and that has no decision yet
(`gate-unknown` otherwise), as `cap:` is.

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

*(none yet)*
