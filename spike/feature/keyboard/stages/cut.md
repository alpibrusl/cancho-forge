# The keyboard's host work, cut into steps

**Status (2026-12-04): a cut, made again after Design answered its questions (`keyboard.md` section 7).
Nothing here is built or measured; no request exists yet, so no step's size in bytes is known.** Made from
`os-kbd/docs/keyboard.md` section 5 (H1 to H13) as it now stands, read against
`forge-prtext/docs/feature-pipeline.md` sections 12 to 15 and 17. The design is not changed. Where a step
names a function that the design does not name, it is a part of a design item's own rules given a name so
that it can be built and tested alone; its rules are the item's, word for word.

**Changed from the first cut.** Step 16 is split in two, **16a and 16b**, because H12 now has two more
functions ("begun", "set"); the other numbers are as they were. Step 03 gains a third function (the walk's
step in a configuration that may be cut), which takes that rule out of 04 and 05. Steps 07 and 14 gain the
functions that say where a count is. Step 18 can now be specified. Nineteen steps.

What the sizes are judged by (section 17): not the request's length but how much one function joins and how
many ways it has to refuse. Two to four small functions that do not call each other built on the first or
second reply; one function that joined six earlier ones with seven refusals took three runs. So every design
item whose function walks, keeps state and refuses in several ways is split so that the last function of it
is a short loop over functions already built and tested. The 12,000-byte check on a request (section 13)
still applies after Specify; a request over it comes back here.

Order: each step uses only earlier steps. Modules: `usb_desc` imports nothing; `hid_kbd` imports `usb_desc`;
`keymap` imports nothing; `typed` imports `hid_kbd` and `keymap`.

## 1. The steps

### 01. `src/usb_desc.cho` — H1 and H2 whole
* **One step of the walk** (H1): takes the bytes, how many count, an offset; answers the descriptor's
  length, its type and the next offset, or one of H1's refusals (each its own number; "the end" its own).
* **A configuration's header** (H2): takes the bytes and their count; answers the count the walk must use,
  the configuration value, the number of interfaces and whether it was cut, or refuses.
* Uses: nothing.
* Why one step: two functions that do not call each other, each a few comparisons on fixed offsets. Why
  not H3 too: H3 may be dropped (design section 4) and must be droppable without touching a built step.
* **Risk: low.** Two independent functions; six refusals in one, three in the other, all judged in a line.

### 02. `src/usb_desc.cho` — H3 whole
* **An interrupt endpoint's interval**: takes a speed and the interval byte; answers the controller's number
  or refuses.
* Uses: nothing. Dropped whole if #94 has it; no later step uses it.
* **Risk: low.** One function, arithmetic, two refusals.

### 03. `src/hid_kbd.cho` — H4, first part: one descriptor judged
* **One step of H4's walk**: takes the bytes, the count, whether the configuration was cut, and an offset;
  answers as step 01's walk does, except that a length past the count is "the end" when the configuration
  was cut and "broken" when it was not, and a type-4 descriptor shorter than 9 or a type-5 shorter than 7 is
  "broken". It is the one place H4's "broken descriptor" is decided.
* **What kind of interface is here**: takes the bytes and the offset of a type-4 descriptor that walk
  answered; answers: not class 3; class 3 and not a candidate (an alternate setting that is not 0 included:
  "class 3 seen"); a candidate, with its interface number.
* **Is this the endpoint wanted**: takes the bytes and the offset of a type-5 descriptor; answers whether
  it is interrupt and inward, and then its address, packet size and interval byte.
* Uses: 01 (the walk).
* Why split here: these are the facts of H4 that need no loop. Why the walk's step is here: both 04 and 05
  walk, and the rule for a cut configuration would otherwise be written twice.
* **Risk: low.** Three functions; one wraps step 01 with three more cases, two read fixed offsets.

### 04. `src/hid_kbd.cho` — H4, second part: the endpoint of one interface
* **A candidate's endpoint**: takes the bytes, the count, whether cut, and the offset just after a
  candidate interface; walks with step 03 until the next type-4 descriptor or the end; answers the first
  wanted endpoint with its three numbers, or "none", or "its packet size is 0" (no further endpoint is
  looked at), or "broken"; and the offset where it stopped.
