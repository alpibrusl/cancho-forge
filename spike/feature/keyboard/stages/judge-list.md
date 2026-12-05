# LIST: what the judge found in the nineteen keyboard requests

Made from the requests alone (spec/01.md to 18.md) and the stubs' signatures. `oracle.py` is the
second implementation; every number below is what it answers. Entries are numbered; **[BACK]** marks
one that should go back to the request's writer before the build. The others are readings chosen,
or things a builder can trip on, written down so that a failed proof can be told from a wrong one.

## The hand-worked examples

Every worked example of requests 02, 05, 06, 08, 09, 12, 13, 14, 15, 17 and 18 was run in the oracle
(`python3 oracle.py` prints the count: 104 checks, 0 wrong). **None is wrong by its own request's
rules.**

* 02: the nine `interval(...)` answers and the five "highest bit" positions are right.
* 05: the 34 bytes answer 1 with `m` = 1, 0, 129, 8, 7; `n == 20` answers -5; `n == 12` answers -3.
* 08: 2 events 481, 260; then 3 events 4, 225, 261.
* 09: all nine `place(...)` answers are right **at step 09**, and the three runs of characters match
  the numbers under them. One of the nine stops being right at step 18: see entry 11.
* 13: 97; 65; the byte 1; 0 bytes; 27, 91, 65.
* 14: 3; waiting 3; 27, 91, 65, -2; with 62 waiting a put of 3 answers 0 and loses 3; a put of 2
  answers 2.
* 15: 500; 0; 4 and 550; 0; 4 and 600; 4 and 1050.
* 17: one byte 65; three bytes 97 (typed at 0, 500, 550); Caps Lock answers 1.
* 18: the ten `place(...)` answers, the three "a zero is the answer" ones, and every row read as
  characters match the table's numbers. There are 22 rows, as said.

## By step

### All steps

1. **Clauses no test can see.** "Nothing read", "no byte is read", "`sequence` is not called",
   "judged and not otherwise used", "it reads no word of the block". The tests check answers and
   what is written; a builder that reads a byte too early passes unless the read traps.
2. **Numbers at the ends of `int`.** Every proof passes 9223372036854775807 and
   -9223372036854775808 where the request says "any number". A builder that adds before it judges
   (`at + 9 > len(b)`) traps and fails the whole test function. This is what the requests ask for;
   it is listed because it is the likeliest way an almost-right builder fails.
3. **Whole arrays are compared.** The proofs make one number of every word of an array (`mix`) and
   compare it after each call, so a word written that the request did not name fails the proof.
   Where a request leaves words free (entry 16), the tests do not look at them.
4. **Proof test functions that pass on the stubs.** Every proof *file* fails on the stubs. These
   functions inside them pass, because every answer they hold is 0 or false and nothing is written:
   06 `keys_that_are_not_lock_keys`; 09 `columns_and_usages_that_do_not_exist`,
   `layouts_that_do_not_exist`, `other_layouts_hold_nothing`; 12
   `usages_and_layouts_that_do_not_exist`; 13 `keys_that_type_nothing`; 18
   `columns_and_usages_that_do_not_exist`, `other_layouts_still_hold_nothing`.

### Step 04

5. **A packet size field with bits above bit 10.** `endpoint_at` answers the size as the field
   `% 2048`, so a field of `0x0800` or `0xF800` is "packet size 0" and `candidate_endpoint` answers 2
   for it. Request 04 only says "the packet size is 0"; the reading chosen is the size `endpoint_at`
   wrote, not the raw field. The proofs hold fields 2048, 4096 and 63488.

### Step 05

6. **`p > c` when the bytes were cut.** "It is the end of the bytes, as -3 below" is read as: go to
   rule 5 with nothing seen, so the answer is -3 (not a HID device). No other reading fits, but the
   answer is not written out in the request.
7. **After a 2 from `candidate_endpoint`** the walk goes on at the offset of the packet-size-0
   endpoint itself (its `m[3]`), so that endpoint is walked a second time and passed over. Its
   later endpoints are never taken: a keyboard whose first wanted endpoint has size 0 and whose
   second is good answers -5. The proofs hold this.
8. An interface that is class 3, subclass 1, protocol 1 with alternate setting 1 is "class 3 seen"
   only. A keyboard with no endpoint under alternate setting 0 and one under alternate setting 1
   answers -5. This follows the rules; it is listed because a real device might be built so.

### Step 08

9. **Counts that are negative.** "If `s[at + 7]` is under 1,000,000,000 it is raised by 1" is read
    as it stands: -5 becomes -4, and the smallest `int` becomes one more. The same for
    `s[at + 8]`. The proofs hold -1, -5 and the smallest `int`.
