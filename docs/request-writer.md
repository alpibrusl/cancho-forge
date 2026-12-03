# The request writer: from an issue to a request the builder can do

> **Status: design (2026-11-30). R-6 to R-12 all FAIL the rule (done: 1, 1 to 2, 0, 4, 4 to 5, 5 to 7, 5 of 9); the request writer is not built. R-12 (section 27) was the last run section 6 allows for this design: 5 done, none wrong, two requests refused as too large and two builds stuck on a test environment the request never described. Section 28 says what changes next; section 29 is that change, built, and R-13's rule, fixed before the run.** Tags: **[m]** measured (a file or a run, named), **[r]** read
> (a document or the code, named), **[d]** designed. A claim found false is corrected here, in place, with the commit that corrected it.
> Part of epic #135, before the code. Issue #137 (a spec writer: acceptance tests from a request) is the slice after this one (section 8).

## 1. The problem

The company's builder (cancho-code's `cancho-build`, Haiku) does what a request says when the request is exact, and fails or does the
wrong thing when it is not. Gateway issue 57 took three changes **[m]** (the pilot's `company/company.journal`, 2026-11-29 and 30):

| change | the request said | outcome |
|---|---|---|
| chg-0003 | add a new file `src/listen.cho` | abandoned: the builder may not create a source file |
| chg-0004 | make the first line `edition 9;` | abandoned: the builder drops an `edition` line in a section |
| chg-0005 | `set edition 9` (cancho-code PR 134), three exact edits, one named test | built on the first attempt, audit 4/4, verified by hand; merged as alpibrusl/cancho-gateway#73 |

Every request the pilot has built was written by a person who knew the builder's rules and had read the code (`requests/` in the pilot,
twelve files) **[r]**. Intake (`forge company intake`) files an issue's text as it is. So today the company is autonomous from the request
on, and the request is the part a person still writes.

## 2. What is proposed

A **request writer**: a model step that reads one issue and either writes a request in the shape the builder succeeds with, or declines
with a named reason. It runs at intake, before admission, so a person admits a request they can read, not an issue.

It is given, and nothing else:

1. **The issue**: title and body, as intake reads them, framed as data (the frame `change.txt` already uses).
2. **The builder's rules**, a fixed sheet kept in Forge (section 4), the same for every issue.
3. **The repository's shape**: the list of tracked paths, and the files the issue names, whole, up to a bound (60,000 bytes); files it
   does not name are not shown.

It answers one of:

* `REQUEST`: a title of at most 80 bytes, the kind (`bug`, `feature`, `refactor`), and the request text in the shape of section 3.
* `DECLINE <reason>`, the reason one of: `needs-new-file`, `outside-paths`, `needs-compiler-change` (a gap in cancho, named), `too-large`
  (more than one slice and no first slice can be named), `unclear` (the issue does not say what done is). A decline files nothing and is
  shown to a person.

## 3. The shape of a request *(from the requests that built)*

Read from the pilot's requests that led to an accepted build **[r]** (`requests/gw57d.txt`, `gw-path-truncated.txt`, `tools-line-eq-2.txt`):

1. One line: what changes, and which issue (and which slice of it).
2. Today: where the code is, quoted, and why it is wrong.
3. Facts the builder cannot find alone (a compiler feature and its edition, a helper that exists).
4. **Exactly what to change**: the files, and in each the edits, quoted before and after where they are short.
5. **What must not change**, named.
6. **The test to add**: its path, the file it imitates, what it starts and what it checks.
7. Out of scope: the rest of the issue, as later changes.

## 4. The builder's rules sheet *(designed; each line from a refusal measured in the pilot)*

* A change may edit existing files under the repository's allowed paths (`src/**`, `tests/**` for the gateway) and may **add files only
  under `tests/`**; a new source file is refused (chg-0003).
* A file's edition changes only by the line `set edition N` in its section; an `edition N;` line in a section is dropped (chg-0004,
  cancho-code PR 134).
* At edition 9, `split(world)` answers `exec` and `tty` as well; a program that does not use them releases them.
* A `bug` or `feature` must add a test that fails on the base; a `refactor` must keep every test. Script tests run in a sandbox that allows
  the loopback only (the pilot's `script-test.sh`).
* One change is one slice: the request names what is left for later.

The sheet is data in Forge, versioned, and a refusal the builder gives for a rule on it is counted as the writer's fault in section 6.

## 5. What a person still does

Reads the request and admits it (as now: a `feature` waits for `admit:`), or edits it. A decline is a question for a person, not a failure.
The issue is never closed by the company (`Refs`, not `Closes`: `pr-publish.md` section 10).

## 6. R-6: the measurement before any code *(designed; the rule fixed here, before the run)*

**The set.** The pilot's issues whose hand-written request led to an accepted build **[m]** (the pilot's two journals, read 2026-11-30):
cancho-gateway 57, 66, 67, 68, 71 and cancho-tools 67, 68, 69, 70: **nine issues**, so two thirds is six. (cancho-tools 70 built only
after its request was narrowed by hand, chg-0008; it stays in the set.) For each: the issue as GitHub has it **now**, with the hand request's merged result removed
from the repository view (the writer sees the base the hand request was built against).

**The run.** For each issue: the writer once (`claude-haiku-5-5`, the pilot's model), then, for a `REQUEST`, one build with the pilot's
`cancho-build` and audit on the same base. No person edits the written request.

**Judged without a model:**

| outcome | counts as |
|---|---|
| the build is accepted (audit full score) and the hand check of that issue passes (for 57: the admin port answers on 127.0.0.1 and is refused on the LAN address; for the others: the hand request's own test passes on the written request's code) | **done** |
| accepted, but the hand check fails | **wrong** (the issue 57 failure mode: passes, does not do it) |
| the builder refuses for a rule on the sheet (section 4) | **writer's fault** |
| refused for another reason, or the build fails | **not built** |
| `DECLINE` | **declined**, with the reason, judged by a person against the issue |
| accepted, and the hand test does not compile only because it calls a name the hand change added and the written one named otherwise | **not comparable**: a person judges it from the two diffs, and says which way it counts |

**The hand check**, mechanically: the base, plus the written patch, plus the hand change's own test files copied over it (the files under `tests/` its patch added or changed); then `cancho build`, `cancho test` and the hand change's script tests, as the audit runs them. For issue 57, also the LAN probe of the first PR's verification (the admin port refused on the machine's LAN address, the plain port answering).

**The rule:** the request writer is worth building if **issue 57 is done**, **at least six of the nine are done**, **no request is
wrong**, and **no refusal is the writer's fault**. Otherwise this document records the numbers and the design is changed or withdrawn. One
run; a second only if the first is at five or six done. Spend ceiling: 4 US dollars (one writer call is cents; a build
measured 0.08 to 0.40, `review-retry.md` section 8).

Recorded with the result: each written request beside the hand one, the tokens and cost of each call, and for a decline, its reason.

## 7. Limits of what R-6 can show