* Uses: 03.
* Why its own step: it is the inner loop of H4. Left inside H4 it makes one function with two nested walks.
* **Risk: medium.** One function, one loop, joins two earlier functions, four ways to end.

### 05. `src/hid_kbd.cho` — H4, the rest: is this a keyboard this driver takes
* **The question of H4**: takes a configuration's bytes and count; begins the walk at the offset the
  header's own length byte says; stops at the first candidate that has its endpoint and reads nothing after
  it; answers the configuration value, the interface number and the endpoint's address, packet size and
  interval byte, or one of H4's five refusals (the header refused; broken; not a HID device; not a boot
  keyboard; no usable endpoint).
* Uses: 01 (header), 03 (walk, interface kind), 04 (a candidate's endpoint).
* Why not smaller: what is left is one walk over interfaces that remembers two things (was a class-3
  interface seen, was a candidate seen) and stops at the first candidate step 04 accepts.
* **Risk: medium**, the highest of the USB side. One function joining four earlier ones with five refusals;
  that is the shape that cost most in section 17, but with one pass, no state machine and each refusal
  decided by a value an earlier function already answered. Design's answers lowered it a little: "broken"
  and "cut" are now step 03's, and nothing after the answer is read. If its request is over the bound,
  there is nothing left to split: it goes back to Design.

### 06. `src/hid_kbd.cho` — H5 and H7 whole
* **A class request's bytes** (H5): takes a number that picks (Set_Protocol boot, Set_Idle 0, Set_Report
  lamps), an interface number and a slice with room for 8; writes the 8 setup bytes; refuses a pick that
  does not exist, an interface outside 0 to 255, a slice too short. *Cut's choice, as the design allows:
  one function with a pick, since the three differ in two bytes.*
* **A key event applied to the locks** (H7): takes the slice and the place of the one word, a usage and
  whether it is a press; answers whether the word changed.
* **The lamp byte** (H7): takes the slice and the place; answers the word.
* Uses: nothing.
* Why one step: three small functions that do not call each other; the longest literal is 8 bytes.
* **Risk: low.**

### 07. `src/hid_kbd.cho` — H6, first part: the questions a report is compared with
* **Is this value a key** (4 to 255 and not `0xE0..0xE7`).
* **Is this value among six places**: takes a slice, a place and a value.
* **A report judged**: takes the report's bytes and count; answers short, rollover or good.
* **Forget**: takes the state's slice and place; all nine words become 0; refuses a state not inside the slice.
* **Where a count is**: the place, within the state, of the count of short reports and of rollover reports
  (a function that answers a number, as H6 now says).
* Uses: nothing.
* Why split here: H6's ignoring rules and its "what is a key" rule are complete without the comparing.
* **Risk: low.** Four small independent functions and a constant or two.

### 08. `src/hid_kbd.cho` — H6, the rest: two reports to presses and releases
* **A report fed**: takes the state's slice and place, a report's bytes and count, and a slice for events
  with room for 20; answers how many events it wrote (releases of old keys, modifiers released, modifiers
  pressed, presses of new keys, in H6's order), raises the count of what it ignored (not past
  1,000,000,000), and makes the new report the state.
* Uses: 07.
* Why one function and not two: the four groups of events are four short loops over the same two sets of
  six; cutting between them would need a half-updated state to be defined, which the design does not have.
* **Risk: medium.** One function, four loops, two refusals and two "ignored" answers, joins three small
  questions. The state it keeps is nine words, not a state machine.

### 09. `src/keymap.cho` — H8 whole: the reader and the US layout
* **A place of a layout**: takes a layout's number, a usage and a column; answers the place, 0 for what
  does not exist.
* Uses: nothing.
* Why one step: one question; the US layout is its only data (section 3).
* **Risk: low to medium** (was medium). No joining, no refusal; the data is now, by H8's own words, a rule
  for letters, a rule for digits, one run of 10 and two runs of 11, all under what a model copied right.

### 10. `src/keymap.cho` — H9 (a) and (b): fixed keys and sequences
* **A fixed key's byte**: takes a usage; answers 13, 27, 127 or 9, or "not one".
* **A sequence key's bytes**: takes a usage and a slice with room for 4; writes 3 or 4 bytes and answers
  how many, 0 when the usage is not one of the ten; refuses a slice too short.
