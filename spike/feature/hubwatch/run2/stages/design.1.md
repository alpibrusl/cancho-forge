# A device behind a hub goes and comes: design (round 2)

*(Designed 2026-12-05 from the checkout at PR 174, never written. Nothing of it built or run. Read: `in/brief.md`,
`in/unplug-design.md`, `in/src/usb_port.cho`, `in/src/kbd_watch.cho`, `CLAUDE.md`, `docs/keyboard.md` 4, 5, 9,
`docs/usb.md`, `src/kbd_drive.cho`, `src/usb_kbd.cho`, `src/usb_dev.cho`, `src/usb.cho`, `src/console.cho`,
`src/xhci_trb.cho`, `src/typed.cho`, `src/table.cho`, `src/kernel.cho`. Facts from memory are marked.)*

## 1. The brief, as understood

**In.** The decisions of asking the hubs' ports, in pure functions in a new pure module, `src/hub_ports.cho`. Which hub
and which port is asked next, and when. What an answer means against what that port said before: came, went, both,
nothing, or an answer that is no answer. When `changes` moves. What is forgotten when a hub goes. It uses
`usb_port.hub_says` and `usb_port.fate`, as they stand. No rule here uses `usb_port.behind` or `kbd_watch`.

**Out.** No line of `usb_dev.cho`, `usb.cho`, `kernel.cho` is written. What they must do is designed and marked machine.
No board. `kbd_drive` is not changed.

**Done, this round.** The host items built, each judged by a held-out test. The machine items listed, each with what
would show it.

