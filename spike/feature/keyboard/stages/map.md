# MAP: "A USB keyboard plugged into the machine types at cancho-os's console."

Read on 2026-12-04 from `os-kbd` (HEAD `5547dd7`).
Paths are relative to that checkout. Nothing was built or run; every statement is from reading.
Scope given: the feature starts where a device's descriptors and interrupt reports are bytes handed up,
and ends where a key is a byte the console reads as it reads a serial key. xHCI start-up, ports and
addressing (#94, #97) are not part of it.

## 1. Where a serial key enters today

There is no input layer: each reader reads the PL011's registers itself through the `con` capability.
`k[0]` is the UART's base (src/kernel.cho:57). All of them test `mmio_read32(con, uart + 0x18) & 16`
(not 0 = nothing waiting) and take the key with `mmio_read32(con, uart) & 255`.

| # | reader | file:line | what it does |
|---|---|---|---|
| a | `getc` (the shell's keys) | src/kernel.cho:169-220 | loops while nothing waits (line 172); returns one byte 0..255 (line 219) |
| b | BOOT.TXT's "a key in the next second stops it" | src/kernel.cho:1506-1509 | only tests the flag for 1 s; does not take the byte |
| c | `load` (a kernel sent over the serial line, then `go <checksum>`) | src/kernel.cho:1356-1358, 1400-1401 | raw bytes of a file, with the port's error bits (`d & 0xf00`) |
| d | `ksys.key` (a hosted program's input typed at the console) | src/ksys.cho:78-114 | tests the flag (97), waits (102-105), reads (106); Ctrl-D (4) ends input, 13 becomes 10, echoes through `base.putc` |
| e | `wifi.typed` (a passphrase, not shown) | src/wifi.cho:823-840 | drains what was waiting (826-829), then reads until Enter |

Form of a key: an `int` holding one byte. `getc` also answers negative numbers that are not keys:
-2/-3/-4/-5 from the network (kernel.cho:199-203), -6 a restart is due (174-176), -8 a program can go on
(206-210); the shell's loop also makes -7 (kernel.cho:1558).

When it is read, and what waits: `getc` is called once per turn of the shell's loop (kernel.cho:1527),
unless a BOOT.TXT line is being typed (1523-1525). Inside `getc`, while no key waits, each pass runs
`run.loose`, the generator's refill, the DHCP renewal, `network.net_poll` (when `k[10] != 0`),
`table.due`, `timer.poll`, then `cpu_do(cpu, "wfi")` only when the network is down and the tick exists
(kernel.cho:173-218). Interrupts are masked and polled (CLAUDE.md:17-18); the timer is what wakes the
`wfi` (CLAUDE.md:327-329), every 10 ms (comment at kernel.cho:167). While `k[4178] != 0` (a console
line's program is away) `getc` does not take keys at all (kernel.cho:171-172; CLAUDE.md:274).

What the shell does with a byte (kernel.cho:1721-1806): 13 or 10 runs the line; 127 or 8 with `n > 0`
erases one; `c >= 32 && c < 127 && n < 128` is added to `line` and echoed with `base.putc`. Any other
byte (escape sequences, bytes >= 128, Ctrl codes) is dropped. No history, no cursor keys: not found.

Output: `base.putc` (src/base.cho:13-32) writes the UART, or the session's queue when `k[26] != 0`.
No screen, framebuffer or font exists in `src/` (searched "screen", "framebuffer": not found in src).

## 2. What of USB exists on main today

Built (docs/usb.md:162-190, 193-249; code):

- `src/pci.cho` (148 lines): `pci.list` lists bus 0 of QEMU `virt` and gives each memory BAR an address
  from 0x10000000 (pci.cho:77-91, 96-148). On a Pi: "no PCI bus on this board" (pci.cho:78-80).
- `src/xhci.cho` (234 lines), shell command `usb` (kernel.cho:1765-1767), **virt only**
  (`k[1] != 1` answers "no xHCI on this board", xhci.cho:173-175). `report` reads version, slots and
  ports, resets the controller, prints each of the first 16 ports' connected/powered/speed from PORTSC
  (xhci.cho:176-226), then `start` writes the rings' registers and sets Run (xhci.cho:70-109) and
  `enable_slot` puts one Enable Slot TRB and polls the event ring's first slot (xhci.cho:113-167).
- `src/xhci_trb.cho` (122 lines, pure): builds Enable Slot, No Op, Link, Address Device TRBs; reads an
  event's type, cycle, pointer, completion code, residual, slot, endpoint, port (xhci_trb.cho:47-122).
  It names the types Normal (1) and Transfer Event (32) (xhci_trb.cho:14-36) but builds no Normal TRB.
- `src/xhci_ring.cho` (73 lines, pure): producer and consumer cursors. It is tested in CI
  (.github/workflows/qemu.yml:72) but is **not in the kernel's file list** (build.sh:148, authority.sh:13
  name `xhci_trb.cho` only) and `xhci.cho` does not import it (xhci.cho:5-6).
- Memory: 64 KB "a controller's rings" at `k[14] + 0x1020000`, mapped as device memory
  (kernel.cho:751-752; docs/memory.md:37; board/pi.layout:31, board/virt.layout:31). Used so far: DCBAA
  at +0, command ring +0x1000, event ring +0x2000, ERST +0x3000 (xhci.cho:64-69).
- Capability `xh`: `0x1020000..0x1030000,0x10000000..0x10004000,0x41020000..0x41030000`, cut in `main`
  (kernel.cho:1914-1915), one line of docs/authority.txt:20.
- Tests: `tests/xhci_trb_test.cho`, `tests/xhci_ring_test.cho` (host, qemu.yml:71-72);
  `XHCI=1 MACHINE=virt ./test.sh pci usb` greps three lines (qemu.yml:641-645).

What is read from a device today, in what form, kept where: **nothing**. The only things read are the
controller's own registers and one event TRB; they are printed and not kept (no word of `k` is written
by xhci.cho or pci.cho). No device descriptor, no configuration, no report is read anywhere.

State of the controller work this feature stands on: CI's comment says Enable Slot is "not yet
asserted. The controller halts with HCE before it answers" (qemu.yml:646-647). docs/usb.md:245-249
says the Device Context layouts and slot/endpoint states "are not read yet".

Missing for a keyboard (what is absent, not how to build it):

1. Any function that hands up a device's descriptors as bytes (control transfers on endpoint 0:
   Setup/Data/Status TRBs are not in xhci_trb.cho). Not found.
2. Any function that hands up an interrupt endpoint's reports (Configure Endpoint, a transfer ring,
   Normal TRBs, Transfer Events taken from the event ring in order). Not found. `enable_slot` reads only
   slot 0 of the event ring and assumes cycle 1 (xhci.cho:130-134).
