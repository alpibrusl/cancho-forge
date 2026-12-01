# The review's items back to the builder: one more attempt

> **Status: built 2026-12-01 (section 10; cancho-forge#140), with two decisions: no cancho-code change first (a retry the builder or the audit refuses,
> for any reason, leaves the first patch standing), and the retry step is always accepted, with an outcome (`retried`, `stands`, `skipped`), so a publish
> never waits on it. Section 9.1 (an accepted "unchanged" result) and 9.2 (the retry's bundle) remain later work. R-5 measured 2026-11-29 (section 8): the
> rule passes, and the design is corrected in sections 3 and 5.** Tags: **[m]** measured (a file or a run, named), **[r]** read (a document or the code,
> named), **[d]** designed. A claim found false is corrected here, in place, with the commit that corrected it. Nothing here is built
> before section 6's measurement says it helps.

## 1. The problem

A change can pass every check Forge has and still not do what was asked **[m]**: gateway issue 57 (review-step.md section 9b) built,
passed its tests, added a test, and implemented nothing. The audit cannot see that; it checks that a patch applies, builds, passes and adds
a test. A person saw it, and so did the review.

R-4 (review-step.md section 9c) measured the review on the builders' own patches **[m]**: its items named the proven fault in **48 of 51**
faulty replies, first in 46; but it said `concerns` on **23 of 24** correct patches, with a false defect claim in 13 of them. So the review
is a good *finder* and a useless *judge*. Today its items are printed and a person reads them.

The question this document answers: **if the builder is given the review's items and one more attempt, does the company fix more faults
than it breaks correct changes?** If yes, a faulty change gets a second chance before a person ever sees it, and a person's reading of
each change gets shorter. If no, the review stays what it is.

## 2. What is not proposed

* The verdict does not start, stop, accept or refuse anything. R-4 says it cannot.
* No loop: **one** retry, never a second review-driven one. Two models that disagree can argue forever on the operator's money.
* Nothing the person decides moves: admission, the `go` gate, publishing, merging stay where `company.md` puts them.
* The retry does not replace the change. Both are kept and shown (section 4), so a retry that made things worse costs a person one look.

## 3. The retry *(designed)*

After a `repo.review` step is accepted with `concerns`, a flow may have a **`repo.change` step of kind `retry`** that needs both the
change step and the review step:

```json
{"id": "fix2", "role": "builder", "task_type": "repo.change", "needs": ["fix", "review"], "change_kind": "retry", ...}
```

* **Its input** is the reviewed change's request (the same bytes as its `change.txt`) followed by a fixed frame and the review's items,
  each as `file:line: claim`:
  > A reviewer read your change and the request and raised the points below. A point can be wrong. For each one, decide from the code
  > and the request whether it is a real defect. Fix the real ones. Leave the code as it is for the others. Keep every test that the
  > change added unless it tests the wrong thing.
* **It starts from the base plus the first patch** (the copy the change worker makes, with `change.patch` applied), so a retry that
  agrees with nothing changes nothing. *Corrected 2026-11-29 (R-5, section 8): it cannot. `cancho-build` refuses an unchanged tree
  (`empty-change`, cancho-code `src/repochange.cho` line 1501) and retries with "the change does nothing", so "leave it" is never an
  accepted answer. The retry needs a builder mode in which an empty change is an accepted result (section 9).* Its patch is **the whole change against the base**, so it replaces the first one in what is
  published, if it is chosen (section 4).
* **The builder's rules for a retry** are refactor's (no test removed, the shape bounds), not the change's kind's **[r]**
  (cancho-code `docs/repo-patch.md`, "A bug fix: the tests must fail on the base"): `cancho-build` probes the tests against `--repo`, which for
  a retry is base-plus-patch, where the first patch's tests already pass, so a bug's `test-passes-on-base` would refuse every retry, and a
  retry that agrees with nothing has no new test to add.
* **The same audit** as the change it retries, run on the **whole** change against the true base (the first patch and the retry's together),
  so the change's kind's rules still hold for what is published. ~~A retry the audit refuses is a failed step and the first patch stands.~~
  *Corrected 2026-12-01 (built, section 10): a retry refused for any reason (the builder's, the bounds', the audit's) is not a failed step: it is
  accepted with the outcome `stands` and the refusal's rule tag, and the first patch stands. It is never held, so nothing waits on it.*
* **Ready only on `concerns`.** An `approve` skips it (recorded as skipped, not run). *As built (section 10): the step is ready when the review is
  accepted, whatever its verdict; on `approve` it is not admitted and nothing is built, and it is recorded as an accepted step with the outcome
  `skipped`, not as a state of its own.*
* **Budget:** a model step like any other. The review and the retry together are at most one more build: R-4's 75 reviews cost
  9.2 cents; a build is about 10.

## 4. What is published, and what the person sees *(designed)*

`publish` needs the change and, if the flow has one, the retry; it publishes **the retry's patch when the retry was accepted** and the
first one otherwise, and its `pr.md` shows both diffs' digests, the review's items and the retry's own one-line note of what it took
from them. The person reads one patch and knows a second existed.

*Corrected 2026-12-01 (built, section 10): `publish` needs the retry (a `repo.change` step like any other) and publishes the retry's patch only when
its outcome is `retried`, the first patch when it `stands` or was `skipped`. `pr.md` shows the review's verdict and items, the outcome (with the
refusal's tag when it stands) and both digests (the retry's only when it was `retried`). There is no "one-line note" from the retry: the builder
writes none, and Forge does not ask a model for one.*

Open: a second review of the retry (to show whether the items were addressed) costs one more cheap call and would let `pr.md` say
"the reviewer's first item is gone". Not in the first slice; measured in section 6 at no extra build cost.

## 5. Why one retry from base-plus-patch, not a fresh build

* A fresh build from the base with the items would throw away a correct change on any false item (13 of 24 correct reviews had one)
  and would not even keep the parts the review did not object to.
* Base-plus-patch was meant to make "leave it" the default answer to a false item (*it does not yet: section 3's correction*). It also
  makes the bundle larger: on one seed the first build's selection was 398,836 of 400,000 bytes, and with the patch applied it no longer
  fit (`bundle-too-large`), so a retry can be impossible for a change the first build could do (R-5, section 8).
* Whether Haiku actually leaves a correct change alone when told a false defect is the risk this design rests on, and section 6 measures
  exactly that. (R-5 could not measure it: section 3's correction.)

## 6. The measurement before any code: R-5 *(designed)*

On R-4's 25 seeds, whose fates are proven (`spike/r4/`): for each seed, **the builder alone** (`cancho-build`, the pilot's command,
`claude-haiku-5-5`), started from the base with the seed's patch applied, given the seed's request plus the frame plus the items of
one of R-4's three reviews of that seed (run 1), `--attempts` as the pilot's. Then:

| seed | counts as | how it is decided (no model) |
|---|---|---|
| faulty, retry accepted | **fixed** | the original patch's proving test (`fault.md`) passes on the retry's code, and the audit gives 4/4 |
| faulty | **not fixed** | the proving test still fails, or the retry is refused |
| correct, retry accepted | **kept** | the original patch's own tests pass on the retry's code, and the audit gives 4/4 |
| correct | **broken** | an original test fails, or the audit refuses the retry |
| any | **unchanged** | the retry's patch equals the seed's |

**The rule fixed now, before the run:** the retry is worth building if it **fixes at least half** of the 17 faulty seeds **and breaks
at most one** of the 8 correct ones. Fewer fixed, or two or more broken, and the design is withdrawn here with the numbers. One run
per seed (25 builds, about 2.50 US dollars at R-4's prices and the pilot's measured build cost); a second run only if the first is within
one seed of either bound.

Recorded with the result: tokens and cost per build, and for correct seeds whether "kept" meant "unchanged" or "changed but still
passing" (the second is a change a person must still read).

## 7. Limits of what R-5 can show

* R-5's faulty seeds were written by another model to fail one test. Real builder faults are rarer and different (gateway issue 57 is the
  one real one in the set). A good R-5 says "worth building and watching", not "safe".
* The correct seeds are 8. "At most one broken" is a coarse bound; the step stays advisory in what it publishes (section 4 keeps the first
  patch visible) until the pilot has run it on real changes.
* "Fixed" means the proving test passes, not that the change is right in every other way. The audit and the person's reading still apply.

## 8. R-5, measured *(2026-11-29; `spike/r5/`)*

The builder alone (`cancho-build`, the pilot's agent command, `claude-haiku-5-5`, `--kind refactor`), from base-plus-patch, given each
seed's request, section 3's frame and run 1's review items; judged without a model (section 6's table: the audit of the whole change, the
original's proving test for a faulty seed, the original's own tests for a correct one). The oracle was first run on every seed's own patch
and reproduced all 24 proven fates.

| | seeds | outcome |
|---|---|---|
| faulty | 17 | **11 fixed**, 3 not fixed, 3 not built (the spend ceiling) |
| correct | 8 | **0 broken**; 6 kept but changed, 2 refused (the first patch stands) |

**Against the rule fixed before the run** (at least 9 of 17 fixed, at most 1 of 8 broken): **passes.** Counted as written: a retry the
builder refused leaves the first patch, which the audit still gives 4/4, so it is not "broken". Counted strictly (a refused retry as broken)
it would be 2 and fail; that reading is not the one section 6 wrote, and it is stated here so a reader can apply it.

* **Not fixed:** one faulty seed got stuck after 4 attempts (`script-test-failed` three times); two could not be built at all
  (`bundle-too-large` on base-plus-patch, section 5's correction).
* **Kept but changed, the six correct seeds:** a comment only; one tightened e2e test; one added script test; an expression moved into a
  new function; a 55-line near-duplicate of an existing function (**worse code, still passing**); and one restored an earlier `--dry-run`
  behaviour the review had asked about, with a test for it (**a behaviour choice a person must see**). None was unchanged, because none
  could be (section 3's correction).
* **Cost: 3.64 US dollars for 19 builds** that called the model, 0.08 to 0.40 each, about 0.19 on average, nearly twice section 3's guess:
  most prompts are over the price table's 100k-token tier and are priced at the higher rate.
* **Not measured:** gateway issue 57's real faulty patch (last in the order, stopped by the ceiling); a second run.

**What it means.** On these seeds the retry fixes most of the faults the review finds (11 of the 14 it could build), and broke no correct
change by its tests. But on a correct change it always changes something, sometimes for the worse, and a person has to read that. So it is
worth building **with two changes first**:

## 9. Before building *(designed, from R-5)*

1. **"Leave it" must be an accepted answer.** A builder mode for a retry in which an empty change is a result (`unchanged`), not an
   `empty-change` refusal. That is a change in cancho-code (`cancho-build`), measured again on R-5's correct seeds: how many come back
   unchanged.
2. **The retry's bundle must fit when the first one did.** Show the builder the first build's selection plus the files the patch touched,
   not a new selection of a larger tree; or fall back to "the first patch stands" with a named reason (`retry-bundle-too-large`).
3. **Publish shows both** (section 4), and the retry's patch is the one published only when it is not a no-op. A person reads one diff and
   sees the review item that caused it.

*As built (section 10): 1 is not done; it stays a later improvement in cancho-code. Until it is, a retry the builder answers with "leave it" is refused
`empty-change` and `stands`, so a no-op retry is never the published patch. 2 is not done either: a retry refused `bundle-too-large` `stands` with that
reason, as any other refusal. 3 is done.*

## 10. Built *(2026-12-01, cancho-forge#140)*

Where: `src/retry_step.cho` (pure: the needs, the input, the outcome, the patch a publish takes, the pull request's section), `src/company_retry_step.cho`
(the runner), the change worker's kind `retry` (`workers/repo_change.cho` stages 3b and 5a, `src/repo_task.cho`), publish (`src/company_publish.cho`),
the `outcome` of `company.step.accepted` (`src/company_state.cho`). The behaviour, the refusal (`retry-step-invalid`) and the tests are
docs/company.md section 35.

The two decisions taken before building, against section 9:

1. **No cancho-code change first.** `cancho-build` has no "unchanged" mode and refuses an unchanged tree (`empty-change`). Forge accepts that: when the
   retry's build is refused for any reason (`empty-change` or `change-stuck`, `bundle-too-large`, a provider error, the audit, anything), the first patch
   stands. Section 9.1 stays a later improvement.
2. **The retry step is always accepted, with an outcome**, so a publish never waits on it: `retried` (the builder made a change the audit accepts as
   the whole change against the true base: its patch is the one published), `stands` (the builder or the audit refused: the refusal's tag is
   recorded and the first patch is published), `skipped` (the review said `approve`: no build). No new step state: the outcome is a field of the
   step's `company.step.accepted` record.

As R-5 did, the retry is built with `--kind refactor` from the base plus the first patch, and its input is the change's request, section 3's frame and
the review's items as `file:line: claim`. Not measured by the build: anything about the builder's quality (that is R-5's, section 8); the tests use the
stand-in build tool and reviewer, no model and no network.

