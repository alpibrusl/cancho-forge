# Specify's notes: the keyboard's host steps

Nineteen requests (`01.md` to `15.md`, `16a.md`, `16b.md`, `17.md`, `18.md`) and four stub files
(`../stub/src/usb_desc.cho`, `hid_kbd.cho`, `keymap.cho`, `typed.cho`). Nothing was built or run but
the stubs, which compile with the pinned compiler (`cancho-d44389e2`, `cancho test --std` through
a throwaway test, in `../specwork/t2`, on copies: the compiler would not read a path with `..`).

## 1. Readings chosen where the design did not fix one (37)

Everywhere: the numbers of the refusals and their order of checks are mine (the design says only
"each with its own number"); a refusal for an answer slice `m` too short is added to every function
that writes one, and is checked first. Those are not counted one by one below.

**Step 01 (H1, H2)**
1. `n < 0` is refused with the same number as `n` above the slice's length (-1). H1 names only the second.
2. "The offset is below 0 or above `n`" is one refusal with one number (-2), not two.
3. H2's "refuses unless at least 9 bytes count, byte 0 is at least 9 and byte 1 is 2" is three numbers
   (-2, -3, -4), in that order; a total length under 9 is -5.
4. `config_head` answers the walk's count as its result and writes value, interfaces, cut (1 or 0) in
   `m[0..2]`. It does not judge a byte 0 larger than the count or the total length (H2 "allows more than 9").

**Step 02 (H3)**
5. When both arguments are wrong the speed is judged first.
6. "Held to 1..16" for speeds 3 and 4 makes an interval byte of 0 into 1 (answer 0).

**Step 03 (H4)**
7. `walk` hands on step 01's refusals for `n` and `at` (-1, -2) as they are; "the end" is -3 and
   "broken" -5; `cut` is a `bool`.
8. A length byte under 2 is broken in a cut configuration too (the cut rule covers only a length past
   the count and one byte left).
9. When a short type 4 or 5 is answered "broken", `m` keeps the length and type `desc_at` wrote.
10. `iface_kind` and `endpoint_at` judge only that their 9 and 7 bytes are inside the slice (not inside
    `n`, which the cut does not give them) and do not check the type byte: the caller asked `walk` first.
11. `endpoint_at` answers "wanted" for a packet size of 0, with the size 0 written; step 04 decides.

**Step 04 (H4)**
12. "The offset where it stopped" is the offset of the descriptor that decided (the next type 4, the
    endpoint found, the endpoint of size 0) or the place of the end; nothing is written on "broken".
13. After "its packet size is 0" the walk of step 05 goes on from that endpoint's own offset, so a
    broken descriptor later in the same interface still refuses the configuration.

**Step 05 (H4)**
14. **A header whose own length byte is more than the walk's count** (byte 0 of 200, total length 9):
    in a cut configuration it is the end of the bytes ("not a HID device"); in one not cut it is a
    broken descriptor. The design does not name the case.
15. A candidate-shaped interface with an alternate setting that is not 0, alone, answers "a HID device
    that is not a boot keyboard" (it is "class 3 seen").
16. An answer slice of fewer than 5 is its own refusal (-6), checked before the header.

**Step 06 (H5, H7)**
17. `request`'s checks are in the order: pick, interface, slice. Picks are 1 Set_Protocol, 2 Set_Idle,
    3 Set_Report. It answers 8.
18. A locks word outside 0..7 is read as 0 (by `lock_key` when it flips, by `lamps` always); `lock_key`
    that changes nothing leaves such a word as it is.

**Step 07 (H6)**
19. `among` takes a slice of numbers, not of bytes (one function cannot take both), so step 08 copies
    the new report's six places into an array of its own.
20. `report_kind` refuses (-1) a count below 0 or above the slice's length. H6 does not name it.
21. The state's layout: word 0 modifiers, 1..6 the places, 7 short, 8 rollover. `forget` zeroes the
    counts too (the cut says "all nine words").

**Step 08 (H6)**
22. **The events' room is twenty words of the same slice as the state, at a place `ev_at`**, not a
    second slice. H6 says "a slice for events"; H12 says they are 20 words of the block. A second slice
    could only be the block again at another place, which means lending one slice twice as writable
    (the pinned compiler accepts it; I did not want a step to stand on that). Overlap with the state is
    refused. See section 2.
23. An event is one word: the usage for a release, `256 + usage` for a press.
24. **A value that stands twice in the old six and is gone is released once** (the design says so only
    for presses).
