# Judge list: steps 06, 09, 12, 13, 14 (webcam-build2)

Held-out tests in `set/proofs/`, written by `judge/oracle.py` from the requests (`set/issues/NN.md`) alone.
Every expected number comes from the oracle (a Python reading of the request's rules). `judge/ref/src/` is the
seed plus the judge's own cancho for the five steps; every test passes on it. `judge/mutate.py` changes the
reference: named single-rule changes (each rule of each request changed once), mechanical mutants of the five
steps' functions, and the other reading of what is open (must pass).

Untouched memory is asserted everywhere: number slices are filled with `-(7001 + 13 i)` (`fill`), byte slices
with `(37 i + 11) mod 256` (`bfill`), payload sources with `(53 i + 101) mod 256` (`sfill`). After each call the
test checks the words written, everything else of `s` (`around`/`kept`), every byte of `pic` (`bsame` for
untouched runs, `copied` for runs that must hold `src` bytes) and that `src` is unchanged (`skept`). Slices have
exactly the lengths the requests name where it matters (a block of exactly 5 words, the block at the last place
it fits, `m` of exactly 5, `p` of exactly `size`), so an out-of-bounds read traps and fails.

Integer overflow traps in the pinned compiler. No test passes a value whose natural arithmetic in the request
overflows (`6 * n`, `2 * nl`, `at + 5`, `from + n`, word 2 + n, word 3 + 1): the extreme values used are
`MINI`/`MAXI` only where nothing is added to them, and `2^40` otherwise.

## Results

`python3 oracle.py` (all pass on `ref/src`); `python3 mutate.py` (log of the run: `work/mutate.log`).
"Named" = single-rule changes in `mutate.py` NAMED, each rule of the request changed once; "mechanical" = every
constant +/-1, operator swap, deleted assignment and dropped `!` inside the step's own functions.

| step | file | test fns | assertions | named killed | mechanical killed | ref |
|---|---|---|---|---|---|---|
| 06 | uvc_budget_proof06_test.cho | 28 | 585 | 22/22 | 101/102 | passes |
| 09 | uvc_probe_proof09_test.cho | 17 | 245 | 28/28 | 105/105 | passes |
| 12 | uvc_frame_proof12_test.cho | 18 | 443 | 13/13 | 62/62 | passes |
| 13 | uvc_frame_proof13_test.cho | 33 | 1191 | 8/8 | 34/34 | passes |
| 14 | uvc_frame_proof14_test.cho | 101 | 3741 | 32/32 | 200/201 | passes |

(Long test functions are split as `name`, `name_2`, ...: the C compiler behind the pinned compiler is very slow on
one huge function.)

Survivors, both equivalent:
- 06 `var best = 0 - 1` -> `0 - 2`: only the sign of the "none yet" marker is read.
- 14 `ends_dropped`'s `return 0` -> `return 1`: the value is never read.

One more survivor in the run, 14 `at + 5 > len(s)` -> `at + 4` in `decide`, was a hole: a block with only four
words inside `s` whose words look valid. `test_block_one_word_short` was added (16 calls) and the mutant now fails
(checked alone after the run; counted above as killed).

Other reading run (OPEN in mutate.py): step 13 with -2 judged before -1: **passes** (the test takes no side).

### Per step: what the test functions cover
- **06** bench_camera (the bench alternates, M 2592/700, buses around every R), passed_over (each of the four
  conditions at its boundary, among good candidates, with huge M), fits (R vs bus, M vs R, each side), order
  (each tie-break both ways, R and interval not in the order, 140 random sets with many ties), not_read_after_n,
  refusals (each, and their order).
- **09** taken_as_asked (sizes 26-34, p longer, m longer, every byte of the three 4-byte fields), interval_rule
  (asked +/- 1, 255, 256, 65536 at byte boundaries), pair_rule (asked pair, listed pairs, crossed pairs, 60 random),
  not_read_after_nl, index_zero, bad_calls, order_of_the_refusals.
- **12** appends (every word 2 / n / from combination at the room's edges, 300 bytes), word_0_not_judged,
  does_not_fit, source_refused, word_2_refused, block_refused, order_of_the_refusals, one_picture (runs of appends).
- **13** every_answer (word 0 x word 2 x expected over three block placements), other_words_not_read,
  examples_by_the_rules, refusals, both_refusals (either accepted), lengths.
- **14** every_transition (state x same/new FID x EOF x ERR x fit/overflow x whole/size wrong: 768 calls),
  odd_words, refused_block, block_one_word_short, refused_source, refused_expected, refused_bits,
  order_of_the_refusals, examples_by_the_rules, streams (32 camera-like runs of 34 payloads), random_payloads
  (20 runs of 30), expected_changes. 1,713 payloads in runs; every answer (-16, -15, -14, -12, -11, -10, 0..16)
  and 116 distinct (state, new FID, EOF, ERR, answer, state after) occur. After every call: the answer, all five
  words, the rest of `s`, every byte of `pic`; after every run the invariant (below, item 8).

## Where a request is unclear, self-contradictory, or an example disagrees with its rules

Every example of every request was run through the oracle (`examples06()` ... `examples14()`).

### Step 06 (one_camera)
1. **Example 3** gives the first candidate as "(M 2592, R 2400, ...)": its alternate, format, frame and interval
   are left out. The oracle tries alternates 1 to 6 with format/frame/interval 1: the answer is 1 each time.
   Agrees. Not otherwise used.
2. **Example 4** ("equal M 500, alternates 4 and 3") gives no R, format, frame or interval. The oracle assumes
   both fit and are otherwise equal: alternate 3 chosen. Agrees.
3. **n so large that 6n overflows**: the rule is "len(c) under 6n"; an implementation that multiplies traps.
   **Not asserted** (n from -2^40 to 2^40 only).
4. **"The function writes nothing"**: `c` is a read-only reference by type; nothing to assert.
5. A format or frame index of 0 or under is not "passed over" (only alternate, interval, R and M are named), so
   such a candidate competes and its index takes part in the order. Clear by the rule; **asserted**.

### Step 09 (probe_read)
1. **Pairs after the nl-th in `list`**: the request says `list` "holds nl pairs", refuses a list shorter than
   `2 nl` (so a longer one is allowed) and the rule compares "one of the nl pairs of list". It does not say, as
   step 06 does, that what follows is not read. Read as: only the first nl pairs are compared. **Asserted**
   (`test_not_read_after_nl`, 4 calls); the named change "pairs after nl read" is killed by it.
2. An interval asked over 4294967295 is not refused; the rule (answer at least the one asked) can never hold:
   -3. Clear; **asserted**.
3. Format/frame asked of 0 or over 255 are not refused either; they simply never equal a byte. **Asserted** (one
   call: a format of 261 asked against a byte 5).
4. `nl` so large that 2 nl overflows: **not asserted** (nl to 2^40, -2^40).
5. All examples agree with the rules.

### Step 12 (append)
1. **Word 0 is not judged by append** (the refusal list is complete and does not name it): any word 0 appends,
   and -4 sets word 0 to 2 whatever it was. **Asserted** (`test_word_0_not_judged`).
2. `n` of 0 with `from` equal to `len(src)` is taken (from + n is not over len(src)). **Asserted**.
3. All examples agree with the rules.

### Step 13 (whole)
1. **Order of the two refusals is not stated.** "Refusals, checked first: the block is not inside s: -1;
   expected under 0: -2." Unlike steps 06/09/12/14 it does not say "in this order, first one met". When both
   hold, the test **accepts either -1 or -2** (`test_both_refusals`, 8 calls). The other reading (-2 first) is
   in `mutate.py` OPEN and **passes**.
2. Word 0 other than 0 to 3 (e.g. 7, -1): by the rule only 2 is "damaged"; anything else is judged by size.
   **Asserted**.
3. `at` so large that at + 5 overflows: **not asserted** (2^40 and MINI only).
4. All examples agree with the rules.

### Step 14 (decide)
1. **Example bullet 4 disagrees with the rules if read as one run.** "One payload of 8 bytes, FID 0, EOF: 8.
   One of 6 bytes, FID 0, EOF: -15, word 3 = 1, word 4 = 5." Bullet 1 chains its payloads on one block, but if
   bullet 4 does, the second payload arrives on a delivered picture with the same FID: by part B the rules give
   **-12** (a repeat), not -15. -15 holds only if the second payload starts on a fresh block of zeros. The test
   asserts **the rules** both ways: a fresh block -> -15, word 3 = 1, word 4 = 5; the same block after the
   8-byte picture -> -12, nothing changes. The example's numbers are never copied.
2. **Part B's "nothing changes" after part A changed something.** A new FID with ERR on a building, damaged or
   delivered picture: part A drops/clears it (word 0 = 0, and word 3/4 for a drop), then part B state 0 with ERR
   says "the payload is dropped and nothing changes: answer -11". Read as: part B changes nothing more; part A's
   changes stand (the request: "three parts in order, in one call", part B is "by word 0 now"). **Asserted**
   (every_transition, streams). A reading that undoes part A would fail; I do not count it as genuinely open.
3. **Word 1 outside 0 and 1** is not refused (only words 0 and 2 are judged): every FID then differs from it and
   part A runs. **Asserted** (`test_odd_words`).
4. **Words 3 and 4 hold anything** (negative, MINI): word 3 is counted up from what it holds. **Asserted**,
   except word 3 = MAXI (+1 overflows): **not asserted**.
5. **Word 2 is not reset by a drop**, only when a picture starts ("Words 1 and 2 change only where said"); after a
   drop it still holds the dropped picture's count and must still pass the -1 check on the next call.
   **Asserted**.
6. **Example bullet 1, "FID 0 again: -12"** gives no EOF/ERR. The rules answer -12 for all four; the oracle checks
   all four. Agrees.
7. The refusals are numbered -1, -2, -3, -5 (no -4). Not unclear; the test asserts -5 for the bits.
8. The invariant "every picture ends exactly once": a block that starts building or damaged holds one picture
   that must also end. Each run asserts, from the calls' own answers, `delivered + (word 3 now - word 3 at
   start) + (1 if word 0 is 1 or 2 now) == (1 if word 0 was 1 or 2 at start) + pictures started`, the right side
   computed by the oracle. Also asserted exactly after every call through the five words.
9. All other examples agree with the rules.

## Not done / not asserted
- Values whose arithmetic overflows 64 bits (listed above per step).
- Aliasing `src` and `pic` (cancho's references keep them apart).