**Decided (the owner's default, D4 of round 1).** While a hub is kept, its ports are asked for their status in turn, one
port per period, and what they answer moves `changes`. The hub's interrupt endpoint is not used.

## 2. What exists and what is missing

**Exists.**
* The keyboard's own watch: `kbd_watch` (8 words; every function judged by `inside`). Not changed here.
* The port fates: `usb_port.hub_says` (P3) takes two 16-bit words (status, change) and answers `c + 2e + 4g`
  (`in/src/usb_port.cho`:35-43). `usb_port.fate` (P4) answers 0 leave, 1 went, 2 came, 3 went and came (:48-70).
* A hub's port is asked its status by `usb.port_status` (usb.cho:370-375). It is **private** (`fn`), reads the status
  word only, and asks with `control(..., 0xa3, 0, 0, p, 4)`. The change word (bytes 2 and 3) is not read.
* A hub's port's change is cleared by `usb.hub_reset` (usb.cho:389, feature 16, C_PORT_CONNECTION), after a reset. Nothing
  else clears it.
* A hub's port count is a local of `usb.hub` (usb.cho:474), capped at 15 (usb.cho:505-507). It is **not kept**. A hub's
  ports are asked only inside `usb.list` (usb.cho:708-747), which resets the controller.
* A root port's changes are read and cleared (usb.cho:355-367, 736-749). The controller's type 34 event is dropped:
  `usb.event` keeps only type 32 (usb.cho:84, 104-116). `xhci_trb.type_port_status_change` (xhci_trb.cho:42) and
  `port_of` (xhci_trb.cho:120) exist and nobody calls them.
* The layer's state `st`: 960 words are kept (usb.cho:23, 678-704). Lists 0 to 12 fill `st[128..959]` (usb.cho:40-47).
  **There is no free list.** "One more kept word" (round 1, L1) is a word past 959, which is not kept; or an unused bit of
  a used word (`st[320+slot]` uses bits 0..32; no rule reads bits 33 and up).
* The keyboard's driver: `usb_kbd.poll` returns at once unless `kbd_drive.due` says 1, which it does only in state 5
  (usb_kbd.cho:102; kbd_drive.cho:184-199). `started` is called from a typed line (usb_kbd.cho:199-208).
* Block placement: `usb_kbd.block(k) = table.splice_at(k) - kbd_drive.room()` (usb_kbd.cho:25-27): `typed`'s 102 words,
  then `kbd_drive`'s 16.

**Missing.**
* No per-port memory: nothing keeps what a hub's port said before. `fate` needs a change to compare against.
* No cursor: nothing says which hub and port is asked next.
* No hub-port asking outside `usb.list`; `port_status` is private.
* The hubs and their port counts are not kept when `usb` ends (usb.cho:19).
* Nothing reads the change word of a hub port.

## 3. The parts

| part | file | what it is | holds | row |
|---|---|---|---|---|
| the keyboard's watch | `src/kbd_watch.cho` (`in/src/`, host) | when to ask the layer whether anything came or went, and when the driver looks again | 8 words of `k`, at a place the caller names | `[]` |
| a port read | `src/usb_port.cho` (`in/src/`, host) | what a port's words say; the ack word; what becomes of a slot | nothing | `[]` |
| **the hub ports** | `src/hub_ports.cho` **(new, host)** | which hub port is asked next; what each port said last; what an answer changes; what a gone hub forgets | 98 words of `k`, at a place the caller names | `[]` |
| the driver's decisions | `src/kbd_drive.cho` | **not changed** | its 16 words | `[]` |
| the driver's machine part | `src/usb_kbd.cho`, `src/console.cho` | carries numbers between the pure parts and the layer; the look | as today, plus the watch's 8 and the hub block's 98 | as today |
| the layer | `src/usb_dev.cho`, `src/usb.cho` | `changes`, `hub_port`, `renew` (machine, its people's) | one word for `changes` (L1); one word per hub for its port count (L3) | as today |

The three pure modules: edition 12, import nothing except that `hub_ports` imports `usb_port` (for H7: the seam is the
import, not a copy of its rules; it is added in step 06 only), every row `[]`, no capability, no heap, no trap on any number (a
number is judged before arithmetic is done on it), refusals are numbers (as `kbd_drive`, keyboard.md 9.2).

### 3.1 The hub block (`hub_ports`)

The block is 98 words of the caller's `k`, at a place `at` the caller names (as `kbd_watch`). Every function that takes it
refuses with -1, nothing written, when the block is not inside the slice (one judge, `inside`, not public). `room` takes
no block. `hub_of` and `port_of` answer -1 for a block not inside.

| word | holds |
|---|---|
| 0 | the cursor: the entry asked next, 0 to 31 |
| 1 | the number of entries in use, 0 to 32 |
| 2+3e, 3+3e, 4+3e (entry e, 0 to 31) | the hub's key (the layer's slot for the hub the port is on: 1 to 63; 0 when the entry is free); the port (1 to 15); what the port said last (-1 never asked; else 0 to 7) |

`room()` is 2 + 3 × 32 = 98. The constants are 32 entries (4 hubs of 8 ports; D6) and 15 ports (usb.cho:505-507).

### 3.2 Rules of `hub_ports` (host)

Each rule is one function. An entry is **in use** when its key is not 0.

**H1. `room()`:** answers 98.

**H2. `begin(h, at)`:** not inside: -1, nothing written. Else word 0 and word 1 become 0; every entry's key and port become
0 and its said becomes -1. Answers 0.

**H3. `add(h, at, hub, port)`:** a hub's port is to be asked. In this order:
1. not inside: -1;
2. `hub` below 1 or above 63: -2, nothing written;
3. `port` below 1 or above 15: -3, nothing written;
4. an entry in use already has this `hub` and `port`: 0, nothing written;
5. no entry is free: -4, nothing written;
6. the lowest free entry takes `hub`, `port` and said -1; word 1 is one more; answers 1.

**H4. `forget_hub(h, at, hub)`:** the hub with this key went; its entries go. Not inside: -1. `hub` below 1 or above 63:
-2, nothing written. Else every entry in use whose key is `hub` becomes free (key 0, port 0, said -1); word 1 becomes the
number of entries in use; answers the number freed.

The layer calls H4 once for each hub slot given back. A hub behind another hub is forgotten by its own key when its slot
goes; the entries of the ports of the hub that went are the entries with its key, and they go with it.

**H5. `next(h, at)`:** the entry to ask now. In this order:
1. not inside: -1;
2. word 1 is 0: answers -2; the cursor does not move;
3. the cursor `c` is word 0 (a value outside 0..31 is read as 0). Look at entries `c`, `c+1`, ... (wrapping at 32) for the
   first one in use. The look is at most 32 entries, whatever word 1 says; it reads only the keys;
4. the look found no entry in use: answers -2; nothing written; the cursor does not move;
5. word 0 becomes that entry's index plus 1, wrapping at 32; answers the entry's index.

Word 1 is read only by rule 2. A block whose word 1 is not 0 but whose entries are all free is answered as an empty block
(rule 4): -2, the same answer as rule 2, so the layer has one branch for "nothing to ask". Only a caller's direct write can
make word 1 disagree with the entries (H2 to H4 keep them equal). The alternative, a refusal of its own code for that case,
changes no other answer; it is not chosen because the layer would do nothing else with it.

One entry per call, in turn over the entries in use. A freed entry is skipped.

**H6. `hub_of(h, at, e)` and `port_of(h, at, e)`:** the key, and the port, of entry `e`. -1 when `e` is outside 0..31 or
the block is not inside. Writes nothing.

**H7. `answered(h, at, e, status, change, holds)`:** the answer to asking entry `e`'s port. In this order:
1. not inside: -1;
2. `e` outside 0..31, or entry `e` not in use: -2, nothing written;
3. `holds` is not 0 or 1: -3, nothing written (the layer says 1 when a slot is kept for that port's device, else 0);
4. `says` is `usb_port.hub_says(status, change)`. When `says` is -1 (a word outside 0..65535, or no answer): nothing is
   written and the answer is -4. This is the "answer that is no answer": it moves nothing and changes no said. The cursor
   has already moved (H5), so the port is asked again on its next turn;
5. `f` is `usb_port.fate(holds, says)`; entry `e`'s said becomes `says`; answers `f` (0 leave, 1 went, 2 came, 3 both).

**H8. `moves(h, at, f)`:** does this fate move `changes`? Not inside: -1. `f` is 1, 2 or 3: 1. `f` is 0: 0. Any other `f`: -2.

### 3.3 Changes to existing functions

**None.** `kbd_watch`, `usb_port` and `kbd_drive` answer as before for every input.

### 3.4 The seam below (asked of the people of `usb_dev` and `usb`)

**L1. `usb_dev.changes(cpu, xh, k, at)`.** Answers a number 0 or more, **different from the last one it gave whenever a
device has come to or gone from any port since**: the controller's own ports (type 34 events, which `usb.event` drops
today) or a hub's port. -1 when nothing is kept. Each call asks at most **one** hub port: `next` (H5), then the port's
status (L2), then `answered` (H7); `moves` (H8) says whether the number moves. It waits no longer than one hub-port
request (usb_dev's control bound) and sends nothing else to a device. The number is one word of `st`, which the layer's
people name; it is **not** a word past 959.

**L2. `usb_dev.hub_port(cpu, xh, k, hub_slot, port)`.** Asks the hub in `hub_slot` for port `port`'s status: all four
bytes of `GetPortStatus` (usb.cho:370-375 reads only two). When bit 0 of the change word is set, it clears feature 16 on
that port (usb.cho:389 does so). Answers `status | (change << 16)`; -1 when nothing is kept; -2 when no such hub is kept;
-10 less the completion code when the request was not answered.

**L3. The hub's port count.** The layer keeps each hub's port count in one word of `st` (usb.cho:474 has it, not kept
today). It calls `hub_ports.add` (H3) for ports 1 to count when a hub is named, and `hub_ports.forget_hub` (H4) when the
hub's slot is given back.

**L4. `usb_dev.renew(cpu, xh, k)`.** As round 1's L2: the ports looked at again without starting the controller over.
Answers how many devices went plus how many came (0 nothing), -1 when nothing is kept, -3 when one that came found no
room. A device behind a hub that went is gone: its slot given back, every word of its lists zero (usb_dev.cho:108, 179,
293, 326). A device that came gets a slot and its lists as `usb` writes them (usb.cho:653-655), and is not configured.
Waits are bounded and said.

**Offered with it:** `usb_port` (P1 to P5) and `hub_ports` (H1 to H8). If the layer has these already, they are dropped.

### 3.5 The seam above

Nothing new. A keyboard that went leaves the queue of typed bytes as it is; `typed.gone` forgets held keys and the repeat
(typed.cho:239-246). `console.none` and `take` do not change.

## 4. The work

### Host

Build order: H1, H2, H3, H4, H5, H6, H7, H8. `usb_port` and `kbd_watch` are as built. Each host item is judged by a
second implementation written from this text (sequences of calls and the words after each; about a third in the request).

**W-H1 (host).** `hub_ports.room`. (Rule H1.)
**W-H2 (host).** `hub_ports.begin`. (Rule H2.)
**W-H3 (host).** `hub_ports.add`. (Rule H3.)
**W-H4 (host).** `hub_ports.forget_hub`. (Rule H4.)
**W-H5 (host).** `hub_ports.next`. (Rule H5.)
**W-H6 (host).** `hub_ports.hub_of`, `hub_ports.port_of`. (Rule H6.)
**W-H7 (host).** `hub_ports.answered`, which calls `usb_port.hub_says` and `usb_port.fate`. (Rule H7.)
**W-H8 (host).** `hub_ports.moves`. (Rule H8.)

Each W-H item is one function with one job. A builder may write `inside` once, private.

### Machine

**M1 (machine; the layer's). `changes` with a hub.** *QEMU `virt`, `USBDEV='-device usb-hub -device usb-kbd'`, the
keyboard on the hub's port 1.* `usb`, then `usb keyboard on`; then QMP `device_del kb` (peer.py needs `device_del` and
`device_add`, peer.py:29; test.sh:59 makes the socket only when `USBKEYS` is set). The line `usb keyboard` shows the
watch's word 3 moved (M6). Worst case: one period per entry in use before a pull on a hub's port is seen (D7).

**M2 (machine; the layer's). `renew` after a hub's pull.** *QEMU `virt`.* After `device_del`: `usb keyboard` says
`on, none found` with why -2, and no line was typed between. After `device_add usb-kbd` on the hub: `read`, with a slot.
A second device opened before (`usb read` of another hub port) still prints its reports after both (it stayed).

**M3 (machine; the layer's). The change word and its clear.** *QEMU `virt`.* After `device_del` on a hub port, the next
`hub_port` answer has bit 0 of the change word set, and the one after has it clear (the clear worked: no second move).
If the set bit is not seen, the layer reads the wrong word (usb.cho:370-375). *Then the board (M9).*

**M4 (machine). Pages and slots come back.** *QEMU `virt`.* The keyboard on a hub taken out and put in twelve times (36
pages if none came back; 28 are left, usb.md:565): the twelfth still says `read`, why 0, never -3.

**M5 (machine). `usb_kbd.poll` carries the watch and the hub asking.** Before `kbd_drive.due` (usb_kbd.cho:102):
`t = kbd_watch.tick(k, wat, state, now)`; when 1: `changes(..)`, `kbd_watch.saw(..)`, and when that is 1
`kbd_watch.renewed(renew(..))`. Then today's receives, as they are. Then, when `t` was 1: `v = kbd_watch.verdict(k, wat,
state)`; 2: `kbd_drive.switch(k, d, 1)`; 1 or 2: the look (usb_kbd.cho:56-92, moved into a function both `started` and
`poll` call).

**Order rule in `started` (new).** The first `changes` of a turning-on is asked **before** the look, not after. `saw`
takes it as the base (after `fresh`, word 2 is 0). Reason: a device pulled between the look and a base taken after it
would be absorbed into the base; no move would be owed, and the keyboard would stay "on, none found". With the base
taken first, a pull during the look is a move the next verdict acts on. *Shown by:* `usb keyboard on` and then
`device_del` inside 250 ms of it, in QEMU.

`started` calls `kbd_watch.begin` where it calls `kbd_drive.begin`, and `fresh` every time. No `if` in the machine part
judges a number itself. *QEMU `virt`.* `USBKEYS` pressed after `device_del` and `device_add`, with no line typed between:
the keys are the shell's line and are answered.

**M6 (machine). The words and the line.** `table.table_room()` gains `kbd_watch.room()` (8) and `hub_ports.room()` (98)
(table.cho:175-176). The hub block and the watch sit before the 118 (usb_kbd.cho:25-27). `usb keyboard`'s line gains
`, watch <word 3>, looks <word 5>, renews <word 6>, watch why <word 7>` (usb_kbd.cho:180-186). *QEMU, both boards:* the
Pi 3 (no controller) says `on, none found`, the shell goes on, and `watch why -1`. `./authority.sh`: no bound changes;
**not checked**.

**M7 (machine). A held key stops.** *QEMU `virt`, on a hub.* A key held (`a=3000`, peer.py), the device deleted after one
second: the echo holds no more `a` than one second and one period give (1 + 10 + 5 at the defaults, so fewer than 20),
and none after. Today's answer is not known (keyboard.md 9.6 item 3).

**M8 (machine). What a pull gives, measured.** *QEMU `virt`, then the board.* `usb trace` after a pull behind a hub, and
`usb keyboard`'s why: whether errors (-14) come, how many and how fast, or silence. usb.md:743 and :799 give -14 for an
unplugged device; how often, and how fast, is not measured. It settles keyboard.md 9.6 item 3, and whether three errors
can end a keyboard before the watch sees it go (then state 6; verdict's rule 5 brings it back at the same move).

**M9 (machine). The board.** *One Pi 4, one session, said so.* The keyboard behind the owner's hub, or on the controller's
port 1.4 (usb.md:633), pulled while read: no key repeats, `usb keyboard` says `on, none found`. Put back in the same socket
and in another: keys type, nobody typed. `usb ping` of a servo adapter answers after it (the bus was not forgotten).
**Not measured:** what a watch costs with the board's hubs.

**M10 (machine). CI.** M2, M3, M5, M7 as lines of `.github/workflows/qemu.yml`, both backends (CLAUDE.md: every milestone
boots in QEMU in CI).

### Decision

**D1 (decision; the owner's, with the layer's people). How `renew` is made.** (a) As L4: only what changed is touched.
(b) `usb.list` with `putc` silenced (`k[4267]`, as kernel.cho:185-187 does for DHCP): it starts the controller over,
about half a second of waits (usb.cho:733; usb.md:650), every endpoint closed, and the servo bus's adapter forgotten at
each pull (usb_dev.cho:404-411). *Recommended and default: (a).* The host work does not wait: under (b) every slot answers
-2 or -1 after it, and the rules give the same result (lost, then looked for, then read).
**Correction to round 1:** the "50 ms" there is measured on the Pi 4 (usb.md:649-651, "A port's reset was over within 50
ms each time"). It is not a QEMU figure.

**D2 (decision). The period: 250 ms.** A guess; not measured. It bounds how long a held key repeats after a silent pull,
and how often the layer is asked. *Default 250.*

**D3 (decision). An ended keyboard (state 6) is tried again when anything comes or goes.** The other choice: only
`usb keyboard on` brings it back, as today. *Recommended and default: tried again* (verdict's rule 5).

**D4 (decision, decided by the owner). Hubs are asked, not interrupted.** One hub port per period (H5, L1).

**D5 (decision). No look on a clock alone.** *Recommended and default: not built.*

**D6 (decision). How many hubs and ports are watched.** *Default: 32 entries, that is 4 hubs of 8 ports; `room()` 98.* A
fifth hub's ports, and a ninth port of a hub, get -4 from H3 and are found by `usb` only, as today. A larger table costs
words of `k`; more asking costs one control transfer per period for each port. The owner chooses. The host work does not
wait: the size is the constant 32 and the constant 15, which a test may change.

**D7 (decision). One port per period, or all ports per period.** *Default: one.* All ports at once would cost one control
transfer per port per period. With one, the worst case is one period per entry in use before a pull is seen (about 2 s
at 8 ports). Not measured on a board.

## 5. What this does not do, and what would show it wrong

**Does not.**
* Turn the keyboard on by itself: `usb` and `usb keyboard on` are still typed once (BOOT.TXT's list is the owner's,
  keyboard.md 9.6 item 5).
* Choose among keyboards: the first boot keyboard by slot is taken, as today.
* Use a hub's interrupt endpoint. A pull on a hub's port is seen within the periods of D7, not at once.
* Ask a hub's ports beyond 8, or a fifth hub (D6). Those are found by `usb` only.
* Keep held keys or the dead state of the layout across a pull.
* Serve a program's input or the passphrase from the keyboard (keyboard.md 9.4).
* Anything for the servo adapters going or coming, though `renew` gives the layer the means.
* Write any machine part, or try anything on a board.

**Would show it wrong.**
* A hub port's change bit is not set by the hub on a pull, or is not cleared by feature 16 (usb.cho:389). Then `changes`
  moves once per pull, or never. M3 shows it. The cure is in the layer's read or clear, not a new rule.
* `renew` cannot be made without starting over (the controller refuses a slot given back, or a port reset disturbs its
  neighbours). Then D1 falls to (b) and the bus's adapter is the price. M2 shows it.
* A slot given back keeps a word (the "configured" bit, usb_dev.cho:108): the new keyboard at that number is "opened"
  without being opened and never read; `usb keyboard` says `read` and reports stay 0. M5 shows it.
* A pull gives errors so fast that the state is 6 before the first watch, and `changes` does not move: the keyboard stays
  ended. M8 shows it; the cure is D3 and verdict's rule 5, not a new rule.
* A look made straight after `renew` finds a keyboard that does not answer yet: state 1 with the look spent, until the
  next move. M9 shows it; the cure would be a second look one period later.
* A watch (the layer's state read and kept once more each period, about 3,800 register accesses a call, keyboard.md 9.1,
  **not timed**) makes typing or the network slower on the board. M9.
* A number of the layer's that comes back to an old value between two watches (a count that wraps, or went and came
  counted as +1 and -1): `saw` sees no move. L1 says "different whenever"; a count that only rises does it.
* A hub that never answers keeps its entries; H7 rule 4 moves nothing, and they are freed only when its hub goes (H4).
  Not measured.