25. An ignored report answers 0 events (not a number of its own); the counts tell which.
26. Old state words outside 0..255 are read as 0. The state keeps the report's six places as they came
    (values that are not keys too).
27. A count of bytes wrong (`n < 0`, `n > len(rep)`) is -3, after the two refusals for places.

**Step 09 (H8)**
28. Columns are numbered 0 plain, 1 Shift, 2 AltGr.

**Steps 10 to 13 (H9)**
29. `sequence` refuses a slice under 4 for every usage, also the 3-byte ones and usages that are no
    sequence. `fixed` answers 0 for "not one"; `keypad_char` 0 for "none"; `ctrl` -1 for "no byte".
30. A modifier byte outside 0..255 and locks outside 0..7 are taken as 0 (`row_char`, `key_bytes`).
31. Caps exchanges plain and Shift only; the AltGr column is not changed by it. `row_char` answers a
    place only when it is 32..126 (the design says "0 or above 127 gives 0 bytes"; 1..31 and 127 cannot
    be in a table, and answer 0).
32. In mode 0 a sequence key, and a keypad key standing for one, write nothing at all to `out`.

**Step 14 (H10)**
33. The queue is not a ring: the oldest byte is at word 2 and `take` moves the rest down. `put` takes
    its bytes as a slice of bytes with a count, **so H10's "a byte outside 0..255 is refused" cannot
    happen and has no number** (step 13 writes bytes; the alternative was four numbers as arguments).
34. A count word outside 0..64 is refused (-3) by `put`, `take`, `waiting`; `empty` mends it. `empty`
    keeps the count of lost. `take` answers -2 for "none".

**Step 15 (H11)**
35. `pressed` refuses a usage outside 1..255 (-5). `released` zeroes both words. A state word outside
    1..255 is "none repeats". `released` judges the clock though it does not use it (the cut gives it one).

**Steps 16a, 16b, 17 (H12)**
36. The block's layout: 0..8 report state, 9 locks, 10..11 repeat, 12..77 queue, 78 layout, 79 mode,
    80 delay, 81 period, 82..101 events. The design gives the sizes and not the order. No function
    answers these places (the cut names none); the driver and the `keyboard` command will need the
    queue's place (12) and the counts', so a later cut may want `queue_at()` and the like.
37. Answers: `key_typed` judges the block with `judged(blk, at, 0)` (it has no clock) and answers the
    bytes the key gave even when the queue did not take them; `ticked` answers the bytes typed (0 also
    for "none due"), and -3 when the block's delay or period is not one `begun` wrote; `fed` answers
    1 or 0 for the lamps, and -3 for a wrong count of report bytes.

**Step 18 (H13)**: no reading chosen. The rows are the design's, turned to decimal; they were not
checked against OpenBSD's file (the design gives that to the judge).

## 2. Steps not specified exactly as cut

* **08**: the cut says "a slice for events with room for 20"; the request has a place in the state's
  own slice (choice 22). Everything else is as cut. If Design prefers a second slice, 08 and one line
  of 17 change; then 17 must lend the block twice, or keep the events outside the block against H12.
* **14**: `put` takes a slice of bytes, so one of H10's refusals is gone (choice 33).
* **07**: six functions, not the cut's "four and a constant or two": the two counts' places are two
  functions.
* Every other step is as cut. No request is near the bound, so 15's stated fallback (splitting "due?")
  was not used.

## 3. Things a builder is told that are not in the design

* A function that needs an array of its own makes it in a region (steps 04, 05, 08, 16b), and the pinned
  compiler refuses a statement after one that always returns (found while checking the stubs).
* Short worked examples stand in 02, 05, 08, 09, 13, 14, 15, 17 and 18. They were worked by hand from
  the rules, not run; the judge's own examples are the authority, and a disagreement between the two is
  a fault in the request.
