# The judge's list: `kbd_drive`, seven held-out tests

The tests are `../set/proofs/kbd_drive_proof01_test.cho` to `07`. `oracle.py` here writes them: it holds the
rules of docs/keyboard.md section 9.2 (K1 to K14 and both "Settled after ..." paragraphs) in Python, runs each
call there, and writes the call with the answer and the words after as one assertion. No number is copied
from a request's table. `ref/src/kbd_drive.cho` is the same design in cancho, written apart from the Python,
only to show the tests pass on an implementation and fail on changed ones. The Specify role's reference
(`kbd-run/specwork/`) was not read.

How a test is made. A slice of 22 words holding 9001 to 9022, the block at place 3 (also at 0 and 6, the
first and last places inside). A state is reached by writing the block's words (`load`, a helper of the test
file), never through another step; step 06 alone also calls `next`, `due`, `lamps`, `received`, which the cut
lists as its needs. After almost every call the assertion holds the answer AND `mix(d)`, one number made of
all 22 words: a word written outside the block, or a word the rule did not name, fails. Where it helps a
reader the changed words are also asserted by name.

| step | file | test functions | assertions | calls of the module |
|---|---|---|---|---|
| 01 | kbd_drive_proof01_test.cho | 5 | 119 | `room`, `most`, `begin`, `word` |
| 02 | kbd_drive_proof02_test.cho | 5 | 274 | `switch`, `lost`, `set` |
| 03 | kbd_drive_proof03_test.cho | 4 | 122 | `found` |
| 04 | kbd_drive_proof04_test.cho | 6 | 316 | `next`, `due`, `lamps` |
| 05 | kbd_drive_proof05_test.cho | 7 | 234 | `received` |
| 06 | kbd_drive_proof06_test.cho | 9 | 1,006 | `answered`; `next`, `due`, `lamps`, `received` in one function |
| 07 | kbd_drive_proof07_test.cho | 6 | 728 | `setup`, `asked` |

42 test functions, 2,799 assertions. The largest file is 167 KB; none has a carriage return. By script: each
test calls only public functions its own request shows, and (06) those of the steps the cut lists as its
needs; steps 02 to 05 call nothing of step 01, step 07 nothing of any other step.

## What each test holds

**01.** `room()` 118, `most()` 4. `begin` at places 3, 0, 6 and 5 and 1 over a slice of other numbers and
over a block holding the largest and smallest number: sixteen words exactly, nothing around them. `begin`
refused (-1, nothing written) at 7, 8, 21, 22, -1, -16, -22, the largest and smallest number and the two
next to them; on slices of 16 (places 1, -1), 15 and 0 words. `word` for every `i` from -2 to 17 and the
extremes, at three places, reading the largest and smallest number; 0 for a block not inside whatever `i`
is; on slices of 16, 15 and 0 words; and the six words `begin` wrote read back through `word`.

**02.** `switch` on from thirteen states (0 to 7, -1, 8, 255, both extremes) over a block of other numbers:
from 0 and 6 words 1 to 11 are 0 and the state 1, any other is left; on twice. For each state six other
values of `on` (-2, nothing changed) and off twice. At the first and last place. `lost` from the same
thirteen states, twice each, and with words 9, 11 and the settings at extremes (not written). `set`: each of
12, 13, 14, 15 with eleven values around both ends of its range; thirteen other `which` (0, 1, 7, 10, 11, 16,
17, -1, -12, 28, 268, extremes); in states 0, 5, 6, -1. All three on blocks not inside (five places, a
slice of 15), before any other argument is judged.

**03.** The order: a state that is not 1 answers -2 with a bad slot, `n` -1 and an empty `m`; a bad slot -3
before `n` of -1; `n` of -1 answers 2 and writes only word 10, with `kb` negative and `m` empty or short;
`n` or `kb` below 0 answers 0 with an empty `m`; then -4 for `m` of 4 and of 0 words, `n` and `kb` of 0 not
being below 0. Each of the five numbers just under and just over its range, far out, and at the extremes;
the address also at 0, 1, 15, 128, 144, 255, 257, 385. Taken: four keyboards with the numbers at both ends
of every range, words 0 to 6 by name, words 7 to 15 left; the next call refused; an `m` of six words; the
first and last place. Blocks not inside.