10. **The value 1 in the old six.** The line "values that are not keys (0, 2, 3, 224 to 231)" leaves
    out 1. A 1 cannot come from a report (it would be rollover), but the state's words are "any
    numbers at all". By `is_key` a 1 is not a key and makes no event; the proofs hold a state of six
    1s.

### Step 09

11. **[BACK] `place(2, 4, 0)` is 0 here and 97 after step 18.** Request 09 gives `place(2, 4, 0)` is 0
   as an example and says "`layout` is not 1: 0". Request 18 makes `place(2, 4, 0)` 97, and says no
   file but `src/keymap.cho` is written. A builder told to put the request's examples in its test
   leaves `tests/keymap_step09_test.cho` asserting 0 for layout 2; that test fails once step 18 is
   built, and step 18 may not touch it. The same can happen with a builder's own cases for layout 2
   in the tests of steps 12, 13, 16b and 17 (`row_char(4, 0, 0, 2)`, a block begun with layout 2).
   Either request 09 drops that example and says layout 2 is not to be tested (a later step adds
   it), or request 18 says which earlier tests it may change. **The judge's shown examples and
   proofs for steps 09 to 17 never ask about layout 2**; they use 0, 3, -1, 77 and the ends of
   `int` for "a layout that does not exist". Proof 18 holds layout 2, also through `row_char`,
   `key_bytes` and `fed`.
12. Rules 2, 3 and 4 of request 09 all answer 0, so their order cannot be seen. Nothing to choose.

### Step 12

13. **Caps with AltGr.** Column 2 stays 2 whatever Caps is; the plain place is still read. With the
    US layout this is always 0. Held for layout 2 in proof 18.

### Step 13

14. **Ctrl is judged on the modifier byte after rule 2.** A `mods` of 257 or 272 is "taken as 0", so
    it is not Ctrl and usage 4 types 97, not the byte 1. Rule 7 writes `mods % 2 == 1`, which on the
    raw 257 would be true; the reading chosen is that rule 2 holds for the whole function. The
    proofs hold 257, 272, 273 and negative values.
15. In (c), a keypad digit with Num off in mode 0, and keypad 5 in any mode, answer 0 and do not go
    on to (d). With the layouts there are this cannot be told from going on (their places are 0).

### Step 14

16. **What `take` leaves past the waiting bytes.** "The word the last waiting byte was in may keep
    its value: words at and after `q[at + 2 + count]` mean nothing." So a `take` may leave anything
    there. The tests never look at those words after a `take`, and never count on them (when a test
    sets the count by hand after takes, it writes the 64 words again first). The judge's own cancho
    implementation spoils the word on purpose, and passes. If the writer wants the word kept, the
    request should say "keeps its value".
17. **A count of lost that is negative.** "Raised by `n`, but never past 1,000,000,000" is read as
    it stands: -10 with a put of 3 becomes -7. Held in the proofs.
18. **A place that is good but is not the queue's.** `at` is good whenever 66 words from it are
    inside the slice; in a slice of 72 words with the queue at 3, the places 4, 5 and 6 are good too
    and name other words as count and lost. The oracle answers by the words found there; the proofs
    hold a few such calls.
19. `take` judges the count before it says "none": a count of 65 answers -3, never -2. The numbers
    run -1, -3, -2 in the order of the rules. Held.

### Step 15

20. **`released` and a word that is no usage.** With `r[at]` 300 (or 0, or negative), `released`
    of the same number answers 0 and changes nothing: the usage must be 1 to 255 *and* equal.
    `due` with such a word answers 0. Held.
21. **`due` with a time far in the past** (the smallest `int`): the answer is the usage and the next
    time is `now + period`; `r[at + 1] + period` does not overflow there. Held.

### Step 16a

22. `begun` and `settings` judge the mode before the layout, though the layout is the argument
    before it: layout 0 with mode 2 answers -2. Clear in the request; a builder that judges in the
    order of the arguments fails the proof.

### Step 16b

23. **A queue whose count is no count.** `key_typed` answers `n` "whether or not the queue took
    them". When word 12 holds 65 or a negative number, `put` refuses (-3), nothing is written and
    nothing is counted as lost, and the answer is still `n`. The request's "bytes that did not fit
    are counted as lost by the queue itself" is not true of that case. Held in the proofs as the
    rules give it.
24. **`ticked` moves the next time even when nothing is typed.** A key that types nothing now, or
    whose bytes are lost to a full queue, still has word 11 moved on by `due`. "Nothing changed" is
    said only for the refusals and for "no repeat is due". Held.

### Step 17

25. **A press whose bytes were lost still repeats.** `key_typed` answers above 0 for it, so
    `pressed` is called. Held.
26. **After `gone`, keys still down are pressed again** by the next report (the state was
    forgotten), and typed again. This follows the rules; held in one proof.