* 05's example bytes are QEMU's 34-byte keyboard configuration as I wrote it from the design's fact 12
  (bytes 6..8 of the header and the HID descriptor's tail are from memory; no rule reads them).

## 4. Imports and files to build with

| module | imports | build and test with |
|---|---|---|
| `usb_desc` | nothing | `src/usb_desc.cho` |
| `hid_kbd` | `usb_desc` | `src/hid_kbd.cho src/usb_desc.cho` |
| `keymap` | nothing | `src/keymap.cho` |
| `typed` | nothing in 14, 15; `hid_kbd` from 16a; `keymap` too from 16b | 14, 15: `src/typed.cho`; 16a: with `hid_kbd.cho`, `usb_desc.cho`; 16b, 17: with `keymap.cho` too |

The stub `typed.cho` has both imports from the start.

## 5. Sizes (bytes; the bound is 8,000)

| request | bytes |
|---|---|
| 01 | 3629 |
| 02 | 1770 |
| 03 | 5054 |
| 04 | 4846 |
| 05 | 5699 |
| 06 | 3142 |
| 07 | 3315 |
| 08 | 5194 |
| 09 | 3584 |
| 10 | 2538 |
| 11 | 2494 |
| 12 | 3650 |
| 13 | 4767 |
| 14 | 4009 |
| 15 | 4014 |
| 16a | 4219 |
| 16b | 4931 |
| 17 | 5453 |
| 18 | 4365 |

The largest is 05, at 5,699 bytes (after the judge's list, section 6). Each request ends with a part "The signatures": its one code block of
signatures, the same lines as the stub's (checked by script: 42 signatures, all matched).

## 6. The judge's list (`../judge/LIST.md`, 30 entries), answered

No signature was changed and no stub. **No rule was changed**: in every entry worded again, the judge's
reading was the one meant. 14 worded again, 0 rule changed, 16 left as they are.

| entry | request | what was done |
|---|---|---|
| 1 | all | left as it is: "nothing read" and the like say what is meant; that no test sees them is the judge's to know |
| 2 | all | left as it is: the requests already say how each sum is to be judged ("judge it as `at > len(b) - 9`") |
| 3 | all | left as it is: it is how the tests compare, and the requests name every word written |
| 4 | 06, 09, 12, 13, 18 | left as it is: about the proofs, not the requests |
| 5 | 04 | worded again: the packet size judged is the one `endpoint_at` wrote (the field's bits 10 to 0; 2048 and 63488 are 0) |
| 6 | 05 | worded again: `p > c` in a cut configuration answers -3, written out |
| 7 | 04, 05 | worded again: after a 2 the endpoint is walked again and passed over; a later endpoint of that interface is never taken; such a keyboard answers -5 |
| 8 | 05 | left as it is: it follows the design's H4 (choice 15 above); a device built so is refused with -5 |
| 9 | 08 | worded again: a negative count is raised by 1 like any other |
| 10 | 08 | worded again: the values that are not keys are what `is_key` says, 1 among them |
| 11 | 09, 12, 13, 16b, 17 | worded again: 09's example `place(2, 4, 0)` is now `place(3, 4, 0)`; 09 says a later step adds layout 2 and that its test must not ask about layout 2; 12, 13, 16b and 17 say the same of their tests. The rule of 09 ("`layout` is not 1: 0") stands for the step as built; no rule of 18 changed. The judge's tests for 09 to 17 never ask about layout 2, so none needs making again |
| 12 | 09 | left as it is: nothing to choose |
| 13 | 12 | left as it is: the request says column 2 stays 2 |
| 14 | 13 | worded again: Ctrl is judged on `mods` as rule 2 left it; 257 is not Ctrl |
| 15 | 13 | left as it is: rule 5 says 0 and stops; it cannot be told from going on |
| 16 | 14 | worded again: after a `take` the freed word may hold anything, and no test may look at it (the judge's reading) |
| 17 | 14 | worded again: a negative count of lost is raised by `n` like any other |
| 18 | 14 | left as it is: a good place is any 66 words inside the slice; the answer is by the words found |
| 19 | 14 | left as it is: the order -1, -3, -2 is written in the request |
| 20 | 15 | left as it is: the request says "1 to 255 and equals" |
| 21 | 15 | left as it is: the request's last paragraph says when the sum is made |
| 22 | 16a | worded again: the mode is judged before the layout, said outright with layout 0 and mode 2 |
| 23 | 16b | worded again: when `put` refuses for a count that is no count, nothing is written or counted and the answer is still `n` |
| 24 | 16b | worded again: `due` has moved word 11 on also when the key typed nothing or its bytes were lost |
| 25 | 17 | worded again: a press whose bytes the queue lost did type, and repeats |
| 26 | 17 | left as it is: it follows from `gone` forgetting the state; the design's H12 says so |
| 27 | 17 | left as it is: the request says each press sees the locks as the presses before it left them |
| 28 | 18 | worded again (28b): AltGr on a key with no third symbol types nothing, and that is meant though OpenBSD types the plain character; the design says "every other AltGr place is 0". 28a and 28c need nothing |
| 29 | 09 | left as it is: `0x64` as `0x31` is the design's H8 |
| 30 | 18 | left as it is: it is what the request says |

Entry 28b is a thing for Design to know: the Spanish layout differs from its source in that one way.
