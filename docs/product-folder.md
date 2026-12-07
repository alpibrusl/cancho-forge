# The product folder: `forge/` in a product's repository

> Designed 2026-12-05, at the owner's word. What is built is marked *(built)*; everything else is *(designed)* and
> nothing reads it yet. The first product with the folder is cancho-os.

## 1. Why

Forge works on a product's repository. What Forge must know of a product, it has been told by a session each time: the
flow of stages, each stage's role, the facts a stage is handed (a camera's descriptors), the checkout the stages read,
the gate, and which other repositories the work may reach. Those are the product's, and they change with its code. So
they are kept with its code, in a folder `forge/` at the top of its repository, and Forge reads them from a checkout.

`docs/autonomy.md` section 3 designed one registry of every repository (`needs`, `pins`, `gate`) kept in the company.
The folder is the other half and does not replace it: a product says of itself what it needs and whom its work may
reach; the company's registry says which repositories Forge may touch at all and under which merge policy. Where both
speak, the registry is the bound: a sibling the registry does not hold cannot be reached, whatever a product's folder
says. *(The registry is not built. Until it is, the folder's word is checked by `forge product issue` alone.)*

## 2. What is in it

```
forge/
  README.md                 what this folder is, for a person who finds it
  product.md                what the product is for, whom it serves, what it will not do, and where it is going next
  siblings.tsv              the other repositories its work may reach, and whether an issue may be opened in each (section 3)
  features.tsv              the features: name, state, where its folder or its record is
  features/<name>/          one feature a folder
    flow.tsv                the stages and their needs (docs/feature-pipeline.md section 26)
    roles/<stage>.md        what each stage is told (and roles/<stage>.files for a one-question stage)
    in/brief.md             what is asked, in the owner's words
    in/                     and the facts the stages are handed: measured, with where each came from
```

Rules of the folder:

1. **Strategy and decisions, not a second design.** `product.md` says what and why and points at the product's own
   documents for how. A design that is in the product's `docs/` is named there by its path and not copied.
2. **Facts say where they came from**: measured on which device and when, or copied from which document, or the
   session's memory (marked so, as `in/uvc-tables.md` does).
3. **Nothing private**: no serial number, no whole address of a real board, no picture a camera took, no key. The
   folder is as public as the repository.
4. **A run is not kept in it.** A feature's run directory (`out/`, `asks/`, the journal) is made beside the checkout
   by whoever starts the stages; what a finished feature leaves in the repository is its code, its documents and a line
   in `features.tsv`.
5. **The folder is protected** in the sense of `docs/autonomy.md` section 4 *(designed)*: a change to `forge/` is a
   change to what Forge may do for the product, and is not mergeable by policy.

`features.tsv`, a line a feature, three parts apart by a tab: `<name>`, `<state>` (`asked`, `designed`, `cut`,
`built`, `dropped`), and a path in the repository (its folder while it is open, its document once it is built).
*(designed; no program reads it)*

## 3. Siblings, and issues in them

A product's work finds faults that are not its own: the compiler refuses what it should take, a tool lacks a flag (the
tools' `write` made no directory, found by the camera case and filed by hand as cancho-tools issue 79). Today a session
decides where an issue goes and asks the owner each time. The folder makes that a file:

```
<name>	<owner>/<repository>	<relation>	<issues>
```

a line a sibling, the four parts apart by one tab (`src/product_siblings.cho` has the exact rules).

* `relation` is `needs` (the product is built with it, pins it or carries its files), `feeds` (it is built with the
  product) or `beside` (they are used together). It is the product's half of the registry's `needs`.
* `issues` is what Forge may do there for this product's work: `none`, `draft` or `open`.
  * `none`: nothing. The fault is written in the product's own record and stays there.
  * `draft`: the issue is written as a file and waits for the owner's word; whoever has the word opens it.
  * `open`: it may be opened with no word.

**`forge product issue <product-dir> <sibling>`** *(built)* reads `forge/siblings.tsv` and answers `draft <repo>` or
`open <repo>`, or refuses: `siblings-missing`, `siblings-invalid`, `sibling-unknown` (the repository is on no line: the
product has no business there), `sibling-issues-closed`. It opens nothing and writes nothing: Forge holds no token that
could. It is the question a stage's agent command asks before it leaves an issue, and the one a publishing step will
ask before it opens one.

**Not built**, and the order to build it in:

1. A stage's word for "this is another repository's fault" (section 43 of the feature pipeline found the lack: a stage
   has no word for "this is the operator's fault" either). An order line `issue <sibling> <path>` for each sibling
   whose word is `draft` or `open`, and a journal line when a stage leaves one. A stage then cannot name a repository
   the folder does not.
2. A bound on issues a feature, as on returns.
3. Opening one whose sibling says `open`, by the step that publishes (`docs/pr-publish.md`), with the same evidence
   rule as a pull request. Until then every word is in effect `draft`.

