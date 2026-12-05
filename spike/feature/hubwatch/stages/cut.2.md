# The hub watch, cut into steps (cut.2)

**Status (2026-12-05): a cut. Nothing is built or measured; no request exists, so no step's size in bytes is known.**
Made from `out/design.2.md` (whole now: sections 1 to 5; the first cut stopped because section 4 was missing).
The design is not changed. `set/cut.tsv` says the same order and needs.

All ten steps are in one new module, `src/hub_watch.cho` (edition 12, imports `usb_port` only, every row `[]`).
Step 01 creates it. H1 to H23 become ten steps; names and rules are the design's. No long table is needed: the
largest is the 14-word block layout (about 1.3 KB), which every request that takes the block carries.

**Not cut, as not host work:** section 4's Machine part (S1 to S6, M1 to M8) and the decisions D1 to D5. D1 to D5
are defaults the host rules already carry (`at` is an argument; D5 is `add`'s -3).

## Shape

* One to four small independent functions a step. A function that joins earlier ones, or has many ordered refusals
  (`due`, `add`, `gone`, `hear_says`, `heard`), is alone or has one small partner.
* Number-only helpers (H1 to H8) do not take the block; they come before what calls them. `heard` (H23) is last, alone.
* **How a test reaches a state.** The design publishes what each word holds, so a held-out test may write words of its
  slice after `begin` (a used entry: word 0 not 0, words 1 to 6; the cursor: words 2 and 3). No step needs a later
  step to set up its test; steps 02, 05, 06 build entries that way because `add` is step 07.
* `inside` (private, judges the block) is made in step 01; later requests name it as "in the file already".

## Steps

### 01. The file, the block begun and read — H9, H10, H11
* Creates `src/hub_watch.cho`; private `inside` (the 50 words are in the slice: `at >= 0`, `at <= len(w) - 50`).
* `room()` answers 50. `begin(w, at)`: -1 when not inside, nothing written; else all 50 words 0, then word 0 -1 and
  word 1 200; answers 0. `word(w, at, i)`: header word `i` (0..7), else 0, and 0 when not inside. `entry_word(w, at, e,
  i)`: word `i` (0..6) of entry `e` (0..5) at `at + 8 + 7e + i`, else 0, and 0 when not inside.
* Uses: nothing. Why first: what every later test reads with.
* **Risk: low.** A constant, a write loop, two getters with an index range each; the entry index is the one slip.

### 02. The gap, how many kept, which slot, which free — H12, H13, H14, H15
* `period(w, at, ms)`: -1 not inside; -2 for `ms` below 10 or above 60,000 (nothing written); else word 1 is `ms`, 0.
  `kept(w, at)`: 0 when not inside, else the count of used entries (word 0 not 0). `find(w, at, slot)`: -1 when not
  inside or `slot` outside 1..63, else the lowest entry with word 0 equal to `slot`, -1 if none. `free_entry(w, at)`:
  -1 not inside, else the lowest unused entry, -1 when all six are used.
* Uses: 01. Why one step: four short functions, none calls another.
* **Risk: low.** What a model may mix up: `period`'s -1 before -2, and `kept` answering 0 where the searchers answer -1.
  The request lists these in a table.

### 03. Nibbles and counters — H1, H2, H4, H5
* `nibble(v, p)`: -1 for `v` below 0 or 2^60 or more, or `p` outside 1..15; else the 4 bits of `v` at bit `4(p-1)`.
  `with_nibble(v, p, n)`: -1 when `v` or `p` is outside that range or `n` outside 0..15; else `v` with that nibble
  replaced. `more(v)`: `v + 1` below 1,000,000,000, else `v`. `turn(v)`: 0 when `v` is below 0 or 999,999,999 or more,
  else `v + 1`.
* Uses: nothing (no block). Why one step: four independent number functions of a few lines.
* **Risk: low.** 2^60 must be a literal in the request (1152921504606846976); if shifts are unsure, Specify gives the
  divisor form.

### 04. A clock, the meaning of an answer, which code moves, which port to clear — H3, H6, H7, H8
* `time_up(last, gap, now)`: in order: `now` outside 0..2^62: 0; `gap` below 10 or above 60,000 read as 200; `last`
  below 0: 1; `last` above `now`: 1; `now - last >= gap`: 1; else 0. `meaning(before, says)`: -1 for `before` outside 0..8
  or `says` outside 0..7; `before` 0: 4 when bit 2 of `says` is set, else 0; else `usb_port.fate((before - 1) % 2,
  says)`. `moves_on(code)`: -1 outside 0..6; 1 for 1, 2, 3, 4, 6; 0 for 0 and 5. `clear_of(status, change)`: `s =
  usb_port.hub_says(status, change)`; -1 when `s` is -1; 1 for 4..7; 0 for 0..3.
* Uses: no earlier step; calls `usb_port.fate`, `usb_port.hub_says` (seed). Why one step: four independent functions.
* **Risk: medium.** `time_up` has an order (subtract only when 0 <= last <= now); `meaning` has a base case and a fate
  case. Both examples-heavy. The request says `fate` is called only after the range check.

### 05. Which hub and port next — H16, H17
* `next_used(w, at, e)`: -1 not inside; else the first used entry among `e+1`..`e+6` taken round 6 (`e` last), -1 if
  none; `e` outside 0..5 read as 5. `next_at(w, at)`: `e*16 + p` of what is asked next, -1 not inside; reads cursor `e0`
  (word 2), `p0` (word 3), `n0` (entry `e0`'s word 4, as 15 when above 15); in order: no ask yet (`e0` outside 0..5 or
  `p0` outside 1..15): first used entry's port 1; entry `e0` used and `p0 < n0`: `e0*16 + p0 + 1`; else the next used
  entry's port 1, or -1. Writes nothing.
* Uses: 01. Why alone: `next_at` calls `next_used` and its three outcomes are ordered; the wrap and the one-hub case
  (that hub again from port 1) are where a model errs.
* **Risk: medium.** One call, a modular wrap. Examples: one hub, two hubs, a free entry between, a cursor out of range,
  a hub with 0 ports or more than 15.

### 06. Is a port to be asked now — H18
* `due(w, at, now)`: -1 not inside; `now` outside 0..2^62: 0; `kept` is 0: 0; `time_up(word 0, word 1, now)` is 0: 0;
  `next_at` below 0: 0; else word 0 becomes `now`, word 2 `a / 16`, word 3 `a % 16`, word 5 one more capped; answers 1.
  Only the last rule writes.
* Uses: 01, 02 (`kept`), 03 (`more`), 04 (`time_up`), 05 (`next_at`). Why alone: joins four earlier steps, five refusals.
* **Risk: high.** Lowered by: each sub-decision is a built, tested function; `due` itself is a chain of five comparisons
  and one write, no loop; the request names the functions it may call and tabulates which words each outcome writes.

### 07. A hub kept; a silence heard — H19, H21
* `add(w, at, slot, root, depth, route, ports)`: -1 not inside; -2 when `slot` outside 1..63, `root` 1..255, `depth`
  0..4, `route` 0..1048575 or `ports` 1..15 fails (nothing written); `find` finds `slot`: its words 0..6 become `slot,
  root, depth, route, ports, 0, 0`, answers that entry; `free_entry` is -1: -3, nothing written; else the same seven
  words at the free entry, answers it. The header is not written. `hear_silence(w, at, e)`: -1 when not inside or `e`
  outside 0..5; word 6 one more capped; entry word 5 `n`: 0 or 1 becomes `n+1`, answers 5; 2 becomes 3 and word 4
  becomes `turn(word 4)`, answers 6; any other `n`: answers 5, nothing more.
* Uses: 01, 02 (`find`, `free_entry`), 03 (`more`, `turn`). Why one step: the two do not call each other.
* **Risk: medium.** `add` has the most refusals and a seven-word write; `hear_silence` three cases. The range table for
  `add` goes in one place in the request.

### 08. A hub forgotten, and those behind it — H20
* `gone(w, at, slot)`: -1 not inside; -2 `slot` outside 1..63; 0 when `find` is -1 (nothing written); else read that
  entry's root, depth, route, zero its seven words, then each other used entry `b` has its seven words zeroed when
  `usb_port.behind(root, depth, route, b's root, b's depth, b's route)` is 1; word 7 one more capped once for each entry
  zeroed; answers that count (1 to 6). The cursor is untouched.
* Uses: 01, 02 (`find`), 03 (`more`); calls `usb_port.behind` (seed). Why alone: a loop that must read before it writes,
  and a count that is both the answer and a repeat count.
* **Risk: medium.** The trap is zeroing the entry before its place is read; the request says read first and gives a hub
  with one behind it, a sibling hub, and a same-depth neighbour of another route.

### 09. What one port's answer does — H22
* `hear_says(w, at, e, p, says)`: -1 for not inside, `e` outside 0..5, `p` outside 1..15 or `says` outside 0..7; else `v`
  = entry word 6 (0 if below 0 or 2^60 or more), `before = nibble(v, p)` (0 if above 8), `code = meaning(before, says)`;
  entry word 6 becomes `with_nibble(v, p, says + 1)`, word 5 becomes 0, and word 4 becomes `turn(word 4)` when
  `moves_on(code)` is 1; answers `code` (0 to 4).
* Uses: 01, 03 (`nibble`, `with_nibble`, `turn`), 04 (`meaning`, `moves_on`). Why alone: joins five earlier functions
  and writes three words; the design splits it out of `heard` for this.
* **Risk: high.** Lowered by: one group of refusals, no loop, a straight sequence of calls listed in order, and every
  number it uses built in 03 and 04. The request gives about six (before, says) cases with the answer and the three
  words after.

### 10. The layer's answer heard — H23
* `heard(w, at, status, change)`: -1 not inside; -2 when the cursor's `e` (word 2) is outside 0..5 or `p` (word 3) is
  outside 1..15; -3 when entry `e` is free; -2 when `p` is above the entry's word 4 (15 if above 15); `status` -1:
  answers `hear_silence`; -4 for `status` or `change` outside 0..65535 (nothing written); else answers
  `hear_says(.., usb_port.hub_says(status, change))`. Answers 0 to 6; negatives write nothing; the cursor does not move.
* Uses: 01, 07 (`hear_silence`), 09 (`hear_says`); calls `usb_port.hub_says` (seed). Why last, alone: joins the two answer
  paths with five refusals.
* **Risk: medium.** The work is in 07 and 09; what is left is the order of refusals (`status` -1 is silence even with a
  bad `change`) and two calls.

## Risks together

| risk | steps |
|---|---|
| low | 01, 02, 03 |
| medium | 04, 05, 07, 08, 10 |
| high | 06, 09 |

None measured.

## For Specify

1. Every request that takes the block carries its layout table (~1.3 KB); 06, 07 and 09 are the largest, perhaps 5 to 6 KB.
2. A held-out test must not call a later step's function: 05's and 06's tests build entries by writing words, not `add`.
3. `next_at` and `due` answers are `e*16 + p`; give the decoding (`/ 16`, `% 16`) once.
4. Every request: judge a number before arithmetic on it; literals 2^60 = 1152921504606846976, 2^62 = 4611686018427387904.
5. `begin`, `word`, `find`, `due`, `add`, `gone`, `heard`, `more`, `turn`, `period` were not tried as function names on this
   compiler; Specify should try them.

## Left out, and defaults taken

* No host item is left out: H1 to H23 are in steps 01 to 10.
* **Default taken:** the design's build-order line ends "H24 last, alone"; there is no H24. I took it to mean H23
  (`heard`), built last and alone. It does not change the cut.
* **Default taken:** `heard` and `hear_says` may read entry words with `word`/`entry_word` or directly; the Uses column
  lists 01 either way (`inside` is there).
* No question to Design: no item was too imprecise to become a request, and no two items need each other.
