# A keyboard that goes and comes: the host work cut into steps

**Status (2026-12-05): a cut. Nothing here is built or measured; no request exists, so no step's size in bytes
is known.** Made from `out/design.1.md` section 4, "Host" (W1 to W9, `src/kbd_watch.cho`; P1 to P5,
`src/usb_port.cho`). The design is not changed; every public function, its name and what it takes are the
design's. `set/cut.tsv` says the same order and needs; `forge feature check` read its seven lines and refused
only what Specify has not made yet (requests and held-out tests).

Fourteen items become seven steps: 01 to 05 in the new module `kbd_watch`, 06 and 07 in the new module
`usb_port`. Both modules import nothing, so no step calls `kbd_drive`, `usb` or `usb_dev`, and no step changes a
function that exists (`kbd_drive.cho` is not touched). **No question is asked of Design**: every rule of W1 to
W9 and P1 to P5 is an ordered list or a table precise enough for a request. Readings taken where the text
leaves a little room are in section 4.

What shaped it (the pattern cut `kbd-drive`, built 7 of 7): two to four small independent functions a step; a
function whose rule is an order of many outcomes is alone. Nothing needs a long table: the longest are P4's
five lines and the block's eight words.

**How a test reaches a state.** `kbd_watch`'s block is 8 words of a slice the test owns and the design
publishes what each holds, so a held-out test may write a word directly after `begin` and no step needs a
later one to set it up. `tick` and `verdict` take the driver's state as a plain number: no test needs
`kbd_drive`. `usb_port` holds nothing.

## 1. The steps

### 01. The file, the block begun and read: W1, W2, W9
* Creates `src/kbd_watch.cho` (edition 12, the module line, no import).
* Adds `room` (takes nothing, answers 8); `begin` (takes the slice and the place; words 0 to 7 become -1, 250,
  0, 0, 0, 0, 0, 0 and it answers 0; -1 and nothing written for a block not inside); `word` (takes the slice,
  the place and `i`; answers word `i` for 0 to 7, 0 for any other `i` and for a block not inside; writes
  nothing). With them the one judge of the place, `inside`, not public: true when `at >= 0` and
  `at <= len(w) - 8`.
* Needs: nothing.
* Why first and together: the smallest things, and what every later step's test starts from and reads with.
* **Risk: low.** One constant and two functions with one refusal each. The one thing to get wrong is copying
  `kbd_drive`'s 16 where this block is 8.

### 02. The number forgotten, the period set: W3, W4
* Adds `fresh` (takes the slice and the place; word 0 becomes -1, words 2, 3, 4, 7 become 0, words 1, 5, 6 are
  left; answers 0; -1 not inside) and `period` (takes the slice, the place and `ms`; -1 not inside; -2 and
  nothing written for `ms` below 10 or above 60,000; else word 1 becomes `ms`, answers 0).
* Needs: 01 (`inside`; the test uses `begin` and `word`).
* Why one step: two functions that do not call each other, a few lines each.
* **Risk: low.** What a test must pin: `fresh` leaves words 1, 5 and 6 (it is not `begin`), and `period`
  judges the block before `ms`.

