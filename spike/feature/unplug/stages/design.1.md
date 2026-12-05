# A keyboard that goes and comes: design

*(Designed 2026-12-05 from the checkout at PR 174. Nothing of it built or run. Read: `CLAUDE.md`,
`docs/keyboard.md` 4, 5, 9, `docs/usb.md`, `src/kbd_drive.cho`, `src/usb_kbd.cho`, `src/usb_dev.cho`, `src/usb.cho`,
`src/console.cho`, parts of `src/xhci_trb.cho`, `src/typed.cho`, `src/table.cho`, `test.sh`.)*

## 1. The brief, as understood

**In.** What the driver decides when its keyboard goes and when one comes, all of it in pure functions. What the
layer below (`usb_dev`, `usb`) must hand up for that, as a seam its people can agree to or object to.

**Out.** No line of `usb_dev.cho`, `usb.cho`, `usb_kbd.cho`, `console.cho`, `kernel.cho` is written in this
round: what they must do is designed and marked machine. No board, no screen.

**Done.** The host items of section 4 built, each judged by a held-out test. The machine items listed, each with
what would show it.

**Kept, the owner's.** The keyboard is on only after `usb keyboard on`. "Without a command" means: once on, a
keyboard pulled out and put back (or another put in) types again and nobody typed `usb` or `usb keyboard on`.
US layout by default. Names say what a thing is, no board and no chip.

## 2. What exists and what is missing

**Exists.**
* A driver that loses its keyboard cleanly when the layer says the slot is not there: `received` with -1 or -2
  calls `lose` (words 1..8 zero, word 10 the answer, state 1) and answers 2 (kbd_drive.cho:257-260, 217-226);
  the machine part then calls `typed.gone` (usb_kbd.cho:120-122), which forgets held keys and the repeat
  (typed.cho:239-246). The lamps' request does the same (kbd_drive.cho:325-326, usb_kbd.cho:134-136).
* Three errors in a row end it: state 6, word 10 the answer (kbd_drive.cho:228-238, 261-263).
* `switch(1)` from state 0 or 6 makes the state 1 with words 1..11 zero (kbd_drive.cho:71-80).
* A look: slots 1 to 63 asked, the first boot keyboard opened and asked twice (usb_kbd.cho:56-92). It runs only
  inside `started`, which only a typed line calls (usb_kbd.cho:199-208).
* On reaching state 5 a keyboard is told the locks the console still has (kbd_drive.cho:353-360).
* The controller says a port changed: an event of type 34 (usb.md:428, 453: seen on the one Pi 4, at start).
  `xhci_trb.type_port_status_change` and `port_of` exist and nobody calls them (xhci_trb.cho:42, 120).
* A root port's status word is read and its changes cleared (usb.cho:355-367, 736-749); a hub's port is asked
  its status (usb.cho:370-375); a slot is given back (usb.cho:342-350, used only while addressing).