* Uses: nothing.
* **Risk: low.** Two independent functions; the ten sequences follow two rules (a final letter; a digit and `7E`).

### 11. `src/keymap.cho` — H9 (c): the keypad
* **A keypad key's character**: takes a usage and whether Num is on; answers `/ * - +`, or with Num on the
  digit or `.`, else "none".
* **A keypad key as another key**: takes a usage; answers the usage of the key of (b) it is when Num is off
  (End, Down, ... Delete), 0 for keypad 5 and for any other usage.
* Uses: nothing (it answers usages; step 13 gives them to step 10).
* Why apart from 10: eleven more pairs to get right; together the step would be four functions of data.
* **Risk: low.**

### 12. `src/keymap.cho` — H9 (d) and (e): a row under modifiers and locks, and Ctrl
* **A row's character**: takes a usage, the modifier byte, the locks and a layout's number; chooses the
  column (AltGr, else Shift, else plain), exchanges plain and Shift under Caps when the plain place is a
  letter; answers the character, or 0 when the place is 0 or above 127.
* **Ctrl on a character**: takes a character; answers the byte H9 (e) gives (for a space, the byte 0) or
  "no byte", the two told apart.
* Uses: 09 (the reader).
* **Risk: low to medium.** Two functions; the first reads the table twice (the plain place decides Caps).

### 13. `src/keymap.cho` — H9, the rest: a pressed key to bytes
* **The function of H9**: takes a usage, the modifier byte, the locks, a layout's number, a mode (one that
  is not 1 is 0) and a slice with room for 4; answers how many bytes it wrote, in H9's order (a) to (f).
* Uses: 10, 11, 12.
* Why it is one step now: every rule of (a) to (e) is already a function; what is left is their order,
  the mode, and Ctrl applied only after (d).
