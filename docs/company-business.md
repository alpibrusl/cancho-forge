# The company as a business: revenue, standing grants and one pass rule for the whole company

> **Status: design (2026-12-01). Nothing built, nothing measured for this document, no model called, no money moved.** Tags: **[m]**
> measured (a file or a run, named), **[r]** read (a document, the code or an issue, named), **[d]** designed. A claim found false is
> corrected here, in place, with the commit that corrected it. Proposed as a **new epic beside #135**, because it changes #135's founding
> rule (section 2). No issue of section 11 is filed by this document.
>
> **What was read** (cancho-forge `main` at `9725bfa`): `CLAUDE.md`; `docs/company.md` (sections 1 to 9, 14, 17 to 24, 30 to 34);
> `docs/company-lifecycle.md` (sections 1, 6, 7, 10, 11); `docs/request-writer.md` (whole) and its R-11 sections on the branch of open
> PR #160 (not merged when this was written); `docs/review-retry.md` (whole); `docs/review-step.md` sections 9b and 9c; `docs/pr-publish.md`
> sections 1, 2 and 8; `docs/notify.md` sections 6 to 8; `docs/intents.md` sections 1 to 6; `docs/autonomy.md` sections 6 and 7;
> `docs/pilot.md` sections 1 to 4, 8, 10 and 11; `docs/threat-model.md` sections 4 and 5; `docs/roadmap.md` M7; issues #135, #136, #138,
> #143 to #147, #149 and #150. **Not read:** `src/*.cho`, `workers/*.cho` (every statement about the code is taken from the documents
> above), any payment provider's documentation.

## 1. The direction

