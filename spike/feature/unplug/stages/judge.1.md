# A keyboard that goes and comes: the judge's examples and held-out tests

**Status (2026-12-05): judged. Seven requests have their examples and their held-out tests; every check of this
stage held for 7 of 7 steps. Nothing is built; no request was given to a builder. No question was asked of
Specify.** Made from `spec/01.md` to `spec/07.md`, `stub/src/*.cho`, `set/cut.tsv` and `out/specify.1.md` alone
(the design, the cut's output and the checkout's `docs/` were not read).

## 1. What was made

| file | what |
|---|---|
| `judge/oracle.py` | the second implementation (Python, all 16 functions), the cases, and the generator of the files below; `python3 judge/oracle.py` makes them again byte for byte (tried: the same sums twice) and runs every check; it ends `checks: all held` |
| `set/issues/01.md` to `07.md` | each request unchanged (the file begins with the bytes of `spec/<step>.md`), then `## The test` |
| `set/proofs/kbd_watch_proof01..05_test.cho`, `set/proofs/usb_port_proof06..07_test.cho` | the held-out tests |
| `judge/ref/src/kbd_watch.cho`, `judge/ref/src/usb_port.cho` | a cancho module by the judge, from the requests, with a `// step NN` line over each function as the stub has. Not asked for by the order. It is there only so that the test files can be seen to PASS on a right module, and not only to fail on the stub. The builder must never see it. |

The scratch work is under `<scratch>/judge` (`stub`, `ref`, `toNN`, `beforeNN`); the oracle removes and remakes it.

| step | module | shown test (bytes, asserts) | my part of the issue | the issue | held-out test (bytes, asserts) |
|---|---|---|---|---|---|
| 01 | kbd_watch | 2,700, 17 | 2,924 | 6,301 | 14,810, 108 |
| 02 | kbd_watch | 2,462, 15 | 2,686 | 6,435 | 13,604, 85 |
| 03 | kbd_watch | 3,034, 19 | 3,258 | 8,087 | 24,280, 145 |
| 04 | kbd_watch | 3,037, 19 | 3,261 | 7,702 | 13,943, 92 |
| 05 | kbd_watch | 3,283, 20 | 3,507 | 8,859 | 36,279, 215 |
| 06 | usb_port | 1,975, 35 | 2,198 | 5,812 | 15,300, 269 |
| 07 | usb_port | 2,129, 37 | 2,352 | 7,329 | 30,598, 485 |

## 2. The checks, and for how many steps each held

Run by `judge/oracle.py` with the compiler and the forge binary of `in/places.md`, TMPDIR the scratch place.

| check | held |
|---|---|
| the shown examples, as the file the builder would write, compile against the stub | 7 of 7 |
| the held-out test compiles against the stub | 7 of 7 |
| the held-out test FAILS on the stub | 7 of 7 |
| the held-out test fails on a module that has the steps before it built and its own step still empty (not ordered; added) | 7 of 7 |
| shown test and held-out test PASS on the judge's cancho module, whole, and with only the steps up to its own built (not ordered; added) | 7 of 7, both |
| `cancho fmt --check` on the test file (shown and held-out; the files handed on are the formatted ones) | 14 of 14 |
| a test calls only functions of its own step and earlier ones (by the names it calls) | 14 of 14 |
| my part at most 4,000 bytes; the issue under 12,000 | 7 of 7; 7 of 7 |
| no string literal over 80 bytes, no run of one character over 20 (no test file holds a string literal at all) | 7 of 7 |
| `forge feature check <set>` | ends `valid: 7 steps` |

No step changes a function that exists, so "fails on the function as it is" did not arise.

Every answer and every "after" a request's own table states was written into the oracle as what the request says
(`want=`, `after=`) and asserted against the oracle's own answer: **every call of all seven tables agrees**.
The numbers Specify named to be met first all
agree: `root_ack(16646144)` 16646656, `root_ack(8388608)` 8389120, `root_says(737)` 1, `hub_says(259, 0)` 3,
`behind(255, 4, 17185, 255, 5, 344865)` 1, `behind(1, 1, 20, 1, 2, 20)` 0, and the two `tick` rows with word 0 of
-9223372036854775807 and 9223372036854775807. No request was found wrong.

One more look, not ordered and not kept as a file: 37 small faults were put by hand into the judge's cancho module,
one at a time (an end of a range off by one, `at + 8`, a word written that must stay, word 4 compared for word 3,
bit 16 for bit 17, `>=` for `>` in `behind`, and the like). **The held-out tests caught 37 of 37.** The shown
tests caught 35 of 37 (they do not see `verdict` clearing word 7, nor `root_a` of 256 taken): they are examples,
not the judge.

## 3. How the tests are made

* **kbd_watch, shown:** a slice of 14 words that all hold 7 and the block at 3, as the requests' tables. One helper,
  `holds(w, at, a, ..., h)`: the eight words are these AND every other word of the slice is still 7. Almost every
  assert is `answer && holds(...)`, so every word is read after every call. The test sets a word with `w[5] = 2;`.
* **kbd_watch, held out:** a slice of 20 words, word `i` holding `9000 + i`, the block at 5 (so a write to the wrong
  place is seen, and the places are not the request's); other slices of 0, 1, 7, 8, 9 and 20 words (the block at the
  last place inside). First the request's own table again on that slice, then more: every refusal, both ends of
  every range (`at`, `i`, `ms`, `state`, `now`, word 1 as the period, the cap), the largest and smallest numbers as
  arguments and as words, and the words that must stay holding numbers that would show a write.
