# Always on: Forge owns two products and reports to the board

> **Status: design, nothing built, nothing measured; the board's decisions taken (section 9).** Written 2026-12-07 at the owner's word ("lets do both tools and jpeg, so one
> maintains and evolves something that exists and the other starts a new repo"). What Forge does now is taken from `company.md`,
> `autonomy.md`, `feature-pipeline.md` and `product-folder.md` on `main` at f84351d. If this document and the code disagree, the code
> is right and this document is corrected in place.

## 1. What is asked

Forge takes a product and keeps it going without being started: it finds its own work (failures, issues, pins, the next feature),
does it, proves it, lands it, and reports to the owner **as a company reports to its board**. The owner sets the mission, the budget
and the rules, reads a report, and is asked only what only the board can decide.

Two products, chosen because a program, not a person, can judge almost all of their work:

| product | kind | why it is a good first one |
|---|---|---|
| `cancho-tools` (exists) | **maintain and evolve** | ten tools with JSON schemas and conformance gates; each tool has an incumbent (`grep`, `jq`, `tar`, ...) to compare with; CI runs in about 5 minutes on a computer; it has dependents (cancho-os pins it as `TOOLS_REF`, the stage agents use its MCP server), so its work is real: issues, pins, a red main, a dependent that needs a change |
| a JPEG decoder (new repository) | **start from a brief** | the work is endless and well cut: "the next family of pictures decodes bit-exact"; the judge is a second decoder (Pillow, libjpeg) on pictures generated for the purpose; nothing physical; and it comes back to the robot: cancho-os could decode its cameras' pictures instead of only checking their markers |

cancho-os is **not** one of them yet. It needs a board for most of its proof, one physical board shared by sessions, a person to cut
its power when it hangs, and a compiler edition (14) that Forge's pinned compiler does not know. Section 8 says what must hold first.

## 2. The loop

One verb, run by a timer on the operator's machine (`launchd` on the Mac today; any host later), does one pass and stops. It holds no
state of its own: everything is in the company directory and its journal, as now (`company.md` section 7), so a pass that is killed is
a pass that did nothing.

```
forge company tick <company-dir> <operator-file> [now=...]
```

A pass, in order; each part is a verb that exists or a slice of section 7:

1. **Sense.** The operator's timer writes what Forge cannot fetch (Forge has no network, `company.md` section 30): open issues, the
   last CI run of each owned repository's main and its conclusion, the pins of the dependents, the pinned compiler's newest release.
   Forge reads those files.
2. **Find work.** Each sensed thing becomes a change request or nothing, with the same writer and intake limits as now (sections 17,
   24, 30):
   - an issue with a label the product folder names (`forge/features/...`, `siblings.tsv`): **correction** or **feature**;
   - a red main: **incident** (#144), whose first step is a bisect to the commit, then a correction;
   - a pin behind: **pin bump** (#141, `autonomy.md` section 5);
   - nothing sensed and budget left: the **next feature** from the board's intents (section 4).
3. **Route.** A change gets a flow by its kind, never by a model's choice:

   | kind | flow | exists |
   |---|---|---|
   | correction | Specify, Vet, judge, build (`feature-pipeline.md` sections 63, 64) | stages yes; judge is the session's |
   | feature | Design, Cut, Specify, Vet, judge, build (sections 59 to 62) | the same |
   | pin bump | branch, bump, gate, dependents' gates (`autonomy.md` section 5) | designed |
   | incident | bisect, then correction | no |
   | split | a file over the builder's 2,000-line guard cut in two, behaviour unchanged, tests unchanged | no (R-19's two refusals) |

4. **Do.** One change at a time per repository, the steps run by `forge feature next` and the build tool, each start bounded by the
   change's share of the budget (section 5).
5. **Prove.** Only by programs that are not the doer: the held-out test from the judge stage, the repository's gate, the authority
   ceiling, mutants for the held-out test, and for JPEG the second decoder.
6. **Land.** By `autonomy.md` section 4's policy: Forge writes `forge/evidence`, GitHub merges. Section 6 says how it starts.
7. **Watch.** The next pass reads main's CI after a merge; red within one pass is reverted by Forge (a revert is a change that only
   removes a merge, and is itself landed by the policy), and the incident filed.
8. **Account.** Every start's cost is in the journal; the report (section 3) is made from the journal alone.

What a pass never does: change the policy, the registry, CI, the oracles, the budget or the board's intents (`autonomy.md` section 4,
"protected"); publish anything outside the owned repositories (a release, a post, a comment on another's repository).

## 3. The board report

A file Forge writes from the journal, once a week and when something needs the board, sent by the notifier that exists
(`company.md` section 34, `notify.md`). It holds:

- **Spent** against the budget, by product and by kind of work, and the cost of each merged change.
- **Landed**: each merge with its evidence (the records of section 2 step 5), and each revert.
- **Refused or stuck**: each change that did not land, with its refusal tag.
- **Health**: main's CI over the week, the pins, open issues by age.
- **Asked of the board**: only the kinds of section 4, each one question with its choices, and what waits on it.

Nothing in it is a model's account of itself: every line is a journal entry or a record of a program Forge ran.

### 3.1 The product's own folder, and its progress page

Each owned product has `forge/` (`product-folder.md`: `product.md`, `features/`, `siblings.tsv`), as cancho-os has since
cancho-os PR 187. **Neither cancho-tools nor cancho-jpeg has one yet**: writing it is the first change of slices B and D, made by a
person's hand like cancho-os's, since the folder holds the mission and the intents, which are the board's.

Forge keeps one more file there, its own: `forge/progress.json`, written at the end of every pass that changed something, from
the journal alone (the same rule as the report: no model's words in it). It holds what a visitor of the product can be shown:

- the intents in the board's order, each with its state (`next`, `in-progress`, `landed`, `stuck`) and its changes;
- every landed change: date, title, link to the pull request, and its evidence (gate green, held-out asserts, mutants killed,
  the authority row unchanged or widened);
- for cancho-jpeg, the conformance families of section 7.1, each with pictures decoded bit-exact out of pictures tried;
- health: main's CI over the last thirty days, the pins, the open issues by age.

The product's landing page draws it: a section "Built by Forge" with the intents as a progress track, the landed changes as a
timeline, and for cancho-jpeg a grid of the families. cancho-tools' site is made by its own cancho program (`dev/site`, in its
pages workflow), which then reads `forge/progress.json`; cancho-jpeg's page is new and made the same way. Forge's
`docs/feature-board.html` (feature-pipeline section 37) is the start of the drawing. The file changes through a pull request
like any other, and under section 6 it lands by policy: it is not a protected path.

What the page does not show is the board's: money, the questions asked of the board, and anything that is stuck for a reason
the board has not seen (decision D6).

## 4. What stays the board's

- The **mission and intents** of each product (`intents.md`): what to build next is chosen by Forge only among the intents the board
  wrote, in the board's order.
- The **budget**: a month's ceiling per product, and a ceiling per change.
- The **rules**: the merge policy, the registry, the oracles, the protected paths. A change to any of them is a change for the board,
  asked in words.
- **Outward acts**: a release, a post, a new repository, a licence, an outside service, anything that costs money outside the model
  budget.
- **New authority**: a tool or a capability a product did not have (an authority row that widens), since `autonomy.md` makes that
  never mergeable by policy.

**This changes a rule of epic #135** ("a person decides every act that leaves the company (a merge, ...)"): under this design a merge
inside the policy is not asked. That is decision D1 below; until the board takes it, step 6 of section 2 opens the pull request and
the board merges, as now.

### 4.1 Forge's own repositories: cancho-code and cancho-forge (D7, proposed)

cancho-code is Forge's hands (`repo.patch` writes every change Forge lands); cancho-forge is Forge. Changing them is
self-improvement, and the record says it already works by hand: of the `repo.patch` pull requests of the month to 2026-12-07
(cancho-code #122 to #143), all but two that were checked (#123, #134) cite Forge or one of its measured runs (R-13 to R-19,
`docs/request-writer.md`). The
risk is that Forge judges changes to its own judges: a change that loosens a check lets through the next change it should have
stopped. So the two are products with four rules no other product has:

1. **Forge proposes, the board merges.** D1 does not apply: no merge here is ever by policy, after any count of agreements.
   Epic #135's rule ("a person decides every act that leaves the company") stands for both. Forge's part is the finding (an
   issue filed from a failed run, with the run's evidence), the change and its proof, up to an open pull request.
2. **The previous release judges.** A change to either repository is built, gated and judged by the release the operator
   runs (the pinned `forge` and the pinned cancho-code build), never by the change itself, as a compiler is bootstrapped by
   the one before it. A change is used by Forge only once it is released and pinned, which is the board's act.
3. **Protected parts.** Forge does not write, and refuses a change that touches:
   - the gate scripts and CI workflows (`scripts/gate.sh`, `scripts/check_*.sh`, `scripts/test-repo-patch.sh` and its
     mutants, `.github/workflows/`);
   - the judges and the pass rules (`docs/` sections that fix a pass rule; the judge stage's role and oracles);
   - the money: the caps and the ledger rules;
   - the refusal tags (the refusals table of `docs/architecture.md`, cancho-code's documented tags);
   - the compiler pin (`.cancho-rev`, the pin in `cancho.toml`);
   - the committed effects reports (`docs/authority*.json`), and any change that widens a program's authority (section 4).

   The list is in each repository's `forge/product.md`, under "What it will not do", as decisions, not gaps. A change that
   touches one is refused before it reaches the board, with a rule tag (a name of the form `self-protected-path`, documented
   and tested when it is built, #150).
4. **In order.** cancho-code first, after slices A to F have run on cancho-tools: it has the strongest checks of the two
   (the `repo.patch` mutants in CI) and open issues of its own (cancho-code #148 to #151). cancho-forge last, and only after a
   month of cancho-code without a disagreement where Forge would have merged and the board would not.

What this does not settle: whether a finding Forge files against itself is worth the board's reading (the shadow stage's
reasons will show), and whether the protected list is complete (a path it misses is found by the board at review, and added).

## 5. Money

Each product has a month's ceiling and a ceiling per change; a start is not made whose worst cost is over what is left (the rule of
`agent-ask.sh` and `agent-cancho.sh`, moved into Forge). For scale, measured so far: a correction 0.06 USD (section 64), six
isochronous pieces 0.37 USD (section 62), eight camera pieces 0.59 USD (section 60). A first ceiling of a few dollars a week per
product is enough to learn from; the board sets it (D3).

## 6. Landing, in two stages

1. **Shadow.** Forge evaluates the policy and writes, in the report, what it **would** merge; the board merges or not. Each
   disagreement (Forge would merge, the board did not, or the other way) is recorded with the board's reason.
2. **Policy.** After a number of agreements the board fixes (D4), with no disagreement where Forge would have merged and the board
   would not, the `forge/evidence` status is turned on for that repository and the board stops being asked about merges there.

## 7. Slices, in order

Each slice: design in `docs/` first, a pass rule fixed before its measured run, every refusal tagged and tested (#150).

| slice | what | its pass rule measures |
|---|---|---|
| A | **The judge as a stage**: one question to a model that did not write the request, which writes a second implementation (Python, a test oracle), the held-out test from it, and runs mutants of the request's rules | on the camera steps already built (sections 54 to 64): its tests pass on the built code and kill the wrong variants the session's judge used |
| B | **`forge company tick`** with the correction and pin-bump routes, on cancho-tools, shadow landing | a week on cancho-tools with defects seeded as issues by the board: found, built, proved, a pull request each, within the budget, nothing outside the owned repository touched |
| C | **The board report** from the journal (#147 controller) | every number of the week's report recomputed from the journal by a second program |
| C2 | **The progress page**: `forge/progress.json` from the journal, and the landing page that draws it, on cancho-tools first | every number on the page recomputed from the journal by a second program; the page rebuilt on a pass that lands nothing changes nothing |
| D | **A new product from a brief**: `forge product new` makes the product folder, and the board creates the repository (an outward act); then the feature route on the JPEG brief | the first milestone (section 7.1) decodes bit-exact against Pillow on its picture set |
| E | **Incident and revert**: a red main bisected, reverted, corrected | on a red main the board causes on purpose in cancho-tools |
| F | **Policy landing** on cancho-tools, after D4's count | the agreements counted in the report |

B to F need A: without a judge that is Forge's, every proof in the loop is the session's.

### 7.1 The JPEG brief (the board's to accept, D2)

A pure cancho module set, no capability, edition 12 until Forge's compiler is moved on (the same bound as the camera pieces), that
decodes **baseline sequential JPEG** (SOF0) to pixels:

1. Markers and segments: SOI, APPn skipped, DQT, SOF0, DHT, SOS, DRI, EOI; refusals tagged for everything else.
2. Huffman decoding and the default tables for MJPEG (a camera's frames have no DHT: UVC's MJPEG uses the tables of the standard's
   annex K).
3. Dequantization and the inverse DCT, with the integer method stated, so the second decoder can be held to bit-exact.
4. Colour: greyscale and YCbCr at 4:4:4, 4:2:2 and 4:2:0, to RGB.
5. Restart intervals.

The judge's second implementation is Pillow (libjpeg underneath) with the same IDCT method. The pictures are **generated** (Pillow or
`cjpeg` over synthetic patterns at each setting); **never a camera's picture**, which shows a home. Progressive and arithmetic coding
are out.

## 8. Before cancho-os joins

- Forge's compiler moved to an edition the product uses, so Forge builds in the product, not beside it.
- A **bench stage**: a board held by one session at a time (a lock all sessions honour), a power relay the bench can cut, and the
  console recorded, so a hung board is reset without a person.
- A policy for code that reaches hardware (an Mmio bound, a write to a servo): never merged by policy; always the board's.

## 9. Decisions for the board

**Taken 2026-12-07: the owner accepted D1 to D5 as proposed.** Where the proposal named no number, the session filled one in; the
owner may change any of them, and a change is a decision recorded here.

| | taken |
|---|---|
| D1 | yes: inside the policy a merge is not asked, for cancho-tools and the JPEG repository, after the shadow stage; epic #135's rule stands for every other repository |
| D2 | the brief of section 7.1; the repository `alpibrusl/cancho-jpeg`, public, EUPL-1.2 like cancho-tools; the owner creates it (or tells the session to) |
| D3 | 5 USD a week per product (about 20 a month), 0.50 USD per change; the ceiling of a measured run of a slice is set in its own rule |
| D4 | 10 changes in a row where Forge and the board agree, none where Forge would merge and the board would not |
| D5 | the operator's Mac, under `launchd`, until the loop has run a month |
| D6 | *open*: whether the progress page shows money (the cost of each landed change, the month's spend). Proposed: no; the board report keeps it |
| D7 | *proposed 2026-12-07, at the owner's word*: Forge on its own repositories, cancho-code then cancho-forge, under the four rules of section 4.1 (the board merges, the previous release judges, protected parts, in order) |

As proposed:

- **D1** Merges inside the policy are not asked (section 4), changing epic #135's rule for these two repositories, after shadow
  landing (section 6).
- **D2** The JPEG product: its brief (section 7.1), the repository's name and its licence (the same as cancho-tools' is proposed).
  Creating the repository is the board's act.
- **D3** The budget: a month's ceiling per product and per change.
- **D4** How many agreements in shadow before policy landing.
- **D5** Where the timer runs: the operator's Mac (now), or a host (EU, `Hetzner` or `OVHcloud` first).

## 10. What this document does not know

- Whether the stages write good features for cancho-tools, whose code is larger and older than the camera pieces (R-19: 8 of 12
  defects, two refused for file size).
- Whether a judge stage on a model writes tests as strong as the session's judge (slice A measures it).
- Whether a week of real issues is enough work to learn from, or whether the board must seed it.
- What landing by policy does to the board's trust; the shadow stage is there to find out.
