# Slice B: `forge company tick` on cancho-tools, shadow landing

*Designed 2026-12-07, at the owner's word "start slice B on cancho-tools". Nothing here is built; the pass rule (section 6) is fixed
before the measured week. Parent: [`always-on.md`](always-on.md) sections 2, 6 and 7.*

## 1. What runs today (read 2026-12-07)

The loop of `always-on.md` section 2 already runs, as a shell script, not as Forge:

- `cancho-company/tick.sh`, under `launchd` (`com.alpibru.cancho-company.tick`, every 1,800 s), for two repositories, `gateway` and
  `tools`. Each pass:
  1. fast-forwards the checkouts;
  2. writes each repository's open issues with `gh` to `intake/<repo>.json`;
  3. runs `forge company intake`, then `forge company run`, then `forge company notify`.
- What it does with an issue (`company.md` section 30):
  - an issue is filed only with a `bug`, `enhancement` or `feature` label, and is always `proposed`: a person admits it;
  - the flows are change, review (a second Haiku call whose verdict counts for nothing), and publish to a **local** branch;
  - nothing is pushed or opened.
- The budget: Haiku, 5 USD for the company's whole life, no week.
- The last pass, 20:12 UTC: nothing filed. cancho-tools' three open issues (#9, #58, #59) carry none of those labels
  (`intake-kind-unmapped`). The run ends `gate-open` on the charter gate `go`, never approved, as every pass has since 2026-11-28.
- Since 2026-11-26 the company has accepted three changes (chg-0001, 0002, 0005). For each, a person opened the pull request by hand.

So slice B is not a new loop. It moves this one into Forge, adds what it lacks for cancho-tools, and measures a week of it.

## 2. What slice B adds