### 03. Is a watch due: W5 alone
* Adds `tick` (takes the slice, the place, the driver's state and `now`): W5's six rules in their order; -1
  not inside; 0 for a state outside 1 to 6 or a `now` outside 0 to 2^62; the period is word 1, read as 250
  when that word is below 10 or above 60,000; due (word 0 becomes `now`, answers 1) when word 0 is below 0, or
  above `now`, or `now` less word 0 is the period or more; else 0. Only word 0 is ever written.
* Needs: 01.
* Why alone: it calls nothing, but its order is the rule twice over: the refusals come before any word is
  read, and the three questions of rule 5 are asked in order so that the subtraction is made only with
  0 <= word 0 <= `now` <= 2^62 (no trap for any words a test writes).
* **Risk: medium.** One function, no loop, no join; six ordered rules, one arithmetic guard, and a word (1)
  that is read with a default and never written.

### 04. The layer's number judged: W6 alone
* Adds `saw` (takes the slice, the place and `n`, the answer of `changes`): -1 not inside; `n` below 0: word 7
  becomes `n`, answers 0; no base yet (word 2 not 1): word 2 becomes 1, words 3 and 4 become `n`, answers 0;
  `n` equals word 3: 0, nothing written; else word 3 becomes `n`, answers 1.
* Needs: 01.
* Why alone: five ordered outcomes, each with its own set of words written. It could share a step with
  `renewed`; it is kept apart so that 05 holds the two functions that share "one more, capped" and each
  request stays well under the 9,200 bytes that built.
* **Risk: low to medium.** One function, five outcomes, no arithmetic (`n` is only compared).

### 05. The renew recorded, must the driver look: W7, W8
* Adds `renewed` (takes the slice, the place and `r`, the answer of `renew`): -1 not inside; `r` below 0:
  word 7 becomes `r`, answers 0; else word 7 becomes 0, word 6 one more, capped, answers 1.
* Adds `verdict` (takes the slice, the place and the driver's state): -1 not inside; 0 when word 2 is not 1;
  0 when word 3 equals word 4; state 1: word 4 becomes word 3, word 5 one more, capped, answers 1; state 6:
  the same two words written, answers 2; any other state: 0 and nothing written.
* Needs: 01. `verdict` reads the words `saw` (04) writes but does not call it; the test may call `saw`, an
  earlier step, or write the words.
* Why one step: two functions that do not call each other and share one small rule ("raised by 1 when below
  1,000,000,000, else left"), written once here.
* Why last of the watch: with 01 to 04 built, this step's test can also run the whole sequence the machine
  part will run (`begin`, `tick`, `saw`, `renewed`, `verdict`) and read the eight words after each call.
* **Risk: medium.** Two functions, three and six outcomes, no join. What a model may get wrong: `verdict`
  with a state that is neither 1 nor 6 writes nothing (the look stays owed), and the cap.

### 06. What a port's status says: P1, P2, P3
* Creates `src/usb_port.cho` (edition 12, the module line, no import; it holds nothing).
* Adds `root_says` (takes a root port's status word; -1 outside 0 to 4294967295; else bit 0, plus 2 times
  bit 1, plus 4 times bit 17); `root_ack` (takes the same word; -1 outside the same range; else 512 plus
  bits 17 to 23 of the word as they are, every other bit 0); `hub_says` (takes a hub's two words for a port;
  -1 when either is outside 0 to 65535; else bit 0 of the first, plus 2 times bit 1 of the first, plus 4
  times bit 0 of the second).
* Needs: nothing.
* Why one step: three functions of numbers that do not call each other, a range and one line of bits each.
* **Risk: low to medium.** Three one-rule functions. The risk is a bit's place (17, and 17 to 23), which
  examples pin (131072 says 4; 0xfe0000 acks to 0xfe0200; 2 acks to 512).

### 07. What becomes of a port, and is a device behind a hub: P4, P5
* Adds `fate` (takes `holds` and `says`; -1 when `holds` is not 0 or 1 or `says` is outside 0 to 7; else P4's
  table: 0 leave, 1 went, 2 came, 3 went and another came) and `behind` (takes hub a's and device b's root
  port, depth and route; -1 when any root is outside 1 to 255, any depth outside 0 to 5 or any route outside
  0 to 1048575; else 1 when the roots are equal, b is deeper than a and the lowest `4 * depth_a` bits of b's
  route equal a's route; else 0).
* Needs: nothing. `fate` takes the number `root_says` and `hub_says` answer but does not call them.
* Why one step and last: two functions that touch no state and call nothing; nothing waits for them.
* **Risk: medium**, for `behind`: six ranges judged before anything else, then a mask whose width is
  `4 * depth_a` (0 bits when the depth is 0, never more than 16 once b must be deeper). `fate` alone is low.

## 2. The risks, together

Low: 01, 02. Low to medium: 04, 06. Medium: 03, 05, 07. High: none.

None measured. No step is high: no function of this design joins earlier ones, and none has `answered`'s four
actions. No design item had to be split; the items are joined two or three to a step, never more.

## 3. For Specify

1. **The block judged, once.** Step 01 leaves `inside` (8 words, not 16); every later request of `kbd_watch`
   lists it under "in the file already". `kbd_watch` does not import `kbd_drive`.
2. **One more, capped, once.** Step 05 may leave it as one function that is not public, used by `renewed`
   and `verdict`. The rule is "below 1,000,000,000: raised by 1; else left", so a word a test wrote above the
   cap, or below 0, is judged by that rule as it stands (above: left; below 0: raised by 1).
3. **Tests set the state by writing words.** Say in each request from 02 on that the test owns the slice and
   may write any word of the block after `begin`. A held-out test must not call a function of a later step:
   03's test reaches "word 0 above `now`" by writing word 0, 04's test reads word 3 with `word`.
4. **Every word is read after a call**, not only the answer: `tick` writes word 0 alone and only when due;
   `saw`'s rule 4 and `verdict`'s rule 6 write nothing; every -1 and `period`'s -2 write nothing.
5. **`at` is the place of the 8 words.** `room()` is 8, the block alone (not as `kbd_drive.room()`).
6. **Bits.** The checkout's code uses `&` and `>>` on numbers (`usb.cho:201`, `253`), and hexadecimal
   literals (`0xfffc`), so P1 to P3 and P5 may be said and built with them; every number is in its range
   (0 or more) before a bit of it is taken, so nothing traps. A shift by `4 * depth_a` is at most 20.
7. **Names.** `inside`, `room`, `begin`, `word`, `fresh`, `period`, `tick`, `saw`, `renewed`, `verdict`,
   `root_says`, `root_ack`, `hub_says`, `fate`, `behind` were parsed as function names by the compiler of
   `in/places.md` (a file of fifteen one-line functions; it was refused only for having no `main`).
8. **Sizes.** Steps 03, 05 and 07 are the ones whose requests could grow: keep the examples to what pins the
   order, and the rest in the held-out test (the design asks about a third in the request).

## 4. Readings taken (no ask; each is the text as written, said so that Specify writes the same)

1. **W5 reads word 1 with a default and never repairs it.** A word 1 of 5 stays 5 after `tick`; the period
   used is 250.
2. **W6, rule 2, before a base.** A negative `n` writes word 7 only and leaves word 2 as it is, so the next
   number of 0 or more is still taken as the base.
3. **W7 with `r` of 0 or more sets word 7 to 0**, also when the number in word 7 was a refusal of `changes`
   that `saw` wrote. As written ("the last answer below 0 of `changes` or `renew`", cleared by a good renew).
4. **P2 for a word with bit 1 set** answers without it (512 plus bits 17 to 23): no refusal.
5. **P5 does not judge that a route has as many nibbles as its depth.** A `route_a` with a bit above its
   `4 * depth_a` can equal no lowest bits of `route_b`, so the answer is 0 by the rule itself; with
   `depth_a` 0 that is the design's "`route_a` must be 0". `route_b`'s own length is not judged.
6. **P1's bit 17 and P3's bit 0 of the second word** are, by the design's own words, from memory and not
   settled in the checkout. The steps build the rule as stated; if a document later says another bit, step
   06's two functions change by one number each and nothing else in the cut moves.

## 5. Left out

Nothing of W1 to W9 or P1 to P5. The design says the P items are dropped "if the layer has these already":
nobody can say so in this run and the checkout has no `usb_port`, so they are cut. They are the last two
steps and need nothing of 01 to 05, so dropping them later removes lines 06 and 07 of `set/cut.tsv` and
nothing else. M1 to M10 are machine work and D1 to D5 are decisions: not cut. The design's defaults (D1 (a),
D2 250 ms, D3 tried again, D5 not built) are the ones W2 and W8 already carry; the cut depends on none of them.
