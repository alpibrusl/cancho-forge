# A hub that is asked: design

*(Designed 2026-12-05 from the checkout at PR 174 and the seed's `usb_port.cho` and `kbd_watch.cho` (`in/src/`).
Nothing of it built or run. Read: `in/brief.md`, `in/unplug-design.md` (whole), `CLAUDE.md`, `docs/keyboard.md` 9,
`docs/usb.md` (hubs, "as built", "Not done"), `src/usb.cho`, `src/usb_dev.cho`, `src/usb_kbd.cho`.)*

## 1. The brief, as understood

**Sentence.** cancho-os notices that a device behind a USB hub has gone or come, with nobody asking.

**Decided by the owner.** D4 of the round before, as recommended: the hubs are asked. While a hub is kept, its
ports are asked their status in turn, on a period, and what they answer moves `changes`. The hub's interrupt
endpoint is not used.

**In.** Every decision of that asking, in one new pure module: which hub and port next, and when; what an answer
means against what that port said before; when `changes` moves; what is forgotten when a hub goes. The seam the
layer's machine part must keep.

**Out.** No line of `usb_dev.cho`, `usb.cho`, `kernel.cho` is written. No board. Nothing of the keyboard's driver.

**Done.** The host items of section 4, each judged by a held-out test. The machine items, each with what would
show it.

## 2. What exists and what is missing

**Exists.**
* A hub's port is asked its status: `control(.., 0xa3, 0, 0, p, 4)`, four bytes into the data page; `port_status`
  keeps the first two and answers -1 when the hub did not answer (usb.cho:370-375).
* A hub's port "connection changed" is cleared by `control(.., 0x23, 1, 16, p, 0)` (usb.cho:389).
* Each hub is walked at `usb`: configured, its port count read (usb.cho:474), the controller told (usb.cho:499),
  the count held to 15 (usb.cho:505), each port asked once (usb.cho:517-545). `hub` knows slot, root, route, depth.
* A device's place is kept: word 3 of its list `root | depth << 8 | speed << 16 | class << 24`, word 4 its route
  (usb.cho:50-54; `slot_in`, usb_dev.cho:`slot_in`). A device behind a hub at depth d has its route made by
  `xhci_ctx.route_of(route, d, p)` (usb.cho:528).
* The pure functions of the round before: `usb_port.hub_says` (usb_port.cho:35), `fate` (:48), `behind` (:75);
  `kbd_watch` (kbd_watch.cho:16-165), which takes `changes` as a number and compares it.
* An edition-12 module may import another (typed.cho imports hid_kbd and keymap).
* The kept state `st` is 960 words (usb.cho:680-690). Words 0 to 25 are named (usb.cho:11-39), 128 to 959 are the
  lists. **Words 26 to 127: no line of `src/` uses them** (grep of `st[26]` to `st[127]`: none; `st[11]` is the
  bus's adapter, usb_dev.cho:411). `usb.list` makes `st` new and all zero each time (usb.cho:717).

**Missing.**
* **A hub's ports say nothing by themselves** (usb.md:561: the hub's own endpoint is not used; usb.md:743).
  On the Pi 4 the keyboard is at 1.4, behind the hub inside the controller's chip (usb.md:644): its root port
  never changes.
* **Nothing remembers what a hub's port said.** `usb` asks each once and keeps nothing of it.
* **The port count of a hub is not kept.** It is read at usb.cho:474 and given to the controller, nothing more.
* **A change bit is read by nobody.** `port_status` drops bytes 2 and 3.
* **No time-driven asking.** Nothing in `usb_dev` or `usb` is called on a clock.
* **Not measured:** what one ask costs (a control transfer, plus `recall` and `keep` of about 3,800 register
  accesses, keyboard.md 9.1), how a hub answers while one of its devices is pulled, how long a silent hub keeps
  `control` waiting (its wait is up to 1 s, usb.cho:224).

## 3. The parts

