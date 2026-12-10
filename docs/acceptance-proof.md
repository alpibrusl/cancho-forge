# The acceptance proof: what lets Forge merge its own pull request

*Designed 2026-12-10, during the backlog trial ([`backlog-trial.md`](backlog-trial.md)). Nothing here is built, and nothing is
built until that trial has ended (2026-12-23 at the latest): the trial forbids changing Forge while it runs. Section 6's pass rule is
fixed here, before any code.*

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

## 3. The design

### 3.1 The item

`acceptance`: the pull request's head, merged onto the current base, passes the change's **acceptance proof**. The proof is a test
that:

1. **was fixed before the change began.** Its sha256 is in the company journal before the change step is admitted (a new record,
   `company.change.proof`), so it cannot be adjusted to fit a patch.
2. **fails on the base commit.** Forge runs it there and records the failure. A proof that passes on the base is refused
   (`proof-passes-on-base`): it tests nothing.
3. **was never shown to the worker.** It is stored in the company directory under `proofs/<change>/`, outside every work tree. It is
   not in the brief, the request, the repository or any file the worker's step can read (the step's `Fs` root does not reach it).
   This is the property that makes it independent. The worker can still read the issue's "done when", which the proof checks.

### 3.2 Where the proof comes from

| source | when | who writes it |
|---|---|---|
| the filer | an issue filed by an agent (the trial's finders, a future `audit` agent) | the agent that found the defect, as in the trial. Its issue and its proof are filed together; the proof goes to `proofs/`, the issue to GitHub |
| the proof step | any other issue (a person's) | a new step, `repo.proof`, before `repo.change`. A model gets the issue and the base, **not** a patch or any later context, and writes a test that must fail on the base. Its own context, as the review's. |
| none | the proof step fails or is refused | the pull request is opened as today and waits for a person (`merge-evidence-missing`, item `acceptance`). Nothing is lost; the trial's flow is the fallback |

The proof step runs once per change, before the builder. Running it on the base is how it shows it tests the defect.

### 3.3 The merge

With `acceptance` in the policy's `require`, a pull request is mergeable by policy when, against its head merged onto the current base:

* `acceptance`: the proof passes;
* `gate`: the repository's CI is green, every required check;
* everything else in [`autonomy.md`](autonomy.md) section 4 (authority not widened, nothing protected touched, size, budget, same
  head).

A base that moved since the change was made is not a refusal here, as it was for chg-0012's pull request (`pr-base-moved`): the
proof and the gate are run on the head merged onto the new base. If that merge has conflicts, the pull request waits for a person
(`merge-conflict`).

How the merge happens is unchanged from [`autonomy.md`](autonomy.md): Forge writes the status `forge/evidence` and GitHub merges.
Forge never holds a token that can push to `main`.

After the merge, the proof is committed to the repository's tests in a follow-up commit by Forge, so the defect stays fixed. Once a
change is merged, its proof has nothing left to hide.

### 3.4 What stays with a person

* Any pull request without a proof, with a failed or refused proof, or with a red check: it waits, as every pull request does today.
* The policy, which repositories have `acceptance` in `require`, and the operator grant for `repo.proof`.
* Reverting a merge. Forge never reverts on its own; a revert inside the trial window of section 6 counts against it.

### 3.5 Refusals *(designed)*

| tag | meaning |
|---|---|
| `proof-missing` | the step needs a proof and the change has none recorded |
| `proof-passes-on-base` | the proof passes on the base commit, so it does not test the defect |
| `proof-changed` | the proof's bytes are not those whose sha256 the journal recorded |
| `proof-unreadable` | the proof's file is not a test the repository's harness can run |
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
* **Cost.** One more model step per change (the proof step), and one more test run per pull request. Section 6 measures it.

## 5. Build order (after the trial)

1. `company.change.proof`, the `proofs/` directory, and the base run (`proof-passes-on-base`): proofs from the filer only.
2. The `acceptance` item in the merge policy and the `forge/evidence` status ([`autonomy.md`](autonomy.md) section 4 builds the rest).
3. `repo.proof`, the proof step, for issues that come without one.

## 6. How it is measured, and the pass rule

Fixed now, before any code.

**M1, replay.** The trial's proofs and pull requests, as recorded in `cancho-company/trial/`, run through the built gate. Pass: the gate
would merge exactly the pull requests the trial merged and refuse exactly the ones it did not, for the same reason.

**M2, the proof step against the filer.** For each of the trial's 19 issues, the proof step writes a proof from the issue alone.
Pass: at least 15 of 19 fail on the base commit; on the trial's pull requests, each such proof agrees with the finder's proof (both
pass or both fail) on at least 90% of the pull requests where both exist; and no proof passes on a pull request whose finder's
proof fails.

**M3, live.** A new set of at least 10 issues filed by a person (not an agent), with `acceptance` in the policy, Forge merging. Pass:
no merge is reverted or found wrong within 14 days; at least half the merged pull requests merged with no person's act; the proof
step costs at most 10 cents per change on average.

A failure of any of the three is recorded here, in place, and the item stays a person's until it passes.