## 4. How Forge reads it

*(built, a measurement's tool)* `spike/feature/start.sh <product checkout> <feature> <run dir>` makes a run directory
from `forge/features/<feature>/`: it is `spike/feature/webcam/start.sh` with the product's folder in place of Forge's
own copy.

*(designed)* `forge feature start <product-dir> <feature> <run-dir>` in Forge itself, refusing a feature that is not in
`features.tsv`; and `forge company` reading a product's gate and pins from the folder in place of the manifest.

## 5. What is not measured

No stage has yet been run from a product's folder, and no issue has been drafted through `forge product issue`.
Checked by hand on cancho-os's folder (its pull request "forge/: what Forge is told of this product"): the command
answers `draft <repo>` for each of its six siblings and `sibling-unknown` for a repository it does not name;
`start.sh` makes a run directory from it whose roles are byte for byte Forge's own copy, and `forge feature next`
reads it. In the gate: 6 unit tests (`tests/product_siblings_test.cho`) and 11 checks (`scripts/check_product.sh`). The
camera case's files in cancho-os are the ones the runs of sections 38 to 45 of the feature pipeline used, moved.

## 6. Starting the folder in a repository: `forge product init`

> Designed 2026-12-07, at the owner's word ("merge both, then init"). The program is *(built)* (same day, at the
> owner's word "yes, build it"); points 1 and 2 of its pass rule are measured (section 6.6), point 1 failed. The drafting
> step (6.3) and batch 1 (6.4) are *(built)* and measured (section 6.7, at the word "build the draft first"): points 3 and 5
> pass; point 4 is the owner's, in the pull requests.

Three repositories have the folder, each written by a session and read by the owner: cancho-os, cancho-tools and
cancho-jpeg. The always-on loop (`docs/always-on.md`) can only watch a repository that says what it is for, so the
folder is the price of entry, and writing it by hand for each of the 45 public `cancho*` repositories is a session's
day. Most of it is not judgment. The command starts the folder; the owner still confirms it.

### 6.1 What is derived, what is drafted, what is decided

| Part | Made by | From |
|---|---|---|
| `README.md` | the program, the same text for every product | Forge's own copy |
| `siblings.tsv` | the program, by the rules of 6.2 | the product's checkout and a directory of its siblings' checkouts |
| the facts in `product.md`: compiler pin, what CI runs | the program | `cancho.toml` (`cancho = ...`) or `.cancho-rev`; the `run:` lines of `.github/workflows/*.yml`, each with its file |
| `features.tsv` | the program, empty | |
| the rest of `product.md`: what it is for, whom it serves, what it will not do, the intents in order | one question to a model (6.3), marked `Status: draft` | the product's `README.md`, `cancho.toml`, its open issues' titles |
| the order of the intents, and `draft` → confirmed | the owner, in the pull request | |

Forge acts on no product whose `product.md` says `draft`. A sibling line is never `open` from the program: every line
it writes says `draft`, and only the owner widens it.

### 6.2 The sibling rules

`forge product init <checkout> <name> <siblings-dir>` reads `<siblings-dir>/<repo>/`, one checkout a sibling, made by
the operator (shallow clones of the public repositories; Forge holds no token and opens no connection). Lines, in this
order, each `<name> alpibrusl/<name> <relation> draft`:

1. **`cancho needs`** when the product pins a compiler (`cancho.toml`'s `cancho = ...` or `.cancho-rev`).
2. **`<dep> needs`** for each `[dependencies.<x>]` whose `git` is `https://github.com/alpibrusl/<dep>` (other than
   `cancho` itself, already on line 1).
3. **`<sib> feeds`** for each sibling that *builds or tests with* the product: its `cancho.toml` has a dependency on
   the product's repository, or a file under its `.github/workflows/`, `scripts/` or `tests/`, or its `build.sh`,
   names the product as a word (`<name>` bounded by anything but a letter, a digit or `-`). Documents, `README.md`,
   `spike/` and `forge/` do not count: a mention there is talk, not use.
4. **`cancho-forge beside`** always, and rule 3 never makes cancho-forge `feeds` (Forge's tests name every product
   it has worked on; that is Forge using the product as a subject, which is what `beside` means).

*(Added while building, before any measured run.)* A name gets one line: the first rule that gives it keeps it (if the compiler's
own tests name a product, cancho stays `needs` and is not also `feeds`). `scripts/` and `tests/` are searched six
directories deep, and no link is followed: not a top directory reached through one (`dirs.enter`, no link at any component;
the gate's check found the first build following a sibling's `tests` that was a link outside it), not a directory a
listing calls a link, not a file. A file over 1 MiB is passed over. The directory of the product itself, and anything not a
repository name, are not siblings.

What the rules cannot see is said, not guessed: a planned use with no code yet (cancho-jpeg's `cancho-os feeds`: the
decoder is for the camera, and no line of cancho-os names it) is added by the owner in the pull request. The program
writes into the pull request's body, for each line, the file that gave it.

Refusals, each a rule tag tested in the gate: `init-folder-exists` (a `forge/` is there: the command never overwrites
one; cancho-os, cancho-tools and cancho-jpeg refuse), `init-checkout-missing`, `init-name-invalid` (not a repository
name), `init-siblings-missing` (no siblings directory), `init-toml-invalid` (a `cancho.toml` it cannot read: not one
quoted string after `cancho =` or `git =`, not a regular file, over 1 MiB), and, added while building,
`init-siblings-invalid` (the lines made are not a `siblings.tsv`: over 32, say) and `init-write-failed` (the folder could
not be made). `docs/architecture.md` has the table, each with the case that reaches it.

### 6.3 The draft of `product.md`

One question (`spike/feature/agent-ask.sh`'s kind, the stage of section 26 with one answer), on Haiku, a start a
product, `STAGE_BUDGET=0.05`. Handed: the product's `README.md`, `cancho.toml`, the titles of its open issues (fetched
by the operator's script, which holds the `gh` login; the program does not), the rules of section 2 of this document,
and the two confirmed `product.md` files (cancho-tools and cancho-jpeg) as the shape. Asked: the four parts and at most
five intents, each naming the issue or the file it comes from, an intent with no source being struck. Private
repositories are not asked about at all: only a public repository's files go to a model's provider, and the operator's
list of repositories is the public ones (`gh repo list --visibility public`).

*(Added while building, 2026-12-07, at the owner's word "build the draft first", before any run.)* The script asks; Forge
writes. Putting the answer into `product.md` is deciding what the folder says, so it is a verb of the program, not a line of
the script: **`forge product draft <checkout> <answer> <issues>`**. `<answer>` is the model's reply as it came; `<issues>` is
the operator's list of open issues, a line each, `<number>` a tab `<title>` (an empty file when there are none).

The answer is four parts under exactly these headings, in this order, and a last line `END`:
`## What it is for`, `## Whom it serves first`, `## What it will not do`, `## Intents, in order (draft)`. In each part every
line that is not blank is one item: `- ` and text in the first three, `<n>. ` and text in the intents. Every item ends with
its sources, `(from <s>, <s>, ...)`, where a source is `#<n>` (an issue on the operator's list) or a path in backquotes
(a regular file of the checkout, reached with no link; not `forge/`). The program:

* **strikes** an item with no sources, with a source not there, or that is not an item, and the sixth intent and after; each
  is printed `struck <part> <k>: <why>`, and each kept one `kept <part> <k> from <sources>`. Intents are numbered again
  after striking. A part left with nothing says so (`- Nothing in the files this was drafted from.`);
* **refuses** the whole answer, writing nothing, for `draft-private`: a pattern of rule 3 of section 2 that a program can see
  (six pairs of hexadecimal digits joined by `:`, `-----BEGIN`, `sk-ant-`, `ghp_`, `github_pat_`, `AKIA`). A name, a
  picture's description or a home's address it cannot see; that is the owner's reading in the pull request;
* replaces the one line `<!-- The drafted half goes here ... -->` that `forge product init` wrote with the kept parts, and
  changes nothing else (the facts and `Status: draft.` stay).

Refusals: `draft-folder-missing` (no readable `forge/product.md`), `draft-not-a-draft` (the placeholder line is not there
exactly once: drafted already, or written by hand), `draft-answer-invalid` (unreadable, over 64 KiB, the four headings not
there in order, no `END`, a control byte), `draft-issues-invalid` (a line not `<number>` tab `<title>`, over 1 MiB),
`draft-private`, `draft-write-failed`. A product.md the program writes then still has a source on every line it added, which
is point 3 of 6.5 checked by the program and not only by a reader.

The question is `spike/product-init/ask.sh <checkout> <name> <out dir>` (a measuring tool, as `agent-ask.sh`): it writes the
question from the files above and the rules of this paragraph, asks once through `spike/r1/ask.cho`'s binary with Haiku
(thinking off, at most 4,000 tokens of answer), and refuses to ask when the question's worst cost (a token every 2 bytes, a
whole answer) is over what is left of the batch's cap. It never edits the folder; `forge product draft` does.

### 6.4 The pull request, and batches

The operator's script (`spike/product-init/run.sh`, a measuring tool like `spike/feature/start.sh`) runs the program
and the question on a batch, and opens one pull request a repository on a branch `forge-folder` with the folder only,
the body listing each sibling line's source. Merging is the owner's word, as for every change to `forge/`
(rule 5 of section 2). A batch has a whole cap set before it starts; a product whose question would pass the cap is
left out and listed, never half written.

Batch 1, five public repositories pushed in the week of 2026-12-07 and without the folder: cancho-agent, cancho-code,
cancho-db, cancho-ssh, cancho-gpu. Cap 0.25 USD. Later batches only after batch 1's reading.

### 6.5 Pass rule (committed before any run)

1. **Siblings agree with the hand.** Run on cancho-tools and cancho-jpeg as they were before their folders (a copy
   without `forge/`), the program's `siblings.tsv` equals the file the owner confirmed (both merged 2026-12-07), as
   sets of lines, with one difference named now: cancho-jpeg's `cancho-os feeds`, a planned use (6.2). Any other
   missing line, or any extra one, fails the point, and the extra line is reported, not dropped.
2. **Never overwrites.** On cancho-os, cancho-tools and cancho-jpeg as they are, the command refuses
   `init-folder-exists` and the checkout is unchanged (`git status` clean).
3. **Every fact has a source.** In each of batch 1's folders, every line of `siblings.tsv` and every fact in
   `product.md` names the file it came from, and a scan for the private patterns of rule 3 of section 2 finds none.
4. **The drafts are worth reading.** Of batch 1's five `product.md` drafts, the owner confirms at least three with no
   change beyond reordering the intents or striking one. Fewer than three, and the drafting question is redesigned
   before batch 2; the derived half may still go on.
5. **Inside the cap.** Batch 1's questions together spend at most 0.25 USD, read from the stages' own accounts.
6. **The gate.** The program is cancho in `src/`, its tests in the gate, every refusal of 6.2 reached by one.

Points 1, 2 and 6 decide whether the program is done; 3 to 5 whether batches go on.

### 6.6 Reading of points 1, 2 and 6 (2026-12-07, the session's)

Built: `src/product_init.cho` (pure: the word rule, the pin, the sibling dependencies, `.cancho-rev`, what CI runs; 9 unit
tests) and `src/product_init_cmd.cho` (the verb), wired as `forge product init`; `scripts/check_product_init.sh` in the
gate (32 checks: every rule, links not followed, every refusal and that it writes nothing). The forge binary's authority
report is unchanged. Siblings: shallow clones of the 43 public `cancho*` repositories at 2026-12-07T11:58 (`run1/heads.txt`
for the three compared); the program takes 2.8 s over all of them. Evidence: `spike/product-init/run1/`.

1. **Siblings agree with the hand: FAIL**, on both products, as the rule was committed.
   * cancho-tools: every confirmed line made, and **9 more**. Seven are dependents the hand-written file missed: cancho-fetch,
     cancho-flow, cancho-ml, cancho-mqtt, cancho-stats and cancho-table each pin cancho-tools in `cancho.toml`
     (`git = "https://github.com/alpibrusl/cancho-tools"`), and cancho-rl fetches it in `scripts/tools.sh`. Two are false:
     cancho-dns names it in a docstring of `scripts/manifest.py` ("cancho-tools' pattern"), and cancho-ui as data in a page
     test (`scripts/check-islands.js`, a rock of the landing page). Rule 3 counts a word in a script as use; a comment and
     a test's data are talk.
   * cancho-jpeg: `cancho-forge beside` made; **two** confirmed lines missing, `cancho-os feeds` (named in 6.5) and
     `cancho needs`: the repository has no `cancho.toml` and no `.cancho-rev` yet, so its compiler pin is a plan too. 6.5
     named one planned line and should have named both.
2. **Never overwrites: pass.** cancho-os, cancho-tools and cancho-jpeg refuse `init-folder-exists`; `git status` (ignored
   files included) is the same before and after.
6. **The gate:** the new section passes, 32 checks. On this Mac 42 checks fail in four sections this change does not touch (`cancho vcs` publishing, spike R-2, the gate runner's hang timing, the audit mutants harness); run on `main` on the same Mac, those sections fail alike (32, 5, 2, and 1 of the timing checks), so they are this machine's. **CI on the pull request passes the whole gate** (Linux, 24 min 48 s, the commit that built the program).

What it says. The derived half found more than the hand did: seven real dependents of cancho-tools that no session had
listed, against two words that are talk. So the confirmed `siblings.tsv` of cancho-tools is the weaker file, not the
program's. The board decided the same day: the seven are added to cancho-tools' file (cancho-tools PR 82), the two false lines
are not. Two changes would make the rule agree, and either needs the board's word before a second run, with a new pass
rule: count a word only outside comments (which needs a comment syntax a file kind, so `.py`, `.sh`, `.js`, `.cho`), or
count `scripts/` only where a line clones, fetches or pins (`git clone`, `fetch`, `_REF`, `_REV`), as cancho-os and
cancho-rl do. Points 3 to 5 wait for the drafting question, which is not built. *(Built the same day: section 6.7.)*

### 6.7 Batch 1: reading of points 3 and 5 (2026-12-07, the session's)

Built: `forge product draft` (6.3; `src/product_draft.cho`, pure, 9 unit tests; `src/product_draft_cmd.cho`;
`scripts/check_product_draft.sh` in the gate, every refusal reached and each shown to leave `product.md` unchanged). The forge
binary's effects are unchanged (`cancho authority`: the same `performs` list, 29 more pure functions). `spike/product-init/ask.sh`
and `run.sh` as 6.3 and 6.4 say. The five repositories of 6.4, shallow clones at the heads in `batch1/run1/<repo>/head`; Haiku
(`claude-haiku-5-5`), thinking off, 1 and 5 USD a million tokens in and out. Evidence: `spike/product-init/batch1/`.

**Run 1** (4,000 tokens of answer at most). Two of five drafts came out empty and one was refused:

* cancho-agent (12 items) and cancho-code (19) wrote every item `... (from <source>).`, a full stop after the sources. 6.3
  says an item *ends* with its sources, so the program struck all 31, rightly by its rule, and wrote three empty parts and no
  intent for each.
* cancho-gpu's answer stopped at the bound, 4,000 tokens, before `END`: `draft-answer-invalid`, nothing written.
* cancho-db (14 items) and cancho-ssh (13) were kept whole.

**Changed after run 1, said here, not hidden.** (a) The program takes one full stop after the sources as the sentence's, and
drops it (`product_draft.item`, a test of it). (b) cancho-gpu was asked again with 8,000 tokens at most. **Run 2**
(`run.sh` with `REDO=1`: the same clones at the same heads; the folder made again; a reply that ended with `END` kept, not asked
again, so only cancho-gpu was asked):

| repository | open issues | items kept | struck | intents | asked, USD |
|---|---|---|---|---|---|
| cancho-agent | 0 | 12 | 0 | 4 | 0.0167 |
| cancho-code | 25 | 8 | 11 | 5 | 0.0227 |
| cancho-db | 2 | 14 | 0 | 5 | 0.0253 |
| cancho-ssh | 0 | 13 | 0 | 4 | 0.0181 |
| cancho-gpu | 24 | 16 | 0 | 5 | 0.0414 (run 1, cut off) + 0.0419 |

cancho-code's 11 struck items all name `(from README.md)` with no backquotes, which 6.3 does not take as a source; the 8 kept
are those that name an issue. Left as the rule says: what the README says of cancho-code is missing from its draft, and the
owner sees the struck lines in the pull request.

3. **Every fact has a source: pass**, all five (run 2). Every sibling line printed with the file that gave it, every item of
   the drafted parts ends `(from ...)` with a source the program found, and no pattern of rule 3 in any folder (`run.sh`'s
   check, and `draft-private` in the program). In run 1 too, but only because the program struck what had none.
5. **Inside the cap: pass.** Both runs together, read from each ask's own usage line: **0.1662 USD of 0.25** (run 1 0.1243,
   run 2 0.0419). The worst any single question could have cost was 0.0658.
4. **The drafts are worth reading:** the owner's, in the five pull requests opened from `run.sh`'s branches (`forge-folder`).
   Not read yet.

What it says. The program, not the model, kept the folder honest: an answer that broke the format lost its lines and said
why, and nothing unsourced reached a file. The format is where the model failed, not the content: of five answers, two broke
6.3's line shape (the full stop; one of them also the backquotes) and one ran past its bound. A second question, or a format the model breaks less (sources as a closing
`Sources:` list, say), is the board's call before batch 2, with point 4's count. *(The owner read the drafts' trouble as deeper: the READMEs
 are behind the code. Section 6.8 is the answer, designed the same day.)*

### 6.8 The code before the documents (designed 2026-12-07, at the owner's word; nothing built)

Batch 1's drafts said what the READMEs said, and a README is a claim about the code, not the code. cancho-gpu's README was last
changed on 2026-12-05 at `4ddbf7e`; by 2026-12-07 37 commits had landed after it (merges not counted), 28 of them touching
files outside `docs/` and `*.md`, among them Qwen4's mixture of experts, EuroLLM 22B and serving 32,768 positions. Its draft
named none of it: its intents were two open issues of the README's time. And four of five drafts filled "What it will not do"
with what is *not yet* done (a gap) in place of what is decided against (a refusal).

**What the question is handed, besides 6.3's files** (each gathered by the operator's script, as the issues are, and each a
source the program checks):

| source | gathered by | names in an item |
|---|---|---|
| the effects of each program: `cancho authority <entry> --std`, for each `[[bin]]` of `cancho.toml` (or, with none, `src/*.cho`) | `ask.sh`, with the compiler at the product's pin | `` `authority` `` |
| pull requests merged in the last 30 days: number, date, title | `run.sh`, `gh pr list --state merged` | `#<n>` |
| the files of `src/` and the other top directories with code, by name only | the program (it reads the checkout already) | a path, as now |
| how far the README is behind: its last commit, and the commits after it that touch files outside `docs/` and `*.md` (merges not counted) | `run.sh`, from a clone with its history (`--filter=blob:none`, not `--depth 1`) | not a source: a fact |

The program takes `<issues>` as two lists in one file, the open issues and the merged pull requests (a third column `open` or
`merged`, so a line is `<n>` tab `<state>` tab `<title>`); `#<n>` is a source when it is on either. `forge product draft` gains
one argument, `<facts>`: the README's last commit and the count after it, written into `product.md`'s Facts with where they
came from.

**What the program does with them:**

* **A README-only line is marked.** When the README is 10 or more code commits behind, an item whose sources are only files
  ending `.md` is kept with ` — README only; the README is <k> code commits behind` after its sources, and printed
  `kept ... (readme-only)`. The owner sees at a glance which lines to doubt.
* **A refusal needs a refusal's source.** In "What it will not do", an item is kept only with `authority`, an issue or pull
  request, or a document; and an item with the words `yet`, `not been`, `not built` or `so far` is struck there
  (`struck will-not <k>: a gap, not a decision`). Gaps belong to the intents.
* Nothing else of 6.3 changes: the four parts, the placeholder, the refusals, the private patterns.

**What the question says, besides 6.3's rules:** what the code does now is in the merged pull requests and the authority
report; the README may be behind (the count is given); a line the code or a pull request shows comes before one only the
README says; intents follow the work merged in the last 30 days and the open issues; "will not do" is a decision, never a gap;
and one example of a sources ending done right (`` (from `README.md`, #12) ``) and two done wrong (`(from README.md)`,
`` (from `README.md`). ``).

**Pass rule (committed before any run).** Batch 1 again, the same five repositories at their heads on the day of the run, a
fresh `forge-folder` branch each (the five pull requests of 6.7 are closed and replaced, not stacked). Haiku, thinking off,
8,000 tokens at most, whole-run cap **0.25 USD**.

1. **Current.** In each repository that merged a pull request in the last 30 days, at least one kept intent names one of them.
2. **Decisions, not gaps.** No kept item of "What it will not do", in any of the five, says `yet`, `not been`, `not built` or
   `so far` (the program strikes them; the point is that the drafts are left with something: each of the five keeps at least
   one item there or says it has none).
3. **The format holds.** Across the five, items struck for their form (`no sources`, `not an item`, a source not `#<n>` or a
   path in backquotes) are at most 1 in 10 of the items written.
4. **Every fact has a source,** as 6.5 point 3, the new facts included.
5. **The drafts are worth reading,** as 6.5 point 4: the owner confirms at least three of five with no change beyond reordering
   or striking.
6. **Inside the cap,** read from each ask's usage.
7. **The gate,** with the new refusals and markings reached by tests.

Points 1 to 3 are the program's reading and are reported the day of the run; 5 is the owner's.

*(Added while building, 2026-12-07, before the run.)*

* **The effects report** is gathered by `spike/product-init/authority.sh`, in this order, because the five repositories hold
  their authority three different ways: the product's own check, if it has one (`tests/authority.sh`,
  `scripts/check-authority.sh`), run with the pinned compiler; the reports it commits (`authority*.json`, `authority*.txt`,
  outside `tests/`); and only failing both, `cancho authority` over each `[[bin]]`'s sources (or `src/*.cho` and
  `vendor/*.cho`). The pinned compilers of cancho-db (`1506cec8`) and cancho-ssh (`e9cbde86`) were built for it from the
  compiler's repository (stage 0 `a49ea779`, each reproducing itself). cancho-agent's cannot be gathered: its sources import a
  module its own test script fetches, so its facts say so and no line may cite `authority`.
* **`<facts>`** is two lines: `readme` tab `<commit>` tab `<date>` tab `<count>` (or `readme` tab `none`), and `authority` tab
  `yes` or `no`; anything else is `draft-facts-invalid`. A source `` `authority` `` is struck when the report was not handed.
* **The file names** are listed in the question by the script (`git ls-files`, at most 400), not by the program; a path is
  still a source only when the program finds it a regular file of the checkout.
* **The pull request quotes the effects report**, so the board can check a line that cites it.
* **The five pull requests of 6.7 are closed** with a link to their replacements, which are on a new branch,
  `forge-folder-code` (a branch is never force-pushed).

### 6.9 Keeping the documents current (a pointer; designed in `docs/always-on.md`, not here)

6.8 only stops the draft trusting a stale README; it does not make the README current. That is maintenance, so it is the
always-on loop's (slice B, `forge company tick`), as three things it does each tick, to be designed there:

* **Drift is counted.** The same count as 6.8, the README's code commits behind, for every product the loop watches; past a
  bound (to be set there) a `README` intent is opened in the product, a `draft` for the board like any other.
* **The rewrite is checked against the code.** A stage rewrites the README from the code, the authority report and the pull
  requests merged since; a judge checks each claim it makes against them. The owner's rule is that a README is rewritten,
  not added to, on every merge.
* **Numbers are generated, not typed.** A figure the README quotes from a measurement (tokens a second, a test count) comes
  from a file a script writes and CI checks with `--check`, as cancho-tools checks its schemas and manifest; a number cannot
  go stale when CI writes it.

And the same for this folder: the derived facts of `product.md` are derived again each tick, and a folder whose facts differ
from its code is stale, which Forge says before acting on it.

### 6.10 Reading of 6.8 on batch 1 (2026-12-07, the session's)

Run 3 (`spike/product-init/batch1/run3/`): the five repositories at their heads of that afternoon, Haiku, thinking off, 8,000
tokens at most. Each question asked once; none cut off, none refused. *(Correction, in place: the commit that built 6.8,
`5c04fee`, says 13 unit tests and 33 checks; they are 12 and 32.)*

| repository | README behind (code commits) | effects gathered | merged in 30 days cited by an intent | items written | struck for form | gaps struck | marked README only | USD |
|---|---|---|---|---|---|---|---|---|
| cancho-agent | 1 | no | 2 | 14 | 0 | 0 | 0 | 0.0232 |
| cancho-code | 82 | yes | **0** | 15 | 0 | 0 | 5 | 0.0291 |
| cancho-db | 2 | yes | 5 | 15 | 2 | 0 | 0 | 0.0410 |
| cancho-ssh | 1 | yes | 2 | 14 | 0 | 0 | 0 | 0.0397 |
| cancho-gpu | 28 | yes | 6 | 16 | 0 | 0 | 2 | 0.0595 |

1. **Current: FAIL**, four of five. cancho-gpu's draft is now of its code: Qwen4-35B at 32,768 positions (#334, #335), the
   front with one runner a model (#314, #333), Kolibri for cancho-code's agent loop (#300, #305); none of it was in run 2's.
   cancho-code merged ten pull requests in the 30 days, every one on `repo.patch` (#134 to #143), and no line of its draft
   names one: its intents are open issues, its purpose the README's, five lines marked README only (82 commits behind). The
   mark did its work there; the draft did not follow the code.
2. **Decisions, not gaps: pass.** No gap kept in "What it will not do" in any of the five (the program struck none: the
   question's rule held), and each keeps three or four decisions, a third of them from the effects report (cancho-gpu's front
   on 127.0.0.1 only, cancho-code's board with no network).
3. **The format holds: pass.** 2 of 74 items struck for form (cancho-db, two lines with no sources); in run 1 it was 31 of 74.
4. **Every fact has a source: pass**, all five.
5. **The owner's,** in the five new pull requests.
6. **Inside the cap: pass.** 0.1925 USD of 0.25.

Found, not in the pass rule: the question told the model that a README-only line is marked for the board, and it marked lines
itself, in the text: cancho-agent's nine lines begin `Board to confirm:` (its README is 1 commit behind, so the program marked
none), and three lines elsewhere carry `[README only, for the board]` beside the program's own mark. The program's mark is the
one to keep; the question should say the program marks, not the model.

What it says. Handing the code's evidence works where the evidence speaks of the product's own work (gpu, db, ssh). Where the
merged work is a tool the README does not name at all (cancho-code's `repo.patch`), the model kept to the README and the open
issues; the program cannot see that, only mark it.

### 6.11 Following the merged work (designed 2026-12-07, at the owner's word "redraft cancho-code from its repo.patch work")

What 6.10 found, in cancho-code's question: the merged pull requests were there, a flat list of 23 titles, 15 of them on
`repo.patch`, under a README 82 commits behind that never names it; the model wrote the purpose from the README. And the
question's own line ("a line only the README supports is marked so for the board") made the model mark lines itself. Two
changes to the question (`spike/product-init/ask.sh`), none to the program:

1. **The work, by area.** When the README is 10 or more code commits behind (the bound of 6.8), the question adds a block,
   *the work of the last 30 days by area*: the merged titles grouped by their first word before `:` or a space (lower case,
   `-` read as `.`, so `repo-patch` and `repo.patch selection` are `repo.patch`), each area with its count and numbers, the
   areas of three or more only. And one rule: each such area is named in "What it is for", cited by its pull requests; the
   README is then a source for what it still says, not for what the product is.
2. **The program marks, not the model.** The line becomes: the program marks a line only the README supports; write the item
   and its sources, nothing else (no note to the board, no mark of your own).

The reading adds two counts to `run.sh`'s line: `for-merged`, kept items of "What it is for" citing a pull request merged in
the 30 days; `self-marks`, kept items whose text before `(from` says `README only`, `board to confirm` or `for the board`.

**Pass rule (committed before the run).** cancho-code alone, its head on the day, a fresh `forge-folder-code2` branch (cancho-code#146
closed and replaced, not stacked). Haiku, thinking off, 8,000 tokens at most, cap **0.10 USD**.

1. **The purpose is the code's.** At least one kept item of "What it is for" cites a merged `repo.patch` pull request.
2. **Current,** as 6.8 point 1: a kept intent names a pull request merged in the 30 days.
3. **No self-marks:** `self-marks` is 0.
4. **The format holds and every fact has a source,** as 6.8 points 3 and 4 (at most 1 in 10 struck for form).
5. **Inside the cap.**
6. **The owner's,** as 6.5 point 4, in the replacement pull request.

Points 1 to 5 are the program's reading, reported the day of the run. A FAIL is reported as a FAIL, and nothing is re-asked
under this rule.

### 6.12 Reading of 6.11 on cancho-code (2026-12-07, the session's)

Run 4 (`spike/product-init/batch1/run4/`): cancho-code at its head of that evening, asked once, nothing cut off or refused.
The area block named one area, `repo.patch`, 15 merged.

1. **The purpose is the code's: pass.** The first item of "What it is for" is now `repo.patch`: it selects the code a request
   names, patches it, and refuses a change that fails the project's own build and tests (from #122, #125, #141). The README's
   two purpose lines follow it, marked README only by the program.
2. **Current: FAIL.** No intent names a merged pull request. Its five intents are open issues (#131, #104, #115, #80, #9),
   each cited rightly. What the reading shows: cancho-code has no open issue on `repo.patch` at all, so there is no tracked
   next step in the area where all its recent work is; the question tells the model intents are next work, and merged work is
   done work. The board's to settle: open the `repo.patch` issues, or say the area is finished for now.
3. **No self-marks: pass,** 0 (run 3: three lines elsewhere, nine in cancho-agent).
4. **The format holds and every fact has a source: pass,** 0 of 14 struck for form, every line sourced.
5. **Inside the cap: pass,** 0.0285 USD of 0.10.
6. **The owner's,** in the replacement pull request.

### 6.13 A redraft once the folder is merged (designed 2026-12-07, at the owner's word "redraft cancho-code after #147 merges")

6.12 found no open `repo.patch` issue in cancho-code; the owner had four opened (cancho-code#148 to #151, each from what
`docs/repo-patch.md` says it does not do yet). The question is unchanged (6.11's). `run.sh` takes `REDRAFT=1`: a repository whose
`forge/` is merged has it removed in the clone before `forge product init`, so the commit, and the pull request, is the change to
the merged folder. The program is unchanged: a merged `product.md` with its placeholder gone is refused as before
(`draft-not-a-draft`); a redraft starts from init.

**Pass rule (committed before the run).** cancho-code alone, at its head after #147 merged, a fresh `forge-folder-code3` branch.
Haiku, thinking off, 8,000 tokens at most, cap **0.10 USD**, asked once.

1. **The new issues are seen:** at least one kept intent cites one of #148 to #151.
2. **The purpose stays the code's,** as 6.11 point 1.
3. **No self-marks,** as 6.11 point 3.
4. **The format holds and every fact has a source,** as 6.8 points 3 and 4.
5. **Inside the cap.**
6. **The owner's,** in the pull request.

6.8 point 1 (an intent names a merged pull request) is not asked again here: 6.12 showed why it fails on a repository whose
next work is open issues, and that is a question for the pass rule of a batch, not of this run.

### 6.14 Reading of 6.13 (2026-12-07, the session's)

Run 5 (`spike/product-init/batch1/run5/`): cancho-code at the merge of #147, asked once, nothing cut off or refused.

1. **The new issues are seen: pass.** Intents 2 to 4 are #151, #150 and #149, in that order, after #131 (the acceptance check
   that refuses every unit); #148 (measuring the selection) is not among the five.
2. **The purpose stays the code's: pass.** Two of the five purpose lines cite `repo.patch` pull requests (#121, #122, #127;
   #128, #129, #141); one line is marked README only, against five in run 4.
3. **No self-marks: pass,** 0.
4. **The format holds and every fact has a source: pass,** 0 of 15 struck for form.
5. **Inside the cap: pass,** 0.0313 USD of 0.10.
6. **The owner's.** Two lines corrected by hand at the session's review, before the pull request: "What it is for" 3 said
   the narrowing (#128, #129, #141) limits what a change *changes*; it limits what the model is *shown*, and now says so. And
   "What it is for" 5 (the compiler pinned at a release, #117 to #119) was struck: upkeep, not what the product is for. The
   evidence keeps the folder as corrected; `reply` and `draft.out` are the model's and the program's.

6.8 point 1, not asked under 6.13, would pass here (two intents cite pull requests merged in the 30 days, #121 and #138).