| part | file | what it is | holds | row |
|---|---|---|---|---|
| the hub watch | `src/hub_watch.cho` **(new, host)** | which hub's port is asked next and when; what an answer means; when `changes` moves; what is forgotten | 50 words of a slice it is handed | `[]` |
| a port read | `src/usb_port.cho` (seed) | `hub_says`, `fate`, `behind`: **not changed** | nothing | `[]` |
| the keyboard's watch | `src/kbd_watch.cho` (seed) | **not changed**: it takes `changes` as it is | its 8 words | `[]` |
| the layer | `src/usb_dev.cho`, `src/usb.cho` | `changes` asks one port a period; `renew` asks them all; `hub` registers (machine, its people's) | the 50 words in `st` | as today |

`hub_watch`: edition 12, imports `usb_port` only, every row `[]`, no capability, no heap, **no trap on any
numbers** (a number is judged before arithmetic is done on it), refusals are numbers. As `kbd_watch`.

**Where its words are.** `st[64]` to `st[113]` (D1). They are in the kept words, so they are kept with the rest
and **forgotten when `usb` starts the controller over**, which is when every slot is meaningless. The module takes
`w` and `at`, so a block in `k` instead changes nothing in it.

**The block.** Word i is `w[at + i]`. 8 words of header, then 6 entries of 7 words from `at + 8`; word i of
entry e is `w[at + 8 + 7 * e + i]`. `room()` is 50. Every function that takes the block refuses with -1, nothing
written, when `at < 0` or `at > len(w) - 50` (one private judge `inside`), except the getters, which answer 0.

| header word | holds |
|---|---|
| 0 | the millisecond of the last ask; -1 none yet |
| 1 | the gap between two asks in ms (200 at `begin`) |
| 2, 3 | the cursor: the entry (0 to 5) and the port (1 to 15) asked last; port 0 none yet |
| 4 | **moves**: the number the layer adds into `changes`; 0 to 999,999,999, then 0 again |
| 5 | asks made, counted by `due` (capped at 1,000,000,000, as `kbd_watch.more`, kbd_watch.cho:125) |
| 6 | answers that were no answer, counted by `heard` (capped) |
| 7 | entries forgotten, counted by `gone` (capped) |

| entry word | holds |
|---|---|
| 0 | the hub's slot, 1 to 63; **0: the entry is free** |
| 1, 2, 3 | its root port (1..255), its depth (0..4), its route (0..1048575): the layer's own words |
| 4 | its ports, 1 to 15 |
| 5 | no-answers in a row, 0 to 3 (3: the silence was reported; it stays 3 until the hub answers) |
| 6 | what each port said last: 15 nibbles, port p at bits `4 * (p - 1)`. A nibble is **0: never asked**, or `says + 1`, 1 to 8 (`says` is `hub_says`'s answer, 0 to 7) |

An all-zero block is a valid empty one: no hub is kept, so nothing is asked and nothing moves. (`usb.list` makes
`st` all zero each time, usb.cho:717, so a block in `st` needs no `begin`; a block in `k` does.) `begin` zeroes
all 50 words, then sets words 0 and 1.

Getters (`word`, `entry_word`, `kept`) answer 0 for a block not inside or an index out of range. The searchers
(`find`, `free_entry`, `next_used`, `next_at`) answer -1. The rest answer -1 for a block not inside, as the
sentence above says. An entry is **used** when its word 0 is not 0, everywhere below.

**Why 6 hubs, 15 ports.** The Pi 4 measured three hubs (usb.md:627-634); the layer holds 13 devices (usb.md:609).
A hub that does not fit is not watched (D5). 15 is the layer's own clamp (usb.cho:505), and depth 4 is the
deepest hub that is configured (usb.cho:456).

**How it works, in one paragraph.** `changes` is called once a keyboard period (250 ms, `kbd_watch.tick`).
Each call asks `hub_watch.due` with the time. It answers 1 when a gap has passed and a hub is kept, and puts in
the cursor the next port, hub after hub, port after port, round and round. The layer sends that one port a status
request and gives the two words it got (or -1) to `heard`. `heard` compares them with what that port said last.
A port that went or came moves word 4. A port that said "changed" has the change cleared. A hub that gives no
answer three times in a row also moves word 4, once. `changes` is the layer's own count of the controller's
events plus word 4, so it is different from the last one whenever a device came or went, root or hub. Then
`kbd_watch.saw`, `renew` and the look go on as the round before designed. A hub that went is `gone`: it and the
hubs behind it leave the block.

## 4. The work

**Conventions.** Every function below is `pub` except `inside`, so a test reaches each one. 2^62 is
4611686018427387904; 2^60 is 1152921504606846976. `E(e, i)` is the place `at + 8 + 7 * e + i`, entry `e` word `i`.
"One more, capped": v below 1,000,000,000 becomes v + 1, else stays. A number is judged before any arithmetic is
done on it. A refusal writes nothing. A place's depth and route are the hub's own: the root device is depth 0,
route 0 (usb.cho:758); what is on port p of a hub at (depth, route) is at depth + 1 and route
`route | p << 4 * depth` (usb.cho:543, xhci_ctx.cho:76-85), so `usb_port.behind` fits the entries
(usb_port.cho:75).

**Who calls whom.** `due` calls `kept`, `time_up`, `next_at` (which calls `next_used`) and `more`. `add` calls `find`
and `free_entry`. `gone` calls `find`, `usb_port.behind` and `more`. `heard` calls `hear_silence` or `hear_says`;
`hear_says` calls `nibble`, `meaning` (which calls `usb_port.fate`), `with_nibble`, `moves_on`, `turn`;
`hear_silence` calls `more`, `turn`. `heard` and `clear_of` call `usb_port.hub_says`. Nothing else calls anything.

### Host

Order that builds: H1 to H8 (numbers only, any order); H9 to H14; H15, H16, H19, H20 (searching); H17, H18, H21
(they use those); H22, H23; H24 last, alone. Each is judged by a second implementation written from this text:
sequences of calls and the words after each; about a third of the cases are refusals and the edges.

**H1 (host). `nibble(v, p)`.** `v` below 0 or 2^60 or more, or `p` below 1 or above 15: -1. Else the 4 bits of `v`
at bits `4 * (p - 1)`: `v >> 4 * (p - 1) & 15`.

**H2 (host). `with_nibble(v, p, n)`.** `v` or `p` outside H1's range, or `n` below 0 or above 15: -1. Else `v` with
that nibble replaced by `n`, every other bit as it was.

**H3 (host). `time_up(last, gap, now)`.** In this order: `now` below 0 or above 2^62: 0. `gap` read as 200 when below
10 or above 60,000. `last` below 0: 1. `last` above `now` (the clock went back): 1. `now - last` at least `gap`: 1.
Else 0. The subtraction is done only when 0 <= `last` <= `now`. As `kbd_watch.tick` rules 3 to 5 (kbd_watch.cho:81-96).

**H4 (host). `more(v)`.** v below 1,000,000,000: v + 1; else v. As kbd_watch.cho:125.

**H5 (host). `turn(v)`.** v below 0, or 999,999,999 or more: 0. Else v + 1. (The count of moves goes round, so it
never stops moving; `more` would stop it.)

**H6 (host). `meaning(before, says)`.** What a port's answer means against the one before. `before` is a nibble as
the entry keeps it (0 never asked, else `says + 1`, 1 to 8). `before` outside 0..8, or `says` outside 0..7: -1. In
this order: `before` is 0: 4 when `says / 4 % 2` is 1 (the connection changed since the layer last cleared it), else
0. Else `holds = (before - 1) % 2` (the port's last answer said "connected") and the answer is `usb_port.fate(holds,
says)`: 0 nothing, 1 went, 2 came, 3 went and another came. So the answers are 0 to 4.

**H7 (host). `moves_on(code)`.** Does a code of `heard` move `changes`? `code` below 0 or above 6: -1. 1, 2, 3, 4, 6: 1.
0 and 5: 0. (Codes: 0 nothing, 1 went, 2 came, 3 went and came, 4 changed at the first look, 5 no answer, 6 a hub
silent three times.)

**H8 (host). `clear_of(status, change)`.** Must the layer clear this port's "connection changed"? `s =
usb_port.hub_says(status, change)`; `s` below 0: -1 (no answer, or numbers outside 16 bits: clear nothing). `s` 4 to
7: 1. `s` 0 to 3: 0.

**H9 (host). `room()`:** 50.

**H10 (host). `begin(w, at)`.** Not inside: -1, nothing written. Else all 50 words become 0, then word 0 becomes -1
and word 1 becomes 200; answers 0.

**H11 (host). `word(w, at, i)`.** `i` 0..7, block inside: the header word `i`. Else 0. Writes nothing.
**`entry_word(w, at, e, i)`:** `e` 0..5 and `i` 0..6, block inside: `E(e, i)`. Else 0. Writes nothing.

**H12 (host). `period(w, at, ms)`.** Not inside: -1. `ms` below 10 or above 60,000: -2, nothing written. Else word 1
becomes `ms`; answers 0.

**H13 (host). `kept(w, at)`.** Block not inside: 0. Else how many of the 6 entries are used, 0 to 6.

**H14 (host). `find(w, at, slot)`.** Not inside, or `slot` below 1 or above 63: -1. Else the lowest `e` whose word 0
equals `slot`; -1 when none.

**H15 (host). `free_entry(w, at)`.** Not inside: -1. Else the lowest unused `e`; -1 when all 6 are used.

**H16 (host). `next_used(w, at, e)`.** Not inside: -1. Else the first used entry among `e + 1`, `e + 2`, ... `e + 6`
taken round 6 (so `e` itself is last); -1 when none is used. An `e` outside 0..5 is read as 5 (so the first used entry
from 0 answers).

**H17 (host). `next_at(w, at)`.** What is asked next, as `e * 16 + p`. Not inside: -1. Read `e0` = word 2, `p0` =
word 3, and `n0` = entry `e0`'s word 4 read as 15 when above 15. In this order:
1. `e0` outside 0..5, or `p0` outside 1..15 (none asked yet): `n = next_used(w, at, 5)`; -1 when `n` is -1, else
   `n * 16 + 1`.
2. entry `e0` is used and `p0 < n0`: `e0 * 16 + p0 + 1`.
3. Else `n = next_used(w, at, e0)`; -1 when `n` is -1, else `n * 16 + 1`.
Writes nothing. With one hub, step 3 gives that hub again from port 1.

**H18 (host). `due(w, at, now)`.** Is a port to be asked now? In this order:
1. not inside: -1.
2. `now` below 0 or above 2^62: 0.
3. `kept` is 0: 0 (word 0 is not written, so the first hub is asked at once).
4. `time_up(word 0, word 1, now)` is 0: 0.
5. `a = next_at`; `a` below 0: 0 (cannot happen after 3; kept so the function is whole).
6. Else word 0 becomes `now`, word 2 `a / 16`, word 3 `a % 16`, word 5 one more, capped; answers 1.
Only at 6 is anything written.

**H19 (host). `add(w, at, slot, root, depth, route, ports)`.** A hub is kept. In this order:
1. not inside: -1.
2. `slot` outside 1..63, `root` outside 1..255, `depth` outside 0..4, `route` outside 0..1048575, `ports` outside
   1..15: -2, nothing written.
3. `e = find(slot)` is 0 or more (the same slot again): entry `e` words 0 to 6 become `slot, root, depth, route,
   ports, 0, 0`; answers `e`.
4. `e = free_entry` is -1: -3, nothing written (the hub is not watched, D5).
5. Else the same seven words at `e`; answers `e`.
Nothing of the header is written.

**H20 (host). `gone(w, at, slot)`.** A hub's slot was given back. In this order:
1. not inside: -1.
2. `slot` outside 1..63: -2.
3. `e = find(slot)` is -1: 0, nothing written.
4. Read entry `e`'s root, depth, route. Its seven words become 0. `count` is 1. Then for every other used entry `b`,
   in order: when `usb_port.behind(root, depth, route, b's root, b's depth, b's route)` is 1, `b`'s seven words
   become 0 and `count` is one more. (`behind` answering -1 or 0: `b` stays.)
5. Word 7 becomes one more, capped, `count` times. Answers `count`, 1 to 6.
The cursor (words 2, 3) is not touched: `next_at` steps over a free entry.

**H21 (host). `hear_silence(w, at, e)`.** The hub in entry `e` gave no answer. Not inside, or `e` outside 0..5: -1.
Word 6 one more, capped. Let `n` be entry `e`'s word 5. In this order: `n` 0 or 1: word 5 becomes `n + 1`; answers 5.
`n` is 2: word 5 becomes 3, word 4 becomes `turn(word 4)`; answers 6. Any other `n`: nothing more; answers 5.

**H22 (host). `hear_says(w, at, e, p, says)`.** Port `p` of entry `e` said `says`. Not inside, `e` outside 0..5, `p`
outside 1..15, or `says` outside 0..7: -1. Else `v` = entry word 6, read as 0 when below 0 or 2^60 or more;
`before = nibble(v, p)`, read as 0 when above 8. `code = meaning(before, says)`. Then entry word 6 becomes
`with_nibble(v, p, says + 1)`, entry word 5 becomes 0, and when `moves_on(code)` is 1 word 4 becomes `turn(word 4)`.
Answers `code`, 0 to 4.

**H23 (host). `heard(w, at, status, change)`.** The layer asked the port `due` named and got these two words, or
`-1` and `-1` when the hub did not answer. In this order:
1. not inside: -1.
2. `e` = word 2 outside 0..5, or `p` = word 3 outside 1..15 (no ask is owed): -2.
3. entry `e` is free: -3 (the hub went since `due`).
4. `p` above entry `e`'s word 4 (read as 15 when above 15): -2.
5. `status` is -1: answers `hear_silence(w, at, e)`.
6. `status` below 0 or above 65535, or `change` below 0 or above 65535: -4, nothing written.
7. Else answers `hear_says(w, at, e, p, usb_port.hub_says(status, change))`.
Answers 0 to 6 are the codes of H7; the negative ones are refusals and write nothing.
It does not move the cursor: only `due` does.

**Existing functions change: none.** `usb_port` and `kbd_watch` answer every input as before, because this
module only calls `usb_port` and never edits it.

### Machine

**The seam, in what the layer must do.** Its people agree or object to each line.
* **S1.** `hub` (usb.cho:455), after its port count is clamped (usb.cho:505-507) and before the ports are powered, calls
  `add(st, 64, slot, root, depth, route, ports)`. -3: one line, "not watched", and the walk goes on. -2: one line.
* **S2.** Every slot the layer gives back (usb.cho:342-350, and `renew`) is passed to `gone(st, 64, slot)`. It
  does nothing for a slot that is not a hub, so the layer need not know which.
* **S3.** `changes` calls `due(st, 64, now)` with the same millisecond clock `kbd_watch.tick` is given. On 1:
  `slot = entry_word(st, 64, word(st, 64, 2), 0)`, `p = word(st, 64, 3)`; one `control(.., 0xa3, 0, 0, p, 4)` (as
  usb.cho:370-375); status is bytes 0 and 1, change bytes 2 and 3, or -1 and -1 when `control` answers 0. Then
  `heard`, then `clear_of`, and when that is 1 `control(.., 0x23, 1, 16, p, 0)` (usb.cho:389). **`heard` once after
  each `due` of 1, before the next `due`.** `changes` answers its own events' count plus `word(st, 64, 4)`.
  No branch of the layer judges a number: it passes numbers.
* **S4.** `port_status` (usb.cho:370) keeps two bytes; a sibling keeps four (the change word). `port_status` is as it is.
* **S5.** `renew` compares what each port of each kept hub says with its slot lists, with `usb_port.fate`, as the
  round before designed (L2). It needs nothing of the nibbles. A hub that came: `add`. A hub that went: `gone`.
* **S6.** `usb.list` makes `st` new, so the block is empty after it; `hub` fills it again. Nothing calls `begin`
  for a block in `st`.
* **Asked of the layer:** `changes` called at least once a gap (it is, every 250 ms); a slot given back is passed to
  `gone`. **Handed up:** the numbers `due` names; nothing else.

**M1 (machine). Hubs are kept.** *QEMU `virt`, qemu.yml:659 (hubs at 1, 1.3 and 1.3.4).* A line (the layer's people
choose its place; `usb keyboard`'s is one) says three hubs kept. With seven hubs: six kept and one "not watched".
**M2 (machine). The round goes.** *QEMU, `usb-hub` of 8 ports (usb.md:585), idle 3 s.* Word 5 rises about every
250 ms; word 3 runs 1 to 8 and starts again. **M3 (machine). A pull behind a hub.** *QEMU, `device_del` of a keyboard on
a hub (peer.py needs the word, as the round before said).* Word 4 rises by exactly 1 within one round (8 asks, about
2 s), `usb keyboard` says `on, none found` with why -2. **M4 (machine). The change is cleared.** *The same.* After the
pull word 4 does not rise again; `usb trace` shows the 0x23, 1, 16 request once. **M5 (machine). A hub pulled.**
*QEMU, `device_del` of the hub.* After three asks of it word 4 rises once; `renew` calls `gone`; `kept` falls by the
hub and those behind it; word 7 rises by the same; no further rise. **M6 (machine). The first look and the bit.**
*`usb trace` of the four bytes after a pull and after a put-back.* It shows the change word's bit 0 set and held
until cleared; this is the one thing H6 assumes from memory (below). **M7 (machine). The board.** *One Pi 4, one
session, said so.* The keyboard at 1.4 pulled and put back: `usb keyboard` follows without a command. The time to
notice and what a watch costs: **not measured**. **M8 (machine). CI.** M3 and M5 as lines of qemu.yml, both backends.

**From memory.** That a hub keeps a port's "connection changed" (word 2, bit 0) until it is cleared, and sets it on a
come and on a go (USB 2.0, 11.24.2.7.2 and 11.12.3; read only as far as usb.cho:389 clears feature 16). Settled by
M6. If it is false H6's `g` rules never fire and a device that came and went between two asks is missed; a go or a
come that stays is still seen through `c`.

### Decision

**D1 (decision). Where the 50 words are.** *Recommended and default: `st[64]` to `st[113]`* (no line of `src/` uses
`st[26]` to `st[127]`: grep). They are kept with `st` and empty after `usb.list`. The other: `k`, 50 words more in
`table.table_room()`. The host work does not wait: `at` is an argument.
**D2 (decision). The gap and the order.** *Default: a gap of 200 ms (H10), one port a `due`, hub after hub.* So a
round takes (all ports of all kept hubs) times 250 ms: 8 ports 2 s, 15 ports 3.75 s. *Not measured.* Other: all of a
hub's ports in one call (a control transfer each, cost unknown). `period` moves the gap; a rule change is H3 and H18.
**D3 (decision). The first answer of a port is a base**, and moves only when the change bit is set (H6). Other: never
moves (a change before the first look is missed) or always moves for a connected port (one needless `renew` a hub).
*Default as H6.*
**D4 (decision). Three silences in a row move once** (H21). Other: one (a busy hub costs a `renew`) or five (a
pulled hub is noticed later). *Default 3; not measured.*
**D5 (decision). 6 hubs and 15 ports.** A hub that does not fit is not watched (H19 step 4, -3), and its devices are
seen only at the next `usb`. *Default as written; the Pi 4 has three (usb.md:627-634).* The room is the only number
that changes: `room()` (H9) and the 6 and 7 of the entry layout.

## 5. What this does not do, and what would show it wrong

**Does not.**
* Use the hub's interrupt endpoint (usb.md:561): a pull is seen when its port is next asked, not at once.
* Say which device came or went: it moves a number; `renew` finds out.
* Find hubs: only `hub` and `renew` call `add`.
* Watch a hub that does not fit, a port above 15, or a hub deeper than 4 (usb.cho:456 does not configure it).
* Write any of `usb_dev.cho`, `usb.cho`, `kernel.cho`; run on a board; touch the keyboard's driver.
* Say what one ask costs: **not measured**.

**Would show it wrong.**
* A hub that drops its change bit or never sets it (M6): then a swap between two asks is missed.
* A clear that does not take (M4): the same port would answer 3 at every ask and `changes` would move for ever.
* A slot given back that was a hub and was not passed to `gone` (S2): its entry is silent, moves once (H21), and
  stays; one entry less for ever. M5 shows it.
* A hub that does not answer while one of its devices is pulled: it would count as silence; three in a row is
  one move and a `renew` that finds it still there. Not measured.
* `changes` made as events plus word 4 where both move and cancel: needs the events to fall, which they do not.
* A round too long for a person (D2): a pull noticed after 4 s on a 15-port hub. M7 would show it.