**04.** `next` in sixteen states (-9, 258, 261 and the extremes among them); writes nothing. `due`: the same
millisecond twice, a clock that went back, 2^62 and one under, 2^62 + 1, -1 and the extremes (not due, word 9
not written), word 9 holding extremes (only "not equal" is asked), nine states that are not 5. `lamps`: every
flags word 0 to 15 with `changed` 0, 1, 0, 2, -1; asked again; `changed` at extremes; flags words 16, 17, 18,
19, 31, -1, -2, 99, 255 and extremes read as 0 (settled 1), and the flag set from 0; ten states that are not
5 with four flags words. Blocks not inside, the first and last place.

**05.** A report: word 8 becomes 0 whatever it held (3, 7, -1, extremes), word 11 one more, and not raised at
1,000,000,000, one over, or the largest number; raised from 999,999,998, 999,999,999, a negative word, the
smallest number. Nothing came (0, -10) with five values of word 8. Lost (-1, -2) over four blocks, words 0
to 11 by name, word 9 and 11 at extremes left; then no longer reading. An error: nine answers (-3, -14, -16,
-11, -9, -4, -12, -100, the smallest number), three in a row, the third ends it and words 1 to 7 stay; a
report between errors puts the count back and "nothing came" does not. An error with word 8 at 0, 1, 2, 3,
4, 100, the largest number, -1, -5, the smallest number (settled 2). Ten states that are not 5 with eight
answers. Blocks not inside, the first and last place.

**06.** Refused: eleven states, four flags words, ten actions (0, 4, 6, -1 and extremes among them), every
pair that is not allowed, with an answer of 0 and (actions 1 and 5) of -14; the lamps' answer with a flags
word outside 0 to 15 (flag 1 is then not set). Actions 1, 2, 3: thirteen answers each (0, 1, 34, the largest
number, -16, -1, -2, -3, -10, -14, -15, -17, the smallest number) over several flags words and `lamps`;
action 3 with eighteen values of `lamps` (0 to 9, 15, 16, -1, -7, 256, 257, extremes) over four flags words,
with 0 and with -16; answered once, the same again refused. The lamps' answer: the thirteen answers over
seven pairs of flags word and word 8; 0 does not put the error count back; the third error ends it; lost
keeps word 11. A flags word outside 0 to 15: a flag set makes the word the flags alone; a call that writes
no flag leaves it. A whole life through `next`, `due`, `lamps`, `received`. Blocks not inside, the first and
last place.

**07.** `setup`: eight sets of bytes (0 and 255 in every place, each byte different, each pair's low and
high byte apart); `b` of 9 and `out` of 6 (the sixth word left); -1 and nothing written for `b` of 7 and 0,
`out` of 4 and 0, in eight pairings. `asked`: every `n` from -1 to two past the end for each of the seven
lines and three more; `n` at the extremes; every line one letter away from one of the seven (one up, one
down, a capital, `_`, at every place: 300 lines); forty other lines, each also at 12, 13, 14 bytes; a slice
of bytes with 0, 9, 160, 238, 245, 255 in it; an empty slice.

## Mutants