* `k[4267]` silences `putc` (CLAUDE.md, the paragraph on a program's writes; kernel.cho uses it for DHCP).

**Missing.**
* **The port's word is thrown away.** `usb.event` takes a type-34 event and drops it (usb.cho:84, 104-116: only
  type 32 is kept). "Gone (S5) is not built" (usb.md:743); unplugging is "seen at the next `usb`" (usb.md, "Not
  done").
* **Nobody looks while nothing is read.** `poll` returns at once unless the state is 5 (usb_kbd.cho:102,
  kbd_drive.cho:188). In state 1 or 6 nothing is ever asked again until a line is typed.
* **Nothing gives one device a slot.** Only `usb.list` does, and it resets the controller, numbers every slot
  again, forgets what was opened and the servo bus's adapter (usb.cho:19, 708-747; usb_dev.cho:404-405), and
  prints (usb.cho:559 takes `con`).
* **Pages are never taken back.** `st[21]` only rises (usb.cho:36, 336; usb_dev.cho:166, 170); 28 pages are left
  to devices (usb.md, "Memory"). A keyboard costs 3.
* **A hub's ports say nothing by themselves.** The hub's interrupt endpoint is not used (usb.md:561). On the
  Pi 4 the keyboard is at 1.4, behind the hub inside the controller's chip (usb.md:633, 644): its root port
  never changes when the keyboard is pulled.
* **What an unplugged keyboard gives is not measured**, in QEMU or on the board (keyboard.md 9.6, 3; 9.7 "Not
  shown"). Behind a hub: -14 by usb.md:743. On a root port in QEMU: not known (errors, or silence for ever).
  With silence a held key repeats for ever today.

## 3. The parts

| part | file | what it is | holds | row |
|---|---|---|---|---|
| the watch | `src/kbd_watch.cho` **(new, host)** | decides when to ask the layer whether anything came or went, and when the driver looks again | 8 words of a slice it is handed | `[]` |
| a port read | `src/usb_port.cho` **(new, host)** | what a port's status says, what to write to clear it, what to do with the slot kept there; offered to the layer | nothing | `[]` |
| the driver's decisions | `src/kbd_drive.cho` | **not changed**: its rules for -2, for state 6 and for `switch` already carry this feature | its 16 words | `[]` |
| the driver's machine part | `src/usb_kbd.cho`, `src/console.cho` | carries numbers between the three below and the two above (machine, not this round) | as today, and 8 words more of `k` | as today |
| the layer | `src/usb_dev.cho`, `src/usb.cho` | two new functions, `changes` and `renew` (machine, its people's) | one more kept word of `st` | as today |

Both new modules: edition 12, import nothing, every row `[]`, no capability, no heap, **no trap on any numbers**
(a number is judged before arithmetic is done on it), refusals are numbers. As `kbd_drive` (keyboard.md 9.2).

**Why a new module and not `kbd_drive`.** Its 16 words are all used (kbd_drive.cho:11-12) and `room()` is judged
at 118 (kbd_drive.cho:20-22). The watch gets a block of its own; `kbd_drive.room()` stays 118.

**`kbd_watch`'s 8 words**, at a place `at` the caller names in a slice `w` (word i is `w[at + i]`). Every function
that takes the block refuses with -1, nothing written, when `at < 0` or `at > len(w) - 8` (one judge, `inside`,
not public, answers bool), except `word`, which answers 0.

| word | holds |
|---|---|
| 0 | the millisecond of the last watch; -1 when none was made yet |
| 1 | the period in milliseconds (250 at the start) |
| 2 | 1 when a number of the layer's was taken as the base, else 0 |
| 3 | the layer's number last seen |
| 4 | the number the last look was made at |
| 5 | looks the watch asked for (not raised past 1,000,000,000) |
| 6 | renews the layer answered with 0 or more (not raised past 1,000,000,000) |
| 7 | why: the last answer below 0 of `changes` or `renew` (0 none) |

**How it works, in one paragraph.** Once every period, while the keyboard is on, the machine part asks the layer
for one number (`changes`). When the number has moved, it asks the layer to put its slots right (`renew`). A
keyboard that went then has no slot: the driver's next `receive` answers -2 and the rules that exist make the
state 1 and call `typed.gone`. When the number has moved and the driver's state is 1 (looking) or 6 (ended), the
watch says "look", once for that number: the look that exists runs, and a keyboard that is there is opened and
read. A move seen while a keyboard is being read is not lost: it is still owed when the state becomes 1.

### The seam below: asked of the people of `usb_dev` and `usb`

**L1. `usb_dev.changes(cpu, xh, k)`.** Answers a number 0 or more that is **different from the last one it
gave whenever a device has come to or gone from any port since**, the controller's own or a hub's; -1 when
nothing is kept. It may move more often than that (each move costs one `renew`); it must never stay when
something came or went. It never waits and sends nothing to a device. It takes the events that are there now
(nobody else does while no endpoint is read). Suggested: one more kept word of `st`, raised in `usb.event`
where type 34 is dropped today (usb.cho:104-116). **How it learns of a hub's ports is the layer's to choose**
(the hub's interrupt endpoint; or a number that also moves every few seconds while a hub is kept, so that
`renew` asks the hubs). The driver calls it at most once a period (250 ms).

**L2. `usb_dev.renew(cpu, xh, k)`.** The ports looked at again **without starting the controller over**. Answers
how many devices went plus how many came (0: nothing), -1 when nothing is kept, -3 when one that came found no
room. It prints nothing. Its waits are bounded and said (a port's reset: half a second at most, usb.cho:360).
After it:
* a device that **stayed** keeps its slot, what was opened, its rings and its boxes; the servo bus's adapter
  (`st[11]`) is as it was;
* a device that **went** has its slot given back to the controller and **every word of that slot's lists zero**
  (the "configured" bit of list 3 too: with it set, `open` answers 0 and opens nothing, usb_dev.cho:108), so
  `receive`, `request` and `configuration` answer -2 for it (usb_dev.cho:179, 293, 326); `st[11]` is 0 if it
  was the bus's adapter; its pages can be handed out again;
* a device that **came** has a slot and its lists 3, 4, 5 as `usb` would have written them (usb.cho:653-655),
  and is not configured. If the controller gives it the number a gone device had, that is fine: it is not opened.
* devices behind a hub that went are gone too.

**Offered with it:** `usb_port` (section 4, P1 to P5), so that what a status word means and what becomes of a
slot is decided in one judged place. If the layer has these already, the P items are dropped.

**Not asked:** a word "gone" in `receive`'s answers (the old S5). -2 after `renew` says it.

### The seam above

Nothing new. A keyboard that went leaves the queue of typed bytes as it is (bytes already typed are still the
console's); `typed.gone` forgets held keys and the repeat. `console.none` and `take` do not change.

## 4. The work

### Host

Order that builds: W1, W2, W3, W4, W5, W6, W7, W8, W9; P1 to P5 are independent of them and of each other.
2^62 below is 4611686018427387904. "One more, capped" means: raised by 1 when it is below 1,000,000,000, else left.

**W1 (host).** `room()`: answers 8.

**W2 (host).** `begin(w, at)`: block not inside: -1, nothing written. Else words 0..7 become -1, 250, 0, 0, 0, 0,
0, 0; answers 0.

**W3 (host).** `fresh(w, at)` (the keyboard was turned on, or the controller was started over: the layer's
number means nothing now). Not inside: -1. Else word 0 becomes -1 and words 2, 3, 4, 7 become 0; words 1, 5, 6
are left; answers 0.

**W4 (host).** `period(w, at, ms)`. Not inside: -1. `ms` below 10 or above 60,000: -2, nothing written. Else
word 1 becomes `ms`; answers 0.

**W5 (host).** `tick(w, at, state, now)`: is a watch due? `state` is the driver's word 0. In this order:
1. not inside: -1;
2. `state` below 1 or above 6: 0 (off, or not a state);
3. `now` below 0 or above 2^62: 0;
4. let `p` be word 1, read as 250 when it is below 10 or above 60,000 (the word is not written);
5. due when word 0 is below 0, or word 0 is above `now` (the clock went back), or `now` less word 0 is `p` or
   more. The three are asked in that order, so the subtraction is made only with 0 <= word 0 <= `now`.
6. due: word 0 becomes `now`, answers 1. Not due: 0.
Nothing but word 0 is ever written, and only at 6.

**W6 (host).** `saw(w, at, n)`: the answer of `changes` judged. In this order:
1. not inside: -1;
2. `n` below 0: word 7 becomes `n`; answers 0;
3. word 2 is not 1: word 2 becomes 1, words 3 and 4 become `n`; answers 0 (the base: what is there now was just
   looked at by `started`);
4. `n` equals word 3: answers 0, nothing written;
5. else word 3 becomes `n`; answers 1 (ask `renew`).
`n` is only compared for equality: any number 0 or more is taken.

**W7 (host).** `renewed(w, at, r)`: the answer of `renew` recorded. Not inside: -1. `r` below 0: word 7 becomes
`r`; answers 0. Else word 7 becomes 0 and word 6 is one more, capped; answers 1. The machine part does not
branch on the answer: W8 decides the look either way (after a refusal a look finds nothing and costs little).

**W8 (host).** `verdict(w, at, state)`: must the driver look now? In this order:
1. not inside: -1;
2. word 2 is not 1: 0;
3. word 3 equals word 4: 0;
4. `state` is 1: word 4 becomes word 3, word 5 one more, capped; answers 1 (look);
5. `state` is 6: the same two words written; answers 2 (`kbd_drive.switch(1)` first, then look);
6. any other `state`: 0, nothing written (the look stays owed).

**W9 (host).** `word(w, at, i)`: word `i` for 0..7; 0 for any other `i` and for a block not inside. Writes nothing.

**P1 (host).** `usb_port.root_says(sc)`: a root port's 32-bit status word. `sc` below 0 or above 4294967295:
-1. Else `c + 2 * e + 4 * g`, where `c` is bit 0 (something is connected; usb.cho:738), `e` bit 1 (enabled;
usb.cho:354), `g` bit 17 (the connection changed). *Bit 17 is from memory (xHCI 5.4.8, "CSC"); the checkout only
says changes are bits 17 to 23 (usb.cho:353). Settled by Linux's `xhci-port.h` (`PORT_CSC`), or by a `usb trace`
line after `device_del` in QEMU.*

**P2 (host).** `usb_port.root_ack(sc)`: the word that clears what changed and leaves the port on. Out of the
range of P1: -1. Else 512 (bit 9, power) plus bits 17 to 23 of `sc` as they are, every other bit 0: for every
`sc` in range the answer equals `0x200 | (sc & 0xfe0000)` (usb.cho:364). Bit 1 is never set (it would switch
the port off, usb.cho:353).

**P3 (host).** `usb_port.hub_says(status, change)`: the two 16-bit words a hub answers for a port
(usb.cho:370-375 reads the first). Either below 0 or above 65535: -1. Else `c + 2 * e + 4 * g`: `c` bit 0 of
`status`, `e` bit 1 of `status` (usb.cho:383), `g` bit 0 of `change`. *That bit 0 of the second word is "the
connection changed" is from memory (USB 2.0, 11.24.2.7.2); it agrees with feature 16 being cleared at
usb.cho:389. Settled by USB 2.0 table 11-22, or by a hub in QEMU.*

**P4 (host).** `usb_port.fate(holds, says)`: what becomes of one port. `holds` is 1 when a slot is kept for
that place, else 0; `says` is P1's or P3's answer. `holds` not 0 or 1: -1. `says` below 0 or above 7: -1. Else,
with `c = says % 2` and `g = says / 4 % 2`:

| holds | c | g | answers |
|---|---|---|---|
| 0 | 0 | any | 0: leave |
| 0 | 1 | any | 2: came (reset the port, give it a slot) |
| 1 | 0 | any | 1: went (give the slot back) |
| 1 | 1 | 0 | 0: leave |
| 1 | 1 | 1 | 3: went and another came (both, in that order) |

**P5 (host).** `usb_port.behind(root_a, depth_a, route_a, root_b, depth_b, route_b)`: is device b behind hub a?
A place is the controller's port, how many hubs before the device, and its route, 4 bits a hub, the first
hub's port lowest (usb_dev.cho:507-531). Any `root` below 1 or above 255, any `depth` below 0 or above 5, any
`route` below 0 or above 1048575: -1. Else 1 when `root_a == root_b`, `depth_b > depth_a` and the lowest
`4 * depth_a` bits of `route_b` equal `route_a` (for `depth_a` 0: `route_a` must be 0); else 0.
*That `route_a`, a hub's own route, has exactly `depth_a` nibbles is read from usb.md:557 and usb_dev.cho:519;
whether the hub's line stores it so was not read to the end: the builder of `renew` checks it.*

**No existing function changes.** Every input of every function of `kbd_drive` answers as before.

Their judge, as before: a second implementation written from this text, sequences of calls and the words after
each; about a third in the request.

### Machine

**M1 (machine; the layer's). `changes`.** *QEMU `virt`, root port.* `USBDEV='-device usb-kbd,id=kb'`, `usb`,
`usb keyboard on`, QMP `device_del kb`, `usb keyboard`: the line shows the watch's word 3 moved (M6 prints it).
`tests/usb/peer.py` needs two words more, to send `device_del` and `device_add` (it speaks QMP already,
peer.py:29; test.sh:59 makes the socket only when `USBKEYS` is set).

**M2 (machine; the layer's). `renew`**, with P1, P2, P4. *QEMU `virt`.* After `device_del`: `usb keyboard` says
`on, none found` with why -2 and no line was typed between. After `device_add usb-kbd`: it says `read`, with a
slot. `usb read <place>` of another device opened before still prints its reports after both (it stayed).

**M3 (machine; the layer's). Hubs' ports in `changes` and `renew`**, with P3, P5. *QEMU `virt` with
`-device usb-hub` and the keyboard behind it*: M2's two lines again. *Then the board* (M9): QEMU's hub is not
the chip's.

**M4 (machine). Pages and slots come back.** *QEMU `virt`.* The keyboard taken out and put in twelve times
(36 pages if none came back, more than the 28): the twelfth still says `read`, why 0, never -3.

**M5 (machine). `usb_kbd.poll` carries the watch.** Before `kbd_drive.due` (usb_kbd.cho:102):
`t = kbd_watch.tick(k, wat, state, now)`; when 1: `saw(changes(..))`, and when that is 1 `renewed(renew(..))`.
Then today's receives, as they are (a slot that went answers -2, `received` answers 2, `typed.gone`). Then,
when `t` was 1: `v = verdict(k, wat, state)`; 2: `kbd_drive.switch(k, d, 1)`; 1 or 2: the look, which is
usb_kbd.cho:56-92 as it stands, moved into a function both `started` and `poll` call. `started` calls
`kbd_watch.begin` where it calls `kbd_drive.begin`, and `fresh` every time. No `if` in it judges a number
itself. *QEMU `virt`.* `USBKEYS` pressed after `device_del` and `device_add`, with no line typed between: the
keys are the shell's line and it is answered (as keyboard.md 9.5's first row, after a pull).

**M6 (machine). The 8 words and the line.** `table.table_room()` gains `kbd_watch.room()` (table.cho:175-176)
and the watch's block is the 8 words before the 118 (usb_kbd.cho:25-27). `usb keyboard`'s line gains
`, watch <word 3>, looks <word 5>, renews <word 6>, watch why <word 7>` (usb_kbd.cho:180-186). *QEMU, both
boards*: the Pi 3 (no controller) says `on, none found`, the shell goes on, and `watch why -1`.
`./authority.sh`: no bound changes; **not checked**.

**M7 (machine). A held key stops.** *QEMU `virt`.* A key held (`a=3000`, peer.py), the device deleted after
one second: the echo holds no more `a` than one second and one period give (1 + 10 + 5 at the defaults, so
fewer than 20), and none after. Today's answer is not known (section 2).

**M8 (machine). What a pull gives, measured.** *QEMU `virt`, then the board.* `usb trace` after a pull, and
`usb keyboard`'s why: whether errors (-14) come, how many and how fast, or silence. It settles keyboard.md
9.6, 3 and whether three errors can end a keyboard before the watch sees it go (then state 6, and W8's rule 5
brings it back at the same move).

**M9 (machine). The board.** *One Pi 4, one session, said so.* The keyboard at 1.4 pulled while read: no key
repeats, `usb keyboard` says `on, none found`. Put back in the same socket and in another: keys type, nobody
typed. `usb ping` of a servo adapter answers after it (the bus was not forgotten). What a watch costs with the
board's hubs: **not measured**.

**M10 (machine). CI.** M2, M5 and M7 as lines of `.github/workflows/qemu.yml`, both backends (CLAUDE.md: every
milestone boots in QEMU in CI).

### Decision

**D1 (decision; the owner's, with the layer's people). How `renew` is made.** (a) As L2 says: only what
changed is touched. (b) With the code there is: `usb.list` with `putc` silenced (`k[4267]`), which starts the
controller over: about half a second of waits inside the console's wait (usb.cho:733, usb.md:650), every
endpoint closed, and **the servo bus's adapter forgotten at each pull of a keyboard**. *Recommended: (a).*
*Default: (a) is designed for.* The host work does not wait: under (b) every slot answers -2 or -1 after it and
W1 to W9 and `kbd_drive` give the same result (lost, then looked for, then read).

**D2 (decision). The period: 250 ms.** A guess; nothing was measured. It bounds how long a held key repeats
after a silent pull (5 more at 50 ms) and how often the layer is asked. *Default 250, in W2*; W4 changes it,
and no command does in this round.

**D3 (decision). An ended keyboard (state 6) is tried again when anything comes or goes.** The other choice:
only `usb keyboard on` brings it back, as today. *Recommended and default: tried again* (W8, rule 5): a
keyboard that ended on errors and is put in again must type "without a command". The cost is one look for
each move, never more.

**D4 (decision; the layer's people). Hubs.** If `changes` cannot be made to move for a hub's ports, the feature
works in QEMU on a root port and **not on the Pi 4**, where the keyboard is behind a hub. *Recommended: the
number also moves every 2 s while a hub is kept and the driver's state is 1, 5 or 6, until the hub's own
endpoint is read.* *Default: L1 as written;* W5 to W8 take a number that moves too often without harm.

**D5 (decision). No look on a clock alone.** With the layer as built (no `changes`), nothing comes back. A look
every few seconds would work without L1 but asks 63 slots each time (not timed, keyboard.md 9.1) and finds
nothing new unless the controller is started over. *Recommended and default: not built.*

## 5. What this does not do, and what would show it wrong

**Does not.**
* Turn the keyboard on by itself: `usb` and `usb keyboard on` are still typed once (or BOOT.TXT's, the owner's
  open decision, keyboard.md 9.6, 5).
* Choose among keyboards: the first boot keyboard by slot is taken, as today. Two keyboards: one types.
* Keep held keys or the layout's dead state across a pull; the locks are told again (that exists).
* Tell a keyboard pulled from one that is broken, by name: both say why -2 or the error's number.
* Serve a program's input or the passphrase from the keyboard (keyboard.md 9.4: M6 there).
* Anything for the servo adapters going or coming, though `renew` would give the layer the means.
* Write any machine part, or try anything on a board.

**Would show it wrong.**
* `renew` cannot be made without starting over (the controller refuses a slot given back, or a port reset
  disturbs its neighbours): then D1 falls to (b) and the bus's adapter is the price. M2's third line shows it.
* A slot given back keeps a word (the "configured" bit): the new keyboard at that number is "opened" without
  being opened and never read; `usb keyboard` says `read` and reports stay 0. M5 shows it.
* The controller raises no type-34 event for a pull on a root port after the first (the change bit not
  cleared, P2): `changes` moves once and never again. M4 shows it.
* A pull gives errors so fast that the state is 6 before the first watch, and `changes` does not move (a hub's
  port, D4): the keyboard stays ended. M8 and M9 show it; the cure is D4, not a new rule.
* A look made straight after `renew` finds a keyboard that does not answer yet (a real one wants time after
  its reset: usb.md:650 has 50 ms in QEMU's measure only): state 1 with the look spent, until the next move.
  M9 shows it; the cure would be a second look one period later, one more word and one more rule in W8.
* A watch (the layer's state read and kept once more each 250 ms, about 3,800 register accesses a call,
  keyboard.md 9.1, **not timed**) makes typing or the network slower on the board. M9.
* A number of the layer's that comes back to an old value between two watches (a count that wraps, or went
  and came counted as +1 and -1): W6 sees no move. L1 says "different whenever"; a count that only rises does it.
