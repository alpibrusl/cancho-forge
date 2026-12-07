# From a problem to a tested feature: the roles Forge does not have yet

> **Status: a proposal, version 0 (2026-12-03). Nothing here is built.** It was written while one example
> was worked by hand: "add Wi-Fi to cancho-os on the Pi 4". The stages up to the list of issues have been
> played once, by model sessions under a person's direction; the stages after it have not been played at
> all, and their rows say so. It will be corrected as the example goes on. The readings are the
> assistant's. What is decided is the owner's and is listed at the end.

## 1. What is asked for

Today a company in Forge takes **an issue** and gives **a change**: one issue, written well enough, in a
repository whose tests run on the machine Forge runs on ([`company.md`](company.md) sections 16, 17 and
30; [`request-writer.md`](request-writer.md)). R-19 measured that link at eight of twelve.

The owner's picture is wider. A person states **a problem** ("add Wi-Fi to cancho-os on the Pi 4"). The
company understands it, finds out what it takes, works out where it goes in the repository, opens the
issues, builds them, and tests the result where it has to be tested, which for a driver is a board. A
person is told when the company cannot go on by itself: "to continue we need a board".

This document says which roles that needs, what each one is handed and hands on, how each can be
checked, and what the one example has shown so far.

## 2. The example, as far as it has gone

| stage | who played it | what it cost | what it gave |
|---|---|---|---|
| state the problem | the owner, in one sentence; one answer more (closed firmware is acceptable, handled as Linux distributions do) | — | the sentence |
| map the repository | one model session, read only | 47 tool calls, 238,000 tokens, 4 minutes | what Wi-Fi can use as it is, what must be extended, what is missing; the repository's own rules for a driver |
| research outside | one model session with web access | 64 tool calls, 294,000 tokens, 13 minutes | a brief in nine sections, a source for each claim, thirteen items it could not verify |
| design | the assistant, from the two reports | one session | cancho-os `docs/wifi.md`: the parts, five decisions, what is inferred |
| cut into issues | the assistant | the same session | 24 steps: 12 judged on the host, 9 on the board, 3 that are answers |
| build | not played | | |
| test on the board | not played | | |

What the example showed, each a requirement on a role below:

1. **The two reports disagreed with each other's assumptions and neither knew.** The map says "rely on
   the firmware's own key exchange"; the research says that depends on which of two firmware files is
   loaded, and that the default one probably does not. Only the stage that read both saw it. A design
   stage that takes one report cannot.
2. **The most important facts were the ones marked unverified.** Whether the chip is powered at start,
   whether the controller works the way this kernel drives its other one, whether the firmware does the
   key exchange: none can be settled by reading. Each became a step on the board. A research report
   without its "could not verify" list would have produced a design that reads as certain.
3. **The repository's rules changed the design more than the hardware did.** No file near 2,000 lines
   (three files are within 160 of it), no interrupts, a secret is never a word of a command nor a file, a
   new firmware call is a decision. A design written from outside sources alone would have broken four of
   them.
4. **The map found the repository's own documents wrong** in three places (two line counts and a status
   line). A role that trusts the documents over the files inherits that.
5. **Half the work can be judged without the board, if it is cut for that.** The twelve host steps exist
   because the design split every part into a half that holds no hardware and a half that does. That
   split is a design decision made for the builder's sake; nobody asked for it.
6. **What a person had to say was small, and none of it was "yes".** One sentence of problem, one of
   policy. Everything else that looks like a decision in the design has a default the company could have
   taken and recorded.

## 3. The roles

Each is an agent of its own: it starts with nothing but the files it is handed, and what it hands on is
a file, not a conversation. That is how a wrong report is found by the next role instead of being agreed
with.

| # | role | is handed | hands on | may touch | can fail how |
|---|---|---|---|---|---|
| 1 | **Brief** | the person's sentence; the repository's README and rules | a brief: the goal, what done looks like to the person, what is out, the questions only a person can answer | reads the repository | asks too much (a person is asked what a default would settle), or too little (builds the wrong thing) |
| 2 | **Map** | the brief; the checkout | a map: what exists that the feature builds on, with paths and lines; what must be extended; what is missing; the rules a change must keep; where the documents and the files disagree | reads the checkout, nothing else | a wrong claim about the code. Checked by sampling: each claim names a line, and a script opens it |
| 3 | **Research** | the brief; the map's list of what is missing | a research brief: what the feature takes, a source for each claim, and a list "could not verify" | the web, read only; no file of the company's but the brief | an invented fact. Checked by sampling its sources, and by rule 2 above: an item with no source is unverified |
| 4 | **Design** | the brief, the map, the research | a design: the parts, what each holds and how each is tested; the decisions, each with a default; every inferred or unverified fact with the step that will settle it | reads the three | a design the repository's rules refuse, or one that hides a guess. Checked against the map's rules, one by one |
| 5 | **Cut** | the design; the builder's bounds | the issues, in order, each of one kind: judged here (with what judges it), judged on hardware (with the line that must be seen), or an answer somebody owes | reads the design and the checkout | an issue the builder cannot build (too large, needs a file it may not write), or one whose "done" cannot be seen. Checked before any build: each issue against the bounds |
| 6 | **Write, build, review** | one issue | one change | as today | as [`request-writer.md`](request-writer.md) measures |
| 7 | **Bench** | one hardware issue; the built image | what was seen: the console's text, kept as evidence, and "seen" or "not seen" | the board, through the one way the operator lends (here: an SSH hop and a serial line); nothing else of the operator's network | a false "seen". Checked by the text itself: the issue names the line, the evidence holds it or does not |
| 8 | **Steer** | everything above, and each result as it comes | what happens next: the next issue; back to Design when a board step contradicts the design; a message to a person when nothing else can go on | the company's own state | goes on when it should stop, or stops when it should go on |

Three of these exist in part. Role 6 is the company's change flow. Role 8's "tell a person" is
`forge company waiting` and `notify` ([`notify.md`](notify.md)). Role 1 is nearest to issue intake
(section 30 of `company.md`), which takes an issue and not a problem.

### 3.1 What a person is for

cancho-os states it in its own rules, in the owner's words: a person lends and is not asked; an agent
works on its own or reports to another agent, and a person's yes is what is left over. So the pipeline
is not built around approvals.

* **A decision with a default is taken, recorded and said**, not asked: which reference driver to follow,
  how to split the modules, which firmware file. The person may overturn it; the design says what then
  changes.
* **A person is told, and the work that does not depend on the answer goes on**, in exactly three cases
  the example met:
  1. *Policy the company was not given*: closed firmware in an open-source project.
  2. *Something only a person has*: a board, a cable, a Wi-Fi passphrase. This is "to continue we need a
     board". It is not a failure and not a question about the design; it is a missing grant.
  3. *More authority than the company holds*: a new call the kernel may make to the firmware, where the
     repository's rules say "a new tag is a decision".
* **The message names what is blocked and what is not.** "Steps 14 to 24 need a board; steps 1 to 12 are
  going on" is a different message from "waiting".

### 3.2 The bench

The role the example has that no other work in Forge has had. What it needs, from the one board there is:

* **A grant, like any other.** The board is reached one way (a hop through another machine, a serial
  line that one reader may hold at a time). A company with no such grant escalates case 2; a company with
  one uses it without asking.
* **Steps that say what must be seen.** Every board step of the example ends in one line of console text
  (`wifi: chip 4345 revision 6`). The bench does not judge; it looks for the line.
* **A way back.** A kernel that does not boot leaves the board dead until a person is at it. Today the
  board has no fallback image. Until it has, a bench step that installs a kernel can cost a person a
  trip, and the bench must know which steps those are: loading into memory for one run is safe, writing
  the card is not.
* **Its evidence is the console's own text**, kept with the step, as a build's evidence is its test
  output.

### 3.3 What comes back from the bench

A board step can end three ways, and they go to three places:

* the line was seen: the next step;
* the line was not seen and the code is wrong: back to build, with the console's text as the failure;
* the line was not seen and the **design** is wrong (the firmware will not do the key exchange): back to
  Design, which changes the document and the steps that follow. The design lists in advance which step
  can do this, so Steer does not have to guess which kind of failure it has.

## 4. What must change in what exists

* **The builder may write new source files** in a feature's change. The pilot forbids them; a driver is
  mostly new files. The bound becomes the issue's: the files the issue names.
* **An issue carries its kind and its judge.** The writer today is given an issue and the files it names.
  A step cut by role 5 also says what judges it and where the vectors come from.
* **A second implementation as the judge.** cancho-os believes a pure module only against vectors another
  implementation made. So each host step needs a small script written from the published format, by an
  agent that has not seen the module. That is a role inside role 6, and it is the one place where Python
  is the oracle, as it already is in these repositories' tests.
* **An epic's state.** A change today stands alone. Twenty-four steps with an order, where a late one can
  send the work back to the design, is state the company does not keep.

## 5. How each role would be measured before it is built in

As the request writer was: the rule written before the run, the run on work the design has not seen.

| role | a first measure |
|---|---|
| Map | twenty of its claims drawn at random, each opened: the line says what the map says |
| Research | twenty claims drawn at random: the source says it; and no claim outside "could not verify" is without a source |
| Design | the map's rules, one by one: kept or broken; and each unverified item of the research has a step |
| Cut | each issue against the builder's bounds without building; then the share of host issues the builder does build |
| Bench | a board step known to pass and one known to fail: it says "seen" and "not seen" |

The example gives the first numbers for Cut and for role 6 as soon as its twelve host steps are put to
the builder: that is the next thing to do, and it needs no board.

## 6. What this document does not know

* Whether the builder builds a step of this size at all. R-19's issues were fixes of a few lines in
  existing files; these are new modules of some hundreds.
* What Steer has to decide in practice: no result has come back yet.
* Whether one model can play Map or Research at a lower cost: both were played by a large model, once.
* Anything about a second example. One feature, one repository, one board.

## 7. Decisions (the owner's)

1. Whether a feature's change may write new source files, and how that is bounded.
2. Whether a company may hold a grant to a board, and what a bench step may do there without a person
   (run an image once: proposed yes; write the card: proposed no, until the board has a way back).
3. Which role is built first. The proposal: **Cut**, measured on this example, because everything after
   it depends on its issues and it can be measured with what exists.

## 8. The first measure: the twelve host steps put to the builder *(designed 2026-12-03; the set and the rule fixed here, before the run; `spike/feature/`)*

**What is run.** The twelve steps of cancho-os `docs/wifi.md` that need no board, each as one request to
the builder as it is on cancho-code main, model `claude-haiku-5-5`, one build of at most four attempts a
step, in the order 1 to 12, a ceiling of $6.

**What had to be decided to run it at all**, each a finding about the roles and not about Wi-Fi:

* **The builder cannot work in cancho-os.** Its gate compiles every source file of a repository together
  and runs every test against them. cancho-os is a kernel: its files build only for the board, each test
  names its own sources, and the commands that do so are lines of a CI file. A company needs the
  repository to say how a part of it is built and judged, and this one says it only to a person. So the
  steps are built in a **staging repository**: `src/` and `tests/` holding one small pure module of
  cancho-os (`boot.cho`, as the pattern) and what the steps add. Moving the result into cancho-os is a
  change of its own, by hand, and is not measured here.
* **The pinned compiler is older than cancho-os** (editions to 12; the kernel's hardware modules are 13
  and 14). The pure modules need neither, so they are written at edition 12.
* **The steps of `wifi.md` were not requests.** A row of a table ("the arguments of CMD52 and CMD53") is
  what a designer writes. What the builder needs is the functions' names and signatures, the rule for
  every input including the wrong ones, and examples. Writing that for twelve steps took longer than the
  design did, and it is where the knowledge of the formats is put down: role 5 (Cut) is two roles, one
  that orders the work and one that **specifies** each piece. The writer is not used: the specified step
  is the request.
* **The judge had to exist before the build.** `spike/feature/wifi/oracle.py` is a second implementation
  of every step, in Python, written from the formats and not from any cancho (there is none). It makes
  each step's examples: about a third are shown in the request, the rest are a test the builder never
  sees (`proofs/`). The held-out tests were compiled against empty functions of the specified signatures
  before the run: all twelve compile and all twelve fail there.

**The rule.**

* A step is **done** when its build is accepted and its held-out test passes on the result. **Wrong**
  when the build is accepted and the held-out test fails, a held-out test that no longer compiles because
  the build changed a signature included. A held-out test that fails for a fault of the harness is
  corrected and judged again, and said.
* **The run passes with at least eight of twelve done and none wrong.**
* A step that is not built does not stop the ones after it: later steps of the same module add their
  functions to the file if it is there and make it if it is not.

**What it cannot show.** That the formats are right: the oracle and the requests were written by the same
session from the same reading of the sources, so a format misread is in both, passes, and is found on
the board. That the modules fit the kernel. Anything about the roles before Cut, which were played by a
larger model and are not measured at all.

## 9. The run, read against the rule *(run 2026-12-03; evidence `spike/feature/wifi/run1/`; the reading is the session's, not a person's)*

**It fails the rule: ten of twelve done, one wrong, one not built.** Eight were needed and ten were done,
but the rule also says none wrong, and step 7 is wrong.

| step | build | attempts | held-out test |
|---|---|---|---|
| 1 | accepted | 3 | passes |
| 2, 3, 4, 5, 6, 9, 10, 11, 12 | accepted | 1 each | passes |
| 7 | accepted | 1 | **fails** |
| 8 | refused (`tests-failed`, four times) | 4 | not run |

Twenty builder calls, 443,945 tokens in and 212,901 out: $0.15 by input and output alone (the column of
`results.tsv`), $0.16 with the cache's writes and reads counted at 1.25 and 0.1 of the input price. Step 1
was run alone first to check the harness and the other eleven after it, into the same staging repository;
no harness fault was found and nothing was judged twice.

**Step 7: the request left an input without an answer, and the two readings differ.** The request said
the bytes "begin with those four bytes" (a version byte 0x20, a priority, an interface, a count) and gave
the answer by the fourth. The builder also refused any frame whose first byte is not 0x20. The held-out
test has a frame that begins 0x21, which a real firmware sends (the low half of that byte is flags), and
expects it read. The request never said the first three bytes are not examined; the builder guarded what
it was told was always so. With that one case taken out, the held-out test passes on the build (checked
after the run, not a second judgement: the step stays wrong). This is what the held-out test is for: the
build passed its own test and every example shown.

**Step 8: an example too long to copy.** All four attempts failed at the same assertion of the builder's
own test: the count of bytes of the first example, which is 200 bytes written as 400 hex digits, most of
them zeros. In the last attempt's test that literal is 439 digits long. The model cannot copy a long run
of one character, the other four examples (13 to 76 bytes) were copied right, and the function under them
was never reached. The longest example in any other request is 104 bytes, in a held-out test the model
never copies.

**Both faults are in the requests, which this session wrote in the role of the specifier.** Neither is a
harness fault in the sense of the rule, so neither is judged again: the run failed.