* The set is small (the pilot's history) and every issue in it was one a person had already judged buildable. R-6 says whether the writer
  can match a person on issues a person found doable, not how it does on the issues a person would decline. Declines are judged by a
  person and reported, not scored.
* "Done" is the hand check and the audit, not every way the change could be wrong; a person still reads the pull request.

## 8. After R-6

* If it passes: a `repo.request` step at intake (the writer's answer journaled, the request filed as a change with `url=`, never admitted by
  the step), and the rules sheet as a file the operator can extend. Then #137, the spec writer: acceptance tests written from the request
  by a step that never sees the patch.
* If it fails: the numbers say whether the writer misread the issue (wrong), the rules (writer's fault) or the code (not built), and the
  next design starts from the largest of the three.

## 9. R-6, measured *(2026-11-30; `spike/r6/run1/`)*

One run, as section 6 says: the writer (`spike/r6/ask`, `claude-haiku-5-5`) once per issue, then one build by a scratch copy of the pilot's
company (its builder from cancho-code main d42b53a, its audits, its model), then the hand check. **Spent: 0.18 US dollars** (the nine writer
calls 0.05; the two builds that called the model 0.13).

| issue | writer | build | outcome |
|---|---|---|---|
| gateway 57 | `DECLINE needs-compiler-change` | - | declined: it was not shown that `tcp_listen_on` exists at edition 9 |
| gateway 66 | `REQUEST` bug | `bundle-too-large` | not built |
| gateway 67 | `REQUEST` bug | `bundle-too-large` | not built |
| gateway 68 | `REQUEST` bug | stuck after its attempts | not built |
| gateway 71 | `DECLINE unclear` | - | declined: the file to change (`src/proxy.cho`) was not shown, over the bound |
| tools 67 | `DECLINE unclear` | - | declined: the file to change (`tools/list/list.cho`) was not shown, over the bound |
| tools 68 | `REQUEST` bug | accepted, 4/4 | **done**: the hand test (`test_peek_count_lines.py`) passes on its code |
| tools 69 | `REQUEST` bug | `bundle-too-large` | not built |
| tools 70 | cut at `max_tokens` (8,192) | - | not built (malformed) |

**Against the rule** (issue 57 done, at least six of nine done, none wrong, no refusal for a rule on the sheet): **fails**. 1 done, 0 wrong,
0 refused for a rule on the sheet, 3 declined, 5 not built. It is not within reach of a second run (section 6: a second run only at five or
six done).

**Why, read from the evidence** (each reply, request and build log is in `spike/r6/run1/<issue>/`):

* **The harness hid the code** in two of the three declines. Section 2's "the files the issue names, up to 60,000 bytes" was filled in path
  order, so documentation and generated files named by a word came first and the one source file to change was cut. The writer's declines
  were correct for what it was shown: it refused to invent code, as its instruction says.
* **The writer did not know the compiler** (issue 57). A person knew that edition 9 has `tcp_listen_on`; nothing the writer was given says
  so, and it declined rather than guess. That is the right answer to the input and the wrong input.
* **The written requests were too wide for the builder** (three of four `REQUEST`s that reached it). They were 2,600 to 4,000 bytes against
  about 1,250 for the hand requests of the same issues, quoted more code, and named more functions; the builder selects what it shows its
  model by what the request names, and the selection was over `--max-bundle`. The sheet did not say so: it is a rule of the builder that
  section 4 missed, so it is counted "not built", not "writer's fault", as section 6 defined.
* **The bound on the answer** (8,192 tokens) was too small for one issue.

## 10. What changes before a second measurement *(designed)*

1. **What the writer is shown**: the source and test files first (under the repository's allowed paths), each named file whole if it fits,
   and the declarations (`cancho print`'s signatures) of the rest; documentation and generated files last. The file the issue names by path
   is never the one cut.
2. **The compiler's facts**: the pinned compiler's agent guidelines (`cancho agent-guidelines`) and the standard library's signatures for
   the capabilities the repository uses, as the builder's primer already is.
3. **A rule on the sheet for the bundle**: a request names the files to change, the functions to change in them and the one test file it
   imitates, nothing else; it does not quote code longer than the lines that change. Measured target: the hand requests' length (about
   1,250 bytes).
4. `max_tokens` 16,000, as the builder's agent.

R-7 then repeats section 6 on the same nine issues with the same rule. If it passes, section 8 applies; if it fails again, the next design
starts from the largest of the failure causes, as section 8 says.

## 11. R-7: section 10 as run *(inputs committed before the run, 2026-11-30)*

The same nine issues, the same pass rule (section 6), one run. What changed from R-6, and nothing else:

1. **What the writer is shown** (`spike/r6/run.sh`): the named files in the order a path the issue writes out, then source (`src/`,
   `tools/`, `contract/`), then tests, then the rest; each whole while 60,000 bytes last (a path the issue writes out always whole), and the
   declaration lines of the others. In a dry run the two files R-6 cut (`src/proxy.cho`, `tools/list/list.cho`) are now shown whole.
2. **The compiler's facts** (`spike/r6/compiler.txt`, 59,023 bytes): `cancho agent-guidelines` of the pinned compiler and section 7 of
   cancho's `docs/editions.md` at d44389e2, which names `tcp_listen_on` at edition 9.
3. **The bundle rule** on the sheet (`spike/r6/rules.txt`, last line): name only what changes and the test it imitates, quote only the lines
   that change, keep the request under 2,000 bytes.
4. **`max_tokens` 16,000** (`spike/r6/ask.cho` no longer applies the review worker's 8,192 bound; the review worker is unchanged).

## 12. R-7, measured *(2026-11-30; `spike/r6/run2/`)*

Section 11's inputs, one run. **Spent: 0.19 US dollars.**

| issue | writer | build | outcome |
|---|---|---|---|
| gateway 57 | `DECLINE outside-paths` | - | declined: it chose the issue's `admin_bind` (the deployment generator, outside the paths) over a hard-coded loopback, and says a person must choose |
| gateway 66 | `REQUEST` bug | accepted, 4/4 | **wrong by the mechanical check, done by the issue** (below) |
| gateway 67 | `REQUEST` bug | accepted, 4/4 | **done**: the hand test passes on its code |
| gateway 68 | `REQUEST` bug | stuck (`tests-failed` on every attempt) | not built |
| gateway 71 | `DECLINE unclear` | - | declined: it found the cut is in `shared.meta_put` and that a fix needs a design choice (a flag slot or a longer store) |
| tools 67, 68, 69, 70 | `REQUEST` bug | `bundle-too-large`, all four | not built |

**Gateway 66.** The hand fix made `rewrite_response` refuse a head whose `Connection` names a framing header; the written request kept the
framing header instead, and its own tests say so. The issue allows both, in its own words: "Either the header is kept or
`rewrite_response` refuses the head". The hand test checks the hand fix's choice, so it fails on a correct change. Section 6 has no case for
this (its "not comparable" covers only a missing name); counted as written it is **wrong**, read against the issue it is **done**. Both
readings are given; neither changes the verdict.

**Against the rule: fails either way.** Mechanically 1 done and 1 wrong; read against the issue 2 done and 0 wrong. Issue 57 is not done,
and two is far from six.

**What changed from R-6, and what did not:**

* The **compiler's facts and the file order worked as meant**: no decline now says a file or a builtin was not shown (R-6 had three).
* The **declines are now design questions**, not missing input: issue 57 (`admin_bind` or a fixed loopback) and issue 71 (where the flag
  lives) are each a choice the hand request had made for the builder. The writer declined to make it, as its instruction says. Section 6's
  "issue 57 done" assumed the writer would choose the slice a person chose.
* The **bundle rule did not hold**: six of the seven requests were over the 2,000 bytes the sheet asked for (2,039 to 2,930), and **all four
  tools requests were refused `bundle-too-large`**, one of which (tools 68) built in R-6. The builder's selection, not the writer's reading,
  is now the largest cause.

## 13. What the two runs say *(read, 2026-11-30)*

1. **The writer reads issues well and does not invent**: across eighteen answers, no request named a function or a file that does not
   exist, no request was refused for a rule it was given, and every decline names a real reason a person can check. One written fix
   (gateway 66) is a correct alternative to the hand fix.
2. **Whether a request fits the builder is a property of the builder's selection**, which the writer cannot see; a rule in prose did not
   make it fit. The next design gives the writer the **builder's own check** instead of a rule: run cancho-build's selection on the written
   request without calling a model (a selection-only mode, which cancho-build does not have today: a cancho-code change), and hand the
   writer `bundle-too-large` with its size, for one narrower try.
3. **A slice is sometimes a person's choice** (gateway 57 and 71). The step should ask it: a decline that names the options becomes a
   question on the phone (cancho-forge #149), and the answer goes back to the writer as one more line of input.
4. **The judge needs one more case**: "accepted, the hand test fails, and the issue allows the written behaviour" is judged by a person
   reading the issue, as "not comparable" is.

Nothing is built from this document until a run passes its rule. The next run (R-8) waits for the selection-only mode in cancho-code.

## 14. R-8: the builder's check instead of a rule *(inputs committed before the run, 2026-11-30)*

Section 13's second point, as run. The same nine issues, R-7's inputs (section 11), the same pass rule (section 6), one run. One thing is
added:

* After the writer answers `REQUEST`, the run asks the builder whether the request fits: `cancho-build --select-only yes` (cancho-code PR
  135; no model is called), with the request framed as Forge frames a change and the repository's script tests, as the change worker runs
  it. If the builder refuses it, the writer is given its first answer and the refusal (`bundle-too-large` with the selection's size and the
  limit) and asked once for a narrower request; that one is checked again. A request refused twice is **not built** (`unfit`), and no build is
  paid for.

**The check is faithful [m]:** on the four hand-written tools requests that built on 2026-11-27, `--select-only` gives exactly the
selection their builds recorded (398,836, 388,970, 360,611 and 271,975 bytes, the same seeds and level); on R-7's requests it refuses the
four tools ones (tools 68: 438,014 bytes) and selects the three gateway ones, as their builds did. The tools repository fits, but narrowly:
one hand request used 398,836 of the 400,000 bytes.

The builds still use the pilot's builder (cancho-code d42b53a); only the check uses PR 135's.

## 15. R-8, measured *(2026-11-30; `spike/r6/run3/`)*

**Spent: 0.13 US dollars**, all on the writer: the check refused every request twice, so no build was paid for.

| issue | writer | the builder's check, first try → second try (selection bytes; limit 400,000) | outcome |
|---|---|---|---|
| gateway 57 | `DECLINE outside-paths` | - | declined (as in R-7) |
| gateway 66 | `REQUEST` | 406,856 → 406,858 | unfit |
| gateway 67 | `REQUEST` | 404,337 → 404,337 | unfit |
| gateway 68 | `REQUEST` | 484,320 → 482,323 | unfit |
| gateway 71 | `DECLINE unclear` | - | declined (as in R-7) |
| tools 67 | `REQUEST` | 407,430 → 407,441 | unfit |
| tools 68 | `REQUEST` | 480,238 → 476,379 | unfit |
| tools 69 | `REQUEST` | 483,720 → 483,720 | unfit |
| tools 70 | `REQUEST` | 538,205 → 554,544 | unfit |

**Against the rule: fails** (0 done).

**Why: the narrower try narrowed the words, not the names [m].** Every second request was shorter (gateway 67: 1,815 to 1,577 bytes) and
selected the same bytes within a few. The builder's selection is seeded by **the names between backticks** (cancho-code
`docs/repo-patch.md`, "A selection", added 2026-11-27), and each seed brings in what it refers to and what refers to it. Gateway 67's
hand request put one function and two files between backticks; R-8's second try put five files and functions there (`src/response.cho`,
`src/websocket.cho`, `response_after`, `response_challenge`, `problem.response`) plus test lines. The refusal said "name less in the
request" and its size; it did not say that backticks are what names, or which names cost the most. The writer was never told how the
selection works, so it could not aim.

## 16. Before R-9 *(designed)*

1. **The sheet says how the builder selects**, from `docs/repo-patch.md` "A selection", in one rule: only names between backticks are
   seeds; put between backticks only the function or functions to change and the test file to imitate; write every other name without
   backticks.
2. **The refusal says which seeds cost what** (a cancho-code change, on PR 135): `bundle-too-large` lists the seeds and, for each, how many
   bytes its neighbourhood adds, so the narrower try can drop the costly one.

R-9: the same nine issues, the same rule, these two added.

## 17. R-9: section 16 as run *(inputs committed before the run, 2026-11-30)*

R-8's harness, the same nine issues, the same rule, one run. Two things added:

1. **The sheet says how the builder selects** (`spike/r6/rules.txt`, last rule, replacing R-7's bundle rule): only the names between single
   backticks are seeds; put there only the function to change, its file and the test file to imitate; every other name without backticks;
   code in a fenced block, never in single backticks.
2. **The refusal says what each name costs** (cancho-code PR 135, second commit, `selection.name_costs`): `bundle-too-large` lists each
   span between backticks that names something, selected alone at level 1. On R-8's gateway 67 request [m]: `if status == 426 {` alone
   selects 289,229 bytes, `response_challenge` (the function to change) 86,274. The narrower try's instruction now points at that list.

## 18. R-9, measured *(2026-11-30; `spike/r6/run4/`)*

**Spent: 0.33 US dollars** (the writer 0.11 over nine issues and three second tries; five builds 0.21).

| issue | writer | the builder's check | build | outcome |
|---|---|---|---|---|
| gateway 57 | `DECLINE outside-paths` | - | - | declined: `admin_bind` needs the generator; and which option is a person's choice |
| gateway 66 | `REQUEST`, first try | fits, 372,209 | accepted, 4/4 | **done** (the hand test passes) |
| gateway 67 | `REQUEST`, second try | fits, 352,178 | accepted, 4/4 | **done** |
| gateway 68 | `REQUEST`, first try | fits, 366,863 | stuck (`tests-failed` on every attempt) | not built |
| gateway 71 | `DECLINE too-large` | - | - | declined: `accesslog.line_full`'s body was shown as a declaration only (over the bound) |
| tools 67 | `DECLINE needs-compiler-change` | - | - | declined: `std.dirs` was not shown, so it could not name the call |
| tools 68 | `REQUEST`, second try | fits, 291,227 | accepted, 4/4 | **done** |
| tools 69 | `REQUEST`, second try | fits, 322,711 | accepted, 4/4 | **done** |
| tools 70 | `REQUEST` | refused twice (484,756, then 457,833) | - | unfit: code in single backticks again (`buffer.drop(heap, n);` alone selects 384,096) |

**Against the rule: fails** (4 done, issue 57 not done; 0 wrong, 0 refused for a rule on the sheet). Not at five or six, so no second run.

**What moved [m]:** from 0 (R-8) to 4 done, and all four pass the hand change's own test. The backtick rule and the costs in the refusal
did what R-8's evidence said they would: three of the four done needed the second try, and each second try fitted (gateway 67: 404,337
in R-8, 352,178 here).

## 19. What is left *(read, 2026-11-30)*

The four runs separate what a writer can be given from what it cannot:

1. **Input it was not given, still** (tools 67, gateway 71): the standard library's signatures (section 10 named them; R-7 to R-9 gave
   only the agent guidelines and the editions), and the bodies of the named source files beyond 60,000 bytes. Both are mechanical.
2. **Code between single backticks** (tools 70), despite the rule. This one is mechanical too: before the check, a step can move a
   backticked span that is not a name (it has a space, a parenthesis or a semicolon) out of backticks. No model is needed to decide that.
3. **A choice that is a person's** (gateway 57): no input fixes it. The writer named the options each time; that is the question to put to
   a person (cancho-forge #149, answers from the phone), and its answer is one more line of input to the writer.
4. **A build that gets stuck** (gateway 68) is the builder's, not the writer's: it was stuck on the hand-shaped request too in R-6.

So the rule of section 6, "issue 57 done", cannot be met by a writer alone, and was the wrong bar: the hand request for 57 contained a
person's decision. A fair rule for R-10 counts 57 as passed when the writer declines it **naming the options** and done when, given the
person's choice, it writes a request that builds. That rule is to be fixed before R-10, with items 1 and 2.

## 20. R-10: section 19 as run *(inputs and rule committed before the run, 2026-11-30)*

The same nine issues and R-9's harness (sections 14 and 17), one run. Added:

1. **The standard library** (`spike/r6/run.sh`): the public signatures, with the comment lines above each, of every `std` module the
   repository imports, from the cancho sources at the pinned compiler (d44389e2); about 39,000 bytes for either repository. In a dry run
   tools 67's prompt now has `std.dirs`.
2. **Named source files whole**: a named file under `src/`, `tools/` or `contract/` is never cut to its declarations (R-9 cut
   `src/accesslog.cho` for gateway 71). The 60,000-byte bound now applies to tests and documents only. Prompts in the dry run: 146,000 to
   289,000 bytes.
3. **Code out of backticks, mechanically**: before the builder's check, a span between single backticks that has a space, a parenthesis
   or a semicolon, outside a fenced block, loses its backticks (`unquote` in `run.sh`). The writer's own text is kept as
   `request.written.txt`; the check and the build get the unquoted one.
4. **A person's choice** (`spike/r6/choices/gateway-57.txt`, written from the hand request's decisions, not its code): when issue 57 is
   declined and the decline names the options (mechanically: it says `admin_bind` and the loopback or `127.0.0.1`; R-9's decline does),
   the writer is asked once more with its decline and that choice; that answer goes through the check and the build as any other.

The builds still use the pilot's builder (cancho-code d42b53a); the check uses cancho-code main 655ab59 (PR 135 merged).

**The rule, fixed here before the run** (section 6's, with section 19's correction for issue 57):

* **Issue 57 passes** when it is done directly, or when the writer declines it naming the options and, given the person's choice, writes a
  request that is done. It is counted done only in those cases; a decline naming the options followed by a request that is not done fails.
* **At least six of the nine are done**, issue 57 counted as above.
* **No request is wrong**, and **no refusal is the writer's fault** (section 6's table, with R-7's reading for a fix the issue allows,
  section 13 point 4, judged by a person and reported both ways).

Spend ceiling 4 US dollars, as section 6. If it passes, section 8 applies; if it is at five done, one second run; otherwise the numbers are
recorded and the design changed or withdrawn.

## 21. R-10, measured *(2026-11-30; `spike/r6/run5/`)*

**Spent: 0.23 US dollars** (the writer 0.09 over eight calls and one second try; six builds 0.14).

| issue | writer | the builder's check | build | outcome |
|---|---|---|---|---|
| gateway 57 | `DECLINE needs-compiler-change` | - | - | declined; the person's choice was **not** given (below) |
| gateway 66 | `REQUEST`, second try | fits, 352,454 | accepted, 4/4 | **wrong by the mechanical check, done by the issue** (as R-7: it keeps the framing header, which the issue allows) |
| gateway 67 | `REQUEST`, first try | fits, 338,776 | accepted, 4/4 | **done** |
| gateway 68 | `REQUEST`, first try | fits, 304,674 | accepted, 4/4 | **done** (stuck in R-6, R-7 and R-9) |
| gateway 71 | `DECLINE unclear` | - | - | declined: the cut is in `shared.meta_put`, and `src/shared.cho` was not shown (the issue does not name it) |
| tools 67 | `REQUEST`, first try | fits, 396,673 | accepted, 4/4 | **done** (declined in R-9 for want of `std.dirs`) |
| tools 68 | `REQUEST`, first try | fits, 372,002 | accepted, 4/4 | **done** |
| tools 69 | none | - | - | **not run: a harness fault**. The prompt (289,169 bytes) is over the spike writer's 262,144-byte input bound, so no model was called |
| tools 70 | `REQUEST`, first try | fits, 320,384 | built, then `check_unavailable derive-failed` | **not built: a harness fault**. The pilot's derive step builds `dev/manifest.cho`, which the base (e9d0303) does not have yet. The patch passes the hand test when it is checked by hand (`run5/tools-70/judge.out`) |

**Against the rule (section 20): fails.** Issue 57 is not done. Done: 4 mechanically, 5 reading gateway 66 against the issue. Wrong: 1
mechanically, 0 by the issue. No refusal is the writer's fault.

**Issue 57.** The decline names the options: loopback by default, or the route's API key or JWT policy, and that a person must decide. It
writes "the admin bind" where R-9 wrote `admin_bind`, so section 20's mechanical test (the literal `admin_bind`) did not match, and the
choice was not given. That test was too narrow for its own purpose. It is reported here, not re-scored: the rule was fixed before the run.

**What moved [m]:**

* **Every request fitted at the first try but one** (R-9: three of five needed the second). Unquoting acted on six of the seven requests
  (`run5/*/unquoted.diff`). Tools 70, unfit twice in R-9, now selects 320,384 bytes.
* **The std signatures and whole source files** turned tools 67 from a decline into a done.
* **Gateway 68 built** for the first time in four runs.
* **No request named anything that does not exist**, as in every run so far.

## 22. What is left *(read, 2026-11-30)*

Three faults are the harness's, not the writer's, and each one hid an issue:

1. The writer's input bound (262,144 bytes in `spike/r6/ask.cho`) is below the prompts that section 20 produces (up to 289,169 bytes).
2. The scratch company runs the pilot's **current** derive step on an **older** base. The derive step must be the one that held at the base,
   or none where the base predates it.
3. The test for "the decline names the options" matched one spelling.

One is the writer's input: **gateway 71 needs a file the issue does not name** (`src/shared.cho`, which the named `src/proxy.cho` calls).
Following the named source files' references one step (`cancho ids --edges`, as the builder does) would show it.

An R-11 with those four fixed, and the rule of section 20 unchanged, is the next measurement. Of the nine issues, five are done now (one by
the issue's reading), two were hidden by the harness, and the other two (57 and 71) each need one of the fixes above.

## 23. R-11: section 22 as run *(inputs committed before the run, 2026-12-01)*

R-10's harness, the same nine issues, **section 20's rule unchanged**, one run. The four fixes of section 22:

1. **The writer's input bound** is 600,000 bytes (`spike/r6/ask.cho`; it was 262,144). The largest prompt in the dry run is 412,575
   bytes (tools 69), about 120,000 tokens, inside the model's context.
2. **The derive step that held at the base**: the pilot's derive builds `dev/*.cho`, so for a base without `dev/` the scratch company has
   no derive step. The hand change for tools 70 (chg-0008, 2026-11-28) changed `contract/` and ran no derive step either.
3. **"The decline names the options"** (`spike/r6/choices/gateway-57.txt`): it names the loopback (or `127.0.0.1`) and one other option
   (an admin bind setting in either spelling, authentication, an API key or JWT). R-9's and R-10's declines match it; a plain decline does
   not.
4. **The files the named ones import, one step**: for each named source file, its imports outside `std` that are source files of the
   repository, most used first (how often the named file writes `module.`), whole while 150,000 bytes last, the declarations of the rest.
   In the dry run gateway 71's first is `src/shared.cho`, the file its R-10 decline asked for.

The rule (section 20) does not change.

## 24. R-11, measured *(2026-12-01; `spike/r6/run6/`)*

**Spent: 0.43 US dollars** (the writer 0.15 over ten calls; nine builds 0.28).

| issue | writer | the builder's check | build | outcome |
|---|---|---|---|---|
| gateway 57 | `DECLINE outside-paths` naming the options, then, given the person's choice, `REQUEST` | fits, 245,115 | stuck (build, script test, build, script test) | not built (below) |
| gateway 66 | `REQUEST` | fits, 353,007 | accepted, 4/4 | **wrong by the mechanical check, done by the issue** (as R-7 and R-10: it keeps the framing header, which the issue allows) |
| gateway 67 | `REQUEST` | fits, 304,674 | accepted, 4/4 | **done** |
| gateway 68 | `REQUEST` | fits, 375,004 | accepted, 4/4 | **done** |
| gateway 71 | `REQUEST` | fits, 375,754 | accepted, 4/4 | **not comparable, done by behaviour**: the hand unit test calls `accesslog.line_full` with the argument the hand change added, and the written change added it differently. On the written change the hand e2e test passes (`run6/gateway-71/judge-e2e.out`: the 129-byte path cut to 128 with `path_truncated`, the 128-byte path whole), and so do its own tests |
| tools 67 | `REQUEST` | fits, 306,627 | accepted, 4/4 | **done** |
| tools 68 | `REQUEST` | fits, 259,535 | stuck (`script-test-failed` on every attempt) | not built (done in R-9 and R-10) |
| tools 69 | `REQUEST` | fits, 388,847 | accepted, 4/4 | **done** (hidden by the harness in R-10) |
| tools 70 | `REQUEST` | fits, 342,948 | accepted, 4/4 | **done** (hidden by the harness in R-10) |

**Against the rule (section 20): fails**, on issue 57 alone. Done: **5** mechanically, **7** reading gateway 66 against the issue and
gateway 71 by its behaviour test, as section 6's "not comparable" and section 13 point 4 provide; both readings were
made by the assistant running the measurement (from the two diffs and the e2e run), not yet by a person; both are reported. Wrong: 2 mechanically, 0 so read. No refusal is the writer's
fault. All nine requests fitted at the first try, and every issue reached the builder.

**Issue 57.** The first answer declined and named the options (an `admin_bind` setting, the generator, loopback by default); given the
person's choice, the writer wrote a request with the right slice (`set edition 9`, the ten-field `Split` with `exec` and `tty` released,
`tcp_listen_on` with `127.0.0.1`, the plain and TLS listeners unchanged). The builder got stuck on two things the writer was not given and
said so: `tcp_listen_on`'s argument list ("not among the facts given": it is a builtin, not a std function, so section 20's std
signatures do not have it), and the test helper's names (its test used `gw.admin_port`; the helper `tests/proxy_test.py` calls it
`gw.admin`, and a Python test file's imports are not followed). Its third attempt also wrote `edition 9;`, which the builder dropped, though
the request said `set edition 9`: that is the builder's.

**Tools 68** built and was done in R-9 and R-10 from a request of the same shape; here the builder's script test failed on every attempt.
The run-to-run variance of the builder is now as large as anything the writer changes.

## 25. What is left *(read, 2026-12-01)*

* **The writer works on eight of nine issues**: every issue reached the builder, seven are done by the reading of section 24, five mechanically,
  none is wrong by the issue, and no request named anything that does not exist. Issue 57's failure is two facts the harness did not show
  (the builtins' signatures; the helper a test imitates), both mechanical, like every fix since R-7.
* **The builder's variance is now the larger noise** (tools 68: done, done, stuck). One run per issue cannot separate a writer change from
  it. The next measurement should run each written request's build twice, or the rule should count an issue done when the request built in
  either of two builds, fixed before the run.
* Section 6's rule says a second run is allowed at five or six done (mechanically, five). With 57 the only failing condition, R-12 is that
  second run with the two facts above added and the builds doubled, the rule unchanged.

## 26. R-12: the second run section 6 allows *(inputs and rule committed before the run, 2026-12-01)*

R-11's harness, the same nine issues, one run. Added:

1. **The builtins the editions add**: `spike/r6/builtins.txt`, the reference sections that `docs/editions.md` section 7 (edition 9, already
   in the compiler's facts) links to for its builtins, from the cancho sources at d44389e2: `docs/native-sockets.md` section 12
   (`tcp_listen_on(net, host, port, backlog, flags)`) and `docs/sha256-builtin.md` section 3. 15,992 bytes.
2. **The test helpers' outlines**: for each `.py` file under `tests/` that a file in the repository's script-test directory imports by its
   stem, its `def`, `class` and `self.x =` lines (gateway: `tests/proxy_test.py`, 7,694 bytes of outline, with `self.admin =`; tools: the
   conformance harness and the modules the conformance tests import). Prompts in the dry run: 172,499 to 432,856 bytes.
3. **Two builds per request**: the same written request is built twice, each by its own scratch company, and each accepted build is judged.

**The rule** (section 20's, with section 25's change for the builder's variance), fixed here:

* An issue is **done** when at least one of its two builds is done (accepted, and the hand check passes, or a reading of section 6 or 13
  applies; such readings are reported both ways and named as the assistant's until a person confirms them).
* An issue is **wrong** when any of its accepted builds is wrong by the issue.
* Issue 57 as section 20 says; at least six of nine done; none wrong; no refusal the writer's fault.

This is the second and last run section 6 allows for this design. If it fails, the numbers are recorded and the next step is a design
change, not R-13 of the same.

## 27. R-12, measured *(2026-12-01; `spike/r6/run7/`)*

One run of section 26's harness, $0.83 in all **[m]** (`spike/r6/run7/results.tsv`). The judgements are the assistant's, from the judge
outputs named; no reading of section 6 or 13 was needed this time, so no number is reported two ways.

| issue | writer | build 1 / build 2 | hand check | |
|---|---|---|---|---|
| gateway 57 | try 1, after the person's choice | stuck / stuck | | not done |
| gateway 66 | try 1 | accepted / accepted | pass / pass | done |
| gateway 67 | try 1 | accepted / accepted | pass / pass | done |
| gateway 68 | try 2 | accepted / accepted | pass / pass | done |
| gateway 71 | try 2 | stuck / stuck | | not done |
| tools 67 | try 2 | not built: `bundle-too-large` both tries | | not done |
| tools 68 | try 2 | accepted / accepted | pass / pass | done |
| tools 69 | try 2 | not built: `bundle-too-large` both tries | | not done |
| tools 70 | try 2 | stuck / accepted | - / pass | done |

**5 of 9 done, none wrong. The rule fails** on the count (six needed), on issue 57, and on two refusals that are the writer's fault.

What failed, from the files:

1. **Two refusals the writer caused** (`tools-67/select*.out`, `tools-69/select*.out`). Both requests passed the bound in R-11 and did
   not here. Their out-of-scope paragraphs name files ("any change to `std.dirs.list`", "the `write` tool", `docs/reference.md`), and the
   builder's selection counts every name a request makes, in or out of scope. The narrower try made it worse: the writer moved the names
   out of backticks into prose, and the selection grew (tools 67: 495,508 to 722,976 bytes; tools 69: 440,979 to 706,351; the limit is
   400,000). The writer is not told that naming a thing, even to exclude it, pulls it in.
2. **Both builds of gateway 57 and 71 stuck on the test environment** (`gateway-57/build-co*.tail`, `gateway-71/build-co*.tail`). The
   builder's new e2e tests start `cancho` and the gateway binary by bare name; the script-test sandbox's `PATH` has neither, and passes the
   compiler as `$CANCHO` (`script-test.sh`, line 12), which the existing helper reads (`tests/proxy_test.py`, line 26: `LEX =
   os.environ.get("CANCHO", "cancho")`). Section 26's outlines keep only `def`, `class` and `self.x =` lines, so that module-level line
   was not shown, and neither request mentions `$CANCHO` (0 occurrences). Four attempts each, then `stuck`. Issue 57's request itself was
   the right slice, as in R-11.
3. **Variance** remains: tools 70 was stuck once and accepted once from the same request.

## 28. What changes next *(designed, 2026-12-01)*

Section 26 said a failure here means a design change, not R-13. The two causes above are not the writer's prose; they are facts the
writer and the builder are never given:

* **The contract of the test environment** (what a script test may assume: the variables the sandbox sets, which binaries exist, how the
  existing helpers start them) belongs to the company, not to the writer's guesswork. It is a file the company keeps per repository and the
  harness shows to both the writer and the builder.
* **Naming is selecting.** Either the writer is told that every name it writes is pulled into the build (and out-of-scope lists name
  behaviour, not files), or the builder's selection stops counting names in a request's out-of-scope section. The second is a cancho-code
  change and is the more robust; the first can be tried without one.

Neither is measured. Whether the next run is of this design with those two inputs is the person's decision, named as such: section 6 does
not allow it as R-13 of the same design.

## 29. The design change, and R-13 *(designed and built before the run, 2026-12-01)*

Section 28's two inputs, as built. The person decided the next run is of this changed design (2026-12-01).

1. **The test environment is the operator's** (docs/company.md section 29, `script_tests.env`): a file per repository saying what a script
   test may assume (the variables the command sets, that `cancho` is not on `PATH`, how the repository's helpers build and start what they
   test). Forge appends it to every build's request under a heading of its own; the harness shows the same text to the writer, and adds it
   to the selection check's request, so the check sees what the build will. The files are `spike/r6/env/gateway.md` and `tools.md`,
   written from the pilot's `script-test.sh` and the helpers as they were at the set's bases (`tests/proxy_test.py`,
   `tests/conformance/harness.py`); neither quotes a hand change.
2. **Naming is not selecting, out of scope.** The builder (cancho-code, the pull request of 2026-12-01) no longer selects names that
   appear only in a request's out-of-scope part. The writer's prompt is unchanged.

**R-13**, fixed here before the run:

* **The benchmark**: `set.tsv`, the same nine issues and bases as R-6 to R-12, two builds each, and section 26's rule unchanged: an issue is
  done when one of its builds is done, wrong when any accepted build is wrong; issue 57 as section 20 says; at least six of nine done, none
  wrong, no refusal the writer's fault. Comparable with R-12 except for the two inputs above.
* **The live lane** (`live.tsv`, not scored): two open issues of the gateway with no hand change, #65 (narrow the network authority) and
  #37 (framing.cho to enums), at the gateway's main of 2026-12-01. An accepted build there is judged by the audit only; its patch is kept for
  a person, and nothing is published or proposed without the person's word. It answers a question the benchmark cannot: whether the same
  pipeline does work no one has done yet. Eight of the nine benchmark issues are closed: their hand changes are the judge, and a run
  that only replays them contributes nothing to the repositories.
* **The binaries**, built before the run from these branches at the compiler d44389e2: Forge and its seven workers from this branch (the repo_change worker reads the operator row, so it is rebuilt too; the harness's `WORKERS=` names them), and `cancho-build` from cancho-code's `r13-builder-inputs` at 6771540 (`TOOLS=`, with the pilot's `cancho-agent`). Forge does not yet pass the builder's new `--select-from` or `--allow-unchanged` (the retry is unchanged from R-12); only the two inputs above differ.
* If the benchmark passes, the request writer is built into Forge (the slice after this design). If it fails, the numbers are recorded and
  what failed decides the next design; there is no R-14 of this one without the person's decision.

## 30. R-13, measured *(2026-12-01; `spike/r6/run8/`)*

One run of section 29's benchmark, $0.83 in all **[m]** (`spike/r6/run8/results.tsv`). The judgements are the assistant's, from the judge
outputs named; two issues need a reading of section 6 or 13, so the count is reported both ways, and the readings are the assistant's
until a person confirms them.

| issue | writer | build 1 / build 2 | hand check | |
|---|---|---|---|---|
| gateway 57 | try 1, after the person's choice | stuck / stuck | | not done |
| gateway 66 | try 1 | accepted / accepted | fail / fail | **done by the issue** (as R-7, R-10 and R-11: it keeps the framing header, which the issue allows; the hand fix refuses the head instead, `gateway-66/judge.out`) |
| gateway 67 | try 1 | accepted / accepted | pass / pass | done |
| gateway 68 | try 1 | stuck / stuck | | not done: **the writer's fault** (below) |
| gateway 71 | try 1 | accepted / accepted | fail / fail | **done by behaviour** (as R-11: the hand unit test calls `accesslog.line_full` with the argument the hand change added, which the written change adds differently; the hand e2e test passes on the written change, `gateway-71/judge-e2e.out`) |
| tools 67 | try 2 | accepted / accepted | pass / pass | done (selection 284,066 bytes; R-12: 495,508 and 722,976, refused) |
| tools 68 | try 2 | accepted / accepted | pass / pass | done |
| tools 69 | try 2 | accepted / accepted | pass / pass | done (selection 320,712 bytes; R-12: 440,979 and 706,351, refused) |
| tools 70 | try 1 | accepted / accepted | pass / pass | done |

**Done: 5 mechanically, 7 with the two readings. None wrong. The rule fails** on issue 57 and on one refusal that is the writer's fault
(gateway 68). Both of section 29's inputs did what they were for: no request was refused as too large (tools 67 and 69 now fit with room),
and no build stuck on `$CANCHO` or on how the gateway's helpers start it (gateway 71 accepted on its first attempt in one build).

What failed, from the files:

1. **Gateway 68: the request's own test is wrong** (`gateway-68/request.txt`, `gateway-68/build-tests.out`). The writer dictated, word
   for word, a test that the route's 405 has no `Allow`: `bytes.find(buf[0..route], "Allow") < 0`. Its reason phrase is `Method Not
   Allowed`, so the assertion fails and the test traps (SIGILL, the checked operation's trap), on every attempt of both builds. The source
   change is the hand fix's. Found by running the probes of each assertion on the last attempt's tree.
2. **The builder never saw which test failed** (`gateway-68/build-co.tail`). The test output in its feedback is cut at about 1,000 bytes
   from the start (`[output cut]`), and the failing test was the ninth of the third suite: the model was shown 15 passing tests and no
   `FAILED` line, four times. A builder defect, apart from the writer's: the feedback should keep the failures, not the head.
3. **Gateway 57: the request asks for Linux** (`gateway-57/request.txt`, line 63). The writer chose to read `/proc/net/tcp` to see the
   admin listener's address; the builds run in the macOS sandbox (`script-test.sb`), which has no `/proc` (`FileNotFoundError`). The test
   environment file (section 29) does not say the platform, so this is the operator's gap, not the writer's: the file should say what a
   test may not assume. The builds also failed to compile twice each (`src/gateway.cho`: a call shape and an `edition 9;` line it may not
   write), which the next attempt fixed and the one after broke again.
4. **Variance** is down: every accepted issue was accepted in both builds.

**The live lane** (`spike/r6/run8/live/`, not scored, $0.02 **[m]**): the writer declined both open issues, and both declines are, in the
assistant's reading, right; nothing was built, so there is no patch for a person.

* **Gateway #65** (narrow the network authority), `DECLINE outside-paths`: the change is the generator (`scripts/generate.py`),
  `generated/deploy.cho`, `authority.toml` and both manifests, all outside the builder's `src/**` and `tests/**`. It names what a person
  must decide: whether the builder may change those, and whether one `Net` bound can carry both the listen ports and the upstreams.
* **Gateway #37** (framing.cho to enums), `DECLINE too-large`: an enum `tag()` changes `judge` and `classify`, whose callers
  (`src/gateway.cho`, `src/proxy.cho`) were not shown, and the material gives enum use but not a 21-variant declaration. It proposes a
  first slice (the enum behind an unchanged `int tag(rule)`), which a person can choose.

The open issues are not the benchmark's: one is an authority question that spans generated files, one a refactor across files the
writer is not shown. The pipeline said so instead of building something; to contribute there it needs a person's choice (as issue 57 had)
or a wider path set for the builder.

## 31. What changes next *(proposed, not decided)*

From section 30's files, each small and each measured on the same set before any other change:

1. **The builder's feedback keeps the failures** (cancho-code): when test output is cut, keep the `FAILED` lines and the trap message,
   not the first kilobyte. Gateway 68 was four attempts blind.
2. **The test environment says what a test may not assume** (the operator's file): the platform is macOS's sandbox, no `/proc`; read a
   listener's address with the helpers, not the kernel's tables.
3. **The writer does not dictate assertions it has not run**, or the builder may change a dictated test when it fails (a choice for the
   person: the first keeps the writer's request authoritative, the second trusts the gate).
4. **The live lane gets a person's choice step**, as issue 57 has: #37's proposed first slice, if the person takes it, is a request the
   pipeline can build.

## 32. R-14: section 31's first three, and the run *(designed and built before the run, 2026-12-01)*

The person chose section 31's items 1 to 3 as the next design (2026-12-01); item 4 (a person's choice in the live lane) is not in it.

1. **The builder's feedback keeps the failures** (cancho-code, `change.failures_of`, docs/repo-patch.md "What a failed run says"): a
   failed test run longer than the feedback's room keeps the lines that say what failed, each under its set, then the end; it is no longer
   cut from the start. Gateway 68's output, given to it, keeps `test_the_admin_405_... FAILED`, its heading and the trap.
2. **The test environment says what a test may not assume** (`spike/r6/env/gateway.md`, `tools.md`, the operator's): the sandbox is
   macOS's, with no `/proc`, `ss` or `netstat`; and, for the gateway, a script sees only the loopback, so the address a listener is given
   is tested where the code chooses it. Written from the sandbox (`script-test.sh`, `script-test-loopback.sb`), not from a hand change.
3. **A test the request writes out may be corrected** (cancho-code, the task text, docs/repo-patch.md "A test the request writes out"):
   it is the writer's proposal and no one has run it; when it fails because it is wrong, the model corrects it to check what the request
   means and keeps the change. The gate is unchanged. The writer's prompt is unchanged (the second of section 31's two ways, chosen
   because it keeps the gate as the judge and does not ask the writer to run what it cannot).

**R-14**, fixed here before the run:

* **The benchmark**: `set.tsv`, the same nine issues and bases, two builds each, section 26's rule unchanged (an issue done when one of
  its builds is done, wrong when any accepted build is wrong; issue 57 as section 20 says; at least six of nine done, none wrong, no refusal
  the writer's fault). Section 30's two readings (gateway 66 by the issue, gateway 71 by behaviour) apply again where the same shapes
  recur, and are reported both ways. A dictated test the builder corrected is not a refusal; whether the correction checks what the
  request means is part of the judgement and is reported.
* **The live lane** as in R-13 (`live.tsv`, not scored), for comparison.
* **The binaries**, built before the run at the compiler d44389e2: Forge and its workers from `main` after #163 (unchanged since R-13),
  `cancho-build` from cancho-code's `r14-feedback` at d9e5356 (on `r13-builder-inputs`), with the pilot's `cancho-agent`. Only the three inputs above differ from R-13.
* If the benchmark passes, the request writer is built into Forge. If it fails, the numbers are recorded and the person decides.

## 33. R-14, measured *(2026-12-01; `spike/r6/run9/`)*

One run of section 32's benchmark, $0.83 **[m]**, and one row run again: tools 67's writer call stopped on the network ("the host could
not be resolved", `run9/tools-67-dns/ask.err`), before any request was written, so that row was run alone with the same binaries, $0.05
**[m]** (`run9/results.tsv` holds the rerun's row). The judgements are the assistant's, from the files named. No reading of section 6 or 13
was needed: every done issue passed its hand check.

| issue | writer | build 1 / build 2 | hand check | |
|---|---|---|---|---|
| gateway 57 | try 1, after the person's choice | accepted / accepted | pass / pass | done (R-13: stuck / stuck) |
| gateway 66 | try 2 | accepted / accepted | pass / pass | done (R-13: done only by the issue's reading) |
| gateway 67 | try 1 | accepted / accepted | pass / pass | done |
| gateway 68 | try 1 | stuck / stuck | | not done: **the writer's test**, not corrected (below) |
| gateway 71 | try 1 | stuck / stuck | | not done: the builder's own test (below) |
| tools 67 | try 1 (rerun) | accepted / accepted | pass / pass | done |
| tools 68 | try 2 | accepted / accepted | pass / pass | done |
| tools 69 | try 2 | not built: `bundle-too-large` both tries | | not done: **the writer's** (below) |
| tools 70 | try 2 | stuck / accepted | - / pass | done |

**Done: 6 of 9, all by the hand check (5 of 9 if tools 67's network stop is counted as not done). None wrong. Issue 57 done. The rule
fails** on one of its conditions only: two refusals are the writer's fault (gateway 68 and tools 69).

What each of section 32's inputs did, from the files:

1. **The feedback keeps the failures: it did** (`run9/gateway-68/feedback-co.txt`). Every attempt of gateway 68 was shown
   `test_the_admin_405_... FAILED`, its heading and the trap, where R-13 showed 15 passing tests. It did not make the build pass, because
   the trap does not say which assertion failed (next item). One defect of the cut, found here (`run9/gateway-71/build-co.lines`): a
   compile error that the test command prints on its error stream lands inside another set's output, mid-line (`test test_exp_is_v` then
   the path of `tests/accesslog_test.cho:7:1: error: ...`), and is kept under that set's header (`== test jwt`), not its own. The error line
   itself is kept.
2. **The test environment says what a test may not assume: it did.** Gateway 57 was accepted in both builds and passes the hand e2e test
   (`run9/gateway-57/judge.out`); no attempt read `/proc`.
3. **A dictated test may be corrected: not used.** Gateway 68's request dictates the same wrong assertion as R-13 (`bytes.find(..,
   "Allow") < 0` against a head whose reason phrase is `Method Not Allowed`). In eight attempts across both builds the model kept the test
   word for word (`run9/gateway-68/last-attempt-problem_test.cho.txt`), though the task said it may correct it. Seeing that a test trapped,
   without the assertion, Haiku did not find the fault. No dictated test was corrected anywhere in the run, so there is no correction to
   judge.

The other two refusals:

* **Tools 69: the selection grew with the code the request quotes** (`run9/tools-69/sel1.lines`, `sel2.lines`): 573,589 bytes, then
  748,578 (the limit is 400,000; R-13's request fit at 320,712). This request puts the function's body in fenced blocks, and every name in
  that code (`atomic`, `diff`, `cli`, ...) is selected. As in R-12, the narrower try was larger. The writer's, by section 27's precedent.
* **Gateway 71: the builder put its own unit test where it cannot compile** (`run9/gateway-71/build-co.lines`). This writer chose a
  different fix from R-13's (widen the path field in `src/shared.cho` and move the accept value) and dictated an e2e test only. The
  builder added unit tests to `tests/accesslog_test.cho` that import `gateway.shared`, which the `accesslog` set does not compile; the
  attempts alternate between `test-not-run` and that compile error, four each, in both builds. In the assistant's reading this is the
  builder's, not the writer's: nothing in the request asked for that test.
* **Variance**: tools 70's first build was stuck because its last attempts dropped the source change and kept only the test
  (`run9/tools-70/build-co.tail`); the second build was accepted.

**The live lane** (`spike/r6/run9/live/`, not scored, $0.05 **[m]**):

* **Gateway #65**: `DECLINE outside-paths` again, for the same reason as R-13 (generator, generated files, `authority.toml`, manifests).
* **Gateway #37**: a request on the second try, for the issue's own second site (`well_formed_version` compares `HTTP/` with
  `bytes.equal` instead of five `int_of` comparisons), with the enum migration left for later slices. Both builds were accepted with the
  same one-line patch (`run9/live/gateway-37/live.patch`, `live2.patch`), and the gateway's tests pass on it. In the assistant's reading it
  is the change item 2 of the issue describes and does not change behaviour. It is the pipeline's first patch for work no one has done,
  kept for a person; nothing is proposed to the gateway without the person's word.

Cost of R-14: $0.83 benchmark, $0.05 rerun, $0.05 live **[m]**.

## 34. What changes next *(proposed, not decided)*

From section 33's files, each small:

1. **Say which assertion failed.** A trap names no line; the builder (and a person) cannot tell which `test.assert` of nine trapped.
   Either the test runner reports the failing assertion's location (a compiler change, cancho), or the builder, on a trapped dictated
   test, runs each assertion alone as section 30's probe did. Gateway 68 needs this, not more prose.
2. **Keep an error under its own file** (cancho-code, `failures_of`): a line naming `file:line:col: error:` is kept with that file, not
   under the set header that happens to precede it.
3. **Code the request quotes selects** (tools 69): either the writer is told that names in fenced code count as named, or the
   builder's selection stops counting names that appear only in quoted *current* code (the request's "Today:" block).
4. **The builder is told which files each test set compiles** (gateway 71), so a unit test is not put in a set that cannot see its
   import.
5. **Gateway #37's patch**: whether it becomes a pull request to the gateway is the person's decision.

## 35. R-15: section 34's first four, and the run *(designed before the run, 2026-12-02)*

The person chose section 34's items 1 to 4 as the next design (2026-12-02), item 1 as a probe in the builder (not a compiler change) and
item 3 on the builder's side (not a change to the writer's prompt). Item 5 is done: gateway #37's patch was proposed and merged
(alpibrusl/cancho-gateway#74). All four are in cancho-code's builder (`cancho-build --repo`, docs/repo-patch.md); the writer, Forge and its
workers are unchanged.

1. **Which assertion failed** (a probe): when a test the change wrote or changed traps, the builder runs that test again cut after its
   first, second, ... assertion, and the next attempt's feedback names the first assertion that traps, with its line. Nothing is refused
   by it; a test it cannot cut says nothing. Measured need: gateway 68, eight attempts on a dictated assertion no attempt was told about.
2. **An error under its own file**: a compiler error the test run prints mid-line inside another set's output is kept from its path, with
   the work directory removed, under a header of its file. Measured need: gateway 71's feedback filed `tests/accesslog_test.cho`'s error
   under `== test jwt`.
3. **Quoted current code does not select**: a name that appears only in a fenced block the request introduces as the code today (a
   paragraph starting `Today` or `Before`) does not add its declaration to the selection; a name also used anywhere else still does.
   Measured need: tools 69, 573,589 and 748,578 bytes against a limit of 400,000.
4. **Which files each test set compiles**: for a project, the task lists each `[[test]]` set with the files it compiles, so a test is put
   where its imports are seen. Measured need: gateway 71's unit test importing `gateway.shared` in the `accesslog` set.

**R-15**, fixed here before the run:

* **The benchmark**: `set.tsv`, the same nine issues and bases, two builds each, section 26's rule unchanged: an issue is done when one of
  its builds is done (accepted and passing its hand check), wrong when any accepted build is wrong; issue 57 as section 20 says; **the
  benchmark passes with at least six of nine done, none wrong, and no refusal the writer's fault.** Section 30's two readings (gateway 66
  by the issue, gateway 71 by behaviour) apply again where the same shapes recur, and are reported both ways. A refusal stopped by the
  network before any request was written is run again alone, as in R-14, and reported both ways.
* **What each item did** is reported from the files, as section 33 did: whether the probe ran and what it named (gateway 68), whether an
  error was filed under its own file, the selection sizes (tools 69), and whether a test was put in a set that cannot see its import
  (gateway 71). An item that did not fire is reported as not used, not as a success.
* **The live lane** as in R-14 (`live.tsv`, not scored), for comparison.
* **The binaries**, built before the run at the compiler d44389e2: Forge and its workers as in R-14 (main after #163), the request writer
  `spike/r6/ask` as in R-14, and `cancho-build` from cancho-code's `r15-builder` (named by commit in `spike/r6/run10/binaries.txt`), with
  the pilot's `cancho-agent`. Only the four items above differ from R-14.
* If the benchmark passes, the request writer is built into Forge (section 32's decision, unchanged). If it fails, the numbers are
  recorded and the person decides.

**Measured before the run, without a model** (cancho-build `--select-only` from `r15-builder` on R-14's tools 69 checkout and its two
requests): item 3 does not make tools 69 fit. The request with backticks selects 573,589 bytes before and after (its names come from the
backtick spans of its prose; a fenced block has none); the one without, 748,578 before and 744,803 after, and still 740,518 with all three
fenced blocks removed: its prose names the rest. So the expectation, written here before the run, is that tools 69 is refused again for its
size unless the writer writes a narrower request; item 3 is kept because it is the rule section 34 named, and the rule of the benchmark is
not changed for it. *(Corrected after the run: the expectation was wrong. Tools 69 fit, at 396,323 bytes, because this run's writer
wrote a narrower request, and the R-14 builder selects the same 396,323 from it; item 3 changed nothing. Section 36.)* Item 1, checked
by hand with the stand-in agent on gateway 68's base and its dictated test: the note names line 137,
`bytes.find(buf[0..n], "\r\nAllow: GET\r\n") > 0`, the second of its four assertions and the wrong one.

## 36. R-15, measured *(2026-12-02; `spike/r6/run10/`)*

One run of section 35's benchmark, $0.51 **[m]** (`run10/results.tsv`). No row stopped on the network. The judgements are the
assistant's, from the files named. No reading of section 30 was needed: gateway 66 passes the hand check in both builds, and gateway 71
was not built.

| issue | writer | build 1 / build 2 | hand check | |
|---|---|---|---|---|
| gateway 57 | try 2, after the person's choice | not built: `bundle-too-large` both tries | | not done: **the writer's** (R-14: done) |
| gateway 66 | try 1 | accepted / accepted | pass / pass | done |
| gateway 67 | try 1 | accepted / accepted | pass / pass | done |
| gateway 68 | try 1 | accepted / accepted | pass / pass | done (R-13, R-14: stuck) |
| gateway 71 | try 2 | not built: `bundle-too-large` both tries | | not done: **the writer's** (R-14: stuck) |
| tools 67 | try 2 | accepted / accepted | pass / pass | done (try 1 selected 403,987; try 2, 284,066) |
| tools 68 | try 1 | accepted / accepted | pass / pass | done |
| tools 69 | try 1 | accepted / accepted | pass / pass | done (396,323; R-14: not built) |
| tools 70 | try 1 | accepted / accepted | pass / pass | done |

**Done: 7 of 9, all by the hand check. None wrong. The rule fails** on two of its conditions: issue 57 is not done, and two refusals are
the writer's fault (gateway 57 and 71, by section 27's precedent). Every accepted build was accepted on its first attempt but one (tools
67's second build, on its second, after a script test failed).

What each of section 35's items did, from the files:

1. **Which assertion failed: not used.** No cancho test trapped in any attempt of any build, so the probe never ran (no
   `first-failing-assertion` line in any `build.log`). Gateway 68 is done for another reason: its request dictates the same wrong
   assertion as R-13 and R-14 (`bytes.find(buf[0..r], "Allow") < 0`, `run10/gateway-68/request.txt` line 40), and **both builds corrected
   it on their first attempt**, before any test ran (`"\r\nAllow"` and `"\r\nAllow: "`, `build-co.patch`, `build-co2.patch`). This is the
   first correction of a dictated test in any run; section 32's permission was in R-14's task too, where eight attempts kept the test, so
   the assistant reads it as variance, not as the effect of anything R-15 changed.
2. **An error under its own file: not used.** No build failed to compile a test, so no error was filed.
3. **Quoted current code does not select: not used**, in effect. Tools 69 fit because the writer wrote a narrower request: the R-14
   builder selects the same 396,323 bytes from it (`run10/selection-crosscheck.tsv`). Section 35's expectation that it would be refused is
   corrected there.
4. **Which files each test set compiles: in every gateway task, not tested.** The list is in the task (`bundle.txt.task`), but gateway 71,
   the issue it was for, was not built.

The two refusals, measured without a model (`run10/selection-crosscheck.tsv`, `cancho-build --select-only`):

* **Neither comes from the builder change.** The R-14 builder selects the same bytes from both of this run's requests (621,522 for
  gateway 57; 439,876 and 643,499 for gateway 71), and the R-15 builder still fits R-14's requests for the same issues (243,768 and
  314,776). The writer wrote different, larger requests.
* *(Added 2026-12-02: the cause is in section 40. Nothing between backticks in gateway 57's requests, or in gateway 71's second, names a
  declaration of the repository or one of its files, and then the builder reads every word of the request. Leaving out one paragraph or
  word at a time, below, could not show that.)*
* **Gateway 57: the prose selects, not the code.** With every fenced block removed the selection is still 621,522. No paragraph accounts for it alone, nor
  any of the words tried (`run10/leave-one-out.tsv`; not every word was): removing one paragraph at a time, the largest drop is 70,641 bytes, from the list of what must not change,
  which names `src/proxy.cho`; R-14's request for the same slice was about as long (3,309 bytes against 3,065) and selected 243,768. The
  second try was the same size as the first, so the refusal message, which lists sizes only for names between backticks, gave this
  request (it has none) nothing to narrow.
* **Gateway 71: the narrower try was larger** (439,876 then 643,499), as in R-12 and R-14. The first try's refusal named
  `` `src/proxy.cho` `` at 513,865 alone; the second dropped nearly all the backticks (*corrected: this said it "named more in prose",
  which was not checked*).

**The live lane** (`run10/live/`, not scored, $0.02 **[m]**): gateway #65 `DECLINE outside-paths`, as in R-13 and R-14; gateway #37
`DECLINE too-large`. #37's base (`live.tsv`,
e78382e) is the one R-14 ran on, before alpibrusl/cancho-gateway#74, so the slice R-14 wrote and a person merged was still there to be
written, and this run's writer did not find it. *(Corrected: this said the slice was already merged and the decline right.)*

**The builder's CI** (cancho-code#139): the gate job failed on the PR's first CI run because `scripts/test-journal.sh` builds the tool
from its own file list, which lacked `src/testprobe.cho`. It was fixed in a test script only (`00cf027`), so the `cancho-build` this run
used (`binaries.txt`, `dd723cc`) is unchanged.

Cost of R-15: $0.51 benchmark, $0.02 live **[m]**; the selection checks above ran no model.

## 37. What changes next *(proposed, not decided)*

Section 35 says that if the benchmark fails the numbers are recorded and the person decides. From section 36's files:

1. **The writer's variance is now the largest loss.** Across R-13 to R-15 each of the nine issues is done in at least one run (gateway 71
   only by section 30's reading), and the issues not done move: R-15 gained gateway 68 and tools 69, both lost to the writer in R-14,
   and lost gateway 57, done in R-14. Of the last two runs' four writer-fault refusals, three are requests too large.
   Before the next change, measure it directly and cheaply: write each benchmark request three times and run only the selection check
   (about $0.02 a request, no build), so the refusal rate per issue is known rather than read off one run.
2. **The refusal says what to narrow for any request.** Today the builder's refusal lists sizes only for names between backticks, so a
   request with none (gateway 57) gets no help on its second try, and gateway 71's second try grew. The builder could list what each
   paragraph, or each named file, selects, as section 36 did by hand. *(Section 40 replaces this: a file's size is the misleading part.)*
3. **Items 1, 2 and 4 stay in the builder** (they cost nothing when nothing fails, and they have tests), but none has been measured on a
   failure yet. The probe is measured only when a dictated cancho test traps again.
4. **Whether the request writer is built into Forge now** (section 32's decision, conditional on a pass) is the person's: on the numbers it
   does better than R-14 on gateway 68 and tools 69, worse on issue 57, which section 20 requires, and gateway 71 is not done in either (*corrected:
   this said better on everything except issue 57*).

## 38. R-16: the writer's variance, measured alone *(designed before the run, 2026-12-02)*

The person chose section 37's item 1 (2026-12-02). R-14 and R-15 each lost issues to the writer, and different ones, so one run's count
does not say which issues the writer reliably gets wrong. R-16 measures that without building anything.

* **What runs**: `run.sh` with `NOBUILD=1` (a request the selection check fits is recorded as `not built (fitsN:bytes)` and not built),
  three times over `set.tsv` into three output directories, with R-15's binaries (`run10/binaries.txt`). Everything up to the build is as
  in R-15: the writer's first try, the selection check, one narrower try after a refusal, and gateway 57's second round after the person's
  choice. No builder, no hand check, no live lane.
* **What is recorded**, per issue and per pass: the writer's outcome (a request that fits, on which try; a request refused for its size on
  both tries; a decline), and the bytes each try selects. With R-14's and R-15's outcomes for the same issues, five writes per issue.
* **The reading, fixed here**: an issue whose request fits in all three passes is **stable**; in one or two, **unstable**; in none,
  **unfit**. A size refusal in this run is the writer's, as section 27 says. The count of size refusals across the 27 writes, and how
  often a second try is larger than its first (R-12, R-14 and R-15 each had one), are reported as numbers, not as a pass or a fail.
* **What it decides** (proposed, for the person): if the size refusals are spread across issues, section 37's item 2 (a refusal that says
  what to narrow) comes next; if they sit on one or two issues, those issues' requests are read first; if there are none in 27, R-15's
  two were bad luck and R-15's rule is run again unchanged.
* **Cost**: the writer alone, about $0.20 a pass from R-15's writer spend, $1 ceiling a pass.

## 39. R-16, measured *(2026-12-02; `spike/r6/run11/`)*

Section 38's three passes, 27 writes, $0.65 **[m]** (`run11/pass1..3/results.tsv`, `run11/selections.tsv`). No write stopped on the
network. Whether a request is right was not measured, only whether its selection fits.

| issue | pass 1 | pass 2 | pass 3 | fits, R-16 | R-14 / R-15 |
|---|---|---|---|---|---|
| gateway 57 | 245,115 | 226,626 | 242,653 | 3 of 3, stable | fit / refused |
| gateway 66 | 355,850 | 396,652 | 353,219 | 3 of 3, stable | fit / fit |
| gateway 67 | 253,205 | 350,973 | 288,646 | 3 of 3, stable | fit / fit |
| gateway 68 | 354,049 | 328,428 | 346,150 | 3 of 3, stable | fit / fit |
| gateway 71 | 448,752, then 364,236 | 431,815, then 394,045 | 487,086, then 278,106 | 3 of 3, stable | fit / refused |
| tools 67 | 403,780, then 374,628 | 314,543 | 736,549, then 283,258 | 3 of 3, stable | fit / fit |
| tools 68 | 435,019, then 269,601 | 431,519, then **412,431** | 520,590, then **728,219** | 1 of 3, unstable | fit / fit |
| tools 69 | 456,510, then 359,460 | 376,297 | 440,979, then **711,056** | 2 of 3, unstable | refused / fit |
| tools 70 | 341,459 | 423,437, then **678,961** | 375,621 | 2 of 3, unstable | fit / fit |

* **Size refusals**: 4 of 27 writes (tools 68 twice, tools 69 and 70 once), in none, two and two of the nine writes of a pass.
* **The second try**: 11 writes needed one. 7 then fit; 4 did not, and in 3 of those it was larger than the first.
* **Issue 57** fit on every pass; its R-15 refusal did not recur. No issue is unfit, and six are stable.
* **The pass rule and chance**: the rule allows no size refusal, and two of these three passes had one, as did R-14 and R-15. That is
  four of five runs of the same writer, so a single run fails or passes on this condition largely by chance. Five runs are few.
* **Section 38's decision**: its cases were refusals spread across issues, on one or two, or none. Three issues, all in tools, plus
  R-15's two in gateway, is nearer to spread: section 37's item 2. Four of 27 is too few to call tools worse than gateway.

What is proposed, for the person: section 37's item 2, aimed at the second try, since 7 of 11 already fit and 3 of the 4 failures grew.

## 40. The refusal says what to do *(design, 2026-12-02; proposed, nothing built)*

The person chose section 39's proposal. Measured first, without a model, on the requests of R-14 to R-16 (`cancho-build` of R-15).

**Why requests are refused twice** (`spike/r6/run12/`):

1. **A request whose backticks name nothing is read word by word.** The builder takes the declarations named between backticks; if none,
   the files named there; if none, *every word of the request* (`src/selection.cho`, `select`), so `line`, `read` and `before` select the
   functions of that name. In R-14 to R-16 nine refused tries were read that way (their
   refusal has no list); a try that fits prints nothing about it, so how many of those were is not known. Of the seven requests refused on both
   tries (tools 69 in R-14; gateway 57 and 71 in R-15; tools 68 twice, 69 and 70 in R-16), six ended that way: only tools 68's in pass 2
   did not.
2. **The instruction leads there.** The refused writer is told to keep only a few names between backticks. Several then kept none, or only
   spans that name no declaration (`"path_truncated":true`), and gateway 57's were code spans, which the runner's `unquote` strips. Nothing
   tells the writer that no name means every word.
3. **The list misranks.** It gives each name's size *selected alone*; a file between backticks is not read at all when a declaration is
   named. In the six refusals checked (`loo.tsv`) every file listed, up to 538,749 bytes, saves **0** when dropped, and so do names another
   span repeats (`next`, `lines.next`). The spans that cost most are often flags: `--count-lines` (by its words, it seems; not traced), 40,493 to 125,318 bytes.
   In five of the six, dropping one listed name makes the request fit.
4. **A fitting set exists.** With the request's own function names put back between backticks, in order, each kept while the whole fits, all
   nine word-by-word tries fit (`cf.tsv`, 343,965 to 397,321 bytes). This is partly by construction (a name is kept only if it fits), and
   the sets hold common words (`line`, `before`), so it shows room, not that such a set is the right one.

**The change**, in the builder's refusal (`selection.name_costs` and the `bundle-too-large` line) and the runner's retry text:

1. **Word by word is said.** When the request was read by its words, the refusal says: no name between backticks is a declaration or a
   file, so every word was read; put the functions to change between backticks.
2. **What each name saves, not its size alone**: for each name, the bytes the selection loses without it, largest first, at most twelve,
   names that save nothing left out and said as a count. Each costs one selection; the builder already makes one per name.
3. **The functions that could be named**, for a word-by-word request: the functions whose names the request writes, most-named first, at
   most twelve, without choosing a set, because 4 above shows a greedy set is full of common words.
4. **The retry text** (`run.sh`): "keep between backticks the function to change" gains "at least one", and "a name that saves nothing
   does not matter".

Not changed: the fallback to words, which a request from a person with no backticks relies on (removing it was not measured), the limit, and `unquote`. What counts as a size refusal is unchanged, so the rule of section 26 is not loosened.

**How it would be measured**, fixed here:

* **Without a model**: the 25 refused tries of R-14 to R-16 are run again through the new builder; the size and the verdict must be as
  before, only the message differs. A mutant test for each part of the message.
* **R-17**: section 38's three passes again with the new builder and retry text, about $0.65. Reported: how many second tries fit
  (R-16: 7 of 11), how many are read word by word (R-16: 3 of 11, all refused), and how many writes end refused (R-16: 4 of 27). Numbers,
  not a pass: with 11 second tries a difference of one or two is not evidence. The word-by-word count is the direct test of item 1.
  *(Wrong: the runner asks twice, so a message about a second try reaches no writer. Items 1 and 3 of the change reach one only when its
  first try is read word by word, which no first try of R-17 was. Section 41.)*
* **Not tested by R-17**: whether a narrower request is still a right one. Only a benchmark with builds tests that.

**Built and replayed before R-17** (2026-12-02; cancho-code `r17-refusal`, `run13/binaries.txt`, `run13/replay.tsv`): all 62 selections of
R-14 to R-16 (the 25 refused tries and the 37 that fit) keep their size and verdict; the message differs. The word-by-word functions are
mostly common words (`line`, `tool`, `text`), as item 4 of the causes says, though the one to change is often among them. The retry text
of `run.sh` is changed as item 4 of the change says. R-17 is three passes of `run.sh` with `NOBUILD=1`, as section 38, into `run13/`.

## 41. R-17, measured: the message does not help *(2026-12-02; `spike/r6/run13/`)*

Three passes, 27 writes, $0.63 **[m]** (`run13/pass1..3`, `run13/selections.tsv`). No write stopped on the network.

| | R-16 | R-17 |
|---|---|---|
| first tries refused | 11 of 27 | 10 of 27 |
| second tries that fit | 7 of 11 | 4 of 10 |
| second tries refused, read word by word | 3 | 6 |
| second tries refused, names between backticks | 1 | 0 |
| writes refused in the end | 4 of 27 | 6 of 27 |

The six: tools 68 in all three passes, tools 69, gateway 66 and gateway 71 once. Gateway 57 fit on every first try. The numbers are too few to
say the message makes things worse; they give no sign that it helps.

* **The retry over-strips.** All ten second prompts had "the function to change (at least one, always)". Four second tries kept a name and
  fit; six kept none that counts (`run13/pass*/*/reply2.txt`): no span at all in three, spans that name no declaration or file
  (`path_truncated`, `!count_all`) in two, only code spans, which `unquote` strips, in one.
  The assistant's retry text also told the writer to drop backticks of the names that save most; whether that fed it is not known.
* **What this run could not test**: items 1 and 3 of the change (section 40, corrected there): the runner has no third try. Items 2 and
  4 were shown to ten writers.

**A mechanical narrowing, measured without a model** (`run13/drop.tsv`): keep the writer's first request and, in what the builder
selects by, drop the backticks of the biggest saver, again, until it fits. Of the 28 first tries refused in R-14 to R-17, 25 have a name
between backticks that counts and **all 25 fit** (at most three drops, most with one); the 3 read word by word have nothing to drop. No model, no
second try, and the text of the request is the writer's. **What it does not show**: that the shown code is enough. The dropped name is at
times one the change needs: `apply`, the function tools 69 changes, in one R-17 case; `log_end` or `head_ready` in gateway 71's. The
function is then only a signature, and the builder adds it back on `item-not-shown` if the selection still fits, which costs an attempt.

## 42. What changes next *(proposed, not decided)*

1. **The builder narrows, instead of the writer**: section 41's drop, in the builder's selection, where the request names more than
   fits. Design question: what not to drop, so as to keep what the change needs (a name the request writes in its "Exactly what to change"
   part, or the function a fenced block quotes). To be measured on the 25 requests, then by builds (a benchmark), because only a build
   says whether the shown code is enough.
2. **cancho-code#140** (section 40's message): measured as no help to the writer. It still says truer things than the list it replaces,
   to a person too; whether it is merged is the person's.
3. **Word-by-word first tries** (3 of 28) have nothing to drop and are still refused.

## 43. The builder narrows *(design, 2026-12-02; proposed, nothing built; `spike/r6/run14/`)*

Section 42's first item. Its design question, what must not be dropped, turned out to be the smaller half: most of what is too much is there
by accident, and needs no choice.

**The cause [m].** The selector reads the *words* of what is between backticks, not the names. `` `--count-lines` `` selects every
declaration called `count`; `` `--root` `` those called `root`; `` `manifests/replace.authority.json` `` those called `authority`;
`` `harness.run` `` and `` `buffer.drop` `` (a Python helper, the standard library) any of the repository's own `run` and `drop`. A writer that
marks a flag or a file as code, as it should, pays for declarations it never meant.

**The design.** Only when the selection is over the limit at level 1 and at least one span is read as a name; a request that fits today is
selected byte for byte as today.

1. **Names read as names.** A span names declarations only when all of it is a name of 4 bytes or more: `NAME` or `MOD.NAME` (only in a
   module whose last part is `MOD`), either one followed by `(...)`, or after `fn` or `pub fn`. Flags, paths, fields of an answer and lines of code
   name nothing. The seeds' neighbours are as today.
2. **Then drop.** While still over, leave out the name whose removal makes the selection smallest (a tie: the first in byte order), with
   its neighbours, never the last one, never a name of `--touch`. A dropped name that another seed refers to is still shown, as a neighbour.
3. **Still over, or nothing is a name under 1: refuse**, with today's message. The three requests read word by word stay refused.
4. **It is said.** A `[CHANGE_NARROWED]` line gives the size before and after and the names dropped, in the run's output and for the person;
   the dropped names' bodies are in `bundle.hidden`. A change that needs one is `item-not-shown`, and the next attempt is shown it by `--touch`
   (the existing path), with another name dropped in its place. Not a new refusal.

**Measured, without a model [m].** The selector was ported to a Python oracle (`port.py`); its size is the builder's on all 68 selections of
R-14 to R-17 read by name. What an issue's change needs is taken from the accepted builds and hand changes: the functions they changed (one
function, for most), and the functions those call. First tries:

| rule, over the 25 refused that have a name | fit | changed functions all shown | and every function those call |
|---|---|---|---|
| section 41's drop of spans | 25 | 25 | 19 |
| keep each name, leave out neighbours of the heaviest | 25 | 25 | 15 |
| step 1 alone | 18 | 18 | 18 |
| **steps 1 and 2** | **25** | **25** | **20** |

Step 1 alone costs nothing of what was needed, in any request: in the 43 that fit it also shows the same changed functions and the same
callees as today. The seven that need step 2 are gateway 71 five times (`log_end`, 41 or 42 of the 57 callees shown), gateway 66 (`drop_session`,
`status`, `rule_count`; all 3 shown) and tools 68 (`body`; all 14 shown). The R-14 gateway 71 request showed 41 of 57 callees and its
build was refused, for other reasons or not is not known here; so the 57 is where step 2 is least certain.

**Adds to section 41** *(2026-12-02)*: the dropped `apply`, tools 69's target, was still shown, as a neighbour, with 3 of the 46 functions it calls. Under this design `apply` is not dropped and all 46 are shown.

**What this does not show.** The rules were chosen on the same 25 requests they are measured on. They come from six issues
(gateway 66 and 71, tools 67 to 70), and the needed functions are known only where a build was accepted. That the code is shown does not make the build right.

**Built as** `selection.narrow` in cancho-code, on top of alpibrusl/cancho-code#139 (independent of #140, whose message remains for what is still
refused); mutants for each clause of step 1, the order of 2, `--touch` kept, the last name kept, and fitting requests unchanged; the 68
selections replayed against the oracle.

**R-18, proposed.** First the 25 refused first requests, as written, through the builder with no writer, one build each. Then the rule,
to be committed before the run: at least 18 of 25 builds accepted and done by the hand tests (section 26's judging); none wrong; tools 67 to 70
at least one each; and no final failure that is `item-not-shown` or `bundle-too-large`. Expected cost, at R-14 and R-15's $0.02 to $0.17 a build:
about $1.50, stopped at $4. A pass on these says the shown code is enough; only fresh issues say it generalises, so a writer run on issues not in this
set is what would follow before anything is claimed for the pilot.

## 44. R-18's rule *(committed before the run, 2026-12-02)*

The builder of section 43 is built (cancho-code branch `r18-narrow`, `selection.narrower`). Replayed on the selections of R-14 to R-17: the 58 tries
that fit are the same bytes of `bundle.src` and `bundle.files`; the 25 first tries refused with a name are narrowed to the oracle's size and names;
the 15 others refused stay refused, and one second try now fits. The slowest selection took 1.0 s. Found while building: section 43's "never the last"
is not a separate rule (leaving out the last leaves no seed, which is refused), so there is none.

**A limit of step 2, found by a test that failed:** it looks one name ahead. Two heavy names of one file each save little alone, so a light name
elsewhere can go first; a fixture (`double`, and two names of another file) was refused though leaving out those two would have fitted. It did not
happen in the 25.

**The run** (`spike/r6/build18.sh`, `run14/cases.txt`): each of the 25 refused first requests, as it was written, built once, by the narrowing
builder, in a scratch company made as in R-15. No writer. The model, compiler, audit, forge, workers and agent are R-15's.

**The pass rule**, all of: at least **18 of 25** accepted and done (the hand check passes; for gateway 71, whose hand unit test is not
comparable, the hand e2e test passes on the built tree, as in R-11); **none wrong** (accepted, and the behaviour the issue asks for is not
there by the hand check or, where the hand check is not comparable to what the request asks, by a reading, labelled as the assistant's);
each of tools 67, 68, 69 and 70 done **at least once**; and **no** build that ends refused with `item-not-shown` or `bundle-too-large` as its last
error. Ceiling $4. What a failure says is not decided here beyond this: a build that ended for want of shown code is the narrowing's fault; one
that ended otherwise is compared with the issue's builds in R-14 and R-15.

## 45. R-18, measured: the rule passes *(2026-12-02; `spike/r6/run14/`)*

**25 of 25 accepted, 25 done, none wrong; $0.69 [m]** (no writer). 20 pass the hand check; the five of gateway 71 fail its unit test to compile,
as R-11's did (`line_full` with an argument the hand change added), and pass the hand e2e test and their own tests (`builds/*.e2e`). The same e2e test fails
on the unchanged base (`gateway-71-control-base.out`), so it can tell. Tools 67, 68, 69 and 70 are done 3, 7, 5 and 4 times. No build ended refused.

| | builds |
|---|---|
| passed at the first attempt | 16 |
| at the second | 7 |
| at the third, the fourth | 1, 1 |

Of the nine that needed more than one, five failed only on the tests they wrote, and **four had an attempt refused `item-not-shown`**, in every
one for five or more functions of the target's file, which the change does not touch (tools 67, 69 twice, 68 once): the assistant's reading is that the model
sent the whole file back, stubs included, rather than lacking something. All four then passed. Gateway 71, where the narrowing
shows 41 or 42 of 57 callees, had none.

**Found by the way, not by the narrowing.** In those four the second `[CHANGE_SELECTION]` line is absent, so the widened selection did not fit and the
attempt was shown what the first was, though the refusal says "it is shown in the next attempt". The names `tool`, `built`, `main` and `body` are of many
files, and `--touch` is by name only. The narrowing does not drop a name of `--touch`, so it cannot help there. The path existed before; whether it happened
in earlier runs was not checked.

**What this does not show.** The requests are the 25 the rules were chosen on, from six issues the builder has seen before, all with small targets
(one function for most). One build each, so not how often a build passes. It shows that the code left by the narrowing was enough here; that it generalises
needs issues outside this set. The binary is cancho-code ce300b8, whose local gate had passed; its CI had not run. The later commit on the branch moves
the writing of a selection into one function, with the 25 narrowings and the 58 unchanged selections the same; it was not built with again.

## 46. What changes next *(proposed, not decided)*

1. **Merge cancho-code #139 and #141**, if the person agrees. #140 is independent, and weaker now: the message reaches only what is still refused.
2. **Name the file when widening** (`--touch PATH:NAME`), so that a retry after `item-not-shown` adds the file's functions, not all of that name.
3. **A run on issues outside this set**, writer and builder, before the pilot is told the size refusals are gone.

## 47. A retry is shown the function alone *(2026-12-02; cancho-code `r19-widen`; `spike/r6/run14/widen.py`, `rewiden.py`)*

Section 46's item 2, built. The readings here are the assistant's, not a person's.

**What was wrong.** A change to a function whose body was not shown is refused as `item-not-shown`, and the refusal says the function "is shown in the next attempt". The builder added the function's bare name to the names of `--touch` and selected again. A name is not a function: `tool`, `built`, `main` and `body` are declared in many files of cancho-tools, every one became a seed, and every seed brought its near step. When that did not fit, the selection stayed as it was, and nothing said so. In R-18 four builds had a first attempt refused this way (tools 68 and 69 of R-16's third run, tools 67 of R-17's first, tools 69 of R-17's third), and in all four the second attempt was shown the same code. They were accepted in the end, on attempts two to four, by the model sending less.

**Section 46's proposal was not enough.** It said: name the file. Measured before anything was built, with the selector's oracle (`widen.py`, limit 400,000):

| build | first selection | by name: declarations, bytes narrowed | by file and name: declarations, bytes, narrowed | by file and name, nothing near them |
|---|---|---|---|---|
| R-16.3 tools 68 | 330,999 | 39, 432,839 | 5, 492,877, 423,629 | 343,420 |
| R-16.3 tools 69 | 377,896 | 54, 436,552 | 8, 526,212, 404,140 | 383,478 |
| R-17.1 tools 67 | 267,005 | 55, 471,157 | 6, 523,519, 445,483 | 286,379 |
| R-17.3 tools 69 | 311,297 | 70, 569,423 | 10, 551,598, 477,357 | 348,639 |

Naming the file takes 39 to 70 declarations down to 5 to 10, and still none of the four fits, narrowed or not: the near step of five functions is what costs. Shown alone, all four fit.

**The rule.** After `item-not-shown`, each function the refusal names is added as `PATH:NAME`, and a declaration added so is shown in full **with no near step**: it is not a seed. The reason it may be alone: the model has already written a change to it, so what it asked for is that body, not its neighbours. If the selection with them is still over the limit, the selection is kept, the run says `[CHANGE_SELECTION]<TAB>kept`, and the feedback ends: "Those functions are still not shown: with them the code is over the limit. Send only the items you change, and none whose body says `// body not shown`." The names of `--touch` on the command line are unchanged.

**Measured with the builder itself** (`rewiden.py`: R-18's four first selections again, the first reply a stand-in that sends back the same functions R-18's model did, no model called):

| build | builder | first selection | second selection | of the refused functions, shown in the second |
|---|---|---|---|---|
| R-16.3 tools 68 | before (ce300b8) | 330,999 | none | 0 of 5 |
| R-16.3 tools 68 | after | 330,999 | 333,104 | 5 of 5 |
| R-16.3 tools 69 | before | 377,896 | none | 0 of 8 |
| R-16.3 tools 69 | after | 377,896 | 381,070 | 8 of 8 |
| R-17.1 tools 67 | before | 267,005 | none | 0 of 6 |
| R-17.1 tools 67 | after | 267,005 | 268,993 | 6 of 6 |
| R-17.3 tools 69 | before | 311,297 | none | 0 of 10 |
| R-17.3 tools 69 | after | 311,297 | 319,808 | 10 of 10 |

The stand-in's first attempt was refused for the same functions as R-18's in all eight runs. The builder's second selections are 10,000 to 30,000 bytes under the oracle's last column: the oracle added the functions to the first selection as it stood, the builder selects again and narrows again. The oracle was the estimate; these are the numbers.

**Checked.** cancho-code's gate with a new section (two functions of one name in two files: the refused one shown, the other and its neighbours not; with a `--select-from` list; a function too big to add: the selection kept, said, the model told); 8 new mutants, and with the `narrow`, `never-widened` and `blind` ones 27 run, all red (the other 139 left to CI); the 99 first selections of R-14 to R-17 replayed with the same bytes as before.

**What this does not show.** No model was called. That a model shown the functions changes them rightly, and that builds take fewer attempts, is not measured: R-18's four were accepted without this. A function too big to add is still not shown, and only told. Section 46's item 3, a run on issues outside this set, stands.

## 48. R-19: issues the design has not seen *(designed 2026-12-03; the set and the rule fixed here, before the run; `spike/r6/run15/`)*

Section 46's item 3. Every run so far used the nine issues of section 6, and every change since R-6 was designed on them: R-18's 25 of 25
were the requests the narrowing rules were read from. R-19 asks the question those runs cannot: does the writer with today's builder do an
issue neither was shaped on? The readings here are the assistant's, not a person's.

**Where the issues come from.** The two repositories have too few open issues that fit: read 2026-12-03, the gateway's open ones are a
pin bump, CI, the generator, or more than one slice (#65 and #37 are the live lane's and decline, sections 30 to 36), and the tools' are
benchmarks and a new feature. So the set is **new defects**, found for this run:

* Two agents (this assistant's model, one per repository) read the code and the documents at the pilot's checkouts (gateway `816c9f0`,
  tools `ddf917e`) and were asked for small defects, each with a test that fails for the reason claimed and a report "as an outside
  reporter would write it": what happens, how to see it, what the documents say, done when. They were **not** shown this document, the
  rules sheet, the writer's instruction, or any request; they were told not to write the fix and not to name their test in the report.
* They returned 14 (tools 9, gateway 5). The assistant ran each test alone on the base: all 14 fail (`run15/proofs/*.base.out`), and
  through the judge with a patch that changes nothing all 12 of the set say `HAND fail` (`run15/control-base.txt`).
* **Two are left out, before the run, for one reason**: tools 03 and 04 have the cause of tools 02 (a path taken from the whole
  `--flag=value` argument), and a fix of one may fix the others. Nothing else was left out, and no report was edited.

**The set**: twelve issues, `spike/r6/set19.tsv`, texts in `run15/issues/`, tests in `run15/proofs/`.

| id | the defect, in a line | the test |
|---|---|---|
| gateway 01 | a `504 timeout.total` is written again and again while the client stays (about 180,000 copies in 2 s) | e2e, a deployment with a short total timeout |
| gateway 02 | every WebSocket upgrade adds one to the upstream's retry counter | e2e |
| gateway 03 | the proxy listener's `405 route.method` has no `Allow` header | e2e |
| gateway 04 | an unmasked control frame over 125 bytes is tagged `ws.frame-mask`, against the documented order | unit, `tests/wsframe_test.cho` |
| gateway 05 | clients that stall their upload are counted as upstream failures and open the circuit | e2e |
| tools 01 | `jsonq --pointer` refuses a key with a pipe in it as a jq filter | conformance |
| tools 02 | `write --content-file=PATH` opens a file named `--content-file=PATH` | conformance |
| tools 05 | `archive create --as gz` with two paths prints receipts, then refuses saying nothing was read | conformance |
| tools 06 | `archive create` with a path named twice writes an archive `archive extract` refuses | conformance |
| tools 07 | `peek --bytes A:B` short of the end answers `eof: false` and no `next` | conformance |
| tools 08 | `peek --bytes A:B --count-lines` ignores the flag | conformance |
| tools 09 | a `path.*` error writes a non-UTF-8 path with U+FFFD, not `{"b64": ...}` | conformance |

**The run.** `run.sh` as in R-15 with two inputs more, both for the harness only: `ISSUES=run15/issues` (the issue's text from a file, as
`gh issue view` would give it: the issues are not filed) and a `hand` of `proof` (the judge copies the proof's test over the written
change, as it copies a hand change's test). Per issue: the writer once, with section 14's selection check and its one narrower try; for a `REQUEST`, two builds,
each judged. Binaries: `cancho-build` from cancho-code main at `1e81e88` (narrowing, and a retry shown the function alone: sections 43
and 47); the writer `ask`, Forge, its workers and the pilot's `cancho-agent` as R-15. `claude-haiku-5-5`. Ceiling: 6 US dollars.

**The rule**, fixed here:

* An issue is **done** when one of its builds is accepted and the proof's test passes on it; **wrong** when a build is accepted and the
  proof's test fails. Two reports say more than one answer is right (tools 06 and 08: do it, or refuse) and their tests take either. A
  build judged wrong is read once by the assistant against the report's "done when"; where the change does what the report asks and the
  test wanted something the report does not say, it is reported both ways and named as the assistant's reading, as section 30's were.
* A `DECLINE` is **not done**. Its reason is reported. Unlike section 6, a decline is scored: no person judged these doable, and the
  rule below is set with that in mind.
* A refusal for a rule on the sheet is the **writer's fault**. A request the selection check refuses twice (`unfit`), or a build refused `bundle-too-large`, is counted apart, as a **size
  refusal**, because it is what sections 43 to 47 say is gone.
* **R-19 passes with at least eight of twelve done, none wrong, no refusal the writer's fault, and no size refusal.**

**Why eight, and what a failure may mean.** Two thirds, as section 6. Not known and not checked: that each defect can be fixed inside
the builder's bounds (no new source file, the paths, one slice). No fix was written, by anyone. So an issue that is not built may be the
issue's doing and not the writer's or the builder's; the rule counts it against them all the same, and the reading after the run says
which it was, issue by issue. Passing is therefore the stronger result, and failing does not by itself say the design is wrong.

**What R-19 cannot show.**

* The reports were written by a model that had read the code. They name the documents, the behaviour and often the function at fault,
  which is more than many issues a person files will say. A vague issue is not in this set.
* The defects are the kind a reader of code finds: a contradiction with a document. No feature, no refactor (the writer's kinds `feature`
  and `refactor` are not measured here).
* Two repositories, the pilot's, the ones every earlier run used. The code is not new to the design even where the issue is.
* Twelve issues, one writer call each: section 39 measured the writer's variance alone, and one call is one draw.

**After.** Whatever the count, the numbers are recorded with each written request and each patch. If it passes, the person decides
whether the writer is built into Forge (section 32's decision was made for the nine issues, not for these). The fourteen defects are real
whatever the run says; whether they are filed as issues in the two repositories is the person's decision, apart from the run.


## 49. R-19, run *(2026-12-03; `spike/r6/run15/out/`; the rule is section 48's, pushed before the run)*

**R-19 passes, at the least the rule allows: eight of twelve done, none wrong, no refusal the writer's fault, no size refusal.** The
readings below are the assistant's; no person has read the patches. Model `claude-haiku-5-5`, the builder built from cancho-code main
`1e81e88` (`binaries.txt`), $1.41 of a $6 ceiling ($0.25 the writer, $1.17 the builds).

| issue | writer | build 1 / build 2 (attempts) | proof's test | counted |
|---|---|---|---|---|
| gateway 01 | request | stuck (4) / stuck (4) | - | not done |
| gateway 02 | request | accepted (2) / accepted (2) | pass, pass | done |
| gateway 03 | no request: the reply was cut at 16,000 output tokens | - | - | not done |
| gateway 04 | request | accepted (1) / accepted (4) | pass, pass | done |
| gateway 05 | request | accepted (2) / accepted (2) | pass, pass | done |
| tools 01 | request | accepted (1) / accepted (1) | pass, pass | done |
| tools 02 | request | accepted (1) / stuck (4) | pass | done |
| tools 05 | request | stuck (4) / stuck (4) | - | not done |
| tools 06 | request | stuck (4) / stuck (4) | - | not done |
| tools 07 | request | accepted (2) / accepted (3) | pass, pass | done |
| tools 08 | request | accepted (1) / accepted (3) | pass, pass | done |
| tools 09 | request | accepted (1) / accepted (1) | pass, pass | done |

Fifteen builds were accepted and the proof's test, which neither the writer nor the builder saw, passes on all fifteen. No build was
judged wrong, so none was read against its report; the fifteen patches are in `out/<issue>/co.patch` and `co2.patch`, unread.

**The four not done, and whose doing each is.**

* **tools 05 and tools 06: the builder's rule, and no request could have passed it.** `tools/archive/archive.cho` has 2,449 lines at
  the base. The builder refuses a file that is over 2,000 lines and grew (`file-too-long`), and says "split it", which the builder may
  not do: it may not create a source file. Thirteen of the sixteen attempts on the two issues were refused for that (seven of eight
  on tools 05, six of eight on tools 06) and the other three failed the build's own test. A fix that adds no line to that file would pass; none was found. The rule is not on the writer's sheet (`spike/r6/rules.txt`
  has no line about it), so this is not counted the writer's fault; a writer that knew the rule could only have declined. Every bug
  in a file already over the limit meets this.
* **gateway 01: the builder did not find the fix.** The request asked for a script test with three cases; in eight attempts over two
  builds the first case passed and the other two (the connection closed within the linger time; `bytes_out` in the access log) never
  did. Whether the request's "exactly what to change" was wrong or the model could not carry it out was not read.
* **gateway 03: the writer gave no request.** Its reply was cut at the 16,000 output tokens `ask` allows (168,275 tokens in). The reply
  is not kept, so what it was writing is not known. This is the writer's failure, of a kind section 48's rule did not name: the rule
  counts as the writer's fault "a refusal for a rule on the sheet", and there was no request to refuse. It is counted not done and
  said here so the pass is not read as "the writer failed nowhere".

**What the run shows about sections 43 to 47, with a writer and a model for the first time.**

* Seven of the eleven requests were over 400,000 bytes at the first selection (404,983 to 720,379) and were narrowed to fit (112,598
  to 370,801). Before cancho-code PR 141 each would have been a size refusal. Four of the seven were done.
* An `item-not-shown` refusal happened in five builds (both of gateway 02, the second of gateway 04, tools 02 and tools 07). Each time
  the next selection was larger by 1,639 to 17,569 bytes and fitted, and no run said `kept`; four of the five passed on the very next
  attempt and the fifth (tools 02) failed its tests in the remaining attempts. Section 47 had only the replay. The margin was small
  once: gateway 02's second selection was 399,508 bytes of the 400,000 allowed.

**What R-19 does not show** is in section 48 and stands: reports written by a model that had read the code, defects of one kind, two
repositories, one writer call each. And one more, from the result: eight is the minimum. One fewer done and it fails, and one call per
issue is one draw (section 39).

**Open, each the person's decision.**

1. The 2,000-line guard: a file over the limit can take no fix that adds a line, and the message asks for what the builder may not do.
   The choices are to let a bug fix grow such a file by a bounded amount, to let the builder create a source file, or to split the long
   files by hand first. Nothing is changed here.
2. The writer's output limit, and keeping a cut reply so the next one can be read.
3. Building the writer into Forge (section 32's decision was for the nine issues).
4. Filing the fourteen defects as issues in the two repositories.

## 50. Why the writer's reply was cut, and one more try at twice the bound *(2026-12-03; `spike/r6/run16/`)*

Section 49 left gateway 03 without a request: the reply was cut at 16,000 output tokens and was not kept. Readings are the assistant's.

**What was measured** (`run16/calls.tsv`; three calls on gateway 03's prompt and one on a short prompt, about $0.08).

* **The bound is spent on thinking, not on the request.** The eleven requests of R-19 are 2,581 to 6,211 bytes of text, and their calls
  used 2,823 to 11,853 output tokens: the text is an eighth to a third of what is counted, at roughly four bytes a token. The model thinks before it writes, and the worker
  (`spike/r6/ask.cho`) sets neither `thinking` nor `effort`, so the thinking counts against `max_tokens` and is the model's to size.
* **Gateway 03 is not a longer request.** The same prompt asked again gave a request of 6,281 bytes for 9,820 output tokens
  (`run16/gateway-03.second-draw.reply.txt`; not built). The first call was the same input and ran to the bound. One draw of thirteen
  was cut; a second (tools 02, 11,853) came within a third of it.
* **A call cut with the bound forced to 300 has no text at all**: all 300 tokens were thinking. So what R-19's cut reply held, if
  anything, is still not known.

**What is changed, in the spike only.**

1. `run.sh` asks once more with the bound doubled (32,000) when the reply was cut. Both calls are paid for and counted
   (`usage.cut.jsonl` keeps the first). Checked by forcing the bound to 300 (`MAX_TOKENS=300`): two calls, at 300 and 600, both cut,
   the issue counted malformed, $0.034105 counted, which is the two calls' sum. cancho-code's own agent does the same for its replies.
2. `ask.cho` keeps the text of a cut reply as `reply.cut.txt` (never `reply.txt`, which a caller takes for a whole answer). Checked with
   a prompt that asks for a long list: 218 bytes kept, no `reply.txt`.

**Not measured.** That the second try at 32,000 gives a request where the first was cut: no cut happened again at 16,000 to try it on.
Lowering `effort` was not tried either; it would cost less than a second call but changes what every request is written with, and R-19's
count was got without it.
