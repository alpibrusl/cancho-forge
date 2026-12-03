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
