# Specify's notes: the keyboard driver's pure module `kbd_drive`, seven steps

Requests `01.md` to `07.md`, each with its test shown in full (`tests/kbd_drive_stepNN_test.cho`). Made from
`os-kbd-drive/docs/keyboard.md` section 9.2 (with "Settled after the Cut's questions") and `../cut.md`.
Nothing was built by a builder. No step was re-cut.

## Sizes (bytes; refused over 12,000, aim under 9,000)

| request | bytes | adds |
|---|---|---|
| 01 | 5,951 | `inside` (not public), `room`, `most`, `begin`, `word` |
| 02 | 9,096 | `switch`, `lost`, `set` |
| 03 | 7,630 | `found` |
| 04 | 9,234 | `flags` (not public), `next`, `due`, `lamps` |
| 05 | 8,409 | `lose`, `fault` (not public), `received` |
| 06 | 11,693 | `answered` |
| 07 | 6,885 | `setup`, `asked` |

02 and 04 are a little over the aim; 06 is 307 bytes under the bound. About 5,600 bytes of 06 are its test.
Nothing of 06's meaning was cut to fit; if the check counts differently and refuses it, the place to take
bytes from is the test's first function, not the table.

## What was checked, and how

* A reference `kbd_drive.cho` written from 9.2 alone (in `kbd-run/specwork/drive/src/`, not in `spec/`),
  compiled with the pinned compiler `cancho-d44389e2`.
* Each request's test was taken back **out of the request's own text** and run against the reference with
  `cancho test --std`: 7 files, 18 test functions, all pass. `cancho fmt --check` passes on the seven.
* Every row of every example table is an assertion of that step's test, except five rows, which were run
  apart against the reference (`set(.., 15, 0)`, `next` in state -9, `due` at 2^62 + 1, `received` with
  word 11 at 1,000,000,000, `asked("usb keyboard layout", 19)`): all as the tables say.
* By script: each test calls only functions of its own step and of the steps the cut says it needs (06
  calls `next`, `lamps`, `due`, `received` of 04 and 05; 04 and 05 never call `answered`); every public
  function of a step is called by its test; no carriage return in any file; before "## The test" the only
  lines that begin `fn ` or `pub fn ` are the signatures of the functions that step adds.
* NOT checked: that the tests fail on an empty or wrong build (no mutants were run); `forge feature check`
  itself was not run.

## For the check: lines that begin `fn ` inside the shown tests

Each shown test has helper functions and `fn test_...` lines of its own: `same` (all seven), `fresh` and
`fill` (02), `reading` (05), `at_state` (06), `n_of` (07). None has the name of a function of the module.
If the check reads those lines as functions the request adds, that is what they are (functions of the test
file), but say so if it trips.

## Decided

1. Tests keep two slices of 22 words, the block at place 3 in both, and compare the whole slices after
   calls (`same`): a word written outside the block, or one the rule did not name, fails. States are reached
   by writing words after `begin`.
2. `flags(d, at)`, a fourth function that is not public, is added in step 04 and named again in 06, so that
   the two steps read word 7 one way. The design names three; this one is mine (see question 1).
3. Signatures of the three the design names without types: `inside` answers `bool`; `lose` answers `int`
   (always 0); `fault` answers `bool` (whether it ended).
4. Order of checks where the design gives none: the block's place first, always; in `switch`, `on` judged
   before the state; in `set`, one refusal -2 for a wrong `which` and for a wrong value.
5. `found`: `m` is not read and its length not judged before the design's "len(m) < 5" rule, so a short `m`
   with `n` of -1 answers 2. That is the design's order, said outright.
6. `answered`, action 5 with an answer of 0: word 8 is not put back to 0 (the design: "a good report puts
   the count back").
7. `asked`: rule 7 needs 13 bytes or more; `usb keyboard ` alone (13 bytes) is 7; `usb keyboard` followed
   by anything but a space is 0.

## Unsure: the design does not say (also sent as questions)

1. **Word 7 when it is not 0 to 15.** The flags are bits of a word a test (or a fault) may fill with any
   number, and "no trap on any numbers" needs a rule. Written: such a word is read as 0, and the next write
   of a flag writes from 0. If Design wants another rule, 04 and 06 change (rule and tests' edges only; no
   shown example has such a word).
2. **`fault` when word 8 is not 0, 1 or 2.** Written: under 3 it is raised by 1 (a negative word too); at 3
   or more it is left and the keyboard ends. "At 3" in the design is read as "3 or more".
3. **What `setup` answers when it wrote.** The design gives only its -1. Written: 0.
4. **`lost` from state 6** (ended) makes the state 1, looking: the design says "any other", and it is
   written so; but an ended keyboard is then looked for again without a person turning it on.
5. **`due` asks only "not equal"**: a clock that went back is due. As the design's words; said in 04.
