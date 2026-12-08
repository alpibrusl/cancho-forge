# The company board, and work that crosses repositories

> Designed 2026-12-08, at the owner's asking ("is there now a way where I can see the forge work in each repo?"; "design the board,
> consider also dependencies between repos, how they are handled by the different forges"). Section 2 (slice S1) was built the same
> day, at the owner's "build S1 now" (section 8); everything after it is designed only. What exists is marked *(built)*, with the file
> that does it.

## 1. What is asked, and what exists

Two questions:

1. **See the work.** What has Forge taken, in which repository, where does each change stand, what did it cost, which pull request did
   it open, and what waits for a person?
2. **Dependencies.** A repository is built with others (cancho-tools pins the compiler; cancho-os carries the tools' files). When work
   in one needs work in another, who does it, and how is it seen?

What a person has today *(built)*:

| where | what it shows | what it does not |
|---|---|---|
| `forge company status <dir> [format=json]` | each step's state, gates, change counts, spend, the day | which change a step belongs to as one row; cost per change; the pull request |
| `forge company waiting <dir>` | what waits for a person: held steps, open gates, open pull requests | anything that does not wait |
| `logs/tick-*.log` (the operator's timer) | one pass's output | anything across passes |
| GitHub, `author:alpibrupa` | the pull requests | the changes that never reached one; cost; why a step was held |

All of it is per company and in words. There is no view across companies, and nothing about dependencies.

## 2. The board of one company *(built 2026-12-08: `src/company_board.cho`, `docs/company-board.html`, `scripts/company-board.sh`)*

The same two halves as the feature board (`feature-pipeline.md` section 37) and cancho-code's build board: a command that reads and
prints one JSON document, and a page that draws it.

**`forge company board <company-dir>`** reads the company journal and the step directories and writes nothing. It
decides nothing: the state of a step is `company_state`'s, as `status` computes it; the board puts it in rows. No new rule tag: a
journal that cannot be read is refused as `status` refuses it, with the same tags.

The document, a company:

* `company`, `clock`, `budget` as `status` gives them, plus the rolling and per-change caps of `company.md` section 23 with what
  each has spent.
* `changes`: one row a change, newest first, holding
  * `id`, `repo`, `kind`, `title`, `source` (the issue's URL when intake made it), `admitted_by` (`operator-rule` and the login, or the
    gate's decision);
  * `steps`: the change's derived steps in the flow's order, each with its state, attempts, and the refusal tag that held it, if any;
  * `cost_micro`: the sum of the change's `company.spend.recorded` records, and its per-change cap;
  * `patch`: base commit, files, added lines (`company.step.change`), and the derived files left out of the review
    (`review-step.md` section 11);
  * `pr`: number, URL, the commit it opened at (`company.pr.opened`); Forge's verdict (`company.pr.verdict`) and the board's outcome
    and whether they agreed (`company.pr.outcome`, `tick.md` section 6);
  * `waits`: what `waiting` says of this change, in its words.
* `steps_alone`: the manifest's own steps (the charter), which belong to no change.
* `events`: the journal, a line a record, for a person who wants the order.

Every field is read from a record that exists today (`company.change.proposed|admitted`, `company.step.admitted|accepted|change|
published|check_unavailable`, `company.spend.recorded`, `company.pr.opened|verdict|outcome`, `company.gate.decided`,
`company.clock.set`; 68 records in cancho-tools' journal on 2026-12-08). No record is added for the board.

**The page.** `docs/company-board.html` draws the document: one line saying what waits for a person; five numbers (changes open,
pull requests open, held steps, spend against the rolling cap, spend against the lifetime cap); the changes as rows, each step a box coloured by state; a row opens to
its patch figures, its pull request, its cost against its cap and its events. HTML and JavaScript, holding no rule of Forge's.
`scripts/company-board.sh <forge> <company-dir> <out.html>` puts the document in the page so one file opens from disk.

**Where it is written.** The operator's `tick.sh` runs it after `tick` and writes `board/<company id>.html` next to the logs: a
local file, readable with no server. Nothing is published: the board shows issue titles and costs, and where it goes is the
operator's choice (company.md section 4: the operator file and what it writes are outside Forge).

**What it does not show,** and says so on the page:

* A step that is running. The journal has a record when a step ends, not when it starts (the feature board's limit, section 37).
* A pull request's CI and its merge, unless the board's outcome was recorded. Forge holds no token that reads GitHub; the operator's
  `gh pr list` file is read by `tick` for `company.pr.outcome` only.
* Time of day. The journal's clock is the day (`company.md` section 22).

## 3. How dependencies are handled today

Read against the code, 2026-12-08:

| piece | state | where |
|---|---|---|
| A company lists its repositories; a change names exactly one | *(built)* | `company.md` section 16; `company_change.cho` |
| The compiler pin: a repository's `.cancho-rev` must agree with its operator row's `compiler_rev`, or nothing is built | *(built)* | `repo-pin-mismatch`, `workers/repo_change.cho` |
| A `compiler-bump` change kind, the only kind that may move a pin | *(built)* as a kind; no flow does a bump yet | `company_change.cho` |
| A product says which repositories its work may reach and whether an issue may be opened there | *(built)*: `forge/siblings.tsv` and `forge product issue`; **nothing calls it** | `product-folder.md` section 3 |
| The registry: every repository, its `needs` (dependency order), its pins, its owner company | *(designed)* | `autonomy.md` section 3 |
| `pin.bump`: a new compiler revision carried through every repository that pins it, in `needs` order | *(designed)* | `autonomy.md` section 5 |
| One repository, one company, enforced (`repo-owned`) | *(designed)*, open question 8 | `company-lifecycle.md` section 2.1 |

So today **a change never crosses a repository**, and **nothing stops two companies listing the same repository**: the operator's
`company/` (id `cancho-maintainers`, repos `gateway`, `tools`) and `product-tools/` (id `cancho-tools`, repo `tools`) both list
cancho-tools. Only the timer keeps them apart: it ticks `product-tools` alone. That is the convention `company-lifecycle.md` section
2.1 names, and it is the first thing this design closes (section 4, D1).

What a change does when the fault is not its repository's: nothing. A build that fails because the compiler refuses what it should
take is a failed attempt, retried until its cap, and the reason is in an archive the board would show but no one acts on.

## 4. The design for work across repositories *(designed; decisions D1 to D4 are the owner's)*

The principle: **work crosses a company's boundary only as an issue, never as a write.** A company writes to its own repositories
alone. Another company's repository receives an issue, which that company's intake admits or not, under its own budget and its own
rules. This keeps every rule of `company.md` (one company's journal, budget and admit rule govern a repository) and needs no
cross-company lock.

**D1. One company per product, enforced.** The registry of `autonomy.md` section 3 is built, shared by every company of the operator,
with an `owner` company id per repository. A company whose manifest lists a repository another owns is refused at `check`:
`repo-owned`. The `company/` directory's `tools` row is removed when this is built, or the directory is retired. *Built 2026-12-08 as an owners file the operator file names ([`repo-owners.md`](repo-owners.md)), not yet as the
whole registry; `company/` (`cancho-maintainers`) was retired the same day.* *Recommendation:
yes; it is the smallest piece and closes a real overlap.*

**D2. A step may say "this is another repository's fault".** The worker's reply gains a word, `blocked-on <sibling> <file>`: the
fault, written as an issue body. Forge asks `forge product issue` of the change's repository; with `draft` it writes the body in the
step's evidence and the step is held (`blocked-on-sibling`, a new tag) until a person opens it or rejects it; with `open` the PR step's
machinery opens it as the board's account (`pr-publish.md`'s evidence rule), and the step is held until that issue is closed. Either way
the held change shows on the board with the issue's link. A sibling not in `siblings.tsv` is `sibling-unknown`, as today.
*Recommendation: yes, `draft` only for the first weeks: a model's claim that the fault is elsewhere is exactly what a person should see
before another company spends on it.* *Designed 2026-12-08 in [`blocked-on-sibling.md`](blocked-on-sibling.md): draft only, after a failed build or test.*

**D3. The dependent change waits, by issue.** A change held on a sibling's issue is released by the gate `retry:<step>` (it exists) after
the sibling's fix is merged and the pin, if any, moved. Forge does not watch the other company: the operator's intake file of the
sibling's issues says when it closed, and `tick` turns "closed" into a line on the board, not into a decision. *Recommendation: yes; an
automatic release waits until the board has shown a few by hand.*

**D4. Pin bumps go down the `needs` order as issues.** `pin.bump` (`autonomy.md` section 5) is rebuilt on D1 to D3: for a new revision
of repository R, Forge files a `compiler-bump` issue in each repository whose registry row `needs` R, one at a time in `needs` order,
each into its owning company's intake; the next is filed when the previous company's pull request is merged and `pin-not-landed` is
checked on its target branch. The table of `autonomy.md` section 5 is a section of the portfolio board (section 5). *Recommendation:
after D1 to D3 have run a week; not before.*

## 5. The portfolio board *(designed; after section 2)*

Several companies, one page. `scripts/portfolio-board.sh <forge> <out.html> <company-dir>...` runs `forge company board` on each
and puts the documents together in `docs/portfolio-board.html`. Forge adds no command for it: each company's document is its own,
and the page joins them by repository id.

The page draws:

* **A row per repository**: its owning company, its open changes, its open pull requests, its spend this week.
* **The dependency graph** from each repository's `forge/siblings.tsv`, read from the company's checkout at its head (the registry's
  `needs` when D1 is built). An edge is marked when a change on one end is held on an issue in the other (D2), and, for a pin, when
  the dependent's pin is behind the revision its upstream's main pins.
* **The pin table** of D4 while a bump is going down.

Until D1 is built a repository listed by two companies is drawn twice, marked.

## 6. Order, and the rule each piece is held to

| slice | what | passes when |
|---|---|---|
| **S1** | `forge company board` and its page; `tick.sh` writes it | unit tests, the document byte for byte on a journal built in the test (an admitted change with every step state; a held step; a PR opened, verdict, outcome; a charter); a check script on the built binary: the page's document is the command's, nothing in the company directory is written, a title holding `</script>` does not end the page's script; **on cancho-tools' real journal the sum of the changes' `cost_micro` equals `status`'s `cost_micro`, and every PR of `waiting` is on a row.** Seen by the session in a browser, no console error. |
| S2 | the portfolio page over the two existing company directories | the overlap on `tools` is drawn and marked; the edges equal `siblings.tsv`'s lines |
| S3 | D1: the registry and `repo-owned` | a test reaches `repo-owned`; the operator's two directories are refused until one drops `tools` |
| S4 | D2 + D3, `draft` only | a stand-in worker's `blocked-on` holds the step with the body in its evidence; `sibling-unknown` for a repository not listed; the board shows the held change and the draft |
| S5 | D4 | `autonomy.md` section 5's rule, unchanged: complete only when every row is merged and `pin-not-landed` is checked |

S1 is the answer to the first question and needs none of the decisions. S2 shows the dependency picture as it is. S3 to S5 change
what Forge does and each waits for its decision.

## 7. What this document does not decide

* Whether the board is ever served or published (operator's).
* Whether cancho-code's build board (one build's attempts) is joined to a change's row. It would answer "why did the fix fail" without
  opening an archive; it needs the run directory kept beside the step, which today the change worker does not promise.
* Money other than tokens, as `company-lifecycle.md` open question 7.

## 8. S1 as built, read against section 6's rule *(2026-12-08; the reading is the session's)*

**The command.** `forge company board <company-dir>` prints one JSON object. It is `waiting`'s reading path (`company_waiting_cmd.derive_as`,
the same manifest, price table and replay, the same refusals and exit statuses) ending in `company_board.board_json` instead of the
items alone. The board puts `status`'s and `waiting`'s documents in as those verbs print them, so a step's state and what waits are
theirs and cannot drift; its own part is the windows, a row a change (`company_state`'s change fields, `change_spent_micro`,
`change_tries`, `change_issue`, and the change's derived step ids in manifest order) and the journal's whole records as strings (the
last 4,000; older ones counted in `events_left_out`). One shape differs from section 2's sketch: a change row does not repeat the
patch, pull request and verdict as fields; they are its records in `events`, and the page reads them there. No new journal record, no
new rule tag. Authority: `docs/authority.txt` unchanged (the gate's comparison passes).

**The rule, item by item.**

* *Unit tests.* 5 (`tests/company_board_test.cho`): a step's change by its id, whole records only, the change states' names, an empty
  journal (the caps; `status` and `waiting` in the board as printed), two changes newest first with a quoted title and a torn tail left
  out. The rule asked for the document byte for byte on a journal with an admitted change, a held step, a pull request opened, judged
  and decided, and a charter. A derived step needs the change's request file on disk, which a unit test cannot make, so that case is in
  the check script instead: `pull request: the document, byte for byte` builds the expected document in the oracle (the two verbs'
  output, the windows, the row, the records) and compares bytes. The held step is checked there too, by its state and its `retry:` item.
* *Check script.* `scripts/check_company_board.sh`, 28 checks on the built binary, in the gate: the page's document is the command's;
  nothing in the company directory is made or changed; a title holding `</script>` does not end the page's script (the page holds
  exactly two `</script>`); the refusals (`path-invalid` exit 2, `manifest-malformed`, a corrupt journal refused as `status` refuses it,
  a trailing argument exit 2) and the page script making no page when Forge refuses.
* *cancho-tools' real journal* (71 records at the check): the changes' `cost_micro` sum to 2,153,986, `status`'s `cost_micro`; the three
  pull requests `waiting` lists (chg-0002, chg-0003, chg-0005) are each on a row; all 71 records are events. **Passes.**
* *Seen in a browser* (the in-app pane, the page made from the real company): the six changes, their steps coloured by state, the
  expanded rows of chg-0003 and chg-0004 (patch, pull request, Forge's verdict, the board's outcome; chg-0004's $0.83 against its $0.50
  cap shown in red with the note that the cap is checked before a start); no console error.

**Not done in S1.** The operator's `tick.sh` writing `board/<company>.html` after each tick is the operator's file, not this
repository's; it is changed when this is merged and the operator's binary rebuilt. No mutants were run.