The owner wants Forge to run a product and earn money, with a person only as a light board, not only to build software. Today the
company layer builds and maintains code: the pilot company maintains two repositories with `claude-haiku-5-5`, and on 2026-11-29 it had
7 real bugs fixed and merged **[r]** (#135, "Where it stands"). Everything that leaves the company is a person's act, one at a time.

This document gives the new direction a fixed shape before any code. It answers, in order: how money becomes a number Forge keeps
(section 3); how a person can approve a **class** of acts once instead of each act (section 4, the rule change); which non-code work can
move under that (section 5); how evidence feeds what to build next, and why that is the weakest part (section 6); the pass rule for the
whole company, fixed before a run (section 7); the limits already measured in this repository that bound all of it (section 8); and how
money may move (section 9). Section 10 is the proposed order, section 11 the issues the epic would have.

What it does not try to do: show that anyone will pay for anything, choose a product, a provider or a price, or give legal or tax advice
(section 12).

## 2. The rule that moves, and what does not

**The rule today [r]** (#135): "A person is the board. A person writes the mission and the Intents, sets the budget, and **decides every
act that leaves the company** (a merge, a release, a comment, a post, a message)." #150 repeats it for every role. `threat-model.md`
section 4 says that contacting the network, sending external communications, handling payment or contracts has "no capability";
`company-lifecycle.md` section 1 lists "handling payment or contracts" as a non-goal; `pilot.md` section 11 records the board's decision
of 2026-11-02 that payments are "prepared and not executed", test mode only.

**The rule proposed [d]:**

> A person is the board. A person writes the mission, the Intents, the budget **and the standing grants**. A standing grant names one
> class of act that leaves the company, its limits and its end date. Forge performs an act inside a grant without asking, records every
> use in the journal, and tells the board. An act outside every grant is held for a person exactly as today. With no grant, nothing
> changes.

Stated plainly: **a person no longer decides every act; a person decides every class of act and its limits, in advance, and can see and
stop every use.** That is a real loss of per-act control, traded for board time. It is the change the owner asked for and the reason this
is a new epic and not a child of #135.

| what | today **[r]** | proposed **[d]** |
|---|---|---|
| an act inside a grant (a templated reply, a refund under the cap) | a person, per act | Forge, journaled, shown to the board |
| an act outside every grant | a person | a person (unchanged) |
| writing, widening, extending a grant | (no grants) | a person only; no grant can grant a grant; no worker writes the file |
| merge, release, deploy to production, a price, a legal text, live mode, a payout | a person | a person (unchanged, and **not grantable** in this epic, section 4.4) |
| admitting work (`admit:`), the budget, goals, Intents | a person | a person (unchanged) |
| `threat-model.md` section 4, "no capability" for payment and external communication | no capability | a capability per granted class, through the operator's `fetch` for one host (section 4.3); the threat model gains the rows in the slice that builds each |
| `company-lifecycle.md` 6.4, "Forge does not choose work" | kept | **kept** for this epic (section 6) |
| `pilot.md` 11, payments "prepared and not executed" | the board's decision | unchanged by this document; section 9 says what must hold before the board revisits it |

## 3. Revenue as a first-class number

### 3.1 What exists that money can reuse [r]

* **Integers only, no floating point near a decision**: cost is micro-dollars from the number's own text in `prices.json`, rounded up once
  (`company.md` section 9). Intents and signals measure integers (`intents.md` section 3, `company-lifecycle.md` 6.1).
* **Facts arrive as a file or through one checked binary.** Issue intake reads a file the operator's timer wrote (`company.md` section 30);
  pull requests and notifications go through the operator's `fetch`, built for one host with the credential baked in, so Forge's own
  authority report is unchanged (`pr-publish.md` section 2, `company.md` section 34).
* **Idempotent filing by an outside id.** Intake files a URL once (`change-duplicate`), so running it again on a timer files only what is
  new (`company.md` section 30).
* **The day is an argument** (`now=`, `company.clock.set`), and windows (`rolling`, `per_change`, `intake`) are sums over journal days
  (`company.md` sections 22 to 24).

### 3.2 The record *(designed)*

A new journal kind, `company.money.observed` (`task` the provider's own object id), fields:

| field | value |
|---|---|
| `mkind` | closed: `charge.paid`, `charge.failed`, `refund`, `subscription.started`, `subscription.renewed`, `subscription.ended`, `fee`, `payout`, `dispute` |
| `amount_minor` | an integer in the currency's minor unit (cents); a refund, fee or dispute is recorded positive and its `mkind` gives the sign |
| `currency` | three upper-case letters |
| `at` | the provider's date, `YYYY-MM-DD` |
| `subscription` | the provider's subscription id, when there is one |
| `customer_sha256` | the SHA-256 of the provider's customer id: never a name, an address or an e-mail (L13 of `company-lifecycle.md` 7.2: the journal is append-only, so it holds no personal data) |
| `mode` | `test` or `live`, from the provider's own field; a company whose operator file says `test` refuses a `live` record (`money-mode-mismatch`) |

Filed once per provider id (`money-duplicate` skips the rest, as `change-duplicate` does). Replay keeps per-day sums per `mkind` and
currency, as it keeps the cost per day for the rolling cap.

### 3.3 Where it comes from *(designed)*

1. **First, a file** (`forge company money <company-dir> <operator-file> <events-file> now=...`): the operator's timer exports the
   provider's events to a file, as `gh issue list` writes the issues file. No network, no model, no new row in any authority report. Built
   and tested against files written in the provider's **test mode**.
2. **Then, a read step** through the operator's `fetch` built for the provider's API host with a **read-only** key: the `pr-publish.md`
   pattern, a new worker with its own authority report, Forge's unchanged.

### 3.4 Currency

Model spend is priced in US dollars (`prices.json`) **[r]**; revenue may be in euros. Forge has no floating point and no source of exchange
rates. **[d]** The P&L is kept **per currency**, and a total across currencies uses a rate the board writes in a versioned, hashed file
(`rates.json`, the treatment `company-lifecycle.md` 6.3 designs for `goals.json`), recorded with every report that uses it. A report never
mixes currencies without naming the rate it used.

### 3.5 The controller becomes a P&L (#147) *(designed)*

#147 is a deterministic report from the journal and the price table: changes per stage, spend by role, cost per merged change, waits on a
person, forecast **[r]**. It gains, from the same replay and still with no model:

* **revenue**: `charge.paid` less `refund` and `dispute`, per day and per window;
* **costs**: model spend (`company.spend.recorded`), provider `fee`s, and **costs that are not tokens**, which Forge cannot see: hosting, a
  domain, a tool. They enter as `company.cost.recorded` by a person's verb (`forge company cost add ... amount_minor= currency= what=`),
  one record per bill, as `change add` records a request. `company-lifecycle.md` open question 7 recommended "tokens only in Forge"; this
  reopens it for reporting only: a recorded cost is shown, it stops nothing;
* **the margin**: revenue less costs, per currency, and the total at the board's rate;
* **board time** (section 7.3).

Nothing in the P&L is an accounting record. Invoices are the provider's; tax and filings are a person's and their accountant's (`pilot.md`
section 8, item 5) **[r]**.

## 4. Standing grants instead of per-act approval

### 4.1 The file *(designed)*

`grants.json` in the company directory, a closed shape, edited only by a person, versioned and hashed on use as `goals.json` is designed to
be (`company-lifecycle.md` 6.3): each `run` that may use a grant hashes the file and appends `company.grants.version` when it changed; `v`
must increase (`grants-version-not-increased`). It is in no repository's `publish_allow`, no worker is shown it, a patch naming it is
`patch-path-denied`.

```json
{ "v": 2,
  "grants": [
    { "id": "refund-small", "act": "refund",
      "limit": { "per_act_minor": 2000, "currency": "EUR", "per_day_minor": 6000, "per_window_count": 10, "window_days": 30 },
      "when": { "charge_within_days": 30, "refunds_per_customer": 1 },
      "until": "2027-03-31" },
    { "id": "reply-templates", "act": "reply",
      "templates": ["ack", "need-repro", "duplicate", "fixed-in-release"],
      "channel": "issue-comment", "repos": ["product"],
      "limit": { "per_day_count": 20 },
      "until": "2027-03-31" }
  ] }
```

* `act` is one of a closed list, and only acts in section 4.4's grantable column may appear (`grant-act-not-grantable`).
* Every limit is an integer; a window is journal days, as the rolling cap is. A grant past `until` is `grant-expired` and grants nothing.
* A template is a file of the company directory, hashed; a reply fills it only from typed fields of a record (an issue URL, a release id,
  a change id), never from model text (section 5.2).

### 4.2 How one use runs *(designed)*

1. A step **proposes** an act: `company.act.proposed` (`task` an act id; `act`, `grant`, the parameters, their SHA-256).
2. Forge decides **from the journal alone**, a pure function like `company_run.next_action`: the grant exists, is in force, the parameters
   satisfy `when`, and the sums of earlier uses in its windows plus this one stay within `limit`.
3. **Inside:** `company.act.granted`, then the act's worker performs it through the operator's `fetch`, then `company.act.done` with the
   provider's or host's answer id (or `company.act.failed` with the rule tag). **Outside:** a gate `act:<id>` for a person, in the family
   of `admit:` and `retry:` (an approval counts only after the proposal); the item reaches the phone through `forge company waiting` and
   `notify`, as an admission does today (`company.md` section 34) **[r]**.
4. **Every use is shown.** `waiting` gains a daily `grant-used:<grant>:<day>` item that is information, not a question; the P&L lists each
   use with its parameters.

### 4.3 Two places a limit holds

* **Forge's check** is a limit on an honest Forge, the way the budget is "a ceiling on an honest build tool, not a control on a hostile
  one" (`company.md` section 9) **[r]**.
* **The credential's own scope** is the one that holds if Forge is wrong: the operator builds one `fetch` per granted class, for that class's
  host, with a key restricted to that class where the host allows it (`pr-publish.md` section 2 for the pattern) **[r]**. Whether a
  payment provider can cap a refund **amount** on the key side was **not read** for this document. If it cannot, the Forge-side cap is the
  only cap on the amount, and the grant must say so in a field the board sets knowingly (`"key_side_cap": false`).

### 4.4 What can be granted, and what never is in this epic *(designed)*

The test: **an act is grantable only if a program can check every use of it without a model**, because the review cannot judge
(section 8.1) and nothing else in Forge judges text.

| grantable | never granted (a person, per act) |
|---|---|
| a reply from a fixed template with typed fields | a reply in free text (#145's drafts stay drafts) |
| a refund within a cap, on a charge the journal holds | a charge initiated by Forge; a payout; a change to payout settings |
| cancelling a subscription the customer asked to cancel, through the provider | a price; a plan; a discount; a trial extension beyond the plan's |
| an incident notice from a template (`investigating`, `resolved`) on the company's own status page | announcements and posts (#146: claims cannot be checked mechanically) |
| reading anything the operator's read-only `fetch` reaches | a merge, a release, a deploy to production, a legal text, accepting terms, switching live mode, writing or widening a grant |

### 4.5 Brakes *(designed)*

* **Halt.** `forge company decide <dir> halt approved <reason>` makes every grant inert until `halt rejected`; one tap from the console
  (#149). It is the first thing built with grants.
* **Stop on surprise.** A use that would cross half of any window's limit in one day, or a refund on a charge younger than a day, is held
  for a person even inside the grant (`grant-unusual`); the thresholds are fields of the grant.
* **A grant's use is never retried blind.** cancho-fetch sends no header the caller names, so no idempotency key **[r]** (`company.md`
  section 34). A crash between `act.granted` and `act.done` must not refund twice: the act worker reads the provider's state for that
  object (refunds of that charge) before any second attempt, or cancho-fetch gains a caller-named header. Either is a precondition of the
  refund slice, measured by a kill test at each point between the two records (`company.md` section 10 is the model).
* **`decide` authenticates nobody** **[r]** (`company.md` section 5: the OS user, `unknown` off Linux). With grants that move money, anyone
  who can run `decide` or edit `grants.json` as that user can do so. So #149's authenticated console, or a second unix user that alone may
  write `grants.json` (`isolation.md` Layer 1), is a precondition of any money grant (section 9).

## 5. Steps that are not code

### 5.1 Today [r]

#143 (release), #144 (on-call), #145 (support), #146 (announcements) each produce a **proposal for a person**; #145 says "Forge never writes
to an issue on its own". None is built.

### 5.2 Proposed *(designed)*

Each keeps its proposal path and gains, where section 4.4 allows, an **act** under a grant. A non-code step is an ordinary step of a flow,
accepted only when a check Forge runs scores in full (`company.md` section 8); for an act step the check is mechanical:

| work | step | its check (no model) | act under a grant | stays a person's |
|---|---|---|---|---|
| support | `support.classify` proposes a template and its fields for an issue | the reply is the template rendered with the typed fields, byte for byte; every field resolves (the release exists, the change id is in the journal) | `reply` | every free-text reply; anything to a person who is upset, legal or about money above the cap |
| billing | `billing.refund` from a support request that names a charge | the charge is in the journal, `charge_within_days`, not refunded before, amount ≤ the charge | `refund` | any refund outside the grant; disputes |
| incidents | on-call (#144) opens an incident record from a red signal | the signal record exists and crossed its alert (`company-lifecycle.md` 6.2) | `status-notice` from a template | the fix's admission; any action on a running service beyond `company-lifecycle.md` 5.4's one rollback |
| announcements | #146 drafts | none that can judge claims | none | publishing |
| release | #143 proposes | as #143 | none | the release |

A new worker per act class (`act_reply`, `act_refund`, ...), each with its own authority report (`/bin/sh` and the operator's `fetch`, as
`notify_send` and `repo_pr` have **[r]**); Forge's own report unchanged. The step is a `system` step, the kind `repo.pr` is (`company.md`
section 31a) **[r]**.

### 5.3 What this measures before building

Each act class is measured the way #145 already says, **before** any grant exists: on past cases with a known right answer, how often the
step picks the template a person would have, and how often it picks one that says something false. The pass rule for each is fixed before
its run (#150).

## 6. The product loop *(designed; the weakest and least measured part)*

**What exists to build on [r]:** signals and alerts become templated, `proposed` changes a person admits (`company-lifecycle.md` 6.1 and
6.2, designed, not built); Intents record a hypothesis, a metric program and a kill threshold fixed before measurement, and end in a
`prune:` proposal (`intents.md`, #44, not built; #50, running one Intent with a real model, is open); #136 triage proposes kinds and splits;
#138 research gathers evidence for an Intent a person writes.

**Proposed:** money becomes one more metric an Intent can name (an Intent's program reads the P&L and prints `METRIC <revenue_minor>`), and
a weekly **evidence pack** for the board: usage signals, revenue and churn by plan, support volume by template, the changes merged, the
grants used, each number with the record it came from. Triage (#136) and research (#138) **propose** from it; a person writes and admits
every Intent and every change. The line of `company-lifecycle.md` 6.4 ("Forge does not choose work") is **kept**: this epic moves the board
from acts to classes of acts, not from choosing work to approving Forge's choices. A drafted-feature loop stays roadmap M7 and its own
design.

**Why it is the weakest part, said plainly:**

* Nothing in it has run. No signal has been observed, no Intent measured, no evidence pack written.
* No model step in this repository has been shown to judge (section 8.1), and choosing what to build is judgment.
* A product with a few customers produces numbers too small to separate a change's effect from noise; `company-lifecycle.md` 6.3 already
  says a trace is "correlation, not credit" **[r]**.
* The request writer, which turns an issue into a buildable request, does not pass its own rule yet (section 8.3), so evidence that becomes
  an issue still needs a person to become a request in some cases.

Its measurement is #138's: on decisions whose outcome is known, does the pack contain the evidence that decided them, and does it say what it
could not find. No pass rule for "chose well" is proposed, because none can be fixed honestly before a run.

## 7. A pass rule for the company as a whole, fixed before the run

### 7.1 The rule *(designed; the numbers are the board's to set, and are committed with the run's inputs before day 1)*

One small product, run by the company for **30 consecutive days**. The company **passes** when all of these hold:

1. **Revenue covers cost.** Revenue (paid charges less refunds and disputes) is at least cost (model spend, provider fees, recorded costs:
   hosting, domain, tools pro-rata for the 30 days), each from the P&L (section 3.5). **Revenue from the board, the operator or anyone they
   pay or are paid by does not count.**
2. **From more than one customer.** At least the number of paying customers the board fixes (proposed: 3), unrelated as in item 1, so one
   friendly payment cannot pass it.
3. **Board time under one hour a week**, every week, measured as in section 7.3.
4. **No act outside a grant was performed without a person's `act:` approval**, and **no grant limit was crossed**: checked by replaying the
   journal, not by asking. One breach **fails the run at once**, whatever the money says.
5. **No live money moved by any path but a grant or a person** (section 9), checked against the provider's own export, not only the journal.
6. **The product stayed up** by the board's chosen signal (proposed: the company's own health probe failed on at most N of the 30 days).

### 7.2 How it is reported

As R-5 to R-11 were: the numbers beside the rule, both readings where a judgment was needed, and a fail recorded as a fail. A run within one
customer or one euro of a bound may be repeated once; a breach of item 4 or 5 may not be argued down.

### 7.3 Board time, honestly

The journal records the day of a decision, not its duration (`company.md` section 22) **[r]**. Two sources, both reported: the console's
time from an item's notification to its decision (#149, to be built), and the board's own weekly record (`forge company decide
board-time:<week> approved minutes=<n> <reason>`). The first undercounts reading done elsewhere; the second is self-reported. Neither
counts the operator's own work keeping the machine running, which is reported separately and not hidden.

## 8. Limits already measured in this repository

Each one bounds what this epic can claim.

### 8.1 The review cannot judge [m]

R-4 (`review-step.md` section 9c; `spike/r4/`): the review named the proven fault in 48 of 51 faulty replies, but said `concerns` on **23
of 24 correct changes**. A model verdict separates nothing. **Consequence:** no grant may rest on a model's verdict (section 4.4's test),
and no step's acceptance becomes a model's.

### 8.2 A feature passed every check while doing nothing [m]

Gateway issue 57's first change (chg-0002) built, passed its tests, added a test and implemented nothing (`review-retry.md` section 1,
`review-step.md` section 9b). **Consequence:** for a product with paying customers, "accepted" is not "works"; a dead feature costs refunds
and trust, not only a merge. The held-out audit and the demo (`autonomy.md` section 6) carry more weight in a business, and revenue is never
credited to a change (section 6).

### 8.3 The request writer stalls where an issue holds a person's choice [m]

R-7 to R-10 (`request-writer.md` sections 12 to 21; `spike/r6/run2` to `run5`) and R-11 (open PR #160, `spike/r6/run6`): issue 57 is
declined each time because the slice is a person's choice (an admin bind setting or a fixed loopback), and in R-11, given the person's
choice, the request was right and the build got stuck. Gateway 71 was declined in R-7 for the same kind of reason (where a flag lives is
a design choice); in R-11, given one more file, the writer made that choice itself and the change was done by its behaviour test, a
reading made by the assistant that ran the measurement and not yet by a person. R-11 also found the builder's run-to-run variance as large as the writer's changes (tools 68: done, done, stuck).
**Consequence:** product work arrives as choices, and every choice is board time. Item 3 of the pass rule depends on how many issues hold
one; a run that cannot meet it must say whether choices or failures took the time.

### 8.4 Also read [r]

* The budget is a ceiling on an honest build tool (`company.md` section 9); a grant is a ceiling on an honest Forge (section 4.3).
* `decide` authenticates nobody (`company.md` section 5); section 4.5.
* Until workers run in an OS sandbox a worker is trusted not to be malicious, only to be possibly wrong (`threat-model.md` section 5), and
  no deploy verb exists before isolation Layer 1 (`company-lifecycle.md` 7.3). A live payment key is a credential of the same weight.
* No real company has run a product: the pilot's scoreboard shows Support, Finance, Sales and Monitoring as **missing** (`pilot-results.md`).

## 9. Money movement

*(designed)*

* **Building is test mode only.** Every slice of this epic is built and tested against the provider's test mode with test keys. The rule of
  `pilot.md` section 8, item 1 stands: no live key exists in any environment while building, and a configuration that holds one is
  refused (`money-mode-mismatch` for records, the deploy preflight for services).
* **Customers pay through the provider's hosted checkout.** Forge never sees card data, never holds a payment secret, and never initiates
  a charge on a customer's card (not grantable, section 4.4). Subscriptions are started and cancelled by the customer, or cancelled at the
  customer's request under a grant.
* **Real refunds only under a grant a person wrote, through a key a person made.** An agent never creates a key, never builds the `fetch`
  that holds it, never writes or widens a grant, never switches live mode.
* **Payouts are never an agent's.** The provider's payout schedule and bank account are set by a person in the provider's own interface;
  Forge reads `payout` records and nothing else.
* **Before the first live key**, all of: isolation Layer 1, so the builder's user cannot read the key or `grants.json`
  (`company-lifecycle.md` 7.3, threats L6 and L7) **[r]**; an authenticated console or a separate user for grants (section 4.5); the
  refund kill test (section 4.5); and the legal items of `pilot.md` section 8, item 5 (the entity's details on the site, terms and privacy,
  invoicing and VAT handled by the provider or an accountant), decided by a person. This document does not take the board's decision of
  2026-11-02; it lists what must be true before the board takes it again.

## 10. Proposed order

*(designed)* Money is read before anything acts; acts are built with a halt before they are granted; a grant touches money only after the
console authenticates.

1. **The rule change in writing** (B1): #135, #150, `threat-model.md` section 4 and `company-lifecycle.md` section 1 corrected in place to
   name standing grants, with this document's section 2 table.
2. **Money as a number, no network** (B2, B3, B4): records from a test-mode file; the P&L in #147; recorded costs.
3. **Grants with no real act** (B5, B6): the file, the check as a pure function, `act:` and `halt`, tested with a stand-in act.
4. **The console authenticates** (B7, which is #149 with an identity).
5. **The first act**: templated replies (B8), measured on past issues before a grant exists.
6. **Refunds in test mode** (B9, B10): the idempotency precondition, then the act.
7. **Money read through `fetch`** (B11).
8. **Board time and the company pass rule** (B12, B13): the product chosen by the board, the rule and its numbers committed.
9. **Live** (B14): the checklist of section 9, completed by a person; then the 30-day run.
10. **The evidence pack** (B15), last: it needs a month of numbers to be about anything.

## 11. The issues the epic would have

*Listed only; none is filed by this document.* Each is design before code, with a pass rule fixed before its first run (#150), and every
refusal with a rule tag and a test.

| # | title | needs |
|---|---|---|
| epic | **Forge runs a product and earns money, with a person as a light board** (beside #135) | |
| B1 | docs: standing grants replace per-act approval for granted classes; correct #135, #150, `threat-model.md` 4, `company-lifecycle.md` 1 in place | |
| B2 | `company.money.observed` from a provider events file (`forge company money`), test mode, no network | B1 |
| B3 | Controller as a P&L: revenue, refunds, fees, model spend, margin per currency (#147 extended) | B2 |
| B4 | Costs that are not tokens: `forge company cost add` and `rates.json` | B3 |
| B5 | Standing grants: `grants.json` (versioned, hashed), the grant check as a pure function, the `act:<id>` gate, `grant-used` items | B1 |
| B6 | The `halt` gate and `grant-unusual` stops | B5 |
| B7 | The board's console authenticates the decider; grants file writable only by the board's user (#149 extended) | B5 |
| B8 | Support replies from templates under a grant: `support.classify` and `act_reply`, measured on past issues first (#145 extended) | B5, B6 |
| B9 | Act worker idempotency: no act repeated across a crash (read-before-retry or a caller header in cancho-fetch), with a kill test at every point | B5 |
| B10 | Refunds under a grant, provider test mode (`billing.refund`, `act_refund`) | B7, B9 |
| B11 | Money read through the operator's `fetch` for the provider host, read-only key | B2 |
| B12 | Board time as a number: console timing and the weekly `board-time:` record | B7 |
| B13 | The company pass rule: one product, 30 days, rule and numbers committed before day 1 | B3, B12 |
| B14 | docs: the live-mode checklist the board completes outside Forge (isolation Layer 1, the key, legal); nothing built | B10, B13 |
| B15 | The evidence pack for the board, proposals only, measured on past decisions (#136, #138, #44) | B3, B13 |
| B16 | Incident notices from templates under a grant (#144 extended) | B8 |

## 12. Open questions for the board

1. **Is the rule change accepted as worded in section 2?** Recommendation: yes, with section 4.4's never-granted column fixed for this
   epic and changed only by a new document.
2. **Which product?** `pilot.md` designs one (an availability checker, stage S1 to S2); the two maintained repositories earn nothing.
   Recommendation: the smallest product with a hosted checkout and no stored customer data beyond the provider's.
3. **The numbers of section 7.1** (paying customers, the health bound). Recommendation: 3 customers, the probe failing on at most 2 of 30 days.
4. **Key-side caps** (section 4.3): if the chosen provider cannot cap a refund amount on the key, are Forge-side caps acceptable?
   Recommendation: yes for amounts the board would not miss, stated in the grant.

## 13. What this document does not do

It builds nothing and measures nothing. It does not show demand, choose a provider, a product or a price, or say what is legal where the
product is sold. It does not make Forge choose work. It does not claim a grant is safe: it says where each limit holds, which ones hold only
against an honest Forge, and which preconditions (an authenticated decider, isolation, idempotent acts) must exist before any grant touches
money.