* **Risk: medium.** One function that joins five earlier ones, but with one refusal (the slice, "its one
  refusal") and no loop: an ordered chain of "if that one answered, write it".

### 14. `src/typed.cho` — H10 whole: the queue
* **Put** (1 to 4 bytes, all or none; the count of lost raised by the bytes not taken, not past
  1,000,000,000), **take** (the oldest or "none"), **how many wait**, **empty it**, and **where the count
  of lost is**. Each but the last takes the slice and the place of the queue's 66 words.
* Uses: nothing.
* Why one step: the screen's queue, the same size and shape, was built on the first reply (section 12, step 1).
* **Risk: low.** Four small functions over one layout of words, and a constant.

### 15. `src/typed.cho` — H11 whole: repeat
* **Pressed**, **released**, **due?**, **forget**: each takes the slice and the place of the two words;
  the first three take the clock, and pressed and due the delay and the period as well.
* Uses: nothing.
* Why one step: three of the four are two lines; only "due?" has a rule with branches.
* **Risk: medium.** Four functions, each with the same three or four refusals (the place, the clock, the two
  times). If the request passes the bound, the split is "due?" alone as a second step.

### 16a. `src/typed.cho` — H12, first part: the block begun, set, judged, gone
* **Begun** (H12): takes the slice, the block's place and the four settings (layout, mode, delay, period);
  refuses as H12 says; writes the settings and makes the other 98 words 0.
* **Set** (H12): the same four with the same refusals; changes those four words only.
* **The block judged**: takes the slice, the block's place and the clock; answers 0 or which is wrong (the
  102 words not inside the slice; the clock outside H11's range). The times are not its arguments: they are
  words of the block, judged when written.
* **Gone** (H12): steps 07 and 15 forget; the queue, the locks and the settings stay.
* Uses: 07, 15.
* Why split from 16b: H12 now names five functions and needs a sixth. These four touch the block's words
  and call nothing that types; 16b's two are the joins.
* **Risk: low to medium.** Four functions; begun and set carry the same five refusals, which is the most
  refusals of any step and they are judged in a line.

### 16b. `src/typed.cho` — H12, second part: a key typed, and the tick
* **A key typed**: takes the block and a usage; gives the usage to step 13 with the block's modifiers (the
  last believed report's), locks, layout and mode, and the bytes to the queue; answers how many bytes
  step 13 gave.
* **Ticked** (H12): takes the block and the clock; asks step 15, with the block's delay and period, whether
  a key is due and, if so, types it.
* Uses: 13, 14, 15, 16a.
* Why split from 17: "to H9, then its bytes to H10" is said twice in H12, for a press and for a tick. Built
  once and tested alone, it takes the two largest joins out of "fed".
* **Risk: medium.** Two functions, each a join of three earlier ones, no loop, one refusal each (16a's judge).

### 17. `src/typed.cho` — H12, the rest: fed a report
* **Fed**: takes the block, a report and the clock; step 08, writing its events in the block's own 20
  places; then for each event in order: a release to step 15; a press to step 06's locks, then "a key
  typed" (16b), then step 15's "pressed" when at least one byte was given. Answers whether the lamps
  changed. Its test is H12's own: `sendkey shift-a`, the repeat at 0, 500 and 550, Appendix C's twelve.
* Uses: 06, 08, 15, 16a, 16b.
* **Risk: high.** One function that joins five earlier ones over a loop of up to twenty events, and the
  only step whose test is a whole sequence of calls. What was done to lower it: the refusals are one call
  (16a's judge), H9 and the queue are one call (16b's "a key typed"), and, since Design's answer, the times
  and the events' room are the block's and not arguments to judge. Its body is a loop with two branches and
  no rule of its own beyond their order. Why it cannot go lower: the loop over the events of one report is
  the item; cut inside it and neither half can be tested from a report.

### 18. `src/keymap.cho` — H13 whole: the Spanish layout
* Adds layout 2 to the reader of step 09 (the one step that changes a function already built: no new
  function, new rows): layout 1 except H13's 22 rows, every other AltGr place 0. Last, so D3 can drop it.
* Uses: 09.
* **Risk: medium**, for the data only: 22 rows of three numbers, each row short, but many. The design asks
  the judge to check each row against OpenBSD's file before the step is believed; that is the judge's.

## 2. The risks, together

| risk | steps | count |
|---|---|---|
| low | 01, 02, 03, 06, 07, 10, 11, 14 | 8 |
| low to medium | 09, 12, 16a | 3 |
| medium | 04, 05, 08, 13, 15, 16b, 18 | 7 |
| high | 17 | 1 |

None of this is measured. The one thing section 17 says nothing measures before a build (thinking spent on
a join) is exactly what steps 05, 13 and 17 are exposed to; they are the three to read first after a run.

## 3. Tables and long data

A model did not copy a literal of 104 bytes and did copy one of 76 (section 10 item 3). H8 now says a
layout is rules and short rows inside the module, with no literal over 12 bytes, so no step needs a file
the builder does not write:

* **US (step 09)**: letters by rule; the digit keys' plain places by rule; their Shift places one run of
  10 characters; the eleven keys `0x2D..0x31`, `0x33..0x38` as two runs of 11 (plain, Shift); space, and
  `0x32` and `0x64` as `0x31`, by single rows.
* **Spanish (step 18)**: H13's 22 rows, each a usage and three small numbers; no run longer than one row.
  The request should give them as the design's table does (one row a line), never as one array.
* **Sequences and the keypad (steps 10, 11)**: two rules and eleven pairs; nothing to copy but single bytes.
* **Class requests (step 06)**: 8 bytes each.
* The held-out tests can check every place of a layout by loop against the second implementation; that is
  the judge's, and is said here only because it is what catches a wrong row.

## 4. Questions back to Design

The nine of the first cut are answered (`keyboard.md` section 7). One is left, found on reading the answer
to the first:

1. **H4, one byte left over** (step 03). H1 refuses when fewer than 2 bytes are left and more than 0. H4's
   list of what is a broken descriptor does not name that case, for a cut configuration or a whole one. Is
   one stray byte at the end "the end" (when cut, or always) or a broken descriptor? It does not stop the
   step being specified if Specify lists its reading; it is the design's to say.

## 5. Left out of this run

* No host item is left out. **H3 (step 02)** is built unless Design says #94 already has it.
* **H13 (step 18)** is last so that D3 can drop it and nothing waits for it.
* Machine items M1 to M9 and decisions D1 to D10 are not host work and are not cut here.