* **usb_port:** asserts of one call each. Held out: the request's table, then one bit at a time over the whole word,
  mixes, numbers from a fixed generator, the ends of every range and the largest and smallest numbers; for `fate`
  180 pairs; for `behind` each of the six arguments at the ends of its range, every depth against every depth on
  one chain, one bit wrong in either route.
* A failing assert traps, and the compiler then names only the test function ("trapped: killed by signal 4"), not
  the line. The shown files have one or two functions for kbd_watch and one a function for usb_port, so the builder
  learns which function's examples failed and no more.

## 4. Two readings, and inputs without an answer, by step

No request left an input without an answer where a test needs one, and none contradicts another; so nothing was
asked. What follows are the places where a choice was made, each with a safe default.

**01.**
* The table's `begin(w, 6)` is made on the slice that already has a block at 3 (the two would lie over each
  other, and the row's "after" does not say what the whole slice holds then). My tests make the last place inside
  on a second slice of its own; no test of any step puts two blocks in one slice. The answer (0) is the same.
* `word` at a place that is inside but is not the test's block (`word(w, 2, 0)`) reads what is there: tested (the
  request's own row).
* `inside` is not public and is not called by a test: its rule is seen only through the others (`begin` at
  9223372036854775807, 9223372036854775800 and 9223372036854775799 and at the smallest number, on slices of 0 to
  20 words: the answer must be -1 and no trap).

**02.** Nothing chosen. A block not inside with a bad `ms` answers -1 (the request says so): tested.

**03.**
* `now` equal to word 0: not due (`now - word 0` is 0, below every `p`): by the rule; tested.
* Word 1 of exactly 10 and exactly 60,000 is the period itself; 9 and 60,001 are read as 250: tested at both ends.
* A state that is no state with a watch that would be due (word 0 is -1): 0 and word 0 not written: tested.
* A block not inside comes before a bad `state` and a bad `now`: -1: tested.

**04.**
* `n` equal to word 4 but not to word 3 is a number that moved (1, word 3 written): by rule 5; tested.
* A refusal with word 2 of 7 (not 0, not 1): word 7 only, word 2 stays 7: by rule 2 as written; tested.

**05.**
* `more` is not public and no test calls it. A builder that writes the cap inside `renewed` and `verdict` without
  a function `more` passes my tests; `forge feature check` is what looks at the names, not the tests.
* Word 6 or word 5 below 0 goes up by one (the smallest number becomes the smallest plus 1); above the cap it
  stays: as the request says of `more`; tested with the largest and smallest numbers.
* `verdict` with no base, or with word 3 equal to word 4, answers 0 for states 1 and 6 too: tested.
* The held-out test of 05 calls `saw` (step 04) and `fresh` (step 02) in one function, `test_flow`, as the kernel
  would. `set/cut.tsv` names only 01 beside 05; the check printed `05: kbd_watch, test calls 01,02,04` and
  `valid: 7 steps`. If the feature is ever built with 05 on a repository that lacks 02 or 04, that one function
  cannot pass. The shown test of 05 calls only `begin`, `renewed`, `verdict`.
* One case there goes past the request's words and is still the rule: the number moves (`saw` 9) and comes back to
  the number the last look was made at (`saw` 4): then word 3 equals word 4 and `verdict` answers 0, no look.

**06.** Nothing chosen. Either word of `hub_says` out of range answers -1 (both out too): tested. Whether bit 17 and
bit 0 of the second word are the right bits of the real hardware is not something a test of the request can say
(Specify's note, cut 6): the tests hold the request's bits.

**07.** Nothing chosen. `behind` refuses on any one of the six whatever the others are; a `route_a` longer than
`depth_a` answers 0; `route_b` is read only in its lowest `4 * depth_a` bits even when it is longer than `depth_b`
(the held-out test hands a 20-bit route with every `depth_b`): all by the request's words.

## 5. What would make a correct builder fail these tests

* **A word written outside the block, or a word of the block the request says is not written.** `holds` reads the
  whole slice after nearly every call. The requests say this of every function, so it is the rule, not an extra.
* **`inside` written with `at + 8`.** The held-out tests of 01 to 05 call with `at` of 9223372036854775807 (the
  shown test of 01 too): `at + 8` traps. The request of 01 says so; the requests of 02 to 05 give the rule again.
* **A signature that differs from the stub's.** The test files hand a slice they also read (`&!w` where the function
  writes); a test file was compiled only against the stub's signatures.
* **Arithmetic before the range is judged** in `usb_port` (the smallest number, -1) and a subtraction in `tick`
  before the two comparisons: the held-out tests go to the ends of the 64 bits.
* Nothing else is known. The tests need no function that the requests do not show.

## 6. Not done, not known

* Nothing was built by a builder; whether a small model writes the test file of a step exactly (lines up to 138
  bytes in 04, 130 in 03, 116 or less in the others; numbers of 19 digits in 01, 03, 04) is not known. `cancho fmt`
  does not break a long line, so the lines are as the oracle wrote them.
* The judge's cancho module and the oracle have one author and one reading of the requests. Their agreement shows
  that the test files are right cancho and that a module can pass them; it does not show the reading is right.
  What stands against a wrong reading is the requests' own tables, every row of which the oracle meets.
* That a test in another file cannot call `inside` or `more` was not tried; no test calls them.
* The time a held-out test takes was not measured; each ran in a moment.