`mutate.py` changes the reference one place at a time (each number one up and one down; `<`, `<=`, `>`,
`>=`, `==`, `!=` exchanged; `&&`/`||`; `+`/`-`; `*`, `/`; `true`/`false`; a `!` taken away; a statement left
out; one letter of a command's text) and runs all seven tests on each. 685 made, 16 did not compile, 669 ran.

**656 of 669 fail a test. 13 pass every test, and each of the 13 changes nothing a caller can see:**

| mutant | why nothing changes |
|---|---|
| `flags`: `w < 0` to `w < 1`, and to `w <= 0` | a word of 0 answers 0 either way |
| `flag`, `zero`, `lose`: `return 0` to `return 1` | no caller reads the answer; none is public |
| `lose`: `zero(d, at, 1, 8)` from 0 | the state is written 1 straight after |
| `begin`: `zero(d, at, 0, 11)` to 12 | word 12 is written 1 straight after |
| `switch`: `zero(d, at, 1, 11)` from 0 | the state is written 1 straight after |
| `next`: `d[at] >= 2` to `>= 1` | state 1 then answers 1 - 1, which is 0 |
| `lamps`: "flag 1 not set" asked of flag 2 | setting a flag that is set writes the same word |
| `asked`: `n < 0` to `n < 1`, and to `n <= 0` | a line of no bytes is 0 by the last rule too |
| `answered`: `a > 0` to `a >= 0` | 0 made 0 |

By step, a mutant counted for every step whose function it is in (a helper for each step that uses it), and
killed only if THAT step's test fails, since a step's test runs alone:

| step | fail its own test | of | the rest |
|---|---|---|---|
| 01 | 52 | 54 | 2: `begin` and `zero` above |
| 02 | 110 | 114 | 4: `switch`, `lose` (2), `zero` above |
| 03 | 106 | 106 | |
| 04 | 94 | 104 | 5 above (`flags` 2, `flag`, `next`, `lamps`); 5 in `flag`'s taking a flag out, which no function of step 04 can reach (06's test fails on all five) |
| 05 | 100 | 103 | 3: `lose` (2), `zero` above |
| 06 | 211 | 223 | 8 above; 4 in `next`'s -1 for a block not inside, which `answered` never reaches (04's test fails on all four) |
| 07 | 101 | 103 | 2: `asked` above |

`readings.py`: thirty wrong readings of the design made by hand, each run against the test
of the step it belongs to.

All thirty fail the test of their own step:

* step 05: -10 is an error for received (fails: 05)
* step 06: the lamps' answer 0 puts the error count back (fails: 06)
* step 06: -10 to the lamps is not an error (fails: 06)
* step 06: an answer above 0 is a failure (fails: 06)
* step 06: flag 1 left when lamps is 0 on reaching 5 (fails: 06)
* step 06: word 9 left on reaching 5 (fails: 06)
* step 06: a stall of open is no failure (fails: 06)
* step 06: clearing a flag that is clear writes nothing (a word outside 0..15 stays) (fails: 06)
* step 04: due asks 'later than' (fails: 04)
* step 04: lamps set when refused (fails: 04,06)
* step 04: any changed but 0 sets (fails: 04)
* step 04: a flags word outside 0..15 read by its bits (fails: 04,06)
* step 02: lost leaves an ended keyboard (fails: 02)
* step 02: lost clears word 9 too (fails: 02)
* step 02: switch on looks again from any state (fails: 02)
* step 02: switch off clears the settings (fails: 02)
* step 03: m's length judged first (fails: 03)
* step 03: n of -1 after kb (fails: 03)
* step 03: n of -1 ends looking (fails: 03)
* step 05: word 8 negative is not raised (fails: 05,06)
* step 05: ends only at exactly 3 (fails: 05)
* step 05: reports counted without end (fails: 05)
* step 05: lost keeps the keyboard's numbers (fails: 02,05,06)
* step 07: high byte first (fails: 07)
* step 07: 7 for twelve bytes and more (fails: 07)
* step 07: the whole slice, not its first n bytes (fails: 07)
* step 07: setup wants exactly 8 and 5 (fails: 07)
* step 01: word 15 not read (fails: 01)
* step 01: inside by at + 16 (traps for a very large at) (fails: 01)
* step 01: begin keeps settings already there (fails: 01)

## What could not be tested

1. That nothing is READ where a rule says so: `asked` reading no byte when `n` is out of range or past the
   first `n`, `setup` not reading `b[8]` and on, `found` not reading `m` before its length is judged. A read
   that would trap is caught (an empty or short slice is given in each case); a read that does not trap is
   not seen.
2. "No trap on any numbers" is held only at the numbers tried (the extremes of every argument and of the
   words a function does arithmetic on: words 8, 9, 11 and the flags word), not proved.