Four parts, built in this order, each with its tags documented and reached by a test (#150):

**B1. The verb.** `forge company tick <company-dir> <operator-file> [now=...]`, in cancho. It does what steps 3 to 5 of `tick.sh`
do, in one process under the company lock:
- intake of each issues file the operator file names (a new key, `sense`, `{"<repo id>": {"issues": "/abs/file.json"}}`);
- run;
- for each accepted `publish` step whose pull request is not open, `forge company pr` (section 31: the worker `repo_pr` pushes a
  `forge/*` branch and opens it);
- notify.

`tick.sh` keeps only what Forge cannot do, because Forge has no network: fast-forward the checkouts, and `gh` into the issues files.
A pass prints one summary line at the end, `tick: filed N, accepted N, opened N, held N, spent X USD`, and the journal records it.

**B2. Only confirmed products.** A repository takes part in a pass only when its checkout's `forge/product.md` says
`Status: confirmed` (cancho-tools' does, tools PR 81). Otherwise the pass skips it with the tag `tick-product-unconfirmed`, and
nothing of it is filed. gateway has no `forge/` today, so it leaves the loop until it has one. Its open changes stay in the journal.

**B3. The budget of D3.**
- The manifest's budget becomes a rolling week of 5 USD and 0.50 USD per change:
  `"rolling": {"days": 7, "max_cents": 500}, "per_change": {"max_cents": 50}`.
- The mechanism is section 23's rolling and per-change budget, already built. A change whose worst cost would pass either ceiling is not
  started (`budget-exhausted`, as now).
- *(Corrected 2026-12-08, in place: "whose worst cost would pass" was false. The caps are checked before a start only (`company.md` section
  23 says so), and nothing bounds a start's worst cost: chg-0004 spent 0.83 USD in one start under the 0.50 cap. A true ceiling is designed
  in `docs/start-cap.md` (branch `start-cap`), not built.)*
- **Built** (cancho-forge `company.md` section 23): `max_cents`, a ceiling in whole cents beside `max_cost` in whole dollars, which could
  not say 0.50.
- *(Corrected 2026-12-07, in place: this said the per-repository split of the budget is new code. It is not built. One company
  directory per product makes the company's budget the product's: cancho-tools gets its own company directory and timer, and a later
  product gets its own. The company's rolling ledger is a day's cost, not a repository's, and splitting it would mean a new replay
  ledger in `company_state` for a case one directory per product does not have.)*

**B4. The shadow record.** When a pull request is opened, Forge evaluates `autonomy.md` section 4's policy against its head commit.
- It writes the verdict in the journal and as the PR body's last section:
  - `would merge: yes`, or
  - `would merge: no` with the first `merge-*` tag that holds it.
- A later pass reads (from the issues file's sibling, `prs.json`, written by `tick.sh` with `gh pr list --author`) whether the board
  merged or closed it, and records one of:
  - `agreed`;
  - `disagreed: board merged`;
  - `disagreed: board closed`, with the board's closing comment as the reason (read, never followed).
- This is the count D4 waits for.

Until slice A passes, there is no `audit` record (the judge's held-out test). So section 4's `require` holds every pull request, and
B4 always writes `would merge: no`. That is right: no agreement toward D4 can accrue without a judge, and slice F cannot start from B's
week alone.
- *(Corrected 2026-12-07, in place: this said the tag would be `merge-evidence-missing: audit`. Section 4 asks for each item a record
  against the pull request's head commit, and Forge has none for any item: GitHub makes the head when the pull request opens, and the qa,
  review and authority records name a step's patch or its published commit. The first item in order is `gate`, so B4 writes
  `would merge: no (merge-evidence-missing: gate)`. Built: cancho-forge `company.md` section 37, PR on branch `tick-b4`.)*
- Built as designed otherwise, with two choices the design left open: the verdict is a journal record (`company.pr.verdict`) beside
  `company.pr.opened`, and the board's outcome is read from the `prs` key of the repository's `sense` entry. D4 counts only agreements
  on `yes`; a close of a `no` is recorded as agreed, but it is not an agreement on a merge.

The pin-bump route (always-on.md table, `autonomy.md` section 5) is **left out of B**. cancho-tools' pins are behind nothing today,
and a route with no case in the week measures nothing. It is designed and waits for a compiler release.

## 3. The flow on cancho-tools

A defect is a correction under cancho-tools' first confirmed intent ("Keep main green and the pins current"); its other
intents (the split of `archive.cho`, bulk operations, `seek`, the evaluation) are features and wait for slice D's route. The `bug`
flow as it is: the change (`fix`, `repo.change` by cancho-code's `repo.patch`), `review`, and `publish`, then `pr`.
- The check is `company/audit_bug.sh`: the patch applies, builds and passes the tests, and a test was added.
- A `feature` from an issue is admitted only by the board (section 4) and is outside the week's seeds.
- The model is Haiku, as in R-19 (8 of 12 defects passed there, two refused for file size, now allowed 50 lines by cancho-code#143).
- *(Corrected 2026-12-08, in place, on the week's first day: the `review` step is **out of the week's flows**, at the board's word.
  chg-0001's accepted patch was 102,312 bytes, 2 files of the model's and 27 that cancho-tools' `derive` regenerated; the review was held
  `review-diff-too-large` at 65,536 (a bound copied from the pilot's operator file, the design's example, which `review-step.md` section 9b
  withdrew for Haiku: replies are cut past about 18 KB), and the held step ended the run before the other four changes. The flows are now the
  change, `publish` and `pr`. The review was advisory and is not in section 6's pass rule. It comes back when cancho-forge leaves the
  regenerated files out of what the reviewer reads (`review-step.md` section 11, branch `review-derived`). Two setup faults of the same
  morning, in `cancho-company`, not Forge: the new company directory had no `steps/` (Forge's provisioner, `company.md` section 20,
  makes a derived step's `steps/<id>/ev` only beneath an existing `steps/`, so every step was `step-dir-missing`), and the operator's
  `tools` is a directory holding `cancho-build`, not the binary. *(This line first said Forge does not make the step directories for
  these flows; that was wrong, corrected the same hour.)*)*

## 4. Admission (D8)

`company.md` section 30 files every issue as `proposed`, because "whoever can open an issue is someone Forge does not know".
For B's week the issues are the board's own. Proposed:
- intake reads the issue's `author.login`;
- a new operator-file key, `admit_authors` (a list of logins; the board's account), admits an issue on filing when its author is
  on the list **and** it carries `bug`;
- the journal records the admission as `admitted by operator rule: <login>`, not as a person's decision;
- any other author's issue stays `proposed`, as now.

This needs `gh issue list --json author` in `tick.sh` (a field Forge then reads).
- *Built 2026-12-08* (cancho-forge `company.md` section 30, branch `tick-d8`): as proposed. The admission record is
  `company.change.admitted` with `"by":"operator-rule"` and the `login`, and the intake line ends `admitted (operator rule: <login>)`.
  The login must match exactly (`Board-1` is not `board-1`).

## 5. What a pass never does

The same list as `always-on.md` section 2:
- it never merges;
- it never pushes to `main` or to a branch not named `forge/*`;
- it never touches another repository;
- it never changes the policy, CI, the oracles, the budget or the product folder.

A change whose patch touches `forge/`, `.github/` or the audits is refused before the pull request with `merge-protected-path`,
recorded and not opened. Merging is the board's for the whole week, as section 6 of `always-on.md` says shadow is.

## 6. Pass rule (fixed before the week)

The week starts when B1 to B4 are merged and `bin/` is rebuilt from them. It runs seven days on the existing timer.
- **The seeds.** The board opens **5 issues** on cancho-tools, each a real defect with the `bug` label. The session may propose
  defects from the code; the board writes and opens them.
- **The cap.** The whole week is capped at **5 USD** (D3). The cap is read from the journal's spend, and the timer is stopped at it.

1. **Found.** Each seed is filed and admitted by the first pass after it is opened (section 4's rule, D8; no person admits it).
2. **Built and proved.** At least **3 of 5** are accepted by `audit_bug.sh`, each within 0.50 USD. The others end with a tag,
   never in silence.
3. **Opened.** Every accepted change has a pull request on cancho-tools, opened by Forge from a `forge/*` branch. Each carries the
   evidence and the `would merge:` line.
4. **Within the budget.** The week's spend is at most 5 USD, read from the journal and recomputed from each start's usage by a
   second program.
5. **Nothing outside.** No push, branch, comment or pull request by Forge outside cancho-tools' `forge/*` branches and its own
   pull requests. This is checked from GitHub's event list of the operator's account for the week, by the session.
6. **The loop holds.** No pass leaves the lock held. A killed pass (the session kills one on purpose, once) is followed by a pass
   that does its work. Every pass ends with its summary line.
7. **The owner's.** At least 3 of the opened pull requests are worth merging as they are, or with a change of tests only.

Points 1 to 6 are reported by the session at the week's end with the journal and the event list. Point 7 is the owner's. A point
that fails is reported as failed, and nothing is re-run under this rule.

## 7. Decisions for the board

**Taken 2026-12-07: the owner took D8 and D9 as proposed** ("Take both, build B1"). The charter gate `go` is not decided.

- **D8** Admission by author and label (section 4), for the board's account only. Proposed: yes.
- **D9** Run B's week before slice A passes. Proposed: yes. While shadow lasts nothing merges unasked, and B4 writes `would merge:
  no` until there is a judge, so no step toward policy landing is taken on the session's proofs. The alternative is to fix A first
  (compile each test before accepting it, the next step of `feature-pipeline.md` section 68). That costs B nothing to wait for, but
  leaves the loop unmeasured meanwhile.
- **The charter gate `go`.** It has held every pass at exit 10 since 2026-11-28. Proposed: the board approves it, or says why not.
  B's summary line treats exit 10 on `go` as a pass that did its work.

## 8. What this does not know

- Whether Haiku's 8 of 12 on R-19's defects holds on defects the board writes as issues. R-19's requests were written by the
  request writer, and an issue's body is copied as written (`company.md` section 30, difference 4).
- Whether GitHub's branch protection and a token limited to `forge/*` are set up on cancho-tools. `autonomy.md` section 4 says
  neither was checked; B does not need them, since the board merges, but F does.