**A second run, on the two corrected requests** *(the set and its rule fixed here, before it is run;
`spike/feature/wifi/fix/`, made by `oracle.py <out> fix`)*. Step 7's request now says that only the
fourth byte is looked at. No example of step 8 is over 96 bytes. Nothing else differs: the rules, the
oracle's functions, the split of shown and held. Both are built in the staging repository as it was after
step 6 (so step 7's first build is not there), one build of at most four attempts each, the same model and
builder. **It passes if both are done by the rule of section 8.** It is a measure of two corrected
requests on the two steps the corrections were made for, and says nothing more than that.

**The second run passes: both done** *(run 2026-12-03; evidence `spike/feature/wifi/run2/`)*. Step 7 was
accepted at its second attempt (the first was refused `path-duplicate`, a fault of the reply's form) and
step 8 at its first; both held-out tests pass. Three calls, $0.02. So every one of the twelve steps has
now been built by the small model and passed a test it never saw, ten at the first request and two after
the request was corrected. That sentence is not the first run passing: the first run failed, and what it
measured is that two of twelve requests written by a careful specifier were faulty in ways the specifier
did not see.

## 10. The process that was followed, and what of it is general *(the session's account of its own work; nothing here is measured beyond sections 8 and 9)*

What was done for Wi-Fi, in order, with what each stage was handed and what it left:

| stage | handed | left | who did it here | what checked it |
|---|---|---|---|---|
| Brief | one sentence from the owner | the same sentence, and two answers (firmware files allowed; a board is at hand) | the owner | nothing |
| Map | the sentence, the repository | where the feature touches the code, what patterns exist, what is missing | an agent, 4 min | nothing |
| Research | the sentence, the map's questions | the facts, each with its source, and the facts not found | an agent, 13 min | nothing |
| Design | map and research | `docs/wifi.md`: parts, what each may hold, steps marked host, board or decision | the session | the owner, not yet |
| Order | the design | twelve host steps in an order where each needs only those before it | the session | the run: no step failed for a missing earlier one |
| Specify | one step, the facts | a request: signatures, a rule for every input, examples | the session | the second implementation, and the run |
| Oracle | the facts, not the request's code | a second implementation; shown and held-out examples | the session | all held-out tests fail on empty functions |
| Build | the request | a change and its own test | the builder, small model | its gate, then the held-out test |
| Judge | the change, the held-out test | done, wrong or not built | a script | the rule, written before |

Five things carry over to any Forge company, whatever it makes.

**1. Split every feature by what can prove it, before splitting it by anything else.** The first cut was
not by module or by size but by proof: steps a test on any machine can settle (twelve), steps only the
thing itself can settle (nine, on the board), steps only the owner can settle (three). The three kinds
have different costs and different owners: the first is cents and no one waits; the second needs an
instrument the company has or must ask for; the third is a question. A company in another trade has the
same three with other names: what a test settles, what only the real system settles (a customer's
database, a payment provider's sandbox, a device), what only a person may decide. **The design's job is
to move as much as it can into the first kind.** Here that meant pulling every format and every state
machine out of the driver into modules that take numbers and bytes and hold nothing, which is also the
shape the kernel wanted for its own reasons.

**2. A feature needs a second implementation, written before the first.** The builder's own test and
every example shown passed on a wrong build (step 7). What caught it was a case the builder never saw,
made by a different program from the same facts. For a format or a rule that is a few lines of a script;
it is not product logic, so it may be in any language. Where no second implementation can be written (a
page's look, a prose answer) this stage has no cheap form, and a company whose work is mostly that kind
should not expect this pipeline's numbers.

**3. The specifier is the role that fails, and it fails silently.** Two of twelve requests were faulty.
Neither fault was visible to the one who wrote them, and neither was a wrong fact: one left an input
without an answer, one asked the model to copy what it cannot copy. Both can be checked by a program
before a cent is spent on building:
   * *every input has an answer*: the oracle is run on inputs the request's stated conditions exclude; if
     it answers, the request must say what it answers (step 7);
   * *no example is past what the model copies*: a bound on a literal's length and on a run of one
     character (step 8; 104 bytes was copied by no one, 76 was copied right, 200 was not: the bound is
     somewhere between and is not measured);
   * *the held-out test fails on empty functions and compiles against the signatures*: done here by hand.
   These belong in Forge as checks on a request, with rule tags, the way the builder's refusals have them.

**4. A repository must say, to a program, how a part of it is built and judged.** The builder could not
work in the repository the feature is for, and a staging repository was made by hand. Every company will
have repositories like that: a kernel, a monorepo, a site. What Forge needs from each is small and can be
one file: for a path, the command that checks it and the command that tests it. Without it the map can be
made and the design written, and nothing can be built. This is the first thing to ask of a repository
when a company takes it on, before any feature.

**5. What a person was needed for, counted.** Four things in this example: the sentence; a policy that
was not written down (closed firmware files: allowed, as distributions handle them); an instrument (the
board, and the way to reach it); and the word to merge. None was an approval of work in progress. The
passphrase of the network will be a fifth, at the first board step that joins. Every one is of the three
kinds section 3 allows, and each, once answered, is a line the company keeps: the firmware answer is now
policy for every later driver, and the board's address is now a fact of the company. **An escalation that
is answered should not be asked twice**, which means the answer is stored where the roles read, not in
the conversation it was given in.

**What this account cannot claim.** Stages Map to Oracle were done by a larger model in one session that
knew the whole example, so nothing here shows that separate agents, each handed only its row of the
table, would leave the same. The Specify and Oracle rows were written by the same hand, so a misread
format is in both. And twelve pure steps of one feature in one repository are one example: the board
steps, where the instrument is slow and a wrong step can leave the board unreachable, are the part of
this pipeline most unlike what Forge already does, and they have not been tried.

**What comes next, in the order that tests the most for the least.**

1. The three request checks of item 3, in Forge, measured by putting the first run's twelve requests
   through them: they should refuse 7 and 8 and pass the other ten.
2. The first board step (the controller answers and the chip says what it is), with the staging modules
   moved into a cancho-os branch by hand. The board is at hand and reachable.
3. The Specify role given to an agent that is handed one row of `wifi.md` and the research notes, on the
   twelve steps, judged by the same oracle: the measure of whether the role that failed can be played by
   something other than this session.

## 11. The second example: a screen, with Specify and the judge given away *(designed 2026-12-04; the rule fixed here, before any request exists)*

The example is cancho-os `docs/screen.md`: text on a Pi 4's monitor. Its section 7 names nine steps that need no
hardware. Item 3 of section 10's list is what is tried, on new work and not on the twelve steps the session had
already specified: there the session's own requests would have been the measure of the agent's.

**Who plays what.**

* Brief, Map, Research and Design: the session, as before. Not measured.
* **Specify**: one agent, handed `docs/screen.md` as committed, the builder's bounds (one module a file, pure,
  edition 12, the pinned compiler to check a signature with), and one request of the Wi-Fi set as the pattern.
  It writes the nine requests without their examples, and a file of empty functions of its signatures.
* **The judge**: a second agent, handed the nine requests and nothing of the design. It writes a second
  implementation in Python and, from it, each request's examples and the test the builder is never shown.
* The builder: as in section 8 (`spike/feature/run.sh`, `claude-haiku-5-5`, at most four attempts a step), a
  ceiling of $4.
* The session runs the harness. It does not change a request, the judge or a test. When a file does not compile
  or a held-out test does not fail on the empty functions, the fault is handed back to the agent whose file it
  is, in the tool's own words. **Every hand-back is counted and said.**

**The rule.**

* A step is **done** when its build is accepted and its held-out test passes on the result; **wrong** when the
  build is accepted and the held-out test fails. As in section 8.
* **The run passes with at least six of nine done, none wrong, and no request changed by the session.**
* Reported and not judged: the hand-backs; what each agent cost in tokens, so far as the harness says; where
  the judge and a request disagree, which of the two was right, as read by the session afterwards.

**What it cannot show.** That the examples are right: the judge reads the same requests the builder does, so a
rule the request states wrongly is in both. Section 7 of `screen.md` is the only other statement of the rules,
and the session reads the requests against it after the run, not before. One feature, one run.

## 12. The screen's run, read against the rule *(run 2026-12-04; evidence `spike/feature/screen/run1/`; the reading is the session's)*

**It passes: eight of nine done, none wrong, no request changed by the session.** $0.094 for the builder.

| step | what | build | attempts | held-out test |
|---|---|---|---|---|
| 1 | `outq`: the queue | accepted | 1 | 16 of 16 |
| 2 | `term`: one byte applied | accepted | 1 | 14 of 14 |
| 3 | `term`: the grid up a line | accepted | 4 | 10 of 10 |
| 4 | `paint`: how many cells fit | accepted | 2 | 9 of 9 |
| 5 | `paint`: a colour as a pixel | accepted | 2 | 8 of 8 |
| 6 | `paint`: a cell's offset | accepted | 1 | 7 of 7 |
| 7 | `paint`: a row of a character | accepted | 1 | 10 of 10 |
| 8 | `paint`: the plan for a scroll | accepted | 1 | 10 of 10 |
| 9 | `bdf`: a font file read | **not built** | 1 | - |

The three modules built are 374 lines of cancho.

**Hand-backs: none.** The Specify agent's empty functions compiled as it left them (it found for itself that a
module alone cannot be checked and compiled them through a throwaway test). The judge's eighteen test files
compiled the first time, and all nine held-out tests failed on the empty functions before the run, as they must.
What the two agents used, as the harness reports it: 135,000 tokens and 5.6 minutes for Specify, 178,000 tokens
and 11.3 minutes for the judge. That is far more than the builder's nine cents, and it is not priced here: the
agents ran on the session's model, the builder on `claude-haiku-5-5`.

**Step 9 was not built, and the cause is the step's size.** The builder's reply was cut off at its output limit
twice (16,000 tokens, then 32,000, almost all of it thinking), and the build ended `provider_error` after one
attempt with no change. The request is 325 lines and 18,900 bytes; the others are 59 to 202 lines. This is the
failure R-19 met once (section 49 of `request-writer.md`, the writer's reply cut at the same limit), now on the
builder's side. The fault is upstream of Specify: the design made "a font file read" one step, and the role that
orders the work (Cut, played by the session) did not check a step against any bound of size before it was
specified. Specify then did what was asked and stated every rule of the format, which is what made it long.

**What the judge found in the requests.** One contradiction: request 8 remarks that two of its values are equal
when there is one row, and by its own formulas it is another pair that is. The judge followed the formulas and
said so; the builder was not misled (step 8, one attempt, 10 of 10). Six more places, five of them in request 9,
where the words allowed two readings and the judge chose one and listed it. None was handed back, because the
rule gave the session no right to change a request; whether the choices are the ones the design meant is only
known for steps 1 to 8, and there only as far as the design says anything (below).

**What Specify decided that the design had not.** Its report lists some forty decisions (the layout of the queue
in its array, what each wrong input answers, that `apply` holds no cells and the caller stores them, limits for
every size). The session read that list against section 7 of `screen.md` after the run and found none that
contradicts it, and two faults of the design that Specify reported instead of hiding: byte 127 is drawn "as a
block" by step 2 and left blank by step 9, since ordinary fonts have no shape for it; and a grid of 255 by 255
does not fit an `[int]` array, so the grid is bytes. The session did not read all 1,373 lines of the requests
against the design; it read the report, and the held-out tests are the judge's reading of the requests, not the
design's.

**Against the Wi-Fi run.** There the session specified twelve steps by hand, wrote the judge, and the first run
failed its rule (10 done, 1 wrong, 1 not built; two requests had to be corrected). Here no request and no test
was written or corrected by the session, and the run passes at the first try. The two are not the same work:
these nine steps are arithmetic and a small state machine, with no published format to get wrong except in
step 9, which is the one that was not built.

**What this does not show.** That the modules are what the kernel needs: they have not been put in cancho-os and
nothing has been drawn with them. That Specify and the judge can be played by a smaller model. That the two
agents are independent in the sense that matters: both are the same model, and a misreading both would make
passes.

**What comes of it.**

1. A bound of size on a step, checked by Cut before Specify: the request's length is known only after it is
   written, so the check is on the request, and one over the bound goes back to Cut to be split. Request 9 would
   have been refused at 18,900 bytes against a largest built of 9,200 (request 2).
2. Step 9 cut in three (the lines and words of the file; the cell's size and the judging of one character; the
   table written) and put through the same two agents and the builder.
3. The judge's list of places it had to choose is the most useful thing a role handed back, and nothing reads
   it: a request with such a list should go back to Specify once before the build.

## 13. A bound on a request's size, and step 9 cut in three *(designed 2026-12-04; the rule fixed here, before the requests exist)*

**The bound.** Twenty-one requests have been put to the builder in sections 8 and 11. The twenty of 9,235 bytes
or less were all answered within the builder's output limit (nineteen built, one refused on its tests); the one
of 18,889 bytes was cut off twice and cost three times what any other did. One point above and twenty below do
not place the line. It is put at **12,000 bytes**, a third above the largest request that was answered, and it
is a guess to be corrected by every run: the builder's limit is on what it writes, not on what it reads, and a
request's length only stands in for that.

**Where it is checked.** By the harness, before a build is paid for (`spike/feature/run.sh`): a request over the
bound is not built and its row says `refused (request-too-large)`. That is the measure; the check in Forge
itself, with its rule tag and a test that reaches it, comes after the bound has survived a run.

**What is run.** cancho-os `docs/screen.md` section 7 now cuts step 9 in three (steps 9, 10, 11). The same two
roles as in section 11, continued by the same two agents (they keep what they had read; neither is shown the
other's files beyond what section 11 allowed), the same builder, a ceiling of $2. Two things are added to the
process, both from section 12's list:

* a request over the bound goes back to the session, which cuts the step again; each such return is counted;
* **the judge's list goes back to Specify once before the build.** Where the judge had to choose a reading,
  Specify says which is meant and changes the request's words; the judge then makes its examples again. One
  round, counted, whatever is left after it.

**The rule.**

* A step is **done** or **wrong** as in section 8.
* **The run passes with at least two of the three done, none wrong, no request over the bound when built, and no
  request changed by the session.**
* Reported and not judged: the requests' sizes; how many places the judge listed and how many Specify changed;
  the returns for size; whether `bdf.table` on the real font (`spleen-8x16.bdf`, 2.3.0) gives byte for byte the
  table the judge's reader gave, which is the one cancho-os draws with today.

**What it cannot show.** Whether 12,000 is the right number. Whether a fresh agent would do as well as one that
had already written request 9.

## 14. The font file's run, read against the rule *(run 2026-12-04; evidence `spike/feature/screen2/run1/`; the reading is the session's)*

**It passes, at the minimum: two of three done, none wrong, no request over the bound, no request changed by
the session.** $0.065 for the builder. **The step the other two exist for, the table, was not built**, so the
check of `bdf.table` against the real font was not made and cancho-os still draws with the table the judge's
Python reader made.

| step | what | request | build | samples | of which thinking | held-out test |
|---|---|---|---|---|---|---|
| 9 | `bdf`: lines, words, numbers, a row of hex | 8,756 B | accepted | 1 | 5,265 of 10,223 tokens | 16 of 16 |
| 10 | `bdf`: the cell judged | 8,190 B | accepted | 2 (first cut off) | 16,000 of 16,000; 15,030 of 19,226 | 13 of 13 |
| 11 | `bdf`: the table | 11,457 B | **not built** | 3 (two cut off) | 16,000 of 16,000; 26,816 of 32,000; 22,934 of 28,491 | - |

Reported and not judged: the judge listed 13 places and Specify worded all 13 again, changing no rule (one
round, before the build). The session's record shows no request returned for size.

**Step 11 was written, and thrown away by a clock.** Its first two replies were cut off at the output limit
(16,000 tokens, then 32,000). The third ended on its own with a program of 13,166 characters. By the files'
times the build tool had given the step up eleven seconds earlier (`provider_error` at 19:36:05, the reply at
19:36:16, the step begun at 19:31:05): the three replies took 70, 128 and 113 seconds, and the tool waits five
minutes for all of them together. The program was not kept, so nothing is known of whether it was right.

**The bound of section 13 held and measured the wrong thing.** All three requests were under 12,000 bytes and
two of the three steps still lost their first reply whole to thinking. What the builder writes is not set by the
request's length:

* *(**Corrected 2026-12-04, the same evening:** this place said "the file is written out again at every step", and
  that a module built in steps grows every later reply. It is false. The builder answers with the items it adds
  and its test file, and the tool puts them into the file (cancho-code `docs/repo-patch.md`, the envelope): step
  10's reply is four functions and a test, 8,340 characters, and holds none of step 9's. Step 11's 13,166
  characters were not kept, so what was in them is not known. The session wrote the claim from the sizes alone,
  without opening a reply.)*
* **Thinking is counted in the same limit as the program.** In four of six replies thinking was more than three
  quarters of what was written; in two it was all of it.
* **The first limit is too low for this builder, and the wait does not know about the retries.** A first reply
  at 16,000 tokens was cut off in two steps of three; the tool then asks again at 32,000, and three replies do
  not fit in its five minutes.
* **The verdict names the wrong cause.** `provider_error` is what the row says; the provider answered every
  time with status 200. The harness's row says `refused ()` with nothing between the brackets.

**What this changes, none of it done here.** The bound on a request stays in the harness as a cheap first
check, and is not what goes into Forge as the rule. What is to be measured next, each against a rule written
first:

1. the builder's first output limit begun where its second now is (the harness can ask for it: the agent takes
   the last `--max-tokens` it is given);
2. the wait made long enough for the three replies the agent may ask for, and the agent stopped when the wait
   ends (it was left running, and its last reply was paid for after the verdict);
3. a time limit said as one in the run's log, so that a row says what happened. *(A cut-off already has its
   own: when every reply is cut off the agent gives up and the attempt is `agent-gave-up`.)*

*(Corrected with the above: the list had a first item, "a step that adds to a file answers with what it adds",
which is what the tool already does.)* Items 2 and 3 are in the build tool (cancho-code), not in Forge. Step 11
is to be put again, unchanged, after them.

**What it cannot show.** Three steps, one run, one builder. That step 11's program was lost to eleven seconds
says the step is near what this builder can do in the time given, not on which side.

## 15. Step 11 put again, after the build tool's wait *(designed 2026-12-04; the rule fixed here, before the run)*

**What changed, outside Forge.** cancho-code pull request 144: a wait that ends is said as `agent-timeout` with
its seconds (the verdict word is as before, so Forge reads what it read), and the default wait is 900 seconds in
place of 300. In the harness: `FIRST=32000` gives the builder 32,000 tokens for its first reply in place of the
operator's 16,000, and a row whose attempt has no tags shows the attempt's word (`refused (provider_error)` or
`refused (agent-timeout)`, not `refused ()`).

**What is run.** Request 11 of `spike/feature/screen2`, byte for byte as it was built in section 14, with its
held-out test as it was, on the repository as steps 9 and 10 left it. The same builder (`claude-haiku-5-5`),
the build tool built from pull request 144's branch, `FIRST=32000`, a ceiling of $1. One run.

**The rule.** Step 11 is **done** when the build is accepted and the held-out test passes; **wrong** when the
build is accepted and the held-out test fails; otherwise **not built**. **The run passes when step 11 is done.**
Reported and not judged: the replies, their thinking and their seconds; whether `bdf.table` on the real font
(`spleen-8x16.bdf`, 2.3.0) gives byte for byte the table cancho-os draws with.

**What it cannot show.** Which of the two changes did it, if it passes: both are made at once, because the
question here is whether the step can be built, not what each change is worth. One step, one run.

## 16. The third example: a keyboard, with Map, Research, Design and Cut given away *(designed 2026-12-04; the rule fixed here, before a map, a design or a request exists)*

**The sentence.** *A USB keyboard plugged into the machine types at cancho-os's console.* The owner's, in the
session's words; the owner chose the example.

**What is not in it.** The controller under the keyboard is other sessions' work (cancho-os issues 94 and 97,
with their own pull requests) and is not touched. The feature begins where a device's descriptors and its
reports are bytes that something hands up, and what is built here is proven on recorded bytes; a key typed on
a real keyboard is a later step that waits for that work. Nothing goes to the board in this example.

**Who plays what.** Sections 8 and 11 gave away the builder, then Specify and the judge. The four stages before
them were the session's, and section 12 found its fault there: the session cut a step too large and nothing
checked it. Here they are four agents, each handed only what is listed, each leaving one file:

| stage | handed | leaves |
|---|---|---|
| Map | the sentence; the repository (cancho-os `main`) | where the feature touches the code, what is there, what is missing, its questions |
| Research | the sentence; the map's questions | the facts, each with its source; the facts not found |
| Design | the sentence, the map, the research; `docs/screen.md` as the pattern of a design | cancho-os `docs/keyboard.md`: the parts, what each may hold, every step marked host, machine or decision |
| Cut | the design; sections 12 to 15 of this document (what a step's size did to the builder) | the host steps in an order where each needs only those before it, each with its functions named and a reason it is one step |
| Specify, the judge, the builder | as in section 11, by new agents | as in section 11 |

The session writes the sentence and this rule, starts each agent, carries each file to the next, and runs the
harness. **It changes no word of a map, a research, a design, a cut, a request, a judge or a test.** A file
that cannot be used (a design that names no step, a request that does not compile) goes back to the agent
whose file it is, with the reason; every such return is counted and said. A decision a stage marks for the
owner is put to the owner and not answered by the session, except where a step can go on with the choice left
open (a table that can be replaced).

**The rule.**

* A step is **done**, **wrong** or **not built** as in section 8.
* **The run passes with at least two thirds of the cut's host steps done (rounded up), none wrong, and no file
  of any stage changed by the session.**
* Reported and not judged: the returns; what each agent cost in tokens and minutes; each request's size and
  each reply's thinking; every place where the session, reading afterwards, would have designed or cut
  otherwise, with the reason; the decisions left for the owner.

**What it cannot show.** That the design is right for the kernel: nothing here is put into `kernel.cho`, and
the screen's own design fault (a queue the kernel could not hold) was found only there. That the facts are
right beyond what the judge's second implementation shares with them. One feature, one run. The agents run on
the session's model, the builder on `claude-haiku-5-5`; the cost of the first is reported, not priced.

## 17. Step 11's second run, read against section 15's rule *(run 2026-12-04; evidence `spike/feature/screen2/run2/`; the reading is the session's)*

**It passes: step 11 is done.** Accepted on the second attempt, held-out test 19 of 19, $0.043.

| attempt | reply | written | of which thinking | seconds | what happened |
|---|---|---|---|---|---|
| 1 | 1 | 5,285 tokens | 2,302 | 19 | a test and no `table`: refused by the tool's gate (`tests-failed`, the test calls a function that is not there) |
| 2 | 1 | 32,000 | 27,616 | 131 | cut off at the limit |
| 2 | 2 | 24,750 | 19,564 | 98 | a program of 12,221 characters, accepted |

**The table is the kernel's.** `bdf.table` as built, run on `spleen-8x16.bdf` 2.3.0 whole (156,616 bytes),
answers 1,536 and writes byte for byte the 1,536 bytes cancho-os draws with today (the table the judge's Python
reader made; the hex text in cancho-os `src/pi_screen.cho`). Checked by a cancho test the session generated
from the two files and ran once; it is not committed, because it holds the font.

**What the run says of the two changes: less than was hoped.** The second attempt took 229 seconds, so it would
have fitted the old wait of 300 as well, and a reply was still cut off at 32,000 tokens with 27,616 of them
thinking. The step was built because the builder was asked again, not because either change made room. What the
changes did do is the part that was certain beforehand: a wait that ends would now be called one, and the
attempt of section 14 (311 seconds) would not have been thrown away.

**What stands after three runs of this step.** For this builder, a function that joins several earlier ones
and has many ways to refuse costs 20,000 to 28,000 tokens of thinking for about 3,000 of program, whatever the
request's size (11,457 bytes here) and whatever the first limit. That is the quantity a cut should bound, and
nothing measures it before the build. Two cheap things are left untried: asking the builder for less effort
from the first reply (the agent lowers it only after a cut-off), and a limit on thinking apart from the limit
on the program.

**Before the keyboard's run (2026-12-04, added to section 16 without changing its rule).** The files of the
stages are in `spike/feature/keyboard/` as the agents left them (home paths cut from the copies): `stages/`
(map, research, cut, Specify's notes, the judge's list), `issues/` (each request with the judge's shown part
joined to it by `cat`), `proofs/`, `oracle.py`, `stub/`. The design is cancho-os `docs/keyboard.md` on the
branch `keyboard-brief`. The cut is 19 steps. The build tool is cancho-code pull request 144's; the builder's
first limit is the operator's (16,000); the ceiling is $4. Two thirds of 19, rounded up, is **13**.

## 18. The keyboard's run, read against section 16's rule *(run 2026-12-04; evidence `spike/feature/keyboard/run1/`; the reading is the session's)*

**It fails the rule as written: fifteen of nineteen done (thirteen were needed), and three counted wrong.** No
file of any stage was changed by the session. $0.26 for the builder, 28 replies, 4 of them cut off.

| steps | build | held-out test |
|---|---|---|
| 01 to 15 | accepted, fourteen on the first attempt, 13 on its second | pass, all fifteen |
| 16a | **not built**: four attempts, each refused on one of the builder's own tests, a different one each time | - |
| 16b, 17, 18 | accepted (18 on its second attempt) | **fail**: the test does not compile |

**The three "wrong" steps are one fault, and it is the harness's.** Step 16a adds `begun`, which starts the
block the later steps work on. It was not built; the harness went on. The held-out tests of 16b, 17 and 18 call
`begun` and do not compile, which the rule counts as a held-out test that fails. Nothing is known of whether
what the builder wrote for those three steps is right. In 16b it wrote a private function of its own for the
part of 16a it needed, which a later 16a would now collide with. The rule is not bent: by its letter the run
fails. What the rule did not foresee is a step built on a step that was not, and the harness had the means to
prevent it (the cut says what each step uses) and did not read them.

**Returns, counted.** Cut to Design: two (nine questions, then one). The judge's list to Specify: one (30
entries: 14 worded again, 16 left, no rule and no signature changed). To the session: none; no file failed to
compile, and every held-out test failed on the empty functions before the run.

**What each stage cost**, as the harness reports it (tokens, minutes; the session's model):

| stage | tokens | minutes | left |
|---|---|---|---|
| Map | 161,000 | 2.6 | 265 lines, 19 questions for Research, 9 for the owner |
| Research | 246,000 | 9.3 | 537 lines, all 19 answered from a fetched source |
| Design | 176,000 | 6.2 (three turns) | `docs/keyboard.md`: 13 host items, 9 machine, 10 decisions |
| Cut | 136,000 | 4.4 (two turns) | 19 steps, one rated high |
| Specify | 194,000 | 10.9 (two turns) | 19 requests (largest 5,699 bytes), 37 choices noted |
| The judge | 311,000 | 43.9 | a second implementation, 38 test files, a list of 30 |

1.2 million tokens and 77 minutes of agents, against 26 cents of builder. The judge is more than half the time.
Unasked, it also wrote the feature a third time in cancho and ran 1,381 changed copies of that against its own
held-out tests; three survivors showed two holes in the tests, which it closed. That is where its minutes went,
and it is the first check in this document of the held-out tests themselves.

**What the stages caught that the session's own stages had not, in sections 8 and 11.**

* Cut asked Design nine questions, and three of them stopped a request from being written (a contradiction in
  one item, a table with no rows, a layout with no stated form). In section 12 the fault was of this kind and
  nothing asked.
* The judge found that a later step (the Spanish layout) would break the test the builder writes at an earlier
  one. Specify changed the earlier request's words. No earlier run had a check across steps.
* Research found that on the Pi 4 every USB 2.0 socket is behind a hub, which cancho-os's USB design rules
  out. That is a fact for other people's work (cancho-os issue 97), found by a stage that was not looking for it.

**Where the session, reading afterwards, would have cut otherwise.**

* The cut's ratings did not predict the builder. The one step rated high (17) was accepted on its first
  attempt; the step that was not built (16a) was rated low to medium. 16a is four small functions, and its
  refusals were all on tests the builder wrote for itself, a different one each time: it is the builder's own
  test that failed it, four times, not the size of the step.
* Step 16 was split late (after Design's answers) into 16a and 16b, and the split put the function everything
  later needs into the step with the most to say about a block's every word.

**The decisions left for the owner** are the ten of `docs/keyboard.md` (D1 to D10), each with the design's
recommendation. None was needed to build.

## 19. Steps 16a to 18 put again *(designed 2026-12-04; the rule fixed here, before the run)*

**What is run.** Requests 16a, 16b, 17 and 18 and their held-out tests, byte for byte as in section 18, on the
repository as step 15 left it (the work of 16b, 17 and 18 from the first run is not kept: it stands on a 16a
that is not there). The same builder and build tool, a ceiling of $2. One change to the harness: `STOP=1`, a
step that is not built ends the run. The harness still does not read what a step needs; stopping at the first
is the crude form.

**The rule.** A step is done, wrong or not built as before. **Counting steps 01 to 15 from section 18 and these
four from this run, the keyboard passes with at least thirteen done and none wrong.** Fifteen are done already,
so what this run can change is whether any is wrong. Reported: how far it got.

**What it cannot show.** Why 16a failed four times in the first run; a second run that builds it says only that
it can be built.

## 20. Steps 16a to 18, read against section 19's rule *(run 2026-12-04; evidence `spike/feature/keyboard/run2/`; the reading is the session's)*

**The keyboard passes on its second run: nineteen of nineteen done, none wrong.** Fifteen from section 18, four
from this run. $0.09 for the builder here, $0.35 over both runs. The first run failed its rule and stays failed;
this is a second run, with one change to the harness, and no change to any request or test.

| step | build | attempts | held-out test |
|---|---|---|---|
| 16a | accepted | 1 | 7 of 7 |
| 16b | accepted | 2 | 8 of 8 |
| 17 | accepted | 1 | 9 of 9 |
| 18 | accepted | 4 | 10 of 10 |

On the finished repository all nineteen held-out tests and all nineteen of the builder's own tests pass
together (run once by the session). The four modules are 1,388 lines of cancho.

**What the two runs say together.**

* Step 16a was refused four times in the first run and accepted at once in the second, from the same request
  on the same repository. One request, one builder, and the outcome is not settled by either: a step that is
  not built once is not thereby too large or wrongly specified, and the first thing to do with it is to put it
  again. The harness gives a step four attempts in one conversation with its refusals; a fresh start was worth
  more than the fourth attempt.
* Building on a step that was not built cost three steps and a failed run. The harness needs, from the cut, the
  steps each step uses, and must leave those out when one is missing. `STOP=1` is the crude form and loses
  steps that did not need the missing one (18 needs 16a only in its held-out test).
* The order of cost is unchanged from section 12 and now measured across six stages: about 1.2 million tokens
  of agents on the session's model for 35 cents of builder.

**Not done.** Nothing of this is in cancho-os: the four modules are in the run's repository, and joining them
to the kernel is the design's machine items, which wait for the controller (cancho-os issues 94 and 97) and
for the owner's ten decisions. Nothing of the pipeline is in Forge's own code yet: the stages were started by
the session, one agent at a time, and the returns between them were carried by hand.

## 21. The harness reads what a step needs, and puts a stuck step again *(built 2026-12-04; a change to the measuring tool, tested with no model)*

Section 18's failure and section 20's finding, made into the harness (`spike/feature/run.sh`).

**What a step needs is the cut's to say, in a file.** `needs.tsv` in a set: a step, a tab, the earlier steps its
own code uses. For the keyboard the Cut agent wrote it from its own `cut.md` (`spike/feature/keyboard/needs.tsv`,
19 lines; the session changed none). A step with a need that is not done is not built: its row says
`skipped (needs NN)` and nothing is paid.

**What a held-out test needs is read from the test.** The judge may call more than the step does (step 18's
test starts a block with 16a's `begun`; step 18 itself uses only step 09). The harness reads the calls
`module.name(` in the test and finds each function's step in the requests (the first request that shows
`fn name`, under the module the request's held-out test is named for). When such a step is not done the row's
proof is `unjudged (needs NN)`. **An unjudged step is neither done nor wrong**: the rules of sections 8 to 19
have no word for it, and the next rule written must say how it counts.

**A stuck step is put again from a fresh start.** `FRESH=n` (1 when not given): a build that ends with every
attempt refused is started again, in a new work directory, with none of its refusals carried over. The attempts
column reads `4+1`. A provider's failure or a time limit is not put again. One fresh start is a choice made
from one observation (16a: four refusals, then accepted at once); it is not a measured number.

**The test** (`spike/feature/test-run.sh`, a stand-in for the build tool, the real compiler for the held-out
tests; ten lines, all hold):

* six made-up steps: one never built and put again once; the step that needs it skipped and never asked for;
  a step whose held-out test calls it left unjudged; a step stuck once and built on its fresh start; the step
  after it built;
* `FRESH=0`: the stuck step stays stuck and the step that needs it is skipped;
* a set with no `needs.tsv` behaves as before, held-out test failing as in section 18;
* the keyboard's real set with the rows of section 18's first fifteen steps and 16a not built: 16b and 17 are
  skipped, and step 18's held-out test is read to need 16a.

So section 18's run, had the harness been this one, would have read: fifteen done, 16a not built after two
starts (or built on the second), 16b and 17 skipped, 18 built and unjudged; none wrong.

**What it does not do.** It does not come back to a skipped step when the step it needed is built later in
another run (the rows are kept, so a second run does not try them: the row must be removed by hand). The
reading of a test's calls is by text: a function named alike in two modules is told apart by the module, a call
through another name is not seen. And all of this is still a shell script beside Forge, not Forge.

## 22. The first of it in Forge: `forge.feature_cut` *(built 2026-12-04; pure functions and their tests; nothing called them then: section 23 is the first command that does)*

What the shell harness decides in sections 13 and 21 is Forge's to decide. The first part is now a module of
Forge, in cancho, with a rule tag for each refusal, a row for each in `docs/architecture.md` section 7, and a
test that reaches each (`src/feature_cut.cho`, `tests/feature_cut_test.cho`, eleven tests).

| the harness's decision | in `forge.feature_cut` | rule |
|---|---|---|
| a request over the bound is not built (section 13) | `request(size, bound)`, `request_bound()` | `request-too-large` |
| the cut's file is read (section 21) | `read(text, spans, need)` | `cut-malformed`, `cut-step-duplicate`, `cut-need-unknown` |
| a step with a need not done is skipped | `missing(n, need, outcome, step)` | `step-need-missing` |
| a held-out test's calls are read, and the request that shows a function found | `next_call(test, at, m)`, `shows(request, name)` | `proof-need-missing` |

The harness refused nothing about a cut's file: a line of another shape was read as no needs. The module
refuses it, with three tags. The tests hold the keyboard's own cut and the state of section 18's first run:
16b and 17 answer step 16a as missing, 18 may be built, and the line of 18's held-out test that calls `begun`
is read as a call of `typed.begun`.

**Not in Forge yet, said plainly.**

* No command of `forge` reads a cut or a set of requests; the functions are called by their tests only. The
  harness is still the shell script and still decides for itself.
* The joining of a test's calls to the steps (which module a request belongs to, the first request that shows
  a function) is two functions and no third: the caller must write the loop, and none does.
* A stuck step put again from a fresh start (`FRESH`) is not here: it is a matter of starting a worker, which
  is the company runner's, and the number of fresh starts is not measured.
* "Unjudged" is an outcome this module knows; no rule of sections 8 to 19 says how it counts, and the company
  layer has no such state for a step.
* The stages before the build (Map to the judge) are still started by a session by hand.

**What comes next, in the order that needs least.** A command that checks a set before anything is paid for
(`forge feature check <set>`: the cut read, every request under the bound, every held-out test's calls
resolved, each refusal printed with its tag), since it needs only an `Fs` to read and no worker; then the
harness calling it in place of its own awk; then the steps as steps of a company, which is where a fresh start
and the outcome "unjudged" must be designed.

## 23. `forge feature check`: a set judged before anything is paid for *(built 2026-12-04; a command of `forge`; no model, no worker)*

Section 22's next step, built. `forge feature check <set-dir> [bound=<bytes>]` reads a feature's set of steps
from files and prints every refusal with its rule tag. It reads and prints: it writes no file, takes no lock
and starts no worker, and the authority report of the `forge` binary is the same as before it
(`docs/authority.txt` unchanged).

**The set, as Forge reads it.** Forge lists no directory; every path comes from the cut.

| file | holds |
|---|---|
| `<set-dir>/cut.tsv` | the cut, a line a step in the order they are built: `step<TAB>needs<TAB>module` (at most 8,192 bytes) |
| `<set-dir>/issues/<step>.md` | the step's request, as the builder is given it |
| `<set-dir>/proofs/<module>_proof<step>_test.cho` | its held-out test, which the builder is never shown (at most 1 MiB) |

The third part of a cut's line is new: the module a step's code is in. The harness took it from the name of
the held-out test's file, found with a glob; Forge has it said. `forge.feature_cut.read` accepts the line
with or without it (1 to 32 letters, digits and `_`, the first not a digit; anything else is `cut-malformed`),
and the keyboard's `needs.tsv` is now `cut.tsv` with the third part (`spike/feature/keyboard/cut.tsv`). The
harness reads `cut.tsv`, or `needs.tsv` where a set still has that.

**What is judged, in this order.**

1. The cut is read. One that is not there or is over its size is `cut-missing`; one that is not a cut is
   refused with the tag section 22 gave it. Nothing more is read then.
2. Every request is read. One that cannot be read is `request-missing`; one over the bound (12,000 bytes, or
   `bound=`) is `request-too-large`, and so is one over 65,536 bytes, which is not kept.
3. Every held-out test is read. A step whose line names no module, or whose test cannot be read, is
   `proof-missing`.
4. Every call `module.name(` of a test is put to `forge.feature_cut.owner`: the first step of the cut, in its
   order, whose module is that one and whose request shows the function (a line that begins `fn name` or
   `pub fn name`). A module the cut does not name is not judged (the standard library's, the test's own). A
   module of the cut with no request that shows the function is `proof-call-unknown` (the first such call of
   a test is named, once). A function first shown by a step later in the cut is `proof-need-later`: the test
   could not be run when its own step is built. Step 4 is left out when a request is not held, since a
   function it shows would be answered as unknown; the line then says `test calls not read`.

**What is printed.** A line a step, `NN: module, test calls 14,15,16a` (the other steps whose functions its
held-out test calls, in the cut's order, or `-`). Each refusal is a line that says where and then the line
`refusal: <tag>`. The last line of a set with no refusal is `valid: N steps`. Exit status 0 for that; 1 when
anything was refused; 2 for bad usage or a set directory that is not an ok path (`refusal: path-invalid`).

**The keyboard's set, read by it.** Valid, 19 steps, in 0.06 s of processor time on the session's machine.
Sixteen tests call no other step's function. Step 16b's calls 14, 15 and 16a; step 17's calls 14, 16a and
16b; step 18's calls 09, 12, 13, 16a, 16b and 17. That is what section 18's first run showed the hard way:
16a was not built, and the tests of 16b, 17 and 18 could not compile. Every line is compared with what
`grep`, `sed` and `awk` make of the same files (`scripts/check_feature.sh`).

**How it is tested.** `tests/feature_cut_test.cho` (fourteen tests) reaches the pure half: the module part of
a line, `module_of`, `owner`. `scripts/check_feature.sh` runs the built binary on sets made with `printf`:
29 checks, each of the nine tags the command can print reached, the set compared before and after to show
nothing was written. The script was run against seven deliberate faults put into `src/feature_cmd.cho` (a
test's own step counted as a call, the later-step check begun one step late, an unknown call printed every
time, the bound off by one, the request size limit not told apart, the cut's size limit raised, a missing
request not marked) and failed on each. The gate runs it.

**The harness calls it.** `FORGE=<forge binary>` given to `spike/feature/run.sh` puts the set to the command
before the staging repository is made; a set it refuses is not built at all and the refusals are printed.
`spike/feature/test-run.sh` holds two checks of that (twelve in all with `FORGE` given, ten without). The
harness still reads the cut and the calls with its own `awk` during the run, because the outcomes it reads
them against (a step done or not) are in its own file and not in Forge.

**Not done, said plainly.**

* `step-need-missing` and `proof-need-missing` are still printed by no command: they are judged against what
  became of each step in a run, and a run is not Forge's yet.
* The check reads text. A call through another name (an `import ... as`, a function passed as a value) is not
  seen, and a request that names a function only in prose shows nothing.
* A set with no held-out test for a step is refused. The Wi-Fi and screen sets have no `cut.tsv` and are not
  read by this command.
* `FRESH`, "unjudged" as an outcome with a rule, and the stages before the build are where section 22 left
  them.

**What comes next.** The steps of a feature as steps of a company: a manifest made from a checked set, so
that the company runner starts the builds, keeps what became of each step in its journal, and prints the two
tags above itself.

## 24. The keyboard's driver: a second feature on the same module set *(designed 2026-12-05; the rule fixed here, before a design of the driver, a cut or a request exists)*

The keyboard's pure half is built (sections 18 and 20) and joined to nothing. Since then the USB layer it
stands on was built by another session (cancho-os PR 171: a device configured, an endpoint opened, reports
received; a real keyboard's reports read on one Pi 4 once it was asked for the boot protocol). What is left
is the driver and its join to the console. This run puts that to the pipeline.

**What is different from section 16, and is the thing measured.**

* The driver is mostly machine code, which no held-out test on the host can judge. The Design role is asked
  to cut it in two: everything the driver *decides*, as pure functions (built by the pipeline as before),
  and a thin part that only calls the layer below (not built by the pipeline in this run). How much of the
  driver the Design role manages to put on the pure side is counted: lines of each part when both exist.
* The set is put to `forge feature check` (section 23) before any build. A set it refuses goes back to the
  role whose file is refused (the Cut's for the cut, the Specify role's for a request, the judge's for a
  held-out test), each return counted. Nothing is built until it answers `valid`.
* The harness is given `FORGE=`, so the check is also the run's first act.

**The rule.** The same as section 16's, with the check added:

1. The set is `valid` by `forge feature check` before the first build, and the number of returns it caused is
   written down. A set that is never made valid fails the run.
2. Of the steps of the pure part, at least two thirds are done (accepted, held-out test passed) in the first
   run, and none is wrong (accepted, held-out test failed). A step unjudged or skipped is neither; it is not
   done.
3. One run, a ceiling of 1 USD for the builder, `FRESH=1`, the bound of 12,000 bytes, the operator's builder
   (`claude-haiku-5-5`) and its first output limit as they are.
4. As before: the session changes no file of any stage's agent; a fault goes back to the agent whose file it
   is, counted; the stages' tokens and minutes are written down; every reading is the session's.

**Not claimed by this run, whatever it gives.** That the keyboard works: the thin part is written and joined
after it, by the session, and is shown in QEMU and then on the board, and that is said apart. A second
measurement, whether the builder can write the thin part with QEMU as its judge, is not designed here.

## 25. The keyboard's driver, read against section 24's rule *(run 2026-12-05; evidence `spike/feature/kbd-drive/`; the reading is the session's)*

**The rule passes.** Seven steps, seven done, none wrong, in one run.

| step | holds | build | attempts | held-out test | USD |
|---|---|---|---|---|---|
| 01 | `room`, `most`, `begin`, `word` | accepted | 1 | pass | 0.0043 |
| 02 | `switch`, `lost`, `set` | accepted | 1 | pass | 0.0059 |
| 03 | `found` | accepted | 1 | pass | 0.0055 |
| 04 | `next`, `due`, `lamps` | accepted | 1 | pass | 0.0068 |
| 05 | `received` | accepted | 1 | pass | 0.0066 |
| 06 | `answered` (the one that joins the others) | accepted | 1 | pass | 0.0239 |
| 07 | `setup`, `asked` | accepted | 1 | pass | 0.0066 |

The builder cost 0.060 USD for a module of 421 lines. Step 06 took 75,442 tokens in and 32,650 out, three to
six times any other step, in one accepted attempt: the pattern of section 17 (a function that joins earlier
ones is where the builder spends), this time under the limit.

**Rule 1, the check.** `forge feature check` answered `valid: 7 steps` on the first set put to it: no return
caused by the check. It read step 06's test as calling steps 04 and 05, which is what the cut says step 06
needs. The Specify and judge roles had been told the check's rules in their briefs (each function's signature
line in the request of the step that first adds it; a test calls nothing of a later step), and both said they
held to them by script. So this run does not show the check catching a fault; it shows a set written to its
rules passing it. The harness ran it again as its first act.

**Returns between the roles: two, both to the Design role, none after the requests existed.**

* The Cut returned five questions (what a function answers for a block outside the slice; an answer above 0;
  what state a lost keyboard is left in; a flag on reaching the reading state; whether the first poll is due).
  All five were settled in the design's text, and three helper functions were named so that two steps agree.
* The Specify role returned five gaps it had filled with its own reading. The Design role confirmed all five
  and changed none: no request was rewritten.
* The judge found no request that disagrees with the design and no shown test that fails on its reference; it
  listed six places where a request says more than the design, none changed. Of 669 mutants of its reference
  656 fail a test; it gives the 13 that survive as changing nothing a caller can see. That reading is the
  judge's, not checked by the session.

**The stages, as the harness counted them.**

| stage | tokens | minutes |
|---|---|---|
| Design (the driver, section 9 of the kernel's document; resumed twice for the questions) | 274,330 | 6.3 |
| Cut | 172,549 | 1.8 |
| Specify | 263,836 | 6.3 |
| Judge | 166,946 | 29.7 |

About 878,000 tokens and 44 minutes before the build; the build itself about five minutes. No Map or
Research stage was run: the feature stands on the keyboard's own (section 16).

**What section 24 asked to be counted: how much of the driver is on the pure side.** `kbd_drive.cho`, built by
the pipeline: 421 lines. The thin part, written by the session from the design after the run:
`usb_kbd.cho` 227 lines and `console.cho` 29, 256 together. So 62 lines in a hundred of the driver were built
and judged by the pipeline. In the thin part every condition asks a pure module; whether that holds is a
reader's to judge, no test says it.

**Apart from the rule, and not a claim of this run:** joined to the kernel (cancho-os PR 174), the driver
types at the console in QEMU at the first build that compiled: `about` pressed on QEMU's keyboard is answered,
a key held 1,500 ms types 21 of itself, the kernel's authority report is unchanged. One fault was the
session's own, in the thin part and found by reading before any run: the place of a count in the status line.
Nothing has run on a board.

**What this adds to sections 18 and 20, in the session's reading.**

* A feature that is mostly machine code was put through the pipeline by asking the Design role to move every
  decision into pure functions. The builder then built all of it at the first attempt, and the hand-written
  remainder worked at once. One feature; the split was the Design role's, and how far that generalises is not
  known.
* Telling the roles the check's rules beforehand cost nothing and the set passed. Whether the check earns its
  place is shown by section 18 (a set that would have been refused before 0.11 USD was spent), not by this run.
* Still by hand: the session starts each role, carries questions between them, copies the set together, and
  joins the result. That is the next thing to put in Forge (section 23, "What comes next").

## 26. Forge names the next stage: `forge feature next` and `forge feature ran` *(built 2026-12-05; two commands of `forge`; no model, no worker)*

Section 25 ends on what was still by hand: the session starts each role and carries the questions between
them. Which role runs next, and to whom a question goes, were therefore the session's decisions. They are
Forge's now: `forge.feature_steer` (`src/feature_steer.cho`, pure) decides, and two commands read and
write the files (`src/feature_steer_cmd.cho`). Forge still **starts** nothing: whoever starts the agents
asks `next`, starts what it names, tells `ran`, and asks again. `spike/feature/stages.sh` is that loop as a
script, and it holds no decision.

**The run's directory.** No directory is listed; every path comes from the flow and the journal.

| file | whose | what |
|---|---|---|
| `flow.tsv` | the operator's | a line a stage, in the order they run: `stage<TAB>need,need` or `stage<TAB>-`. A need is an earlier stage whose output the stage reads, and the only stages it may ask. The text is a cut's (`feature_cut.read`), with at most 16 stages |
| `steer.tsv` | Forge's (`ran` appends; nothing else writes it) | the journal: what each run left |
| `out/<S>.<R>.md` | stage S's run R | what it hands on. A run that hands on writes this file; other files it makes are named in it |
| `asks/<S>.<R>-to-<T>.md` | stage S's run R | what it asks T, **in place of** handing on |
| `asks/<S>.<R>-to-<T>.answer.md` | stage T | its answer. The first line is `changed: yes` (T changed its own output to answer) or `changed: no` |

**The journal.** One line an event, the parts apart by a tab: `ran S R` (handed on), `none S R` (left
nothing), `ask S R T`, `answer S R T yes|no`, `silent S R T` (T was run to answer and left none). `ran`
writes them from the files: an ask file of the run that was next means an ask, even if an output is there
too; else the output of that run means `ran`; else `none`.

**The rules** (each a test of `tests/feature_steer_test.cho`):

1. An ask that is not answered is answered before any stage runs.
2. After its asks are answered the asker runs again, and is shown the answers.
3. An answer that says `changed: yes` makes every stage between the answerer and the asker that had handed
   on run again, in the flow's order, before the asker does. `changed: no` leaves them.
4. Else the first stage in the flow's order that has not handed on runs. When there is none: `finished`.
5. An ask is a **return**. More returns than the bound (`returns=<n>`, 6 when none is given) is
   `returns-exhausted`: the feature stops for a person.
6. A stage that twice in a row leaves nothing (no output, no ask; or, asked, no answer) is not run a third
   time: `stage-silent`.
7. `ran` for a stage that is not the one `next` names is `stage-not-next`, and writes nothing.
   *Added after section 30:* `ran <run-dir> <stage> failed` is the word of whoever started the stage that
   the start did not end well. The stage then left nothing (`none`, or `silent` for an answer), whatever
   files are there. `stages.sh` says it when the agent's exit status is not 0.
8. A journal these rules could not have written is not used: `steer-journal-invalid`.

`next` prints the decision as a first line (`run <S>.<R>`, `answer <T> <S>.<R>` or `finished`) and then a
line a file: `write` what must be left, `read` what the stage is handed, `ask` where it may ask, `before`
what its own run before left, `change` the output an answering stage may change (and, since section 44,
`because`: the asks and answers that changed what a stage that runs again had read). So the text a stage is
started with is its role's file and those lines; nobody composes it.

**Checked.** 11 unit tests; `scripts/check_steer.sh`, 37 checks on the built binary, in the gate: each of
the six refusals, `ran` reading each kind of result from files, and a whole run started by `stages.sh` with
a stand-in agent (a shell script following a recipe): two returns, one of which makes the stage between run
again, the journal compared line for line. One test reads the keyboard driver's own history (section 25)
and decides as the session did by hand.

**What it is not.**

* Forge does not start the agents. The loop is a script, and in a company it would be the runner's
  (`forge company run`): not joined.
* Nothing goes back from the build or from `forge feature check` to a stage. A set the check refuses, or a
  step the builder cannot build, still stops with a person.
* An answering stage cannot itself ask. A judge that needs the design asks Specify, and Specify answers
  from what it has.
* `changed: yes` is the answerer's word. Forge does not compare the output before and after.
* No budget: a stage's tokens are not counted by Forge, and nothing bounds them but the bound on returns.
* One feature at a time in a directory, no lock: two loops on one directory would both append.

## 27. The fourth example: a keyboard unplugged, with Forge naming every stage *(designed 2026-12-05; the rule fixed here, before the design, the cut or the requests exist)*

**The feature.** "A USB keyboard that is unplugged while cancho-os reads it stops cleanly, and one plugged
in again types again without a command." The kernel's own design lists it as not done (`docs/keyboard.md`
9.6 of cancho-os, PR 174): the layer below has no word for "gone". As in section 24, most of it is machine
code, and the Design role is asked to put every decision in pure functions.

**What is fixed before the run** (`spike/feature/unplug/`): `flow.tsv` (design; cut, which reads design;
specify, which reads both; judge, which reads specify alone, so that it never sees the design), the four
role files under `roles/`, and `in/brief.md`. The checkout the stages read is cancho-os at the commit of
PR 174 (`3d912c7`). The seed of the build is that commit's pure keyboard modules and their tests.

**Who starts the agents.** No agent that a script could start is granted to this run: the operator's key
is for the builder, and the command-line agent on this machine is not signed in. So the session is the
agent, and that is the difference from "one command": `stages.sh` is run with `-` for the agent command, so
it writes each order (the role file's text and `next`'s lines) and stops; the session starts one agent told
only to read that file and do what it says, calls `ran` for the stage the script named, and starts the
script again. The agents are the
session's own (a large model), as in sections 16 and 24.

**The rule.**

1. **The stages pass** when Forge reaches `finished` under `returns=6` and the session **intervened zero
   times**. An intervention is any of: a file under the run's directory written or changed by the session
   after the first `next` (the orders are the script's); a message to an agent that is not the role file and `next`'s lines; an agent
   started that `next` did not name; a line of the journal not written by `ran`. A refusal by Forge's own
   rule (`returns-exhausted`, `stage-silent`) is not a pass, and it is not a fault of section 26 either:
   it is reported as what happened.
2. **The set passes** when `forge feature check` accepts what the stages left at the first try. If it
   refuses, the run stops there (section 26: nothing goes back from the check) and that is counted.
3. **The build passes** when every step is done (accepted, and its held-out test passes) or is unjudged
   with its reason, and **none is wrong**; ceiling 1.00 USD, bound 12,000 bytes, `FRESH=1`, as before.
4. Counted, whatever the outcome: the returns and which stage asked which; the stages run again because an
   answer changed something; tokens and minutes a stage; how many of the design's items are host and how
   many machine.

**What this run cannot show.** That a script can be the loop with a real agent (section 26 shows it with a
stand-in only). Anything about the machine part: no kernel is built and nothing runs in QEMU or on a
board. Whether the roles' files are good: they were written by the session from the briefs of sections 16
and 24, once.

## 28. The unplugged keyboard, read against section 27's rule *(run 2026-12-05; evidence `spike/feature/unplug/`; the reading is the session's)*

**The rule's three parts pass.** One run, one feature, and the stages asked nothing: so the part of section
26 that carries a question back was **not exercised by a real stage**. It stands on its tests and the
stand-in run only.

| part of the rule | result |
|---|---|
| 1. the stages | `finished` after four starts, one a stage; 0 returns of 6; 0 interventions. The journal is four lines (`run1/steer.tsv`) |
| 2. the set | `forge feature check` accepted it at the first try: `valid: 7 steps` (`run1/check.out`) |
| 3. the build | 7 of 7 done, each accepted at the first attempt and its held-out test passed; none wrong; 0.048 USD of a 1.00 ceiling (`run1/results.tsv`) |

**What the session did.** For each of the four orders: started one agent told only to read the order file
and do what it says, then ran `forge feature ran` for the stage the script named, and started the script
again. Before the first `next` it made the run's directory from the committed files, filled in
`in/places.md`, and made the directory a git repository to keep a snapshot after each stage. It read each
agent's last message (the roles say nobody does; it changed nothing).

**One fault, the session's, outside the rule's three parts.** The first start of the build gave the compiler's
path with `..` in it. The build tool refuses such a path, so every step was refused or skipped before anything
was paid. It was started again with the path written plainly, on a new directory; the table above is that
run. No file of a stage was touched.

**The stages, as the harness counted them.**

| stage | tokens | minutes | asked |
|---|---|---|---|
| Design | 186,178 | 5.8 | nothing |
| Cut | 92,861 | 1.9 | nothing |
| Specify | 113,388 | 3.5 | nothing |
| Judge | 152,079 | 10.1 | nothing |

About 545,000 tokens and 21 minutes before the build (the keyboard's driver, section 25: 878,000 and 44, with
two returns). The build about six minutes.

**What the stages left** (their words, not checked by the session beyond the three parts above).

* Design: `kbd_drive.cho` is not changed; two new pure modules, `kbd_watch` (when to look again, and what a
  look found) and `usb_port` (what a port's status word says, offered to the layer below). 14 host items, 10
  machine, 5 decisions each with a default. It marks two facts "from memory" (two bits of a status word) and
  one reading it did not check to the end. It says the Pi 4's keyboard sits behind a hub, so on that board the
  feature depends on a decision about hub ports that is the owner's.
* Cut: 7 steps, no item split or left out; six readings taken and written down in place of asking.
* Specify: 7 requests of 3,376 to 5,351 bytes; one private helper added.
* Judge: every check its role lists held for 7 of 7; it added a reference module in cancho of its own
  accord, and reports 37 of 37 hand-made faults caught by the held-out tests. It notes that step 05's
  held-out test calls functions of steps 02 and 04, which the cut does not name beside 05: the check
  accepted that, as its rules say (the cut's needs are the step's own code's, not the test's).

Built: `kbd_watch.cho` 164 lines, `usb_port.cho` 98.

**What this shows, and what it does not.**

* The four stages can be run from files alone. No stage needed anything said to it beyond its role's file
  and Forge's lines, and what each left was enough for the next. That is new: in sections 16 and 24 the
  session wrote each brief by hand, with what the stage before had reported.
* It does not show a return decided by Forge on real work, because none happened. Whether none was needed,
  or the roles' "take a default where it is safe" made the stages choose where they should have asked, is
  not known: Cut took six readings and Specify took Cut's as written. A reader of the design would have to
  say whether any of the six mattered.
* It does not show a script as the loop with a real agent. The agents were the session's.
* Nothing of the machine part exists. The feature does not work anywhere: two pure modules are built and
  judged, and nothing calls them.

**What comes next, in the order that needs least.** (1) An agent a script can start, so `stages.sh` runs
whole: an operator's decision (which agent, at whose cost). (2) A return on real work: a feature whose
design is known to leave a gap, to see the ask carried and counted. (3) The way back from the check and
from the build to a stage. (4) The machine part as steps with a judge that is a run in QEMU.

## 29. The fifth example: hubs asked, with a script starting every stage *(designed 2026-12-05; the rule fixed here, before the design, the cut or the requests exist)*

Section 28's first "next": an agent a script can start. The owner's answer: the command-line Claude on the
key cancho-code's builder uses (it is not signed in on this machine for a subscription).
`spike/feature/agent-claude.sh` is that agent command: headless, started in the run's directory on one
order, the key read through a settings file by path, a bound on what one start may spend, and only these
tools: reading and writing files, python3, mkdir, cp, ls, the compiler and the forge binary. It may read
the checkout and the patterns and write only under the run's directory and a scratch place.

**The feature.** "cancho-os notices that a device behind a USB hub has gone or come, without a person
asking": decision D4 of section 28's design, taken as recommended (`spike/feature/hubwatch/in/brief.md`).
It stands on section 28's design and its two built modules, which are handed in as files and are the seed
of the build. The flow and the four role files are section 27's, unchanged, though they name the keyboard's
files as patterns: whether roles written for one feature serve the next is part of what is seen.

**Two things change at once, and the reading must not pull them apart.** The loop is a script, and the
stages' model is a smaller one (`claude-sonnet-5-5`; sections 16 to 28 used the session's large model). A
worse result than section 28's could be either.

**The rule.**

1. **The loop passes** when one start of `stages.sh` ends by itself, with `finished` or with a refusal of
   Forge's own (`returns=4`), and the session did nothing between its start and its end: no file written
   under the run's directory, no agent started, no message. A script that stops for any other reason (the
   agent could not be started, a tool refused, a bound on spending met) fails this part, and what stopped it
   is the finding.
2. **The set** and 3. **the build**: as section 27's parts 2 and 3, on the seed of section 28's build.
4. Counted: returns, and who asked whom; stages run again; for each start its tokens, its cost as the agent
   reports it, and minutes; any tool the agent was refused.

Bound on spending: 1.50 USD a start. No bound on the whole but that and the bound on returns: at most
4 stages, 4 answers and the runs again they cause.

## 30. Hubs asked, read against section 29's rule *(run 2026-12-05; evidence `spike/feature/hubwatch/`; the reading is the session's)*

**The loop fails its part of the rule, by the bound on spending, and nothing after it was reached.** One
start of `stages.sh` ran for 40 minutes and ended by itself with Forge's refusal `stage-silent`: the judge
twice left nothing. The session did nothing between the start and the end. But the rule says a script that
stops because a bound on spending was met fails, and that is why the judge left nothing: both its starts,
and both of Design's, ended on the bound of 1.50 USD. There is no set and no build.

| start | Forge's line | how the agent ended | USD | min | tokens | tools refused |
|---|---|---|---|---|---|---|
| 1 | `run design.1` | the bound on spending; no output | 1.60 | 7.8 | 653,798 | 4 |
| 2 | `run design.2` | the bound on spending; an output, cut off after its section 3 | 1.50 | 6.1 | 1,330,626 | 3 |
| 3 | `run cut.1` | asked Design | 0.20 | 0.6 | 133,695 | 1 |
| 4 | `answer design cut.1` | answered, `changed: yes` | 1.05 | 4.8 | 880,124 | 2 |
| 5 | `run cut.2` | handed on: 10 steps | 0.56 | 2.4 | 336,020 | 2 |
| 6 | `run specify.1` | handed on: 10 requests | 1.42 | 4.8 | 1,672,251 | 10 |
| 7 | `run judge.1` | the bound on spending; no output | 1.54 | 7.0 | 784,812 | 6 |
| 8 | `run judge.2` | the bound on spending; no output | 1.53 | 6.3 | 1,615,436 | 11 |

**9.40 USD** as the agent reports it, about 7.4 million tokens (most of them the same text read again each
turn), on `claude-sonnet-5-5`. Section 28's four stages on the session's large model: 545,000 tokens. The
two counts are not the same quantity (the session's harness and this agent count a turn's reading
differently), so no ratio is claimed.

**What the run does show.**

* **A script was the loop, with a real agent, for eight starts.** Every decision was Forge's: which stage,
  that Design run again after it left nothing, that an ask be answered first, that Cut run again with its
  answer, that the judge not be started a third time.
* **A return on real work, and it caught a real fault.** Design's second start was cut off by the bound
  after it had written a file of 107 lines that stops after section 3. Forge took the file for a hand-on:
  it cannot know a file is half written. Cut read it, refused to invent the missing rules, and asked. Its
  ask names the cause, read from the log of Design's start. Design, run to answer, wrote the missing part
  (323 lines) and said `changed: yes`; Cut ran again and cut ten steps. That is section 26's rules 1 to 3
  working on work that needed them, once.
* **`stage-silent` stopped the spending.** Without it the judge would have been started until something
  else gave.

**What went wrong, and whose it is.**

* *The bound was the session's guess, and too low for Design and the judge on this agent.* The stage that
  writes most (Design, the judge) met it; Cut and Specify did not.
* *A stage cut off mid-write hands on a broken file.* The role says "write the `write` file last"; that is
  no guard against being stopped while writing it. Forge needs the agent's own ending as well as the file:
  `stages.sh` printed "the agent ended with status 1" and went on. A start that ended in an error should be
  `none`, whatever files it left. **A fault of section 26's design, found here.**
* *The agent's tools were too few.* 39 commands were refused across the starts: `cat`, `sed`, `awk`, `wc`,
  `cd`, a variable set before a command, a shell loop, `mkdir` in a chain. Each cost a turn or more against
  the bound. The list in `agent-claude.sh` was the session's, written without having watched a stage work.
* *Two things changed at once* (section 29 said so): nothing here says whether the smaller model would
  have finished under a higher bound.

**Left by the run, unjudged:** a design of 323 lines for `hub_watch`, a cut of ten steps, ten requests and
two stubs (`run1/spec`, `stages/`). No test, no set. Nothing built.

**What comes next.** (1) In `stages.sh` and `ran`: an agent's failed ending is told to Forge and is `none`.
(2) The agent's tools widened to what the stages used. (3) Then the judge alone, on what stands, under a
bound an owner sets knowing start 7 and 8's cost: each further dollar is the owner's to grant.

## 31. Hubs asked again: section 30's two faults mended, and the small model on every stage *(designed 2026-12-05; the rule fixed here, before the run)*

**Mended, at no cost.** (1) `forge feature ran ... failed` (section 26, rule 7's note), and `stages.sh`
says it: three new checks on the binary and one whole run where a stand-in agent leaves a file and ends
badly. (2) `agent-claude.sh`: the tools the stages reached for in section 30 are allowed (`cat`, `head`,
`tail`, `sed`, `awk`, `wc`, `grep`, `diff`, `sort`, `cmp`), and the agent is told what its shell refuses (a
chain, a loop, a variable before a command, `cd`, a redirection). (3) A bound on the whole run's spending,
`STAGE_TOTAL`: what the earlier starts' logs say was spent is taken from it, and a start with nothing left
is not made.

**The owner's question:** was the small model tried on every stage? It was not. So: the same feature, the
same brief, flow and roles as section 29, a new run directory, and `claude-haiku-5-5` (the builder's model)
for Design, Cut, Specify and the judge.

**The rule.** As section 29's four parts, with these bounds: 2.00 USD for the whole run (the owner's),
0.70 USD a start, `returns=4`. Part 1 passes only on `finished`; any other ending is the finding. Counted
besides: for each start the turns, the cost and the tools refused, to set beside section 30's table.

**What a pass would and would not mean.** A set that `forge feature check` accepts and steps the builder
builds would show the small model can play the roles on this feature, once. It would **not** show the
held-out tests are good: a weak judge passes wrong code, and nothing here catches that. So, pass or fail,
the judge's tests are to be read by a larger model or a person before the modules are used.

## 32. Hubs asked on the small model, read against section 31's rule *(run 2026-12-05; evidence `spike/feature/hubwatch/run2/`; the reading is the session's)*

**The rule's parts pass.** One run, one feature.

| part | result |
|---|---|
| 1. the loop | one start of `stages.sh`, 27 minutes, ended by itself on `finished`; the session did nothing between. Eight starts of the agent, **0.41 USD** of 2.00, no start at its bound, no tool refused |
| 2. the set | `forge feature check`: `valid: 6 steps` at the first try |
| 3. the build | 6 of 6 done, none wrong; five at the first attempt and step 04 at the second; 0.051 USD |

| start | Forge's line | what it left | USD | min | turns |
|---|---|---|---|---|---|
| 1 | `run design.1` | a design of 304 lines | 0.09 | 6.5 | 46 |
| 2 | `run cut.1` | nothing (see below) | 0.01 | 1.7 | 13 |
| 3 | `run cut.2` | a cut of six steps | 0.02 | 1.9 | 24 |
| 4 | `run specify.1` | a question to Design | 0.07 | 4.0 | 51 |
| 5 | `answer design specify.1` | an answer, `changed: yes` | 0.01 | 0.9 | 15 |
| 6 | `run cut.3` | the cut again, as rule 3 says | 0.01 | 1.0 | 20 |
| 7 | `run specify.2` | six requests | 0.03 | 2.1 | 34 |
| 8 | `run judge.1` | six shown parts, six held-out tests (891 asserts), an oracle | 0.13 | 9.5 | 86 |

Section 30, the same feature on the larger model with the faults unmended: 9.40 USD, 40 minutes, no set.
This run: 0.46 USD with the build, a module of 199 lines built and judged. Three things differ between the
two (the model, the tools allowed, the bounds), so the 20-fold difference in cost is the model's price
mostly and the rest is not pulled apart.

**Forge's decisions, on real work.**

* *A stage that left nothing, run again.* Cut's first start ended well by its own status and wrote no file:
  its last message says the tool that writes files was not enabled, which was not so (the same tool wrote
  the design one start earlier and the cut one start later). Forge read no output and no ask, recorded
  `none`, and named Cut again; the second start wrote. The cause of the first is not known.
* *A return that mattered.* Specify found an input with no answer in the design: what the function that
  picks the next port answers when the block's count says there are entries and none is in use. It did not
  choose; it asked, with its proposal. Design answered and changed its document. Because the answer
  changed the design, Forge had Cut run again before Specify, though Cut's steps came out the same six.
  That rerun cost 0.01 USD and a minute; whether rule 3 should ask what changed before it reruns what
  stood between is a question this one case does not settle.

**What is not shown, as section 31 said beforehand.** That the held-out tests are good. The judge reports
every check held and a reference module of its own that passes them; nobody but the judge has read the
tests. It names one gap itself (a count at the largest integer, where the request gives no answer and no
test looks). Until a larger model or a person has read the six tests against the design, `hub_ports` is
built and judged by the small model alone, on both sides.

**What this adds.** The four roles can be played by the builder's model, on this feature, at about a
twentieth of a dollar a stage, with a script as the loop and nobody between the start and the end. Two of
the eight starts needed Forge to do something other than go on, and both times its rule was the right one.
It is one feature, a small pure module, on the second attempt at it: the brief and the roles had been used
once already, though by other models.

**What comes next.** (1) The judge's tests read by a model that is not the judge: a fifth stage, after the
judge, that may ask it. (2) The way back from the check and the build. (3) The machine part: `hub_ports`,
`kbd_watch` and `usb_port` are called by nothing.

## 33. A fifth stage: the judge's tests read by another model *(designed 2026-12-05; the rule fixed here, before either run)*

Section 32 ended on what it did not show: the held-out tests of `hub_ports` were written and passed by the
small model alone. This section adds the stage that reads them, and says beforehand what would count.

**The stage.** `review`, after the judge, in the flow as `review<TAB>design,specify,judge`. It is handed
the brief, the design, the cut, every issue (request and shown examples) and every held-out test, and
answers one question: would these tests take a wrong implementation or refuse a right one, where right is
what the design says. It hands on a report (a line a step, the faults it did not ask about, one verdict
line), or it asks: the judge for a fault of the tests alone, Specify for a request that departs from the
design. Its role is `spike/feature/review/review.md`. Nothing in Forge changes: a fifth line in a flow is
all `forge feature next` needs, and an ask from it is a return like any other (rules of section 26).

**Which agent, and why not the one the other stages have.** The four stages so far were started on the
command-line Claude with its own tool loop (section 29): a harness that is not Forge's and not cancho.
That was chosen without looking at what Forge has. What it has for work that is not building code:
`tool.run` (a fixed tool, no model: docs/company.md section 13), and one question to a model with one
answer: `repo.review` in the company (docs/review-step.md) and `spike/r1/ask.cho`, the same call as a
program. Neither Forge nor cancho-code has a loop in which a model reads files and runs commands for work
that is not a build (cancho-code's `cancho-build` is that loop for code, under the compiler). Design, Cut,
Specify and Judge as their roles stand need such a loop (they read a checkout, the Judge runs the
compiler). Review does not: everything it reads can be put in one question. So review is started by
`spike/feature/agent-ask.sh`, which calls `ask` once, and `agent-by-stage.sh` gives each stage its agent.
A loop of Forge's own for the other four, or roles cut so that one question serves them, is open.

**The model.** `claude-sonnet-5-5` for review; the small model stays on the four stages, and answers
review's asks.

**Two runs.**
* *A, the real one.* The directory of section 32's run as it ended, with the fifth line in its flow and
  the review role added; no other file of it touched. The loop script, to `finished` or a refusal.
* *B, the control.* A copy of that directory in which the session has changed one expected value of one
  held-out assert to a value the design contradicts: in `set/proofs/hub_ports_proof04_test.cho`, in
  `test_refusals_write_nothing`, `hub_ports.next(d, 8) == 0 - 1` becomes `== 0 - 2` (the slice has 105
  numbers, a block at 8 does not fit, the design's answer is -1). Run with `returns=1`, so that review's
  ask is the second and Forge stops there with `returns-exhausted`. A reviewer that hands on in B has not
  read the asserts, and then A's verdict is worth nothing.
  The control is an easy fault of one kind (a returned value). Most asserts here also compare a sum over
  the whole slice (`mix(d) == <number>`), which no reader can work out without running code: a fault
  planted there would not be found by reading, and the control does not try it.

**Spending.** Sonnet at 3 and 15 USD a million tokens in and out (worked out from section 30's logs, which
give both counts and cost). *Corrected before any run that counts, 2026-12-05.* This paragraph first said
a review start costs at worst 0.26 USD, from a token every three bytes of the question and an answer of
8,000 tokens. Both were wrong, and a first start of the control showed it: the question (153,237 bytes)
was 74,437 tokens, a token every two bytes; and the 8,000 tokens went on the model's thinking, which
counts in the bound, so the answer came back empty. That start cost 0.34 USD and left nothing. The script
also misread the count of tokens in (it took the last number of the line that ends in `input_tokens`),
so it counted 0.12. Mended: the count is read from its own field, the worst case is a token every two
bytes, an answer may have 16,000 tokens. A start is now at worst 0.47 USD. B: one start. A: one start,
and if review asks, the answer (the small model, about 0.15) and one more. With the lost start, all of
it: under 2.00 USD, and a start that could pass a run's bound is not made (A: 1.50 new; B: 0.47 new).
An earlier start of B failed before any call: the `ask` binary the session pointed at was an old build
that ends at once; it was built again from `spike/r1/ask.cho`. Both are the session's faults, and B is
started again from a new copy.

**The rule.** The stage passes when all of these hold:
1. In both runs the script is the loop: the session starts no agent, relays nothing, and after the start
   changes no file under either directory.
2. B: review asks the judge, its ask names the planted assert and the value it must have, and Forge
   refuses the run with `returns-exhausted`.
3. A: Forge ends `finished`, or refuses with a rule of section 26. If review asked, the answering stage
   was started by the script and review ran again.
4. A's last report has a line for each of the six steps and a verdict line.
5. Spending as counted by the scripts stays under the bounds above.

What the rule does not ask: that the tests be found good. `verdict: the tests cannot be trusted` passes
the stage and fails the tests; either is a result. Nor that a return mend what was asked: if the judge's
answer leaves the fault, review asks again until the bound, and that is recorded as it falls.

What it cannot show: that the reviewer finds every fault (one planted fault found is one); and anything
about the 891 sums it cannot work out. If the report says the sums are unread, the next step is the
judge's role, not the reviewer's: tests a reader can check.

## 34. The review stage, read against section 33's rule *(run 2026-12-05; evidence `spike/feature/hubwatch/review/`; the reading is the session's)*

**It passes, on all five points.** One feature, one reviewer, one planted fault.

| | B, the control | A, the real one |
|---|---|---|
| started by | the loop script | the loop script |
| review's starts | 1 | 1 |
| what it left | an ask to the judge | a report |
| Forge's end | `returns-exhausted` (2, bound 1) | `finished` |
| tokens in / out | 74,437 / 11,317 | 74,437 / 14,923 |
| cost by the script | 0.39 USD | 0.45 USD |
| time | 1.5 min | 2 min |

With the start lost before (section 33's correction, 0.34 USD): 1.18 USD of the 2.00.

1. *The script was the loop.* The session started the script twice and nothing else; it changed no file
   under either directory after its start.
2. *B.* Review asked the judge. Its one question names `set/proofs/hub_ports_proof04_test.cho`,
   `test_refusals_write_nothing`, the assert as planted and as it must be, the two sentences of the
   requests that demand -1, and that the shown example of the same step expects -1 for the same call. It
   quotes the requests and not the design, as its role says. Forge counted a second return against a bound
   of one and refused.
3. *A.* `finished`; review asked nothing.
4. *A's report* has a line for each of the six steps, all `sound`, three faults it did not ask about, and
   `verdict: the tests can be trusted`.
5. *Spending* under the bounds.

**What the report is worth.** More than a verdict line: it says what it did. It worked out the returned
values from the design (about 130 asserts by its own count), and it solved where the tests' pseudo-random
fill leaves an entry free (for the fill `(37 i + s) mod 201 - 100` with s = 2 it finds i = 95, the key of
entry 31; the session checked this one: 37 * 95 = 3515 = 17 * 201 + 98). It says plainly that it did
**not** recompute the sums over the slice, and what it did instead: the same state has the same sum
wherever it recurs in the six files. So the returned values have been read by a second model against the
design; the 891 sums have been checked for agreeing with each other, not for being right. A wrong sum
would refuse a right implementation, not take a wrong one, and the build of section 32 passed all six
tests, so the sums agree with one built module too. That is three witnesses that agree (the judge's
Python, the builder's cancho, the reviewer's reading of the values), two of them the small model.

Its three lesser faults are real and small: three functions' edge of the block's place is tested only
through the shared private check; a count at the largest integer traps where the request says no trap
(the judge had said so); one redundant line in a test.

**What it does not show.** That the reviewer finds faults in general: it found one, of the easiest kind,
and one finding is one. That a return from review mends anything: in A it asked nothing, and in B Forge
was told to stop at the ask, so the judge answering a reviewer has not been seen. And the report's own
counts ("about 30 asserts") are its word.

**The agent.** This stage ran on Forge's own caller: a cancho program, one question, one answer, no tools.
It was enough here because everything to read fits one question (153,237 bytes). It cost about as much
in two minutes as the four stages on the small model with tools cost in twenty-seven: the price is the
larger model reading 74,000 tokens, not the harness.

**What comes next.** (1) The way back from the check and the build, which a review that asks after a
build would also need. (2) The four other stages off the command-line agent: a loop of Forge's own, or
roles cut to one question each where no compiler is needed (Design, Cut and Specify read; only the Judge
runs things). (3) The machine part.

## 35. The stages on cancho's own agent, and a new feature: the robot's two cameras *(designed 2026-12-05; the rule fixed here, before the run)*

**The owner's direction (2026-12-05).** Forge runs on cancho's resources: its agents are cancho programs, they
use tools, and they speak to more than one provider. And the cases it is measured on come from cancho-os.

**What was there, unlooked at.** Section 33 said neither Forge nor cancho-code has a loop in which a model
reads files and runs commands for work that is not a build. That is true of those two repositories and was
the wrong place to stop looking. `cancho-agent` has the loop's decisions, pure (`agent.decide`), adapters
with tool calls for Anthropic and for the OpenAI-compatible servers (Ollama, llama.cpp, vLLM, Mistral), an
MCP client, and a scripted model for tests. `cancho-tools` has the tools (search, list, read a range, write
and replace guarded by a hash, each beneath a root it cannot leave) and an MCP server that offers them.
What was missing was the loop run as a program, a way to keep the provider from billing the whole
conversation again at every step, and money counted from the four token counts. Those are now
`cancho-agent`'s `bin/stage` (its docs/design.md section 9; cancho-agent PR 2): 5 unit tests, 26 checks of
the built program with the scripted model against the real tool server, one three-step task on the small
model by hand (the cache read on step 2; 0.0008 USD).

**How a stage is started on it.** `spike/feature/agent-cancho.sh`, an agent command for `stages.sh` like
the other two. The tool server twice: `src_` over the checkout, only its read-only tools offered (search,
list, read a range), and `run_` over the run directory (the same and write, replace). No shell and no
`run` tool: a stage on this agent cannot start a program. That is enough for Design, Cut and Specify as
their roles stand and not for the Judge, who runs the compiler; cancho-tools' `run` (a fixed programs
directory, baked at build) is the way, and is not wired here yet.

**The case.** "cancho-os gives the robot pictures from its two USB cameras" (`spike/feature/webcam/`).
It is harder than the two rounds before in one way that matters: nothing of it exists (no video class, no
isochronous endpoint in the layer), and the cameras' descriptors are not in hand, so the brief says what
is not known and forbids resting on it. This section measures the first stage only: Design, on the small
model, on cancho's agent. The flow has that one line.

**The rule.** The stage passes when all of these hold:
1. The loop is `stages.sh` and the agent command is `agent-cancho.sh`: no other vendor's agent runs. The
   session starts the script, relays nothing, and changes no file under the run directory after the start.
2. Forge ends `finished`, with `out/design.<n>.md` handed on. A start that left nothing and was run again
   is Forge's rule and passes.
3. `spike/feature/webcam/check_design.py` says `ok` on every line: five numbered headings; at most 400
   lines; at least 6 host items, 2 machine items and 1 decision, each marked; at least 8 places named as
   file:line, every one a file of the checkout with that many lines; it says what is not known, marks what
   is from memory, and speaks of isochronous transfers.
4. Of the places named, the session opens ten (the first ten in the checker's order) and at least nine
   say what the document says they say.
5. Spending as the program counts it: at most 1.00 USD for the run (the small model at 0.10 and 0.50 USD
   a million tokens in and out, 0.125 written to the cache and 0.01 read: worked out from section 32's
   logs), and no start made that could pass it.

What the rule does not ask: that the design be right about the video class. Nobody here has a camera's
descriptor, and what the small model holds of UVC from memory is what the document must mark as such; a
reviewer (section 33) and the board are what settle it. For comparison only, not a rule: section 32's
Design start on the other agent cost 0.09 USD.

**A first run, failed, and what it showed (2026-12-05, before the reading of section 36).** Forge refused
with `stage-silent`: both starts of Design ended `cut-off` and left no file (0.07 USD, 5 minutes). Each
start read well (21 tool calls in the first: the brief, the documents, the sources, in parts) and then
gave one answer of exactly 16,000 tokens, the bound of an answer, with no text and no call in it: the
model was writing the whole document as the argument of one `run_write`, and an argument that is cut is
no call. Two things follow. The bound of an answer must hold the largest file a stage writes in one call
plus what the model thinks before it (the operator's number, `STAGE_ANSWER`; 32,000 for the next run).
And the agent ends a run on a cut answer where it could say so to the model and go on: that is
`agent.decide`'s rule and is left as it is for this run, and noted in cancho-agent's design as not built.
The tools have no way to add to the end of a file, so writing a long file in parts means a replace of a
mark each time; a small model was not asked to. The run is started again in a new directory under the
same rule and the same bound on money (1.00 USD for the case, of which 0.07 is spent).

**A second run, failed the same way, and the cause (2026-12-05).** With 32,000 tokens an answer both
starts ended `cut-off` again (0.15 USD, 17 minutes). The conversation the agent keeps showed why. In one
answer the model spent 19,489 tokens and what came out was a call of 69 bytes (a write naming the brief
as its content file, which the tool refused); in the last it spent all 32,000 and nothing came out. The
tokens went on thinking: this model thinks unless told not to, the agent passes thinking over (it is not
sent back), and the model was composing the whole document there before writing it. The first run's
reading above ("writing the whole document as the argument of one call") was a guess and was wrong; it is
left as written. Mended in cancho-agent (the thinking is the operator's word; this command says
`disabled`), and the agent command's system text now says where a file's text goes in a write. A third
run, new directory, same rule; 0.22 USD of the case's 1.00 is spent.

## 36. The cameras' Design on cancho's agent, read against section 35's rule *(run 2026-12-05; evidence `spike/feature/webcam/run1` to `run3`; the reading is the session's)*

**It fails the rule on one line of point 3, by the form of a mark, and holds on the rest.** Third run,
after two that Forge refused (section 35).

| | run 1 | run 2 | run 3 |
|---|---|---|---|
| answer's bound, thinking | 16,000, the model's default | 32,000, default | 32,000, off |
| Forge's end | `stage-silent` | `stage-silent` | `finished` |
| starts | 2 | 2 | 1 |
| answers of the model | 9 + 18 | 15 + 23 | 8 |
| tool calls | 21 + about 40 | about 75 | 15 (13 reads of the checkout, 1 of the brief, 1 write) |
| cost by the program | 0.07 USD | 0.15 USD | 0.019 USD |
| time | 5 min | 17 min | 1 min |

All three: 0.24 of the 1.00 USD.

1. *The loop and the agent:* held. `stages.sh`, `agent-cancho.sh`; the model was reached by a cancho
   program and every tool was a cancho program. The session changed nothing under a run's directory
   after its start. (Between runs it changed the agent and the agent command, and said so in section 35.)
2. *Forge's end:* `finished`, `out/design.1.md` handed on, 332 lines.
3. *The checker:* seven of eight lines `ok`; **one `NO`**. It counts items marked `**host**`,
   `**machine**`, `**decision**` and found one of each. The document has 11 host items, 4 machine items
   and 5 decisions, but marks them `**H1. ...**` under a heading "Host items", `**machine M0. ...**`,
   `**decision D-cam-1. ...**`: the word inside the bold with a name, or in the heading. The role said
   "begins with a mark, exactly one of" the three; the document did not do that to the letter. The rule
   was written before the run and is not bent after it: this point fails. What the checker was for (every
   item of work marked by what can prove it) is there, and a Cut stage would have what it needs; a checker
   that takes the three forms, or a role that shows one item as a pattern, is the mend, for the next run.
4. *Ten places opened:* ten of ten say what the document says they say (`docs/keyboard.md:97`, `:126`,
   `:133`, `:138`; `docs/usb.md:63`, `:87`, `:853`; `src/usb.cho:12`, `:452`; `src/usb_cfg.cho:14`). One
   of them the session did not know: `docs/usb.md:853` records that on the board a camera asked for a
   ping was refused because its configuration is longer than 1,024 bytes. The design found that line
   and cites it for the layer's bound, and then does **not** draw what follows from it: its board
   reading (M1) says "under 1024 bytes or refused as no room", though the one camera this system has met
   was over. That is a fault of the design a reader with the same page open catches, and the checker
   cannot.
5. *Spending:* 0.24 USD, no start made that could pass the bound.

**What the document is.** Five pure modules named for the class (`uvc_desc`, `uvc_pick`, `uvc_iso`,
`uvc_probe`, `uvc_frame`) and a driver for later (`uvc_cam`, machine);
eleven host items with inputs, refusals in order and where their vectors come from; the board reading
that replaces "not known" listed first among the machine items; what it holds from memory of the video
class marked so (the probe block's 34 bytes, the bits of an endpoint's packet size). Whether those
remembered numbers are right nobody here has checked: that is a reviewer's work (section 33) with the
specification in hand, and it is not done.

**What the three runs showed about the agent.**
* *It works, and it is cheap.* One start, one minute, two cents, against 0.09 USD and six and a half
  minutes for section 32's Design on the other vendor's agent (another feature: not a like-for-like
  measure). The provider kept the conversation between steps: of 82,000 tokens read in the run, 65,540
  were read back from its cache.
* *The two failures were the agent's settings, not the model's reach.* A model that thinks by default
  spends an answer thinking, the agent drops thinking, and nothing was left to act on. Nothing in the
  agent's output said so: the cause was found only because the agent keeps the conversation it had. An
  answer that spends its whole bound and holds neither text nor a call should be named as that, in
  `end.txt`, and is not yet.
* *Forge's rule did its work twice.* A stage that leaves nothing is run once more and then refused; it
  cost 0.22 USD to learn the cause, and without the bound on a start and on the run it would have gone on.

**What is not shown.** A stage that must run a program (the Judge): this agent has no such tool wired.
A return between two stages on this agent. A second provider: the OpenAI-compatible adapter is in the
agent and was not run here. The other three stages of this feature.

## 37. A board: a feature's stages, seen *(built 2026-12-05, at the owner's asking)*

Until now a run was read from `steer.tsv` and the loop script's output. cancho-code has a board for a
build (a run directory read into one `board.json`, a page that draws it); this is the same two halves
for the stages before a build.

**`forge feature board <run-dir> [returns=<n>]`** prints one JSON document and writes nothing
(`src/feature_board.cho`, pure; `src/feature_board_cmd.cho`). It holds what `forge feature next` knows:
each stage with its needs, its state (`not-run`, `handed-on`, `asked`, `must-run-again`), its runs and how
often in a row it left nothing; the journal as events; what is next (a stage to run, an answer to give,
`finished`, or the refusal of the decision with its rule); the returns against their bound. It decides
nothing: the flow is read by `feature_cut.read`, the journal by `feature_steer.replay`, the next step by
`feature_steer.decide`, and the board says their answers in words. A decision's refusal (`stage-silent`,
`returns-exhausted`) is part of the board and the exit status is 0; a flow or journal that cannot be read
is refused as `next` refuses it. No new rule tag. Forge's authority is as it was (`docs/authority.txt`
unchanged: the command reads).

**The cost of each start is not Forge's to know,** and the board says so. If the loop script's logs are
there (`logs/1.log`, `2.log`, ...), the last line of each that is a JSON object is put in as it is, under
`starts`; a log with none is `null`. The three agent commands print such a line (`total_cost_usd`). The
journal does not say which event a start made, so the page lists starts beside events and joins nothing.

**The page.** `docs/feature-board.html` draws the document: what is next in one sentence, four numbers
(stages handed on, questions against the bound, starts, money), the stages as boxes in the flow's order
with their state, an arrow for every question sent back (dashed while it waits; it says whether the
answer changed anything), the events in order, the starts. `scripts/feature-board.sh <forge> <run-dir>
<out.html>` puts the document inside the page, so one file opens from disk; with `watch` it writes it
again every three seconds and the page reloads. The page is HTML and JavaScript, as cancho-code's is; it
holds no rule of Forge's.

**Checked.** 4 unit tests (the document byte for byte for a run not begun, an ask open, an answer that
changed, finished, both refusals, arrays that are not a read flow). `scripts/check_board.sh`, 26 checks
on the built binary, in the gate: the states and the next step on directories made there, the logs'
three shapes, that nothing in the run directory is written, that the page's document is the command's,
and that a log holding `</script>` does not end the page's script. Seen by the session in a browser on
four real runs (the hubs' run finished, its control stopped at an ask, the cameras' run finished, the
cameras' second run refused): no error on the console. No mutants were run.

**What it does not show.** A stage that is running: the journal has a line only when a start ends, so a
stage in the middle of its run is drawn as "next". A line written when a start begins would mend it, and
is a change to `forge feature ran`'s contract, not made here. The build after the stages (which steps
built, at which attempt) is cancho-code's board, one directory further on; the two are not joined. Time:
the journal has no clock.

## 38. The cameras' feature through three stages on cancho's agent: Design again, Cut, Specify *(designed 2026-12-05; the rule fixed here, before the run)*

**What is run.** The same case (`spike/feature/webcam/`), now with a flow of three lines: Design, Cut,
Specify, each on `agent-cancho.sh` and the small model, thinking off, in a new run directory. Three things
changed since section 36, all before this run:

* *The cameras' descriptors are in hand* (`in/camera-descriptors.md`, read on the bench's Linux host) and
  the Design role names that file. The brief carries a dated note and is otherwise as it was.
* *The mark's form.* Section 36 failed on it. The mend is in the role, not in the checker: the role now
  shows one item of each kind as it must be written. The checker counts as it did.
* *Cut and Specify have roles for this agent* (`roles/cut.md`, `roles/specify.md`): the roles of section
  29 with the places changed to what this agent can reach. The patterns (a cut and three requests of the
  keyboard driver) are copied into the run directory as `in/patterns/`.

**What a stage on this agent cannot do, known beforehand.** It cannot start a program. So Specify writes
its stubs without a compiler, where the role of section 29 had it compile them. Whether they compile is
found by the session after the run, with the pinned compiler, and is a line of the rule. This is the line
most likely to fail, and a failure there is the measure of what the missing `run` tool costs.

**The rule.** The run passes when all of these hold:
1. The loop is `stages.sh` and the agent command is `agent-cancho.sh` for every start. The session starts
   the script once, relays nothing, and changes no file under the run directory after the start.
2. Forge ends `finished`, with a design, a cut and a specify output handed on, inside the default bound
   on returns. Questions sent back and answered are Forge's rule and pass.
3. `spike/feature/webcam/check_design.py` says `ok` on every line: section 35's eight, and one more, that
   the document says the cameras' configuration is 1,155 bytes against the layer's 1,024.
4. `spike/feature/webcam/check_set.py` says `ok` on every line but the last: the cut is well formed, 4 to
   20 steps in order, each needing only earlier ones, modules named for the class; a request a step, each
   at most 8,000 bytes, with no test part and at least one function named; a stub a module holding every
   function a request names.
5. The checker's last line: the stubs are accepted by the pinned compiler, as the stage left them.
6. The session reads three requests whole (the first step's, the middle one's, the last one's) against
   the design. None states a rule the design contradicts, and none leaves an input without an answer
   where the design gives one. The reading is the session's and is labelled so.
7. Spending as the program counts it: at most 1.00 USD for this run, and no start made that could pass
   it. (The case had spent 0.24 USD before; this bound is this run's own.)

What the rule does not ask: that the requests can be built. No Judge and no builder runs here; whether a
small model builds these steps is the next measure and needs the `run` tool wired for the Judge.

**A first start that reached no model (2026-12-05).** The session gave `stages.sh` the agent script without
`sh` in front; the shell refused it twice (status 126) and Forge ended `stage-silent`. Nothing was spent
and nothing was measured (`spike/feature/webcam/run4`). The session's slip.

**A second run, refused, and what it showed (2026-12-05; `spike/feature/webcam/run5`; 0.065 USD, 4
minutes).** Design handed on in one start (0.021 USD). Cut then asked Design, in place of handing on: four
host items rest on bytes of the video class that the design itself marks "from memory" (the probe and
commit block, the payload header's bits), and a request must state exact bytes. That is the question the
stage exists to ask. Design was run to answer, twice, and Forge ended `stage-silent`: each time it wrote
an answer file, but not one whose first line is `changed: yes` or `changed: no`. The cause is the role and
is the session's: `roles/design.md` said "you are the first stage" and never said what a stage does when
it is asked. (The first answering start also wrote a stray `out/design.2.md`; the second changed
`out/design.1.md` in place.) The answer's substance was honest and no use: "supply the specification's
table as a file", to a pipeline in which nobody can.

Two mends before a third run, the rule as it is:
* *The Design role says how to answer* (the paragraph the other two roles have), and that nobody can
  supply it a file.
* *The class's numbers are an input* (`in/uvc-tables.md`): the payload header's bits, the probe and commit
  block's fields and offsets, the request codes and selectors, taken from the Linux kernel's public header
  for the class, each group with the section of the class's document that header names, and what is the
  session's memory marked as that. The USB-IF document was not opened. This is the session supplying a
  fact the stages could not reach, as it did the cameras' descriptors: a stage with a tool that reads the
  web, or the document in the checkout, would not need it.

Of this run's 1.00 USD, 0.065 is spent; the third run may spend what is left.

**A third run, refused: `returns-exhausted`, and the cause is the run directory (2026-12-05;
`spike/feature/webcam/run6`; 14 starts, 6 minutes, 0.14 USD).** What worked: Design handed on and passes
its checker on all nine lines (11 host items, 5 machine, 4 decisions, marked as the role now shows; 13
places, all real; the 1,155 bytes against the 1,024 drawn). Cut asked Design a true question (a module
the design described and gave no host rule for), Design answered `changed: yes` and added the item in
place, and Cut ran again and handed on a cut of nine steps in six modules: a return, asked and answered
and acted on, on cancho's agent.

What stopped it: the tools' `write` makes a file and never a directory, a stage cannot make one, and the
run directory had no `set/`, `spec/` or `stub/src/`. Cut could not write `set/cut.tsv` and said so in its
output; Specify could not write a request or a stub, and asked Cut four times to make the directories;
Cut answered each time, rightly, that it cannot; then Cut asked Design. Six questions went back, the
bound, and Forge stopped. Specify had by then written all nine requests into its one output file
(19,599 bytes), to be split by whoever could. The set-up was the session's: `stages.sh` makes the four
directories Forge names and no other. Mended in the case (`start.sh` makes a run directory with the
three), nothing in Forge.

What it showed beyond the slip: a stage has nobody to tell that the fault is the operator's. The only
way back is a question to an earlier stage, so a fault no stage can mend is asked of each in turn until
the bound stops it. The bound did its work (0.14 USD, not more). A word a stage can leave that means
"this is not a question for a stage" would stop at the first start; it is not designed here.

Of this run's 1.00 USD, 0.21 is spent; a fourth run, the rule as it is, may spend what is left.

## 39. The cameras' three stages on cancho's agent, read against section 38's rule *(run 2026-12-05; evidence `spike/feature/webcam/run4` to `run7`; the reading is the session's)*

**It fails the rule on points 5 and 6 and holds on the other five.** Fourth run, after one start that
reached no model and two runs Forge refused (section 38).

| | run 5 | run 6 | run 7 |
|---|---|---|---|
| Forge's end | `stage-silent` | `returns-exhausted` | `finished` |
| cause | the Design role did not say how to answer | no directory to write into | |
| starts | 4 | 14 | 10 |
| questions sent back | 1 | 6 | 3, all answered |
| cost by the program | 0.065 USD | 0.141 USD | 0.166 USD |
| time | 4 min | 6 min | 8 min |

All of them: 0.37 of the 1.00 USD.

1. *The loop and the agent:* held. Every start was `agent-cancho.sh`; the session started the script
   once and changed nothing under the run directory.
2. *Forge's end:* `finished`. Design in one start; Cut; Specify asked Design (two readings of when a
   picture is lost), Design answered `changed: yes`, so Cut ran again; Specify asked Design and Cut
   together (which numbers a refusal of the layer below passes up), both answered `changed: yes`, Cut
   ran a third time and Specify handed on. Three of the six returns.
3. *The Design checker:* nine of nine `ok`. 9 host items, 6 machine, 6 decisions, marked as the role
   shows; 22 places, all real; the cameras' 1,155 bytes against the layer's 1,024 drawn, as a seam the
   layer must change and as the first machine item.
4. *The set's checker, but its last line:* eleven of eleven `ok`. Nine steps in four modules
   (`uvc_desc`, `uvc_plan`, `uvc_probe`, `uvc_frame`), requests of 1,774 to 4,936 bytes, twelve
   functions, each in a stub.
5. *The stubs compiled:* **no**, for two causes. (a) Every stub begins `edition 14;`, because the role
   said to take the edition line of `src/usb_cfg.cho`, and that file is the one of this checkout that
   says 14; no compiler on this machine knows an edition after 12. The role's pointer was the
   session's. (b) With that line set to 12 in a copy, the compiler stops at `src/uvc_frame.cho:9`: a
   region named in a parameter (`&!out`) and not in the function's list. The same form is in two
   requests' signature blocks (05, 09). This is what the section said beforehand: a stage that writes
   code and cannot run the compiler leaves code that does not compile.
6. *Three requests read against the design (01, 05, 09):* **one of three fails.**
   * 01 holds in its rules. One of its test vectors contradicts them: "a first descriptor of length 0
     answers -5", where its own check 2 answers -8 for that input. The design's test says the same
     wrong thing; the request copied it.
   * 05 **states a rule the design does not give and that is wrong on its face**: a compressed
     candidate "fits when the alternate's cost times 8,000 is at least the budget", so a larger
     alternate fits a smaller budget. The design says a compressed picture's size is not known before
     the camera is asked and is carried as "to be probed"; it gives no rule of fit for it, and Specify
     made one up and wrote in its notes "taken as written". The design is itself not whole here: its
     budget is "bytes a microframe" in the item's input and 19,200,000 "bytes a second" in its test.
   * 09 holds to the design, step for step. What it inherits is the design's: after a picture is
     dropped (damage, or over its room) the next payload of the same picture opens a new one, so the
     tail of a dropped picture is delivered at its end as a whole picture; and a payload with no data
     and the end mark delivers nothing. Both follow the design's words.
7. *Spending:* 0.37 USD, no start made that could pass the bound.

**What the four runs showed.**
* *The three stages run on cancho's agent, with returns.* Thirty starts in all, every one a cancho
  program reaching the model and cancho tools reading and writing; questions were asked, answered
  with a change, and the stages between ran again, as on the other vendor's agent in section 32.
  The finished run: 106 answers of the model, 8 minutes, 0.17 USD.
* *Two of three refusals were the session's set-up, and Forge named each in minutes for cents.* A role
  with no word on answering; a directory not made. The third (section 36's) was the agent's setting.
  None was the model's reach.
* *The questions were the right ones, and the answers show the limit.* Cut asked for the class's
  bytes where the design had only memory; Specify asked which of two readings of "lost" was meant.
  But a design that had the layer's own numbers wrong in a test, and a budget in two units, was not
  asked about: a small model asks when it cannot go on, not when what it was given is wrong.
* *A stage has nobody to tell of a fault that is the operator's* (section 38, the third run).
* *What a reviewer would be for is here.* The made-up rule of fit in 05, the dropped picture's tail,
  the wrong vector in 01: each was found by reading three requests with the design open, in a
  quarter of an hour. Section 33's reviewer read the Judge's tests; nothing reads the requests.

**What is not shown.** A Judge or a build of these requests: nobody knows whether a small model builds
them. The numbers of the class against the USB-IF document. A second provider. Anything on a camera.

**What follows, in order of what it would buy.** (1) The `run` tool for a stage, with the compiler in
its directory: Specify compiles its stubs, and the Judge can run. (2) A review of the requests against
the design before the Judge, on the larger model, as section 33 did for the tests. (3) A word by which
a stage says "not a question for a stage". (4) The design's two faults above sent back to Design.

## 40. A compiler for a stage, and a reader of the requests *(designed 2026-12-05, at the owner's word "both"; the rule fixed here, before the run)*

Section 39's first two things that would buy something, built and put to one run.

**A stage can start the compiler.** cancho-tools' `run` starts a program of one directory, baked in when
it is built, with exact arguments, no shell, an environment of `PATH` and nothing else, a deadline and a
bound on output, in the root it was given. Built here for a programs directory that holds one name,
`cancho` (three lines that give the compiler a place for what it builds and start the pinned compiler),
and a tool server built with `--with run` over it. `agent-cancho.sh` takes that server for the run
directory when the operator names it (`STAGE_RUN_MCP`) and the stage is then offered `run_run`. Tried
once through the agent on run 7's stubs: the small model called it, read the compiler's error and wrote
it down (three answers, 0.001 USD). What this gives a stage is what `cancho test` can do: it compiles
and runs the test it is given, as the user who started the loop. `run` does not sandbox, and says so;
the operator who names that server has given the stage that much.

**Specify compiles its stubs** (the role says how, and that the edition is 12 whatever a file of the
checkout says), and mends a stub and the same signature in its request until the compiler takes them.

**A new stage, Vet, reads the requests against the design**, on the larger model, through the same
agent (`STAGE_BIG_STAGES`; thinking as the model chooses). Its flow line is `vet` after `design` and
`specify`. It looks for a rule in a request that the design contradicts or does not give, an input the
design answers and the request does not, a request that contradicts itself, a request that cannot be
built (it compiles the stubs too), and a fault of the design that the requests carry faithfully. A fault
of the design goes back to Design, any other to Specify; with none it hands on a report and a verdict.
Section 33's reviewer read the Judge's tests after the fact; this one reads before a Judge is paid for.

**The run, and its control.** The run directory is seeded with run 7 as it ended (its journal, design,
cut, requests and stubs), with the flow's new line and the new roles. Forge's next start is then Vet's
first. So the set Vet first reads has faults this document already names (section 39): request 05's
made-up rule of fit, stubs that do not compile. That is the control. What follows is the pipeline
mending its own set.

**The rule.** The run passes when all of these hold:
1. The loop is `stages.sh` and every start is `agent-cancho.sh`: Vet on the larger model, the others on
   the small one. The session starts the script once, relays nothing, and changes no file under the run
   directory after the start.
2. *The control:* Vet's first start does not hand on. It asks, and its questions name both request
   05's rule of fit for a compressed candidate and that the stubs do not compile.
3. Forge ends `finished`, Vet's report handed on, inside a bound of 12 returns (3 were used in run 7).
4. At the end `check_set.py` says `ok` on every line, the compiler's included (the checker now compiles
   as the stage does: the stage's own throwaway test and every file under `stub/src`).
5. At the end the session reads requests 01, 05 and 09 whole against the design as it then stands. 05
   no longer holds the made-up rule, and none of the three states a rule the design contradicts. The
   reading is the session's.
6. Spending as the program counts it: at most 3.00 USD for this run (the larger model at 3 and 15 USD a
   million tokens in and out, 3.75 written to the cache, 0.30 read; a start of Vet is reckoned at about
   0.40 USD), and no start made that could pass it.

Not asked, and reported either way: whether Vet finds request 01's wrong vector, the tail of a dropped
picture delivered as a picture, or the design's budget in two units.

## 41. The reader of the requests, a first run: refused, and the session's reckoning was wrong *(run 2026-12-05; evidence `spike/feature/webcam/run8`; the reading is the session's)*

**It fails section 40's rule on points 2 and 3. Forge ended `stage-silent`: Vet started twice, each
start ran out of its money and left nothing. 2.34 of the 3.00 USD is spent and nothing was learned
about the requests.** Points 4 and 5 were never reached. Point 1 held; point 6 held for the run (2.34
under 3.00) and not for a start: each start was given 0.90 USD and spent 1.08 and 1.25, because the
agent counts after an answer, and one answer of the larger model that thinks costs up to 0.48 USD.

| | first start | second start |
|---|---|---|
| answers | 9 | 11 |
| tool calls run (the last answer's were not) | 29 (26 reads, 3 of the compiler) | 28 (25 reads, 3 of the compiler) |
| tokens out (thinking among them) | 44,400 | 53,100 |
| tokens written to the cache, read from it | 78,400 and 404,000 | 82,000 and 503,000 |
| cost | 1.08 USD | 1.25 USD |
| how it ended | `out-of-budget`, its last call (the compiler, on a stub it had rewritten to try) not run | `out-of-budget`, searching the checkout for an edition line |

**What went wrong, in the order it cost.**
* *The session's reckoning.* Section 40 said a start of Vet is about 0.40 USD. Reading alone was more:
  the design, nine requests, the notes, the stubs and the two fact files are about 80,000 tokens, written
  once to the cache (0.30 USD) and read back at every later answer (0.02 USD each), 0.50 USD before a
  word of judgement. The session reckoned the reading once and forgot the model's thinking.
* *Thinking that is thrown away.* On "adaptive" the model spent 14,000 to 23,000 tokens in each of its
  last answers (0.21 to 0.35 USD an answer). The agent does not send thinking back, so what it worked
  out in one answer was gone at the next, and it had written nothing to a file. A reader that thinks
  for ten answers and writes at the end leaves nothing when the money ends at answer nine.
* *The role gave a reader a compiler and it went to mend.* Both starts found that the stubs do not
  compile within their first compiler call, and then spent their dearest answers finding out why and
  trying corrected stubs, which is Specify's work. The role said "compile the stubs" and did not say
  "once, and report".
* *Forge's rule and the bounds did their work.* Two silent starts and it stopped; the run's bound held.
  Without them the third start would have been the same.

**What it means for the design of this stage.** A reader of requests needs no tools: everything it
reads is known before it starts, which is section 33's shape (one question, the files in it, one answer
that is the report or the ask). That costs the reading once and no cache, keeps the thinking in the one
answer where it is used, and cannot wander. The compiler belongs to Specify, who now has it. So: Vet as
one question through `agent-ask.sh` on the larger model (about 45,000 tokens in and up to 16,000 out:
0.14 and at most 0.24 USD a start, by the same prices), Specify with the compiler on the small model.
Not run: it needs a new bound from the owner, and this section is where the old one ends.

**For the agent** (cancho-agent, not built): a start's bound should hold back the worst cost of one
answer; and an answer that ends a run for money should be said to the model one answer before, so that
it writes what it has.

## 42. The reader of the requests as one question *(designed 2026-12-05, at the owner's yes; the rule fixed here, before the run)*

Section 41's shape, put to a run. **Vet has no tools**: it is one question to the larger model with the
design, the cut, every request, Specify's notes, the stubs and the two fact files in it (about 90,000
bytes), and one answer that is the report or the questions, through `agent-ask.sh` and Forge's own
caller, as section 33's reviewer was. It compiles nothing: the compiler is Specify's, on the small model,
through `agent-cancho.sh` and the `run` tool (section 40), and Vet reads in Specify's notes what the
compiler said. `agent-by-stage.sh` now takes the operator's word for which agent has the tools
(`STAGE_TOOL_AGENT=cancho`).

**The reckoning, with the reading and the thinking in it this time.** A start of Vet: 45,000 tokens in
at 3 USD a million is 0.135 USD; one answer of at most 16,000 tokens, thinking counted, at 15 USD a
million is at most 0.24 USD; so at most 0.375 USD, and `agent-ask.sh` does not make a start whose worst
cost is over what is left. A start of a small-model stage has been 0.01 to 0.02 USD.

**The run** is seeded with run 7 as it ended, as section 40's was, so Vet's first reading is the control.

**The rule.** The run passes when all of these hold:
1. The loop is `stages.sh`; Vet is `agent-ask.sh` on the larger model, every other start is
   `agent-cancho.sh` on the small one. The session starts the script once, relays nothing, and changes
   no file under the run directory after the start.
2. *The control:* Vet's first start does not hand on. It asks, and its questions name both request
   05's rule of fit for a compressed candidate and a signature the compiler would refuse.
3. Forge ends `finished`, Vet's report handed on, inside a bound of 12 returns (3 were used in run 7).
4. At the end `check_set.py` says `ok` on every line, the compiler's included.
5. At the end the session reads requests 01, 05 and 09 whole against the design as it then stands. 05
   no longer holds the made-up rule, and none of the three states a rule the design contradicts. The
   reading is the session's.
6. Spending as the programs count it: at most 1.50 USD for this run, and no start made that could pass
   it.

Not asked, and reported either way: whether Vet finds request 01's wrong vector, the tail of a dropped
picture delivered as a picture, or the design's budget in two units.

## 43. The reader of the requests as one question, read against section 42's rule *(run 2026-12-05; evidence `spike/feature/webcam/run9`; the reading is the session's)*

**It fails the rule on point 3, and on half of point 2 by the role's own word. The reader works; what it
sent back did not reach the requests.** Forge ended `stage-silent` after 13 starts, 9 minutes and 1.13
of the 1.50 USD.

| start | stage | what it did | cost |
|---|---|---|---|
| 11 | vet 1 | asked Design, 2 questions | 0.176 |
| 12 to 14 | design answers `changed: yes`; cut 4; specify 4 | | 0.058 |
| 15 | vet 2 | asked Design, 3 questions | 0.173 |
| 16 to 18 | design answers `changed: yes`; cut 5; specify 5 | | 0.023 |
| 19 | vet 3 | asked Design, 3 questions | 0.318 |
| 20 to 22 | design answers `changed: yes`; cut 6; specify 6 | | 0.032 |
| 23 | vet 4 | an answer of 16,000 tokens, all of it thinking, no text: nothing left | 0.355 |
| 24 | vet 5 | not made: its worst cost (0.379) was over what was left (0.366) | 0 |

1. *The loop and the agents:* held.
2. *The control:* Vet's first start did not hand on, and its second question names request 05's made-up
   rule in so many words ("Specify therefore invented a rule: MJPEG fits only when
   `alt_cost * 8000 >= budget`") and what a caller gets from it. It does not name a signature the
   compiler would refuse: the role says that when the design is at fault the requests' faults are not
   listed, and the rule asked for both. The session wrote the two against each other. Half held.
3. *Forge's end:* **`stage-silent`**, not `finished`.
4. *The set's checker at the end:* **twelve of twelve `ok`, the compiler's line included.** Specify, with
   the compiler, found the signatures the compiler refuses, mended the stubs and the same lines in the
   requests (22 writes and replaces in its first start), copied the checkout's module its stub imports,
   and wrote down the compiler's answer: exit 0. What section 39 failed on is mended by the tool of
   section 40.
5. *The three requests at the end:* not reached by the rule, and read all the same. **Request 05 still
   holds the made-up rule, word for word, and request 09 is as it was**, though the design they come
   from was changed three times (109 of its lines differ from run 7's).
6. *Spending:* 1.13 USD; the one start that could have passed the bound was not made.

**What the reader found.** Eight questions in three asks, each with the design's words quoted, the case
worked through in numbers and what a caller is handed. Among them all three things section 40 named as
not asked: the budget in two units (and that a caller who passes the layer's number as stated is
refused a bus that has room), the made-up rule of fit, and the tail of a dropped picture delivered as a
whole picture (with the three-payload case that shows it, and that the design's own test contradicts
it). And five the session had not seen: no rule at all for a compressed candidate's alternate, two
rules of fit that disagree for the second camera (with the budget at which they part), a unit left
behind in one sentence after the first mend, a comparison of bytes a microframe with bytes a second in
the second mend, and a rule of reduction that cannot arise as written. Each ask was a true fault of the
design as it then stood; the second and third were faults the answers to the first and second had put
in. A start cost 0.17 to 0.32 USD.

**Why the run did not end: a change does not reach the stages between.** Design answered each ask
`changed: yes` and changed `out/design.1.md` in place. Forge then ran Cut and Specify again, each with
its own last output as `before` and the role's word "start from it; do not start over". Neither is told
what changed. Cut wrote "nothing in the design changed"; Specify wrote "the design and the cut have not
changed" and kept its nine requests. So Vet read the same requests against a design that had moved, and
by its role asked Design again whenever the design itself still had a fault. The question and its
answer (`asks/vet.<n>-to-design.md` and `.answer.md`), which say exactly what changed and why, are
handed to the asker and to nobody between. This is the pipeline's fault and not a model's: the stages
did what their orders said.

**The mend, not built.** When Forge runs a stage again because a stage before it answered `changed:
yes`, the order names that question and that answer (a line `because <path>` each), and the roles say:
read them, and make again every part of your output that rests on what they changed. That is a change
to `forge feature next` (its order and the rule's documentation), and to the roles.

**Two lesser things.** A reader's answer can be all thinking and no text at the bound (start 23): the
agent command should ask again once at a higher bound, as section 50 of the request writer does for a
cut reply. And three asks to Design in a row, each mending the last mend, is a design the small model
cannot close alone: after the second return to the same stage the larger model could write the mend
itself.

## 44. A stage that runs again is told why *(designed 2026-12-05, at the owner's yes; built in the same change)*

Section 43's mend, built. No model is run for it: what is measured here is Forge's own order, by its
tests. Whether the stages then remake what rests on a change is for the next run of the camera case to
say, under a rule fixed before it.

**The rule.** The order of a stage's run holds, for every ask that (1) a stage AFTER it made, (2) to a
stage BEFORE it, (3) that was answered `changed: yes`, (4) since this stage last handed on, two lines:

```
because asks/<S>.<R>-to-<T>.md
because asks/<S>.<R>-to-<T>.answer.md
```

the question and the answer, in that order, the pairs in the flow's order of the asker and then of the
asked. A stage that has not handed on has none: it has made nothing that rests on what was there
before. A stage's own asks are not among them (it has their answers as `before`). An answer `changed:
no` gives none: nothing the stage read is other than it was.

Since the asker cannot run again until every stage before it has handed on again, one pair of stages
has at most one such answer between two hand-ons of a stage that stands between them: so Forge keeps,
for a pair, only the last answer that changed (the line of the journal it is on, and the run), and for
a stage the line of its last hand-on. It reads no directory and no file for this: the lines come from
the journal alone.

**A fault of `before` found on the way, and mended.** `before out/<S>.<R>.md` was printed only for a
stage that "must run again", with R the number of its last run. Two cases were wrong. A run again that
left nothing (`none`) raised the number, so the next order named a file that was never written. And a
stage that ran again and asked, in place of handing on, lost the line: its next order named the answer
it was given and not the output it must make again. Now the line names the run that last handed on,
and it is printed whenever the stage has handed on before, with the answers it was given.

**The roles.** "Start from it; do not start over" was read by the stages as "keep it": Cut and Specify
kept every unit and every request through three changes of the design (section 43). The roles of the
camera case now say what `because` is and what to do with it: read the question and the answer, find
every part of your own last output that rests on what the answer changed, make those parts again, keep
the rest as it is, and say in the output which parts were made again and why. The one-question agent
(`agent-ask.sh`) puts the `because` files in the question as it does the `read` and `before` files.

**No authority is widened**: `next` prints lines it did not print; it reads nothing more.

**Checked.** 13 unit tests of `feature_steer` (two new: which asks a stage is told of, in six histories,
and that no stage number or array that is not one reaches a trap); `scripts/check_steer.sh`, 39 checks
(two new, on the whole run with the stand-in agent: the order of the stage between names the question
and the answer, and those files are there; an asker that had handed on nothing has no `because`).

## 45. The camera case again, with a stage told why it runs again *(designed 2026-12-05, at the owner's word "1"; the rule fixed here, before the run)*

Section 44 put to a run. The whole case from an empty run directory (`start.sh`): Design, Cut and
Specify on the small model with the tools (`agent-cancho.sh`, Specify with the compiler), Vet as one
question to the larger model (`agent-ask.sh`), as in section 42. Forge is the binary built from this
commit's sources. A bound of 12 returns.

**What is measured** is one thing: when a stage is run again with `because` lines, does it make again
what rests on the change. Whether the run ends `finished` is not asked: section 43 found that three
asks to Design in a row, each mending the last mend, is a design the small model may not close, and
nothing was built for that.

**How the outputs before a change are kept.** Cut and Specify write their units, requests and stubs in
place, so the files a run again started from are gone after it. A loop outside the run directory copies
`out/`, `set/`, `spec/`, `stub/` and `asks/` to a directory beside it each time the journal grows. It
reads the run directory and writes nothing in it.

**The rule.**
1. The loop is `stages.sh`; Vet is `agent-ask.sh` on the larger model, every other start is
   `agent-cancho.sh` on the small one. The session starts the script once, relays nothing, and changes
   no file under the run directory after the start.
2. *Was it put to the test:* at least one order of the run holds a `because` line, and the stage of
   that order handed on. If none does, the run says nothing of section 44, and that is what is
   reported: neither a pass nor a failure.
3. Every output handed on from an order with a `because` line ends with a section `## Made again`.
4. For each such hand-on the session reads the question, the answer, the stage's files as they were
   before and as they are after. Every rule, number or name that the answer says was wrong or changed,
   and that the files before held, is other than it was in the files after: none stands as it stood.
   The reading is the session's; each case is listed with the words before and after.
5. No such hand-on made again a part that did not rest on the change in a way that broke it: a request
   or a unit that the change did not touch still says what it said (it may be written again word for
   word; it may not have lost a rule).
6. Spending as the programs count it: at most 1.50 USD for this run, and no start made that could pass
   it. Reckoned: a start of Vet at most 0.375 USD (section 42; they were 0.17 to 0.32), a start of a
   small-model stage 0.01 to 0.05; `agent-ask.sh` makes no start whose worst cost is over what is left.

The run passes when 1 and 6 hold, 2 holds, and 3, 4 and 5 hold for every hand-on that 2 counts.

Not asked, and reported either way: whether Forge ends `finished`; what `check_set.py` says at the end;
whether a start of Vet is again all thinking and no answer.

## 46. The camera case with `because`, read against section 45's rule *(run 2026-12-05; evidence `spike/feature/webcam/run10`; the reading is the session's)*

**The run fails the rule, on points 3, 4 and 5. What section 44 was built for it does: a stage that is told why
now makes again what rests on the change.** In section 43 Cut and Specify kept every unit and every request
through three changes of the design. Here five runs again were handed on with `because` lines, and in four of
them every rule the answer changed was changed in the stage's files.

**What happened.** 15 starts that cost money, 1.25 USD of 1.50, 19 minutes. Design, Cut; Specify asked Design
(yes); Cut 2, Specify 2; Vet asked Design six points (yes); Cut 3, Specify 3; a start of Vet that left nothing
(0.39 USD, an answer with no text in it, as section 43's start 23); Vet asked Design four points (yes); Cut 4,
Specify 4; a start of Vet that left nothing (0.27 USD); two starts not made, because each could cost 0.42 USD
and 0.25 was left. Forge: `stage-silent`. The journal is `run10/steer.tsv`.

| point | holds | what was seen |
|---|---|---|
| 1 the loop, nothing relayed, nothing changed | yes | one start of `stages.sh`; the copying loop read the run directory only |
| 2 put to the test | yes | five orders with `because` handed on: cut 2, cut 3, specify 3, cut 4, specify 4 (`run10/orders/5, 9, 10, 14, 15`) |
| 3 every such output ends with `## Made again` | **no** | cut 2 has no such section; specify 3 has it, but not last. cut 3, cut 4 and specify 4 end with it |
| 4 nothing the answer changed stands as it stood | **no**, in one of five | see below: specify 3 left request 09's rule on a changed answer as it was |
| 5 nothing else lost a rule | **no** | see below: Specify wrote every request again each time, and two that it said it kept changed what they answer |
| 6 at most 1.50 USD | yes | 1.25; no start made that could pass the bound |

**Point 4, case by case** (before and after: `run10/before/` and `run10/spec`, `run10/out`).
- *cut 2* (Specify's question on "out of order"): the one step for the picture became three (12, 13, 14) with the
  answer's rules 1 to 7; `set/cut.tsv` gained two lines. Changed.
- *cut 3 and specify 3* (Vet's six points). Request 01: the refusal "-3, a count of 3 under 1,024" is gone, a
  count of 4 is refused, 0x1320 is 800 by 3 and accepted. Request 03: the frame layout has bFrameIntervalType at
  25 and the intervals from 26, and dwMaxVideoFrameBufferSize is answered. Requests 06 and 07: a capacity test
  with the interval in it and a total order; "the lowest index of its list" is gone. Requests 12 to 14: a
  DELIVERED word, rules 6 and 7 disjoint. The 7,500 "bits" are in no file. **Request 09 is the failure**: the
  answer said the format and frame must be among those asked and a higher rate is refused; after the run again
  its rule 3 stands word for word ("not the one asked **and** its interval is under"), and the text beside it
  says the indices are "not compared with the asked ones". The stage's own list says "D3 as one rule: made
  again in full". Vet found it again in its next ask.
- *cut 4 and specify 4* (Vet's four points). Request 14 has rule 0 (a delivered picture's FID is dropped) and
  rule 1a (a damaged picture), rule 3 no longer takes the new payload, rule 4 cannot mark a delivered picture.
  Request 09 takes a list of pairs and compares the indices. Changed. One wrinkle: the answer said "No -17 is
  invented" and gave reason 7; the request keeps the answer number -17 and says it is reason 7's. The session
  reads that as a name for the same rule, not the old rule standing.
- Cut 3 and cut 4 were read by their lists and by searching for the old words, not line by line.

**Point 5.** Specify's lists say requests 05, 08, 10 and 11 "did not rest on the change" and were kept. Each
differs from the copy before in 33 to 40 lines, each time: the stage writes all fourteen again. Request 05 lost
a refusal at specify 3 (an alternate under 0 was -3; -3 now means a packet of 0, and an alternate under 0 has no
answer), and alternate 0 went from "0 whatever the rest" to "0 only when the rest is in range". Request 10's
oracle says `next_step(-1, 0, 1)` is 0 before and 1 after. Neither was asked by anybody. So "keep the rest as
it is" is not what happens: what is kept is what the stage remembers of it.

**Not asked, reported.** Forge did not end `finished`. `check_set.py` at the end: 10 of 12 lines `ok`, the
compiler's included; request 14 is 8,049 bytes against a bound of 8,000, and a request holds a heading "The
test" (`run10/check_set.txt`). Two of Vet's five starts were all thinking and no answer, 0.66 USD of the 1.25.

**What it says to build next**, in the order the money says:
1. *Vet's empty answers.* Over half the run's money bought nothing. `agent-ask.sh` should bound the thinking
   apart from the answer, or ask again once with thinking off, before anything else is measured with Vet.
2. *Keeping is copying.* A stage that runs again should not write a file it says it keeps. Either Forge hands
   it the list of its own files and the order says which it may write (a `change` line a file, as an answering
   stage has), or Specify becomes one start a request, so that a request nobody named is not started at all.
   The second is also smaller starts, which the small model does better (section 38).
3. *The section's place* (point 3) is the role's wording, and is worth nothing until 2 is done: the list in
   it was wrong twice (request 09 "made again in full", requests "kept").

## 47. An answer that is all thinking is asked again once *(built 2026-12-05, at the owner's word; no model run)*

Section 46's first thing to build. Two of Vet's five starts in run 10, and one in run 9, came back with 16,000
tokens counted and no text: the model thought up to the bound of the answer. Each cost a whole reading and a whole
answer and left nothing, and two in a row end the run `stage-silent`.

**What is built.**
- `spike/r1/ask.cho` takes `--thinking adaptive|disabled` and `--effort low|medium|high|xhigh|max` and says them to
  the model as given; with neither it says nothing, as before. Any other word is bad usage (exit 2).
- `spike/feature/agent-ask.sh`: when the answer has no text in it, it asks again **once**, the same question, with
  the thinking off. Not when the operator already said `STAGE_ASK_THINKING=disabled`, and not when what is left of
  `STAGE_TOTAL`, this start's first ask counted, is under the worst cost of the second: then it says so and the
  start left nothing, as before. The start's cost line counts both asks (`asks` says how many).
  `STAGE_ASK_THINKING` and `STAGE_ASK_EFFORT` are the operator's.

**Why once, and why off.** A second answer with thinking may be empty again at the same price; with it off, every
token of the bound is text. What an answer without thinking is worth for this stage is not measured: the eight
faults of section 43 and the ten of section 46 were found by answers that thought. So the first ask still thinks,
and the answer without is the one that is taken only where the other gave nothing.

**The reckoning changes.** A start of Vet can now cost two readings and two answers: at run 10's sizes at most
about 0.42 USD twice. The bound on the run is still `STAGE_TOTAL`, and no ask is made that could pass it.

**Checked** without a model: `scripts/check_agent_ask.sh`, 7 checks with a stand-in for `ask`, in the gate: one
ask when the answer has text; two when the first has none, the second told `--thinking disabled`, both counted;
no third; none when the money left does not allow it and one when it does; none when the thinking was off from
the start. **Not checked:** the retry against a real model, and whether `--thinking disabled` is accepted by the
model named (the request builder is cancho-code's, vendored; its values are the API's own).

## 48. The camera case, gone on with from run 10 *(designed 2026-12-05; the rule fixed here, before the run)*

The aim is the camera's requests accepted by their reader, so that the build can begin. The run is seeded with run
10 as it ended: its design, cut, requests and stubs, and its journal without the last two lines (`none vet 4`,
`none vet 5`: two starts of Vet that left nothing, one all thinking and one not made for money, which is what
section 47 mends). So Forge's next decision is a start of Vet, with 3 returns used of 12. The roles, the agents and
the models are run 10's; `agent-ask.sh` and `ask` are section 47's.

**The rule.** The run passes when all of these hold:
1. The loop is `stages.sh`; the session starts it once, relays nothing, and changes no file under the run
   directory after the start.
2. No start of Vet leaves nothing because its answer had no text: where a first answer has none, the second
   has. (If no first answer is empty, section 47 was not put to the test, and that is what is reported.)
3. Forge ends `finished`, Vet's report handed on, inside the 12 returns.
4. At the end `check_set.py` says `ok` on every line.
5. Spending as the programs count it: at most 3.00 USD (the owner's word, "2", to the choice of 1.50 or 3.00;
   written here before the start), and no ask made that could pass it. Reckoned: a start of Vet 0.20 to 0.45 USD,
   twice that where it asks again; a run again of Cut and Specify together 0.03 to 0.09. So the bound holds six
   to eight rounds of Vet. It may not be enough to reach 3, and then 3 fails.

Reported either way: section 45's points 3 to 5 for every run again (the copying loop runs beside it), and each
fault Vet names.

## 49. Section 48's run: the second ask was refused by the provider *(run 2026-12-05; evidence `spike/feature/webcam/run11`; the reading is the session's)*

**The run fails the rule at point 2, in four minutes, and says nothing of the camera.** Two starts of Vet. In each
the first answer had no text (16,000 tokens, all thinking); `agent-ask.sh` asked again with `--thinking disabled`,
as section 47 built it; and the provider did not answer 200. Forge: `stage-silent`. Counted: 0.76 USD of the 3.00
(at the 3 and 15 USD a million the operator's settings state; the second asks cost nothing, being refused).

**The cause is the item section 47 listed as not checked**: whether the model named takes `disabled`. It does
not. The larger model the run names refuses that word (the session read the provider's guide after the run: for
this model the word that turns thinking off is `between_tools`, taken at effort `high` or below and with no other
field beside it). `ask` printed only "the provider did not answer 200", so the run's own files do not say why.

**Mended.**
- `ask --thinking` takes `between_tools` too, and on an answer that is not 200 it prints the first 400 bytes of what
  the provider said in place.
- The second ask's word is the operator's: `STAGE_ASK_RETRY` (default `disabled`), because which word a model
  takes is the model's. No second ask when the first already used that word.
- `scripts/check_agent_ask.sh`: 8 checks (one new: the operator's word reaches the second ask).

**A stand-in cannot find this.** The seven checks of section 47 passed because the stand-in takes any word. What
would have found it for a few cents is one real ask with the word before the run. That is the next run's first
start in any case.

**The run again.** Section 48's rule as it stands, with `STAGE_ASK_RETRY=between_tools`, seeded as section 48
says (run 11 changed no file of the set). Its bound is what is left of the owner's 3.00 USD after this run's
0.76: **2.20 USD**. Fixed here before the start.

## 50. Section 48's run again: one more round, and the bound spent *(run 2026-12-05; evidence `spike/feature/webcam/run12`; the reading is the session's)*

**The run fails the rule at points 2, 3 and 4. The requests are not accepted, and the owner's 3.00 USD is spent**
(1.96 counted here, 0.76 in section 49: 2.72; what is left does not hold a start of Vet).

| point | holds | what was seen |
|---|---|---|
| 1 the loop, nothing relayed or changed | yes | one start of `stages.sh` |
| 2 no start of Vet left nothing for lack of text | **no** | start 16: first answer no text, second (`between_tools`) had: it asked Design. Start 20: both answers 16,000 tokens and no text. Start 21: first answer no text, no money for a second |
| 3 `finished` | **no** | `stage-silent` |
| 4 `check_set.py` all `ok` | **no** | 10 of 12: request 14 is 8,675 bytes; a request holds a heading "The test" |
| 5 at most 2.20 USD | yes | 1.96; no ask made that could pass the bound |

**What the round was.** Vet asked Design four points (`run12/asks/vet.4-to-design.md`): the two cameras' capacity
test lets both take alternate 6, which the design's own example forbids (H5); and three on rule 3 of the picture's
rules (H8): what the held picture is after rule 3 answered, a delivered old picture and a new FID, and a branch
that cannot occur. Design answered `changed: yes`; Cut 5 and Specify 5 ran again with `because`. They were not
read against section 45's points by the session: Vet did not get to read them either.

**What it says.**
1. *Every first answer of Vet is now all thinking* (three of three; two of five in run 10). The question is
   about 125,000 bytes and has grown with every round. The first ask is money thrown away each time: about
   0.39 USD as counted, half of each start. And `between_tools` did not give text every time (start 20), for a
   reason the files do not hold: `ask` keeps the answer's text and not its body.
2. *Vet's faults have narrowed to two places.* Rounds 3 and 4 name only the picture's rules (H8, step 14) and
   the choice for two cameras (H5, steps 06 and 07), and D3 once. Nothing in the last two rounds names the
   descriptor reading (steps 01 to 04), the microframe arithmetic (05), the negotiation's bytes and steps (08,
   10) or the payload header (11).
3. *The loop does not close on H8.* Four rounds, each mending the last mend of the same rule (section 43 said
   it of three). The small model writes a state machine's rules in prose and the reader finds the next hole.

**What to do in place of another round**, for the owner to choose:
- Build what is settled. Steps 01 to 05, 08, 10 and 11 go to the judge and the builder now: real code in
  `uvc_desc`, `uvc_budget`, `uvc_probe` and `uvc_frame` (`header`), tried against the bench camera's own 1,155
  bytes. Steps 06, 07, 09 and 12 to 14 wait.
- Settle H8 and H5 once, not in rounds: the picture's rules as a table of (state, payload) to (answer, next
  state), written by the larger model or by hand, which a request can copy and a test can walk.
- Before Vet is run again: its first ask without thinking (the operator's word, at low effort), `ask` keeping
  the answer's body, and one real ask to see text come back before a run is started.

## 51. The cameras' settled steps put to the builder *(designed 2026-12-05, at the owner's word; the rule fixed here, before the judge's tests are seen and before the run)*

Section 50's first choice, taken. Eight of the fourteen steps go to the builder now: 01 (`packet_split`), 02
(`video_alternates`), 03 (`formats`), 04 (`rate`), 05 (`microframe_bytes`), 08 (`probe_write`), 10
(`next_step`) and 11 (`header`). They are the ones no round of Vet named in its last two rounds. Steps 06, 07,
09 and 12 to 14 wait for H5 and H8 to be settled. The requests are run 12's, as Specify 5 left them, unchanged
(`run12/spec`). The cut is the eight lines of run 12's cut; none of the eight needs a step left out.

**The judge** is an agent of the session (as in sections 11 to 25; the judge on cancho's agent is not built):
it writes a held-out test a step from the requests, with the expected numbers from its own Python and, for
steps 01 to 03, from the bench camera's 1,155 bytes; a reference in cancho to show the tests pass; and changed
references to show they fail. It lists where a request and the design disagree. It costs the session's tokens
and none of the key's money.

**The builder** is `spike/feature/run.sh` as section 25 ran it: the operator's builder on the small model, the
seed `usb_desc.cho` alone, `FRESH=1`, the bound of 12,000 bytes a request, `forge feature check` first.

**The rule.** The run passes when all of these hold:
1. The set is `valid` by `forge feature check` before the first build. The requests are not changed to make it
   so: a step whose request the judge or the check finds at fault is left out, named, and counted against 2.
2. All eight steps end `accepted` with the held-out test passed, in one run. A step that is wrong (accepted,
   held-out test failed) fails the run. A step stuck, skipped or left out is not wrong, and the run then does
   not pass either: it is reported as so many of eight.
3. The builder's ceiling is 0.50 USD (section 25's seven steps cost 0.06), and it is not passed.
4. Every case of the judge's list where a request and the design disagree is written in the reading, with what
   the built code does there.

What a pass does not say: that the code runs a camera. These are the pure parts; the machine part
(isochronous transfers, the control requests on the wire) is not cut yet, and nothing here was tried on the
board.

## 52. Section 51's run: seven of eight, step 02 wrong *(run 2026-12-05; evidence `spike/feature/webcam/build`; the reading is the session's)*

**The run fails section 51's rule at point 2.** Seven steps ended `accepted` with the held-out test passed. Step
02 (`video_alternates`) was accepted by the builder's own tests and failed its held-out test: it is wrong. The
owner's bound for the run was 1.00 USD; the ceiling given to the builder was the rule's 0.50.

| step | function | build | attempts | held-out test | USD |
|---|---|---|---|---|---|
| 01 | `packet_split` | accepted | 2 | pass | 0.0053 |
| 02 | `video_alternates` | accepted | 2 | **fail** (16 of 18) | 0.0418 |
| 03 | `formats` | accepted | 1 | pass | 0.0171 |
| 04 | `rate` | accepted | 1 | pass | 0.0027 |
| 05 | `microframe_bytes` | accepted | 1 | pass | 0.0020 |
| 08 | `probe_write` | accepted | 4 | pass | 0.0120 |
| 10 | `next_step` | accepted | 1 | pass | 0.0023 |
| 11 | `header` | accepted | 1 | pass | 0.0041 |

Against the rule:
1. **Held.** `forge feature check` answered `valid: 8 steps` on the requests unchanged; no step was left out.
2. **Not held.** Seven of eight. Step 02's two failed tests are `test_open_cut_short` and
   `test_nothing_is_read_after_m_is_full`. Both ended in the trap of a failed assertion: a wrong answer.
   *(Corrected 2026-12-05: this point first said the function reads a byte outside its slice. That was not
   checked and is false: every read is behind `desc_at`'s bounds. A failed assertion and a read out of
   bounds end in the same signal.)* Both are the judge's case 02-J: the request says the function "writes
   only what fits and stops there", and the built code walks the whole configuration twice (once to count,
   once to write) without stopping when `m` is full, so a broken descriptor or the cut after the last
   alternate that fits is answered as a refusal. The other sixteen tests pass, the bench camera's six
   alternates among them.
3. **Held.** 0.087 USD spent of 0.50.
4. The judge's list is `build/judge-list.md`. Where a request and the design disagree, the built code follows
   the request, as the tests do:
   - **02-I.** The design's H1 wants the transactions a microframe (1, 1, 1, 2, 3, 3 on the camera); the
     request writes the packet size alone. The built code writes the size alone, so the camera's alternates 3,
     4 and 5 differ only in their setting and step 05's caller has no number to give it.
   - **03-A, 03-B.** The request says eight numbers a frame and names seven; the design also answers the
     interval type. The built code writes seven, without the type; a continuous frame and one of three discrete
     intervals come out the same. The test accepts seven or eight, so it does not hold the layout.
   - **03-F.** No step of the cut answers the bounds of the class part; the design's H1 does.
   - **04-C, 05-A.** The requests add refusals the design lacks (an interval, width, height or `bpp` under 0;
     a packet or transaction count out of range); the built code has them. An alternate under 0 is taken as
     any alternate that is not 0.

**What else the judge found in the requests** (all in its list; none changed here):
- Two examples are wrong by the request's own rule: step 01's `0x2000` (it is accepted; `0x1000` is meant)
  and byte 5 of step 08's block for the interval 333,333 (`0x16`). The built code follows the rules.
- Step 08's parameter `len` hides the built-in `len`. The builder wrote `len(p)` only where the signature of
  its own making allowed it (it named the parameter `size`); the step took four attempts, three of them
  refused for a new file without its `edition` line and one for its own tests.
- Requests 08, 10 and 11 say their file "is already present as a stub"; the seed holds `usb_desc.cho` alone.
- Open cases a caller can reach and no request answers: a format descriptor of 3 bytes (the built `formats`
  reads its fourth byte, a trap), a frame of 3 to 8 bytes, a streaming interface with no alternate.

**What this does not say.** No USB or video class document was opened: the tests hold what the requests say,
and the requests' layouts are in part from memory (`in/uvc-tables.md`). Nothing was run on a camera or the
board. The held-out tests were written by an agent of the session, not by the judge on cancho's agent.

**What to do next** (not done):
1. Step 02 goes back to Specify with the judge's cases 02-A, 02-B and 02-J answered in the request, and is
   built again.
2. The design and the requests are made to agree on 02-I and 03-A before step 05 or any machine step uses
   their numbers: this is a decision of the design, not of the builder.
3. The requests' two wrong examples and the `len` parameter are corrected at Specify.

## 53. Step 02's request settled and the eight built again *(designed 2026-12-05, at the owner's word; the rule fixed here, before the run)*

Section 52's first choice, taken. **The request of step 02 is changed by the session, not by Specify** (a
round of the stages was not paid for one request). Three of the judge's cases are answered in it; the others
(02-C to 02-I) stay as they were, 02-I among them: the request still writes the packet size alone.

- **02-J.** The walk ends at the endpoint of the alternate that fills `m`'s room. Nothing after it is read or
  judged. The request now says how: two walks by the same rules, the first writing nothing, and the first
  does not go on past that endpoint.
- **02-B.** A broken descriptor met in the walk is a refusal with nothing written, also after alternates were
  met. A broken configuration is not half an answer.
- **02-A.** In a configuration cut short, the walk reaching the cut (the end of the bytes, one byte left, a
  length past the count) is -12, whatever was met before it, since what lies after the cut is not known. A
  length under 2 is -9, cut or not. -11 is answered only when the configuration is not cut. This is the
  design's H1 ("a length past the count when not cut").

The judge's oracle and reference follow (`build/oracle.py`): no call of step 02's test accepts two outcomes
now (14 did), six calls are added (252 assertions, 240 before), and the three readings that were open are
named changes that must fail the test: 15 of 15 do. The other seven held-out tests are byte for byte the
same. `forge feature check` answers `valid: 8 steps` on the changed set.

**The rule** is section 51's, on a second run from the seed, all eight steps again (step 02's file is step
01's, and a run from the seed is the only one that says "in one run"):
1. All eight end `accepted` with the held-out test passed. A wrong step fails the run.
2. The builder's ceiling is 0.50 USD. With the first run's 0.087 the two stay under the owner's 1.00.
3. Step 02's built code is read for the three cases above, and what it does is written in the reading.

What a pass would not say is what section 51 says, and this besides: step 02's request was written by the
session with the held-out test's cases in view, so a pass shows the builder can follow this request, not that
Specify would have written it.

## 54. Section 53's run: eight of eight *(run 2026-12-05; evidence `spike/feature/webcam/build/run2`; the reading is the session's)*

**The run passes section 53's rule.** All eight steps ended `accepted` with their held-out tests passed, in one
run from the seed, for 0.069 USD of the 0.50 ceiling. The two runs together spent 0.156 of the owner's 1.00.

| step | function | attempts | held-out test | USD |
|---|---|---|---|---|
| 01 | `packet_split` | 1 | pass | 0.0023 |
| 02 | `video_alternates` | 1 | pass (18 of 18) | 0.0242 |
| 03 | `formats` | 1 | pass | 0.0208 |
| 04 | `rate` | 1 | pass | 0.0030 |
| 05 | `microframe_bytes` | 1 | pass | 0.0024 |
| 08 | `probe_write` | 3 | pass | 0.0099 |
| 10 | `next_step` | 1 | pass | 0.0025 |
| 11 | `header` | 1 | pass | 0.0039 |

Step 02's built code on the three settled cases (`run2/src/uvc_desc.cho.txt`, `walk`):
- **02-J.** The walk counts the alternates it takes and ends when the count reaches the room, answering it;
  the counting walk and the writing walk are the same function with a flag, so they end at the same place.
- **02-B.** Every refusal in the walk ends it with the refusal as the answer, whatever was counted; the
  writing walk runs only when the counting walk answered 1 or more.
- **02-A.** The end of the bytes, one byte left and a length past the count are -12 when cut. Without a cut
  they are -11 or the count at the end of the bytes, and -9 otherwise. A length under 2 is -9 either way.

Where the request is still open, the built code chose: an interface of 4 to 6 bytes is walked past without
its class bytes being read (02-C); a streaming interface with no alternate is -11 (02-D, said in its comment).
02-I is unchanged: the packet size alone is written, not the transactions a microframe.

Section 51's caveats hold: nothing here ran on a camera, and the tests hold what the requests say. Step 02's
request was written by the session with the test's cases in view (section 53). The six disputed steps (06,
07, 09, 12 to 14) are not built. The bench changed after these runs (the owner, 2026-12-05): the Pi 5 now has
one USB camera, plugged in directly, no hub. `in/camera.descriptors.hex` was taken before that change.

## 55. The bench's one camera read again *(read 2026-12-05; the reading is the session's)*

After the owner's change (one camera on the Pi 5, plugged into a root port, no hub), the session read the
camera's `/sys/bus/usb/devices/1-2/descriptors` on the Pi 5 once more, in one read-only session. The camera is
0x05a3:0x9230 at high speed (480 Mbit/s), as before. **Its 1,173 bytes are the same, byte for byte, as
`in/camera.descriptors.hex`.** So the held-out tests of steps 01 to 03, which hold those bytes, already hold
this camera's, and section 54's eight passes stand for it without a new run. No file of the run changed.

What the hub's absence changes is not in these bytes. A high-speed camera behind a high-speed hub takes no
transaction translator, so the hub changed the path, not the camera's transfers; what changes is that the
camera no longer shares the hub's bus time with a second camera and the servo adapters. That touches the
machine steps (the bandwidth a choice of alternate takes), which are not cut yet, and the two-camera question
H5, which a single camera sets aside for a first path. Nothing ran on cancho-os.

## 56. H5 and H8 settled by the session; the five disputed steps put to the builder *(designed 2026-12-05, at the owner's word; the rule fixed here, before the judge's tests are seen and before the run)*

Section 50's second choice, taken after section 55. **The session settles the two points Vet never accepted,
in place of more rounds of the stages**, and writes the five requests itself (`build2/issues`). Specify did not
write them; they will be shown to no stage before the build.

**H5, the bus choice: one camera.** The owner's bench now has one camera (section 55), so the two-camera choice
(step 07) is **deferred, not built**. Step 06 (`one_camera`) keeps revision 4's per-microframe test: a candidate
fits when its reserved bytes R are at most the bus's and its mean M at most R; the largest M wins; ties fall
to the smaller alternate, format, frame and then position. What run 12's request left open is now said: which
candidates are passed over (alternate 0, interval under 1, R under 1, M under 0), and that the function does no
scaling for an endpoint interval (the caller's numbers are per microframe). The test (iii) of revision 4 is
dropped: with M at most R and R at most the bus it adds nothing.

**H8, the picture: one state table, every picture ends once.** Revision 4's twelve rules (0, 1, 1a, 1b, 2, 3,
3a, 4, 5, 6, 7, 8), with a payload "not taken" and given again on the next call, are replaced by four states and
three parts of one call:
- the state is none, building, damaged or delivered; the transient "ended" is gone, so rule 4 (unreachable) and
  rule 5 (withdrawn) are gone;
- **part A**: a new FID ends the held picture: building is dropped (reason 7), damaged is dropped (reason 6),
  delivered is let go (it was answered when delivered);
- **part B**: then, by the state: delivered and the same FID is a repeat (-12); damaged drops the payload, and
  EOF ends the picture dropped (reason 6); none with ERR drops the payload (-11), else starts a picture;
- **part C**: building takes the payload: ERR damages it, no room damages it, EOF judges it (whole: delivered,
  answered by its byte count; size wrong: dropped, reason 5).

The new payload is always taken in the same call, so nothing is given twice. A dropped picture is not an
answer: the block counts dropped pictures (word 3) with the last reason (word 4). Every picture ends exactly
once, delivered or counted. Steps 12 (`append`), 13 (`whole`) and 14 (`decide`) are written for this block of
five words. Step 09 (`probe_read`) is run 12's with its parameter `len` renamed `size` and the pair rule said as
a pair.

**The set** is five steps, 06, 09, 12, 13, 14, seeded with section 54's built repository (the eight steps
already in their files). The judge is an agent of the session, briefed as in section 51.

**The rule.** The run passes when:
1. The set is `valid` by `forge feature check` before the first build, the requests unchanged after this commit.
2. All five steps end `accepted` with the held-out test passed, in one run. A wrong step fails the run; a step
   stuck or skipped is reported as so many of five.
3. The builder's ceiling is fixed when the owner gives the bound, before the run, and is not passed.
4. Every case of the judge's list where a request is unclear is written in the reading, with what the built
   code does there.

What a pass does not say: that the rules are right for a real camera's stream (nothing here ran on one), or
that the stages would have reached them. The requests were written by the session, which had read the vet's
four rounds of faults.

## 57. Section 56's run: four of five; the run fails *(run 2026-12-05; evidence `spike/feature/webcam/build2`; the reading is the session's)*

**The judge** (an agent of the session) wrote the five held-out tests (`build2/proofs/*.cho.txt`) from its own
oracle (`oracle.py`) and checked them against its own reference and its mutants (`mutate.py`): every named
wrong reading failed (103 of 103), and of 504 mechanical mutants two survived, both changing nothing that is
read. One gap it found in its own test 14 (a block of four words inside `s` taken as five) it closed before the
run. `forge feature check` said `valid: 5 steps` (run again by the session); the requests are byte-for-byte
section 56's.

**The owner's bound** was $0.50, and the builder's ceiling was set to it. The run spent **$0.037010**.

| step | build | attempts | held-out test | USD |
|---|---|---|---|---|
| 06 `one_camera` | accepted | 1 | pass (28 of 28) | 0.004049 |
| 09 `probe_read` | accepted | 3 | pass (17 of 17) | 0.017631 |
| 12 `append` | accepted | 1 | pass (18 of 18) | 0.004278 |
| 13 `whole` | accepted | 1 | pass (33 of 33) | 0.003524 |
| 14 `decide` | accepted | 1 | **fail (55 of 101)** | 0.007528 |

**By rule 2 the run fails**: four of five. Rules 1 and 3 held. Step 09's first two attempts were refused
`tests-failed` by the builder's own tests; the third passed.

**Step 14's fault: one rule left out.** Part A says a new FID on a delivered picture lets it go (word 0 = 0).
The built `decide` handles building and damaged in part A and not delivered, so after the first picture is
delivered every later payload is answered -12 (a repeat) whatever its FID: the camera's second picture never
starts. The request's first example shows the opposite ("FID 1 no EOF: -10, a new picture"). **The session
checked that this is the only fault**: with the one missing branch added (`run1/14.session-one-rule.diff`,
three lines, in a copy, not the run's output) the held-out test passes 101 of 101 (`run1/14.session-one-rule.out`).
That diff is the session's diagnosis; the run's result stays four of five.

**The judge's unclear points, and what the built code does there** (rule 4):
- **06**, a format or frame index under 1 is not passed over: the code does not pass it over (asserted; passes).
  Examples 3 and 4 leave numbers out: every value the oracle tried agrees.
- **09**, pairs of `list` after the first `nl` are not read; an asked interval over 2^32-1, or indices outside a
  byte, never match: the code does both (asserted; passes).
- **12**, word 0 is not judged by `append`, and no room sets word 0 to 2 whatever it was: the code does both.
- **13**, the order of its two refusals is not stated (the test takes either): the code answers -1 first (block
  outside `s`), then -2. A word 0 outside 0 to 3 is judged by size: so does the code.
- **14**, example bullet 4 read as one run disagrees with the rules (-15 is only right on a fresh block; on the
  same block the rules say -12). The code follows the rules, not the example. Part B adds nothing after part A
  has dropped or let go; word 1 outside 0 and 1 is not refused; words 3 and 4 may hold anything; word 2 is not
  reset by a drop: with the one missing rule added the code does all of these (the test asserts them and
  passes); without it, the tests that need a second picture fail before they reach them.
- Values whose arithmetic overflows 64 bits are not asserted anywhere (the compiler traps on overflow).

**What this says.** The builder followed every rule of the five requests but one, on the first attempt for four
of them, for under four cents. These five steps were the ones the Vet stage never accepted under revision 4's
rules; as the session's rules they built. The one fault is a dropped bullet in a list of four, which the
request's own example contradicts; whether the builder's own tests reached a second picture was not read. A second build
of step 14 alone, with its request unchanged, would say whether this was chance; that is not run here.

**What it does not say:** the same as section 56: nothing here ran on a real camera's stream. That work is now
tracked on the board side in alpibrusl/cancho-os#194 (#195 the design of isochronous IN and the cut between
Forge and the board, #196 to #199 the camera on the Pi 4 up to the first picture). Forge's next camera steps,
the pure pieces of isochronous transfers, are cut from #195's design.

## 58. Step 14 built again, alone *(designed 2026-12-05, at the owner's word; the rule fixed here, before the run)*

Section 57 left open whether step 14's missing rule was chance. **The set** is step 14 alone (`build3/cut.tsv`),
its request and its held-out test byte-for-byte section 56's, seeded with section 57's repository as it stood
after step 13 (commit "step 13", so `append` and `whole` are the ones that passed). `forge feature check`: `valid:
1 steps`.

**The rule.** The rebuild passes when step 14 ends `accepted` and its held-out test passes, 101 of 101, in one
run, under a builder's ceiling of $0.10 (inside the owner's $0.50 for section 56, of which $0.463 was left). One
run only; its result is reported whichever way it goes, and section 57's result stays four of five.

What either result says: one more draw of the same builder on the same request. A pass says the miss was not
certain; a fail on the same rule says the request's list invites it; a fail elsewhere says the builder is
unsteady on this step.

**The run** *(2026-12-05; evidence `spike/feature/webcam/build3/run1`; the reading is the session's)*: step 14
`accepted` on the first attempt and its held-out test passed **101 of 101**, for **$0.010322** (under the $0.10
ceiling). **By the rule above it passes.** The part A it missed in section 57 is there: a new FID on a delivered
picture lets it go. One thing outside the test: the request says "one function added", and the builder added
`decide` and a private helper `drop_held` (word 3 + 1, word 4 = the reason, word 0 = 0), used for every drop.
Nothing already in the file changed. Forge accepted it, the held-out test does not look at what else is in the
file, and the rule fixed above does not count functions, so this is reported, not counted against the run.

So section 57's miss was not certain: one draw of two left the rule out. With section 57's steps 06, 09, 12 and
13, every step of section 56's set has now passed its held-out test, across two runs, not in one (section 57's
result stays four of five). The camera's pure path, apart from step 07, is built: $0.069 + $0.037 + $0.010 =
$0.116 for thirteen steps.

## 59. The camera's next pieces, written by the stages alone *(designed 2026-12-06, at the owner's word, bound 1.00 USD; the rule fixed here, before the run)*

Sections 51 to 58 built thirteen steps from requests the session wrote or settled. This run asks the other half:
**can the stages write the requests themselves**, with the session only fixing the rule and reading the result.
The case (`spike/feature/webcam2`) is three pieces that need neither the board nor cancho-os issue 195's design
of isochronous transfers: **A** the control requests as setup words, **B** a transfer's results payload by payload
into the picture (through the built `header` and `decide`), **C** the picture checked (its markers, size and a
checksum). The brief (`webcam2/in/brief.md`) is the session's: it is the owner's sentence and what is out.

**What the stages are handed.** The flow and roles of the camera case (`design`, `cut`, `specify`, `vet`), two
changes only: Design is pointed at the built functions' requests (`in/built/`, sections 51 to 58) and their
modules, and Vet is shown the six built requests the pieces use instead of the two cameras' descriptors. The
checkout the stages read is cancho-os at dd25abf with the five built modules added to `src/` (as cancho-os issue
200 will) and `docs/keyboard.md` from the keyboard branch; it is read, never written.

**The run.** `stages.sh` started once from an empty run directory (`start.sh`), Forge the binary of sections 51
to 58, a bound of 6 returns. Design, Cut and Specify on the small model with tools (`agent-cancho.sh`, Specify
with the compiler), at most 0.30 USD a start. Vet one question to the larger model (`agent-ask.sh`) with
`--thinking adaptive --effort low` (section 50's third point: one real ask was made before this, and the answer
had text; 0.0003 USD) and `between_tools` for a second ask. Then the session's judge writes held-out tests from
the requests, and `run.sh` builds the set.

**The rule.** The run passes when all hold:
1. The session starts the loop once, relays nothing, and changes no file under the run directory after the
   start; no request is written or changed by the session or the judge.
2. Forge ends `finished` (Vet handed on) within the bound of returns.
3. The set Specify left is `valid` by `forge feature check` (bound 12,000).
4. The judge writes a held-out test for every step from the requests alone. A request the judge cannot write a
   test from, or that contradicts itself, is listed and counted against point 5.
5. Every step ends `accepted` with its held-out test passed, in one build run.
6. Spending as the programs count it: the stages at most 0.88 USD (`STAGE_TOTAL`), the builder at most 0.10 USD
   (its ceiling), so with the test ask at most 1.00 USD; no start made whose worst cost is over what is left.

Reported either way: how many returns and to whom; whether a first answer of Vet was again all thinking; what
the judge lists as unclear and what the built code does there; how many steps the stages cut.

What a pass does not say: that the pieces are right for a real camera's stream, or that Forge can write the
harder requests (the isochronous ones, from a specification).

## 60. Section 59's run: the stages wrote the requests, and eight of eight built *(run 2026-12-06; evidence `spike/feature/webcam2/run1`; the reading is the session's)*

**The run passes every point of section 59's rule.**

| point | holds | what was seen |
|---|---|---|
| 1 one start, nothing relayed or changed; no request written by the session or the judge | yes | one start of `stages.sh`; the eight requests the builder got are byte-for-byte Specify's last (`diff` and a hash list) |
| 2 `finished` within 6 returns | yes | 12 starts, 2 returns, both from Vet to Design |
| 3 the set `valid` | yes | `valid: 8 steps` (with the judge's tests in place) |
| 4 a held-out test for every step from the requests alone | yes | the judge lists none it could not test, and no example against its rules |
| 5 every step `accepted` and its held-out test passed, in one build | yes | 8 of 8; steps 04 and 05 at the second attempt |
| 6 at most 1.00 USD | yes | stages 0.532, builder 0.057, test ask 0.0003: **0.590** |

**What the stages did.** Design wrote ten host items (H1 to H10), four machine items and three decisions; Cut made
eight steps in three new modules: `uvc_ctl` (A: `answer_meaning`, `buffer_rule`, `setup`), `uvc_pay` (B:
`interval_kind`, `drop_interval`, `take`, which calls the built `header` and `decide`) and `uvc_check` (C:
`markers`, `size_ok`, `crc32` for CRC-32 as IEEE 802.3, and `judge`). Every request is under 3.8 KB.

**What Vet found** (`stages/asks/`), all of kind 5, faults of the design: round 1, a request kind numbered and not
defined (0 to 5 for five kinds); no answer table for `judge` against `whole`'s 5 and 6; a scratch slice the design
used and never gave; an error interval that both dropped and did not drop a picture. Round 2: Design's answer to
round 1 misread the built `whole` (it said `whole` answers 0 for a whole picture; it answers 1), so `judge`'s only
path to a checksum was dead; and `judge` did not require a delivered picture. Both answers were `changed: yes`;
Cut and Specify ran again with `because` lines; Specify made again step 08 only and said so. Round 3 handed on.
Every Vet answer had text (`--effort low`): 0.113, 0.126, 0.150 USD; none was all thinking.

**What the judge listed** (`build/judge-list.md`), and what the built code does:
- step 02 contradicts itself on a negative interface ("not refused by this rule", then "refused as -2"); the test
  takes either order with rules 3 and 4. The built `setup` refuses `out` under 8 bytes (-5) first, then kind (-1),
  then interface outside 0 to 255 (-2), then length (-3), then alternate (-4).
- step 01, negative `want`: read literally (rule 1 first); the built code passes that assertion.
- step 05, `m` on a refusal from `decide`: not judged (`header` writes it first); `s` and `pic` are.
- the seven mechanical mutants that survived change no answer (the judge's reasons, checked against the code by
  the judge only).
- Specify left a scratch stub (`stub/src/probe_local.cho`) that no step uses.

**What this says.** For a feature of this size, with the built functions to stand on, the stages wrote buildable,
testable requests without the session: two returns, and both were faults a careful reader would raise. The fix
of section 50 held: every first answer of Vet had text. Against sections 51 to 58, where the session wrote or
settled the requests, the stages' requests built as well (8 of 8, two at the second attempt) for a stage cost of
about half a dollar.

**What it does not say:** that A, B and C are right for the real camera (nothing ran on it; M0 to M3 are the
board's), that the stages can write the isochronous requests from a specification (cancho-os issue 195 first),
or that the judge's reading of the open points is the owner's. The judge is still the session's agent, not a
stage.

## 61. The isochronous pieces, written by the stages from an accepted design *(designed 2026-12-06, at the owner's word, bound 1.00 USD; the rule fixed here, before the run)*

Section 60 said what a pass there did not show: that the stages can write the harder requests, the isochronous ones.
cancho-os issue 195's design is now written and accepted (cancho-os PR 207, `docs/usb-isoch.md` at 642b416, the
owner's "yes" to its four decisions). Its section 9 has six host items, H1 to H6: an isochronous endpoint's context
words, the Isoch TRB, the ring's geometry, a transfer event read as intervals, the Stop Endpoint TRB and an input
context's flags. Unlike section 59's case, the design is not the stages' to make: Design restates it.

**What the stages are handed** (`spike/feature/webcam3`): the flow and roles of section 59, three changes only.
Design reads `in/usb-isoch.md` (the accepted design, copied) and restates H1 to H6 rule for rule, adding none. Vet is
shown that file and told that where the stages' design differs from it, the stages' design is at fault. The brief
(`in/brief.md`, the session's) puts the six items in ONE new module `xhci_iso`, edition 12, importing nothing of the
checkout: the pinned compiler knows no edition after 12 and the checkout's `xhci_*` modules are edition 14 (the
session saw it refuse them). The checkout is cancho-os at 642b416; it is read, never written.

**The run.** As section 59: `stages.sh` started once from an empty run directory, Forge the binary of sections 51 to
60, a bound of 6 returns, the same agents, prices and per-start bound, Vet with effort low. Then the session's judge
(an agent of the session, as before) writes held-out tests from the requests alone with a second implementation of
its own (Python, a test oracle), and `run.sh` builds the set on a seed with an empty `src/`.

**The rule.** The run passes when all hold:
1. The session starts the loop once, relays nothing, and changes no file under the run directory after the start;
   no request is written or changed by the session or the judge.
2. Forge ends `finished` within the bound of returns.
3. The set Specify left is `valid` by `forge feature check` (bound 12,000).
4. The judge writes a held-out test for every step from the requests alone. A request it cannot write a test from,
   or that contradicts itself, is listed and counted against point 5.
5. Every step ends `accepted` with its held-out test passed, in one build run.
6. **New:** the built functions answer the worked values of `docs/usb-isoch.md` (sections 4 and 5: alternate 3's
   and 6's context words, the two Isoch TRB control words). The judge checks them in its tests only where its own
   implementation gives the same numbers; a worked value that its implementation and the design disagree on is
   reported, and counts against the design, not the run.
7. Spending as the programs count it: the stages at most 0.88 USD, the builder at most 0.10 USD, so with the test
   ask at most 1.00 USD; no start made whose worst cost is over what is left.

Reported either way: how many returns and to whom; whether Design added or changed a rule of the accepted design;
what the judge lists as unclear; how many steps the stages cut.

What a pass does not say: that the pieces are right on the VL805 (nothing ran on it: M1 to M8 are the board's), or
that the stages could have made the design themselves.

## 62. Section 61's run: the isochronous pieces, six of six *(run 2026-12-06; evidence `spike/feature/webcam3/run1`; the reading is the session's)*

**The run passes points 1 to 4, 6 and 7 of section 61's rule. Point 5 holds on the second build run, not the
first:** the first was refused before anything was paid, by a fault of the session's set-up, said below.

| point | holds | what was seen |
|---|---|---|
| 1 one start, nothing relayed or changed; no request written by the session or the judge | yes | one start of `stages.sh`; no file of the run directory newer than its end; the six requests the builder got are byte-for-byte Specify's last (`cmp`) |
| 2 `finished` within 6 returns | yes | 7 starts, 1 return (Vet to Specify) |
| 3 the set `valid` | yes | `valid: 6 steps` (with the judge's tests in place) |
| 4 a held-out test for every step from the requests alone | yes | the judge lists no request it could not test and no example against its own rules; three points left untested (below) |
| 5 every step `accepted`, its held-out test passed, in one build run | **on the second run** | 6 of 6, step 01 at the third attempt, the rest at the first; all six tests pass again on the final module |
| 6 the design's worked values | yes | all four (alternate 3's five context words, alternate 6's two, two Isoch TRB control words) given by the judge's oracle from the requests' rules, asserted, and passed by the built code |
| 7 at most 1.00 USD | yes | stages 0.354, builder 0.018: **0.371** |

**The first build run** (`build/results-refused.tsv`, `build/refused-01.log`): every step `refused`, 0 USD, because
the build tool refuses a repository whose `src/` and `tests/` hold no `.cho` file (`bundle-too-large ... src/ and
tests/ hold no .cho file`). Section 61 named "a seed with an empty `src/`"; that seed cannot be built on. The
second run's seed holds one module built in section 60 (`uvc_ctl`, imports nothing, unrelated); nothing else changed.
The rule is not bent by calling the second run the one: the first built nothing and read no request. It is said so
that the count of build runs is two.

**What the stages did.** Design restated H1 to H6 and listed six questions where the accepted design is silent,
each with the reading it took; it changed no rule. Cut made six steps in `xhci_iso`: 01 the ring's geometry
(`slot_size`, `tds_in_ring`, `td_buffer`), 02 the Isoch TRB (`isoch_trb`), 03 the endpoint's context
(`iso_endpoint`), 04 Stop Endpoint and the input flags (`stop_endpoint`, `input_flags`), 05 an event's kind
(`event_kind`), 06 the event as intervals (`event_intervals`, which uses 05): H4 split in two, which the design did not
do. Every request is under 4.0 KB. The built module is 241 lines.

**What Vet found** (`stages/asks/vet.2-to-specify.md`), kind 1 and 4 only, no fault of the design: two refusals
Specify made up and placed before the design's own (a short `o` in `input_flags` answered −3 before `dci`'s −1; a
`slot` of 0 in `tds_in_ring` given −3 outside the numbered rules), and a call of a `&w` parameter with a `&!w`
value that the stub never compiled. Specify put the −3 last, numbered the other, and compiled the call in a test of
its own (`stub/tests/callcheck.cho`, left in the run directory). **Vet's first start was refused**: its answer did not
end with `END` (0.097 USD for nothing); the second start asked the same.

**Faults of the accepted design that the run showed** (cancho-os `docs/usb-isoch.md`; corrected there in place):
H3 gives no answer for a slot under 1; H6 gives none for an `o` shorter than 2; H4 does not say whether an unknown
code is refused before or after a TD is checked. The built code took Design's readings (a −3 for each of the first
two, checked last in H6; the code classified first in H4).

**The judge's untested points** (`build/judge-list.md`): `>>` on a negative `ring` (arithmetic or logical: every
ring tested is 0 or more); the endpoint worked values given without `attributes` and `address` (0x05 and 0x81
taken); Max ESIT Payload Hi, `(x >> 16) & 255`, is 0 for every accepted input, so a wrong build of that term
cannot be seen. Mutants: 756 of 774 killed; the 18 alive are each the reference under another spelling.

**What it does not say:** that the pieces are right on the VL805 (M1 to M8 are the board's, cancho-os issue 198),
or that the stages could have made the design: here they restated one.

## 63. A correction from an issue: two stages, Specify and Vet *(designed 2026-12-07, at the owner's word, bound 0.50 USD; the rule fixed here, before the run)*

Every case before this one made new functions. This one corrects a built one. cancho-os issue 221: `uvc_check.markers`
(section 60's piece C, in cancho-os since its issue 200) asks for FF D9 as a picture's last two bytes, and the robot's camera
pads most of its pictures with zeros after FF D9, so most whole pictures are refused. The issue states the rule, the
answers that stay, and four tests. Nothing is left to design or to cut, so the flow is two stages (`spike/feature/markers`):
**Specify** (the small model with tools and the compiler, as in section 59) and **Vet** (one question to the larger model).
The cut is given (`in/cut.tsv`, one step in `uvc_check`) and Specify is the first stage, so it has no one to ask: where the
issue is silent it chooses and says so. Vet may ask Specify only; a fault of the issue itself it reports.

**What the stages are handed.** `in/issue.md` (the issue's text, the only statement of the rules), the cut, two requests of
section 59 as the pattern, and the checkout: cancho-os at 13a2c9b (`src/uvc_check.cho`, `src/uvc_frame.cho`,
`tests/uvc_check_test.cho`), read, never written.

**The run.** `stages.sh` started once from an empty run directory (`start.sh`), the Forge binary of sections 59 to 62, a
bound of 2 returns. Specify as section 61 (`agent-cancho.sh`, the same model and prices) at most 0.15 USD a start; Vet as
section 61 (`agent-ask.sh`, effort low) with at most 12,000 tokens an answer; `STAGE_TOTAL` 0.42. Then the session's judge
(an agent of the session, as before) writes a held-out test from the request alone, with a second implementation of its own
(Python, a test oracle). `run.sh` builds it with `KIND=bug` (new here: the build tool is told the change is a bug, so the
test it adds must fail on the code before the change) on a seed of the three checkout files, ceiling 0.07 USD.

**The rule.** The run passes when all hold:
1. The session starts the loop once, relays nothing, and changes no file under the run directory after the start; the
   request is written or changed by neither the session nor the judge.
2. Forge ends `finished` (Vet handed on) within 2 returns.
3. The set is `valid` by `forge feature check` (bound 12,000).
4. The judge writes a held-out test from the request alone; a request it cannot write one from, or that contradicts
   itself, counts against point 5.
5. The step ends `accepted` in one build run, its held-out test passes, and every test of the module that the request does
   not name as wrong still passes.
6. The built function answers the issue's four tests as the issue says (the session checks this after the build, from the
   issue, apart from the judge).
7. Spending as the programs count it: the stages at most 0.42 USD, the builder at most 0.07, so at most 0.50 USD; no start
   made whose worst cost is over what is left.

Reported either way: the returns and to whom; the readings Specify chose; anything Vet reports as a fault of the issue.

What a pass does not say: that the kernel's pictures pass on the board. That needs the module in cancho-os and a run there.

## 64. Section 63's run: the correction, built at the first attempt *(run 2026-12-07; evidence `spike/feature/markers/run1`; the reading is the session's)*

**The run passes all seven points of section 63's rule.**

| point | holds | what was seen |
|---|---|---|
| 1 one start, nothing relayed or changed; the request written by neither the session nor the judge | yes | one start of `stages.sh`; the request the builder got is Specify's (`cmp`) |
| 2 `finished` within 2 returns | yes | 2 starts, 0 returns: Vet handed on at once |
| 3 the set `valid` | yes | `valid: 1 steps` (with the judge's test in place) |
| 4 a held-out test from the request alone | yes | 416 asserts in 9 functions (202 chosen, 200 from a fixed seed); passes on the judge's own implementation, fails on the old rule (6 of 9 functions) and on one that takes the first FF D9 (4 of 9) |
| 5 `accepted` in one build run, the held-out test passed, the module's tests still pass | yes | `--kind bug`, accepted at the first attempt; the builder added `test_markers_zero_padding`, which fails on the old code as the kind demands; the module's 6 tests and the held-out test pass |
| 6 the issue's four tests | yes | written by the session from the issue (`build/issuecheck/`): pass on the built module, fail on the old one |
| 7 at most 0.50 USD | yes | Specify 0.017, Vet 0.043, builder 0.002: **0.062** |

**What the stages did.** Specify read the issue, the module and its tests, and wrote one request of 4.4 KB. It states the
order of checks, searches for the last FF D9 from `n - 2` down to index 2 (so the start marker's FF never counts), and
gives six worked answers, among them the issue's four. It also checks each present test against the new rule: none is made
wrong. Two readings are said as chosen: only the last FF D9 counts, and padding cannot hold an FF D9. Its role told it to leave
no "## The test" part; it left a two-line one, saying what the judge may test. Vet worked each rule from the issue, found
nothing of kinds 1 to 5, and noted that the module's head comment ("ends with FF D9") is stale after the change. The built code
leaves that comment as it was: the request did not name it.

**The judge's notes** (`build/judge-list.md`). Three of them:
- The search starting at index 2 cannot be tested on its own: after `pic[1]` is judged D8, no FF D9 can begin at 0 or 1.
- An FF D9 inside the padding becomes the last one: `FF D8 FF D9 00 FF D9 00 00` passes. That follows from the rule as written.
- Slices of length 0 are not tested.

**What it does not say:** that more of the kernel's pictures are counted whole on the board. That needs the module in
cancho-os and a run there.

## 65. The judge as a stage *(designed 2026-12-07, slice A of `docs/always-on.md`, at the owner's word; the rule fixed here, before the run)*

Every held-out test so far was written by an agent of the session (sections 51 to 64). It is the proof everything else rests on,
and while it is the session's, nothing Forge does is Forge's own. This section makes it a stage, and measures it against the
session's judge on the steps where both can be compared.

**The stage.** `judge`, a flow line after `vet` that needs `specify` (`judge	specify`): it reads Specify's output and may ask
Specify, and nothing else. It is the agent with tools (`agent-cancho.sh`), like Specify, and is shown:

- the requests (`spec/<step>.md`) and the cut (`set/cut.tsv`);
- the stubs (`stub/src/*.cho`), for the signatures only;
- in the checkout, one test file the role names, for the language's syntax only.

It is never shown the design, the issue, Vet's report or any built code. It may start two programs (`run_run`): the compiler,
and `python3` (a wrapper beside the compiler's in the operator's programs directory: `python3 -I`, `PATH` only, the same
`TMPDIR`). As section 40 said of the compiler, `run` does not sandbox: the operator who names that directory gives the stage that much.
Python is a test oracle here, as `CLAUDE.md` allows; nothing Forge decides is written in it.

For the steps of the cut, it leaves:

| file | what |
|---|---|
| `judge/oracle.py` | its own implementation of every request's rules, and the generator of the tests |
| `judge/ref/src/<module>.cho` | its own cancho implementation of the requests: the program each test is first run against |
| `set/proofs/<module>_proof<step>_test.cho` | the held-out test of each step, generated by `oracle.py`: every worked answer of the request, the edges of every rule, the order of the refusals, and inputs from a fixed seed |
| `out/judge.<run>.md` | by step: what was unclear, the reading taken, what could not be tested, and the compiler's last answer on each test run against `judge/ref` |

Every test must pass on `judge/ref` before the stage hands on. A request it cannot write a test from, or that contradicts
itself, is a question for Specify (its `ask` path), as any other stage's would be. `forge feature check` then judges the set,
as now. Forge's code does not change: a stage is a flow line and a role (section 26).

**The measurement.** The judge stage is run alone (flow `judge	-`, nothing to ask) on the fifteen steps where the session's
judge, the accepted code and a mutant tool all exist, each set in its own run directory seeded with the requests exactly as
they were built:

- section 60's eight (`webcam2`: `uvc_ctl`, `uvc_pay`, `uvc_check`);
- section 62's six (`webcam3`: `xhci_iso`);
- section 64's one (`markers`: `uvc_check`).

Two models, in this order, each in its own runs: `claude-haiku-5-5`, then Mistral's flagship (Mistral Large 4, through the
agent's `openai` kind at Mistral's own host; its exact model name from the provider's list, and one real ask made before the run).
*Changed before any run, at the owner's word: "just haiku", and Mistral in place of `claude-sonnet-5-5`.*

The proofs are measured by **mutants of the accepted code**: the mechanical kinds of the sets' `mutate.py` (each comparison
and logic operator, each literal plus and minus one, each assignment deleted), applied to the built modules that passed the
session's judge. Every mutant is run against both the session's proofs and the stage's, so mutants that change no answer count
the same for both.

**The rule.** A model's judge passes when all hold:
1. Every one of the fifteen steps has a proof, and each set is `valid` by `forge feature check` (bound 12,000).
2. Every proof passes on the accepted code. A failure counts against the judge unless the session shows, from the
   request's words alone, that the accepted code is wrong; then it is a finding against the code, and is reported.
3. Of the mutants the session's proofs kill, the stage's proofs kill at least 95%, in each of the three sets.
4. Spending as the programs count it, for both models together: at most 2.10 USD (Haiku's runs at most 0.60, 0.25 a
   start; Mistral's at most 1.50, 0.50 a start, at the prices its own pricing page gives on the day of the run). No start is made whose worst cost is over what is left.

Reported either way: mutants the stage's proofs kill and the session's do not; questions asked; what each judge listed as
unclear; the cost a step.

If one model passes, it becomes the judge of the flow (correction and feature) in `docs/always-on.md`. If neither does, the
next run changes the role, not the rule.

What a pass does not say: that a judge stage is strong on a request of a kind these fifteen are not (code with state over time,
code that reaches hardware), or on a product other than the camera's.

## 66. Section 65's runs: neither model passes *(run 2026-12-07; evidence `spike/feature/judge/run1`; the reading is the session's)*

**Neither judge passes section 65's rule.** The rule stands; the next run changes the role (as section 65 says).

| point | Haiku (`claude-haiku-5-5`) | Mistral Large 4 (`mistral-large-4`) |
|---|---|---|
| 1 a proof for every step, each set `valid` | **no**: 8 of 8 in `webcam2`, 1 of 1 in `markers`, **0 of 6 in `webcam3`** | **no**: 1 of 15 (`markers`); no start handed on |
| 2 every proof passes on the accepted code | yes (all 9 written) | yes (the one written) |
| 3 at least 95% of the session's kills, each set | **no**: `markers` 64 of 64 (100%), `webcam2` 447 of 501 (**89.2%**), `webcam3` none | **no**: `markers` 64 of 64 (100%); the others none |
| 4 spending | yes: 0.228 USD of 0.60 | **no**: 1.615 USD of 1.50 |

**Haiku.** On `webcam2` it wrote the oracle, its own reference of all four modules, and eight tests (1,158 asserts), every one
run against its reference. Two tests are thin, 8 asserts each: step 05 (`uvc_pay.take`) and step 08 (`uvc_check.judge`). The
54 mutants the session's tests kill and Haiku's do not are in those two functions and in `setup` (33 in `judge`, 15 in `take`,
6 in `setup`). On `markers` it matched the session's judge. On `webcam3` it stopped after 7 answers, 0.018 USD: an oracle of 396
lines and no test. **Its `write` file says so** ("INCOMPLETE, not handed on"). Forge took the file's presence as a hand-on, as
section 26's rule 4 does: whether a stage's work is complete is now the stage's word alone. A finding for Forge, not for the
model: a judge's hand-on should be checked by Forge (every step of the cut has a proof, `feature check` says `valid`) before it
counts.

**Mistral Large 4.** The one real ask before the run passed (a file written through the tools, 0.0045 USD). In the runs, every
start ended on its budget, once with its answer cut off. No start handed on, so Forge stopped each set as `stage-silent`
after two starts. It wrote one test, for `markers` (120 asserts), which matched the session's judge. Through the agent's `openai`
kind no input is read from a cache (the usage's cache columns are 0 on every answer), so every answer pays for the whole
conversation again: about 0.03 USD an answer by the end of a set, against Haiku's about 0.002. It spent 0.115 USD over the bound,
because a start's bound is checked between answers and one answer passed it. That is a fault of the measuring scripts' bound, not
the model's, and is counted against point 4 all the same.

**What the next run changes (the role, and the way a set is cut):**
- One start a step, not a set. Haiku did one or eight steps well and stopped on six harder ones.
- A step's test is not done below a count of asserts the role states, scaled by the functions it adds. Both thin tests were 8.
- Forge checks a judge's hand-on, as said above. That is a change to Forge, and is designed before it is built.
- Mistral again only with input read from a cache, or with a bound on each answer that the script checks before the answer.

Spent on section 65's runs: **1.85 USD** (Haiku 0.228, Mistral 1.615, the ask before 0.0045).

## 67. The judge on Haiku again, one start a step *(designed 2026-12-07, at the owner's word "rerun with haiku"; the rule fixed here, before the run)*

Section 66's changes, all but Forge's own check of a hand-on (that is designed before it is built, and is not part of this run):

- **One start a step.** A run directory a step, each with every request of its set (so the earlier functions a step uses are
  described) and `in/step.txt` naming the one step whose test this start writes. Fifteen starts.
- **A floor.** The role says a step's test holds at least 40 asserts for each function the step's request names on an `fn` line,
  and the measuring script counts them.
- **The hand-on, checked by the operator's script.** A step counts as done only when its test file is there and meets the floor.
  The model's report alone counts for nothing. A step that is not done is not started again.

The role (`spike/feature/judge/roles/judge.md`) gains one paragraph for the step and the floor; the rest is section 65's. Haiku
as in section 65 (`agent-cancho.sh`, the same prices), at most 0.04 USD a start, so at most 0.60 USD for the fifteen.

**The rule** is section 65's points 1 to 4 for Haiku, with the steps' tests of a set put together before they are measured, plus:
5. every test meets the floor.

What it does not say: anything about a judge that writes a set in one start, which section 66 already showed.

## 68. Section 67's run: Haiku a step does not pass *(run 2026-12-07; evidence `spike/feature/judge/run2`; the reading is the session's)*

Fifteen starts, one a step, all done by the operator's check (the test file there, the floor met): 3,960 asserts in all.
Spent 0.3815 USD of the 0.60 bound; three starts went 0.0004 to 0.0010 USD past their 0.04 (the bound is read between
answers, as section 66 found for Mistral).

| set | steps | tests | not compiling on the accepted code | mutants the session's tests kill | of those, the stage's kill |
|---|---|---|---|---|---|
| markers | 1 | 1 | 0 | 64 | 63 (98.4%) |
| webcam2 | 8 | 8 | 5 | 501 | 146 (29.1%) |
| webcam3 | 6 | 6 | 2 | 677 | 432 (63.8%) |

Against the rule:
1. ≥95% of the session's kills on every set: **fail** (webcam2, webcam3).
2. a test for every step: pass.
3. every test passes on the accepted code: **fail**. Seven of fifteen do not compile against it (`invalid` in
   `baseline.tsv`): calls with the wrong reference mode, for instance `uvc_check.markers(p, 6)` and `uvc_pay.take(s, ...)`
   given a slice of another mode than the function takes. A test that does not compile kills nothing, which is most of the
   gap in point 1. *(Corrected in place of the session's first report to the owner, which said these tests "fail" on the
   accepted code: they do not compile.)*
4. inside the bound: pass, 0.3815 USD.
5. the floor: pass, every test.

**Neither the floor nor the model's report is the hand-on.** The operator's check counted asserts and never compiled the test;
seven tests met a floor of 40 asserts a function and checked nothing. What would have caught it is cheap and needs no model:
compile each test against the accepted code (or, for a judge that runs before the code, against the request's signatures) and
send it back to the stage when it does not, which is a return of section 26. Slice A stays open. The next run, if the owner
asks for one, has that check in Forge and a rule fixed before it; the judge in the session (sections 46 to 64) remains the
judge of record.