3. The non-public functions (`inside`, `flags`, `lose`, `fault`) cannot be called: they are held only
   through the public functions. That a step CALLS the helper an earlier step made, rather than writing the
   rule again, is not seen. `flag`-like code that takes a flag out is first reached in step 06.
4. The file's form: `edition 12`, imports nothing, every row `[]`, no other file changed, step 07's
   functions using nothing of the file. The test's own row is `[]`, so an effect in a public function would
   not compile under it; the rest is the check's or a reviewer's.
5. The reference and the oracle are both the judge's reading of the design. They were written apart and
   agree on all 2,799 assertions, and all eighteen functions of the seven requests' shown tests pass on the
   reference; a reading the judge and Specify both got wrong would not be seen here.

## For the Specify role

No request was found to disagree with the design, and every request's shown test passes on the judge's
reference (7 files, 18 functions, 0 failed). No example row of any request disagrees with the oracle. The
entries below are places where a request says more than the design, or says a thing two ways.

1. **06.md, lines 69 to 70** ("Where a flag is set or cleared, word 7 becomes `flags(d, at)` with that flag
   in or out"). With word 7 outside 0 to 15, action 3 answered 0 with `lamps` 0 (flag 1 "cleared") then
   writes word 7 as 0. The design (settled 1 after Specify's questions) says "read as 0, and the next write
   of a flag starts from 0": it does not say outright that clearing a flag that reads as clear is a write.
   The request's reading is the natural one and the held-out test holds it, in a function of its own
   (`test_a_flags_word_outside_0_to_15_and_a_flag_cleared`, 18 assertions) so that it can be told apart
   from the rest. No shown example has such a word. Also sent to Design below.
2. **04.md, lines 36 to 37 and 51 to 52** against **06.md, lines 69 to 70**: step 04 says a flag is set "by
   writing `flags(d, at) + f` to word 7 when it is not set already ... if it was, nothing is written"; step
   06 says word 7 "becomes" the flags with the flag in. No caller can tell the two apart (the same number is
   written or not), so no test depends on it; it is two wordings of one rule.
3. **05.md, line 50** ("word 11 is raised by 1 unless it is 1,000,000,000 or more") and line 61. The design
   says "not raised past 1,000,000,000". The request is exact where the design is not: a word already above
   (a test or a fault put it there) is left, which no-trap needs at the largest number. The held-out test
   holds the request's reading at 1,000,000,001 and the largest number. Consistent; said for the record.
4. **02.md, lines 35 to 41**: `on` judged before the state, and (lines 49 to 53) one -2 for a wrong `which`
   and a wrong value. The design gives no order; no caller can see one. Nothing to change.
5. **07.md, line 4** ("the new functions use nothing of it and do not call each other") and **line 20**
   ("bytes from `b[8]` on are not read"), **line 24** ("no byte is read"): none of these can be failed by a
   test (see "could not be tested", 1 and 4). If they matter they are a reviewer's.
6. **01.md, line 20**: the block's table says "reports taken" without the design's "(not raised past
   1,000,000,000)", in all seven requests. Step 05 says the rule where it is built, so nothing is lost.

## For Design

1. **A flag cleared in a word outside 0 to 15** (Specify entry 1). Say in settled 1 whether "the next write
   of a flag" includes clearing one: as the request and the test have it, action 3 answered 0 with `lamps`
   outside 1 to 7 makes such a word 0. The other reading (a flag that reads clear is not written, the word
   stays) fails one function of step 06's test and nothing else.
2. **Word 11 above 1,000,000,000**: "not raised past" does not say what a word already past it does. The
   request and the test: left as it is.
3. **K7's refusal with a flags word outside 0 to 15**: action 5 is then refused (-2), since flag 1 reads as
   not set. That follows from settled 1 and is tested; it means a damaged flags word silently drops a lamps
   answer. Said so that it is a decision.
4. **`switch` on from state 6 clears word 10**, the reason the keyboard ended, and word 11, the reports
   taken (K3: words 1 to 11). As written and tested; a person who types `usb keyboard on` after an end loses
   the why. Said in case it was not meant.