3. The seam itself: no signature, buffer or word of `k` exists yet for "bytes handed up". Its shape is
   undefined on main.
4. Anything that reads a descriptor's bytes (device, configuration, interface, endpoint, HID): no
   parser. Not found.
5. Anything that reads a keyboard's report or turns key numbers into bytes; any layout table; any
   notion of modifier, repeat, or a key held across reports. Not found.
6. A place where a byte that did not come from the UART joins what readers a-e of part 1 read. Not found.
7. A polling point for the controller in the shell's loop. docs/usb.md D4 (lines 99-104) says the event
   ring "is read from the shell's loop"; no such call exists in `getc` (kernel.cho:169-220).
8. Any xHCI on a real board: the Pi 4's VL805 behind the PCIe bridge is #97, "the real board only"
   (docs/usb.md:29, 72-74). The Pi 5 may get no USB driver before its console is seen
   (CLAUDE.md:89-90).
9. Hubs: out, by decision D3 (docs/usb.md:96-98).
10. A way for a test to press a key on QEMU's `usb-kbd`: test.sh starts QEMU with `-display none
    -monitor none` (test.sh:54) and `XHCI=1` adds only `-device qemu-xhci,id=xhci` (test.sh:53). QEMU
    8.2.2 lists a `usb-kbd` device (docs/usb.md:36, 41-42). How to send it a key: not found.

Two written decisions say the opposite of the sentence: docs/ROADMAP.md:6 ("Terminal = UART. USB
keyboard on the Pi ... is deferred indefinitely") and docs/usb.md:15 ("Not for: a keyboard").

## 3. Patterns a new part must follow

Pure modules (the model: `src/xhci_trb.cho`, `src/xhci_ring.cho`, `src/wl_rom.cho`, `src/inet.cho`):
- `edition 14; module name;`, no capability parameter, every function's row `[]`, state in a slice the
  caller owns (`&!s [int]`), constants as `pub fn name() -> [] int` (xhci_trb.cho:1-36, xhci_ring.cho:16-20).
- "No trap on any bytes": stated for `inet` (CLAUDE.md:31-32), `fat` (CLAUDE.md:43-44), `wl_rom`
  ("no word traps", src/wl_rom.cho:11). A length is judged before it is used (wl_rom.cho:24-27).
  Arithmetic on a number from outside can stop the kernel: judge it first (CLAUDE.md:152-153).
- Tested on the host: `cancho test tests/<name>_test.cho src/<name>.cho --std`, one line each in
  .github/workflows/qemu.yml:66-79. Tests are `fn test_x() -> [] int` returning 0, with `import std.test`
  (tests/xhci_trb_test.cho:1-19).
- Vectors come from somewhere else, never the module's own output: CLAUDE.md:32, 35 (network);
  tests/xhci_trb_test.cho:4-5 ("worked out separately"); docs/wifi.md:171 and 271 (a second
  implementation, `tests/wifi/oracle.py`, makes the builder's tests and held-out ones:
  `tests/*_step*_test.cho`, `tests/*_held*_test.cho`).
- A file written from a BSD/ISC/MIT source carries that notice; a GPL source would change the kernel's
  licence (docs/drivers.md:14-27). A driver is written from the device's documentation plus one
  reference driver, and checked against something that is not itself (docs/drivers.md:8-12).

Drivers and hardware:
- A register is reached only through an `Mmio` whose bound is the registers used; `main` is the only
  place a bound is chosen; a new register widens one bound there and in every signature that carries
  it, and `./authority.sh` fails until docs/authority.txt is updated (CLAUDE.md:11-16; authority.sh:23-27).
  `narrow` takes literal bounds and cuts at most eight pieces (CLAUDE.md:340; docs/usb.md:183-186).
- Never lend a function a capability it does not need (CLAUDE.md:15).
- No `extern fn`, no `Ffi`, no C, nothing added to `board/boot.S` (CLAUDE.md:7-10).
- Interrupts stay masked and are polled after `wfi`; no shared mutable state (CLAUDE.md:17-18).
  USB waits are polled and every wait has an end (docs/usb.md:99-104; bounded counts at
  xhci.cho:101-104, 128-136).
- Memory a controller writes is device memory, not heap (docs/usb.md:232-239). Regions for known
  sizes; the heap never in a path that must not fail (CLAUDE.md:104-107).
- The kernel's state is the slice `k`; a new word of `k` that belongs to an SSH session must go in
  `sshd.word`'s list (CLAUDE.md:72-74). Highest numbered word found in use below the grants: `k[4279]`;
  the slice is `40 + 4096 + 16 + 128 + grants + table` long (kernel.cho:1814).
- A rule on naming drivers by chip or board: not found in CLAUDE.md, README.md, docs/drivers.md or
  docs/wifi.md (searched "by chip", "named for", "other boards").

Output and commands:
- All shell output goes through `putc`; never write the UART elsewhere (CLAUDE.md:332; base.cho:13-32).
- `src/kernel.cho` "is at 1,985 lines of the rule's 2,000: a new command goes in a module"
  (CLAUDE.md:170-171); files "none near 2,000 lines" (CLAUDE.md:91). A network command goes in
  `network.net_command`, never the shell's loop (CLAUDE.md:92-93; network.cho:1517). A module's
  command function answers 1 when the line was its own, 0 otherwise (network.cho:1513-1514), and the
  shell chains them (kernel.cho:1742-1790 console; 1638-1705 over SSH).
- A command is on the reader's list `reading` only if it changes nothing and reaches nowhere
  (CLAUDE.md:68-70; the list is at src/run.cho:158-165). `usb` and `pci` are console-only branches
  (kernel.cho:1765-1772).
- BOOT.TXT's list of lines the kernel may type to itself is `src/boot.cho` (`allowed`, boot.cho:40);
  "Adding a command to that list is a decision" (CLAUDE.md:324-326).
- A new source file must be added to `KERNEL_FILES` and the three build lines of build.sh
  (148, 167, 169, 171) and to `SOURCES` in authority.sh:13.

Proof and words:
- Every milestone boots in QEMU in CI with a scripted shell check (CLAUDE.md:19); a change must pass
  both backends (CLAUDE.md:23-24; matrix at qemu.yml:35). CI's QEMU is Ubuntu 24.04's package
  (qemu.yml:31, 39); QEMU 8.x has only raspi3b for a Pi (CLAUDE.md:25).
- "measured in QEMU" stays on everything not seen on the board (CLAUDE.md:87-88). The Pi 5's code is
  not described as working (CLAUDE.md:89-90).
- README and `docs/index.html` are rewritten where stale, not appended to; detail in `docs/`
  (CLAUDE.md:85-86).
- docs/usb.md marks each fact measured / read / from memory (docs/usb.md:4-7).
- A file-length check in CI or a script: not found (the 2,000 rule is stated in CLAUDE.md only).

## 4. Where the feature would touch existing code

| place | why | near a limit? |
|---|---|---|
| `getc`, src/kernel.cho:169-220 | the one place the shell's key is read and where everything polled is polled | **kernel.cho is 1,994 lines** (rule 2,000; CLAUDE.md said 1,985). Six lines of room. `getc` takes 20 parameters already (kernel.cho:169) and is not lent `xh` |
| the shell's loop, kernel.cho:1527 and the `usb` branch 1765-1767 | call site of `getc`; where `xh` is in hand (`shell_with` has it) | same file |
| BOOT.TXT's key test, kernel.cho:1506-1509 | reads the UART's flag directly | same file |
| `load`, kernel.cho:1356-1401 | reads raw bytes from the UART directly (a file, not typing) | same file |
| `ksys.key`, src/ksys.cho:78-114 | a program's console input reads the UART directly | **ksys.cho is 1,983 lines**. `key` is a lent function: the `system ksys(...)` block lends 19 values of the compiler's 20 (CLAUDE.md:238) and `xh` is not one of them |
| `wifi.typed`, src/wifi.cho:823-840 | passphrase read from the UART directly | wifi.cho 1,272 |
| `main`, kernel.cho:1898-1994 | only if a new bound is needed (`xh`'s bound or a new piece of the 64 KB) | same file; `narrow`'s eight-piece limit, already cut four times (1908-1915) |
| `src/xhci.cho` (234), `src/xhci_trb.cho` (122) | where descriptors and reports would be handed up from; other people's work in progress (#94) | small; but changing under the feature |
| the 64 KB at `k[14] + 0x1020000` | 0x4000 of it is laid out (xhci.cho:64-69); buffers for descriptors/reports would live with it | room not yet assigned beyond +0x3000 |
| `k` | any state kept between polls (keys held, bytes waiting) | size fixed at kernel.cho:1814; a word belonging to a session goes in `sshd.word` |
| build.sh:148-171, authority.sh:13, docs/authority.txt | new files; any change of rows | long single lines repeated four times |
| test.sh:53-54, .github/workflows/qemu.yml:66-79 and 633-647 | a keyboard device on the QEMU line; host tests; a shell check | `-monitor none` today |
| docs/usb.md:15, docs/ROADMAP.md:6, README.md, docs/index.html | they say the keyboard is not built / not for USB | rewrite-not-append rule |
| `network.cho` (1,877), `run.cho` (1,662), `agentprog.cho` (1,637), `inet.cho` (1,651) | not needed by the feature as read; listed because they are the other files near 2,000 | avoid adding there |

Other points of contact seen:
- `k[4178]` (a console program is away: `getc` leaves keys for it, kernel.cho:171-172) and `k[4271]`
  (Ctrl-D was typed, ksys.cho:107-110) are tied to console typing.
- Roles: the console is the owner without a key; lines "console and owner only" are judged by where
  they were typed (`k[26]`, e.g. network.cho:1539-1540 "only from the serial console"). A USB key
  would be typing at the console in that sense; nothing in the code distinguishes two console sources.
- On a board with the network up `getc` never sleeps (kernel.cho:164-167, 215-217); with it down it
  sleeps in `wfi` up to a tick.

## 5. Questions for Research (not answered here)

1. USB HID 1.11: what are the exact bytes of the boot-protocol keyboard input report (length, the
   modifier byte's bits, the reserved byte, the key array), and what do the values 0x00 to 0x03 in the
   key array mean (no event, ErrorRollOver, POSTFail, ErrorUndefined)?
2. USB HID 1.11: which interface descriptor fields mark a boot keyboard (bInterfaceClass,
   bInterfaceSubClass, bInterfaceProtocol values), and can a device be used from those alone without
   reading its report descriptor?
3. USB HID 1.11: the class requests SET_PROTOCOL, SET_IDLE, GET_REPORT, SET_REPORT: bmRequestType,
   bRequest, wValue, wIndex, wLength of each; which are required of a boot keyboard; what protocol a
   device is in after reset/configuration.
4. USB 2.0 chapter 9: the byte layouts of the device, configuration, interface, endpoint descriptors,
   and of the HID descriptor (HID 1.11 section 6.2.1) inside a configuration; how they are walked
   (bLength/bDescriptorType), and the largest wTotalLength a parser must expect.
5. USB 2.0 chapter 9: the standard requests a keyboard needs before reports flow (GET_DESCRIPTOR,
   SET_ADDRESS, SET_CONFIGURATION) with their setup bytes; which of them xHCI's Address Device does.
6. HID Usage Tables (page 0x07, Keyboard/Keypad): the usage numbers for letters, digits, punctuation,
   Enter, Escape, Backspace, Tab, Space, the arrows, Delete, CapsLock, the keypad; and which of them
   depend on layout.
7. For a US layout, the table usage + Shift -> ASCII byte for every printable character 32..126; for
   a Spanish (ISO) layout the same, including which characters need AltGr and how dead keys are defined.
   Named source for each table.
8. What byte(s) a serial terminal sends for Enter, Backspace, Tab, Escape, Ctrl+letter, Ctrl-D and the
   arrow keys (the shell accepts 13/10, 127/8, 32..126, and `ksys.key` treats 4 as end of input).
9. HID 1.11: how key repeat works with boot reports (the device reports state, not events); what
   SET_IDLE's duration does; what typematic delay and rate common systems use.
10. HID 1.11 / common practice: how a reader of 6-key boot reports turns two successive reports into
    press and release events, and how rollover/phantom (all 0x01) reports are to be treated.
11. The keyboard's LEDs: the output report's bits (NumLock, CapsLock, ScrollLock) and whether a host
    must send it for CapsLock to work as a state.
12. The interrupt IN endpoint of a boot keyboard: wMaxPacketSize and bInterval ranges at low, full and
    high speed, and how bInterval maps to xHCI's endpoint context Interval field (xHCI 1.2c section 6.2.3).
13. xHCI 1.2c: what a Transfer Event for an interrupt IN endpoint carries (pointer, residual, completion
    codes including Short Packet and Stall), so the form of "a report handed up" can be stated.
14. QEMU 8.2.2 `hw/usb/dev-hid.c`: the `usb-kbd` device's vendor/product IDs, speed, descriptors, report
    length, whether it honours SET_PROTOCOL and SET_IDLE, and its endpoint's interval.
15. QEMU 8.2.2: how a key is sent to `usb-kbd` without a display (HMP `sendkey`, QMP `send-key` /
    `input-send-event`), what each needs on the command line, and whether `-display none` routes them
    to the USB keyboard on the `virt` machine.
16. Which real keyboards fail boot protocol or need the report descriptor (composite devices, NKRO
    keyboards, keyboards behind an internal hub): a named source such as Linux `usbhid`/`usbkbd.c`
    quirks or the FreeBSD/OpenBSD `ukbd.c` (and each file's licence, docs/drivers.md section 2).
17. Low-speed and full-speed keyboards on an xHCI root port versus behind a hub (hubs are out by D3):
    does a root port of the VL805 and of `qemu-xhci` take a low-speed device directly?
18. A permissively licensed reference for a HID boot keyboard driver (BSD/ISC/MIT), and its size, as
    docs/drivers.md section 4 lists for other drivers.
19. A second implementation for test vectors: which existing tool or library can produce or decode
    boot reports and configuration descriptors independently (for example Linux `usbmon`/`lsusb -v`
    captures, Python `hid` tables), so vectors are not the module's own output.

## 6. Questions only the owner can answer

1. docs/ROADMAP.md:6 and docs/usb.md:15 decide "Terminal = UART" and USB "not for a keyboard". Is
   this feature the reversal of both, and are those lines to be rewritten with it?
2. The controller below does not yet enable a slot in CI (qemu.yml:646-647) and exists only on QEMU
   `virt`. Is the feature to be built now against an agreed seam (a stated form of "descriptor bytes"
   and "report bytes") and tested with made-up bytes, with the join to xHCI left to #94? Who fixes
   the seam's shape: this pipeline, or the people doing #94?
3. "Types at the console" has five readers of the UART (part 1, a-e). Which must a USB key reach:
   the shell's line only, or also a program's input (`ksys.key`), the Wi-Fi passphrase, BOOT.TXT's
   stop key? (`load`'s bytes are a file, presumably not.)
4. There is no screen: what is typed on a USB keyboard is echoed on the serial line (and nothing is
   seen without one). Is that the intended result for now?
5. Which layout: US only, Spanish, or chosen by a command or a file? Is a non-ASCII key (ñ, accents)
   dropped, as the shell drops bytes >= 127 today?
6. A keyboard plugged into the board is typing at the console with the console's authority (owner,
   no key, asks answered there). Is physical USB access meant to carry that, as the serial header does?
7. `kernel.cho` (1,994) and `ksys.cho` (1,983) cannot take the change as they are. Is moving `getc`
   (or console input as a whole) into a module an acceptable part of this feature?
8. A new shell command for the keyboard (state, layout): wanted or not, and may a reader's key run it?
   May anything about it go on BOOT.TXT's list?
9. What counts as done: a scripted key in QEMU `virt` in CI only, or a real keyboard on the Pi 4
   (which needs #97)?