27. **Lock keys and the order of the places.** A report in which Num Lock and keypad 1 are both
    new types `1` if Num Lock stands in an earlier place than keypad 1, and nothing (mode 0) if it
    stands after. The request says the locks are "as step 1 has just left them" for each press in
    turn; held in both orders, and for Caps Lock with a letter.

### Step 18

28. **The rows against OpenBSD.** Fetched: `sys/dev/usb/ukbdmap.c` (rev 1.51) and
    `sys/dev/pckbc/wskbdmap_mfii.c` (rev 1.50), from the GitHub mirror of OpenBSD's tree, on
    2026-12-04; copies are in `judgework/fetched/`. `ukbd_keydesc_es` has 23 rows; the request has
    22. **All 22 rows of the request agree with it**, taking a symbol that is not ASCII as 0 and
    the four dead keys as 128 to 131:
    KC(30) `1 ! |`; KC(31) `2 " @`; KC(32) `3`, periodcentered, `#`; KC(33) `4 $ ~`; KC(35) `6 &`;
    KC(36) `7 /`; KC(37) `8 (`; KC(38) `9 )`; KC(39) `0 =`; KC(45) `' ?`; KC(46) exclamdown,
    questiondown; KC(47) dead_grave, dead_circumflex, `[`; KC(48) `+ * ]`; KC(49) and KC(50)
    ccedilla, Ccedilla, `}`; KC(51) ntilde; KC(52) dead_acute, dead_diaeresis, `{`; KC(53) degree,
    ordfeminine, backslash; KC(54) `, ;`; KC(55) `. :`; KC(56) `- _`; KC(100) `< >`. KC(34) has no
    row there either. The differences:
    * a. OpenBSD's 23rd row is KC(230), Mode_switch and Multi_key: the AltGr key itself. It is
      outside 4 to 100 and types nothing; the request rightly has no row for it.
    * b. **AltGr on a key whose row has no third symbol.** OpenBSD fills the AltGr group from the
      plain one when a row has one or two symbols (`fillmapentry` in `sys/dev/wscons/wskbdutil.c`,
      cases 1 and 2), and the US table under it likewise. So there AltGr with `6` types `6`, AltGr
      with `a` types `a`, AltGr with `,` types `,`. The request answers 0 for every AltGr place
      that is not given (rules 3 and the 0s in the AltGr column). This is the request's choice, not
      a wrong row, but it is the one place where the layout does not behave as the table it came
      from.
    * c. The PS/2 table (`pckbd_keydesc_es`) has the same symbols; it has one ccedilla row where
      the USB one has two (KC(49) and KC(50)).
29. **The US layout under it.** OpenBSD's US table has no row for KC(100); request 09 gives usage
    `0x64` the backslash and bar of `0x31`. Request 09 does not say it follows OpenBSD, and in
    layout 2 the key has its own row, so nothing follows from this.
30. Rule 1 judges the column and the usage before the rows, and a row's 0 is the answer. The proof
    holds every usage -1 to 103 in the three columns, and a sum over usages -20 to 279 and columns
    -1 to 3, for layouts 1, 2, 0, 3 and -1.

## What would make a correct builder fail these tests

Nothing known beyond the entries above (2, 3, 14 and 22 are the likely ones). Two checks were made
beyond the ones asked for:

* every shown test and every proof **passes** on a cancho implementation the judge wrote from the
  same requests (`judgework/ref/`; `python3 oracle.py --ref`): 19 of 19 steps. Its `take` spoils
  the word entry 16 leaves free, on purpose. This run found three faults in the judge's own tests
  (a test array too short, a count set by hand over words a `take` had left, a place that was good
  after all); they are mended.
* 1,381 mutants of that implementation (a number raised by 1, a comparison turned, `&&` and `||`
  or `+` and `-` exchanged, one at a time) were run against the proofs (`judgework/mutate.py`,
  the record in `judgework/mutate.out`). 51 were not caught at first. Three of them were holes in
  the proofs, now closed: a total length above 255 (`256 * b[3]`) was never told from a wrong
  one, and a `take` from a full queue that ends where the slice ends was never asked. The other 48
  change nothing a caller can see (a bound at a value that cannot come, an answer on a path that
  cannot be reached, the word entry 16 leaves free).

## The checks asked for

`python3 oracle.py --check`, with the pinned compiler, against the stubs:

* every shown example block, as the test file the builder would write
  (`shown/<module>_stepNN_test.cho`), compiles against the stubs: 19 of 19;
* every proof compiles against the stubs and fails on them: 19 of 19 (entry 4 names the test
  functions inside them that an empty function passes);
* every shown test and every proof passes `cancho fmt --check`: 38 of 38 files;
* every shown part is under 4,000 bytes (the largest is 3,874), no literal in one is over 80 bytes,
  no line has a run of one character over 20, and each request with its shown part is under
  12,000 bytes (the largest, 05, is 9,106).
