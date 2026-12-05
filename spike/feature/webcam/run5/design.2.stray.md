# The cameras: UVC for two cameras on one bus, as pure rules first (design, round 2)

Status: design, revised after the cut's questions (asks/cut.1-to-design.md). Nothing built or run. Read from the checkout
and from `in/`. Where the bytes of a camera are used, they are the bytes of `in/camera.descriptors.hex`, never constants.
Items that rest on the UVC specification are marked. No UVC specification copy is in the checkout or in `in/`.

## 1. The brief, as I understand it

In. Pure modules named for the class (UVC), not for a camera or a board:

- read a configuration descriptor for its video parts: the control and streaming interfaces, the formats and picture
  sizes, the streaming alternate settings and what each costs the bus;
- choose, for two cameras on one bus, a format, a size, a rate and an alternate for each, under a room the layer states,
  with a rule for when both do not fit;
- the bytes of the negotiation (PROBE and COMMIT) a camera expects before it sends;
- take the stream apart: the header of each packet, joining packets into one picture, knowing a picture is whole, and
  what is done with a packet that is damaged, late or out of order;
- the seam: what the machine part hands these functions and does with their answers.

Out. Nothing of `src/xhci*.cho`, `src/usb*.cho` or `src/kernel.cho` is changed in this round. An isochronous endpoint
the checkout does not have is a seam marked machine. Decoding a compressed picture into pixels. Any use of the
pictures. A board.

Done, in this round. This document: the parts, and the work as a list where every item is host, machine or decision,
the host items precise enough to build and test without a camera.

What the readings settle (`in/camera-descriptors.md`, read on another host, 2026-12-05). The two cameras are the same
model, maker 0x05a3, product 0x9230, class 0xEF/2/1 with an interface association. Their configuration is **1,155 bytes**
with two interfaces: video control (interface 0, class 0x0E subclass 1, one interrupt endpoint 0x83, 16 bytes, interval 6)
and video streaming (interface 1, class 0x0E subclass 2, class part 935 bytes). The pictures come on an **isochronous**
endpoint 0x81 (attributes 0x05), alternates 1 to 6 with packets of 128, 256, 800, 800, 800, 1,024 bytes and 1, 1, 1, 2, 3, 3
transactions a microframe (1, 1, 1, 2, 3, 3 read from bits 11-12 of the packet size is the rule this design uses; the
file gives bytes a microframe as 128, 256, 800, 1,600, 2,400, 3,072). Interval 1 on each. Two formats (MJPEG, YUY2) and
ten sizes each (the tenth repeats the first).

The rule stays: nothing may rest on a number of a camera that is not read from its descriptor at run time. The bytes are
what the pure functions are tested on, not constants for them.

Not known (the descriptor file's own list): the strings; the probe and commit answers (they need a camera asked); whether
the camera sends what its descriptor says; anything on cancho-os; whether the bus has room for two of these cameras at
once. The arithmetic in the file is arithmetic on the descriptor, not a measurement.

## 2. What exists and what is missing

What exists (read in the checkout):

- The layer refuses this camera before any video class is reached. `src/usb_dev.cho:45` refuses a configuration whose
  total is over 1,024 (`total > 1024`); `src/usb_dev.cho:624-627` says so in the console message. The camera's 1,155 bytes
  are over that. This bound is the first thing the layer must change (U1).
- The configuration is read into a slice of 1,024 bytes: `src/usb_dev.cho:549-550` and `:624-625` allocate
  `alloc_slice[r](1024, ...)`. `src/usb_dev.cho:287-300` is `configuration`, which returns the byte count or a refusal
  (-2 no such device, -3 no room, -10 less the completion code). Read at `src/usb_dev.cho:40-50`: the first read is 9
  bytes, then the whole `total`, refused when `total < 9 || total > room || total > len(out) || total > 1024` (`:45`).
- The descriptor walker is generic. `src/usb_desc.cho:15` `desc_at` takes one step and refuses with -1 to -7 (order in its
  header, `src/usb_desc.cho:11-14`). `src/usb_desc.cho:48` `config_head` reads the configuration header (value, interface
  count, whether cut short) with refusals -1 to -6 (`:46-47`). `src/usb_desc.cho:81` `interval` computes the interval
  field for speeds 1 to 4.
- The endpoint reader is for serial only. `src/usb_cfg.cho:17` `find` looks for the first endpoint of kind 2 or 3 (bulk,
  interrupt) in one direction; it does not know kind 1 (isochronous), interfaces or alternate settings. `src/usb_cfg.cho:40`
  `total` reads the total length; `:48-62` read address, attributes, packet (11 bits, `:57`) and interval of an endpoint.
- The controller's endpoint type: `src/xhci_ctx.cho:122` `kind_of` maps attributes and direction to the controller's
  number; its header (`:120-121`) says 1 and 5 are isochronous. So the type value exists.
- Nothing opens an isochronous endpoint. `src/xhci_ctx.cho:129` `interval_of` returns 0 for any endpoint whose attributes
  are not interrupt (`:130-132`). `src/usb_dev.cho:132` `open` builds the endpoint context and takes no interval other
  than the one `interval_of` gives. The transfer side has one ring kind, Normal TRBs (`src/usb_dev.cho:59-60`). Isochronous
  transfers need the Isoch TRB, its frame id and the controller's microframe timing. Whether `src/xhci_trb.cho` has any of
  that is **not known**: not read in full; to be read before machine item M4 is written.
- `src/usb_dev.cho:250` refuses a control request with data in (`n > 8`, or input with `n > 0`); the request carries 8
  bytes out or none. PROBE and COMMIT are control requests with 26 bytes out (**from memory**: UVC 1.00, section 4.3.1.1).
  So they need data out of a length the request does not carry. This is a gap in the layer.
- `src/usb_dev.cho:132` `open` opens one interrupt- or bulk-in endpoint and one bulk-out. Nothing in `src/usb_dev.cho`
  sends Set_Interface. The control interface's interrupt endpoint 0x83 is not opened. Whether the layer may open it and
  the streaming alternates at once is **not known**; the seam asks for it.
- Nothing for video. `src/` has no UVC, video or camera module.

What is missing, in one line each: a configuration of more than 1,024 bytes; Set_Interface; a control request with 26 bytes
out; an isochronous endpoint with its interval and its Isoch TRBs; a ring for a second endpoint of the streaming interface;
memory for two cameras' rings and isochronous transfer buffers (one ring page per device today; the memory budget is the
layer's to state).

## 3. The parts

Names are by what a thing is. None is named for a camera or a board. Every pure module imports nothing, holds no
capability, traps on no bytes, and judges every length or count before arithmetic on it (CLAUDE.md; `docs/keyboard.md`
section 4). The clock is an argument (milliseconds, or microframes where the isochronous rate needs them).

| part | file | what it is | holds (state) | row |
|---|---|---|---|---|
| video descriptor reader | `src/uvc_desc.cho` | the video parts of a configuration: control and streaming interfaces, formats, sizes, rates, alternates and packet sizes | nothing; reads a slice the caller owns and writes into a small `m` array the caller gives | `[]` |
| bus budget | `src/uvc_bus.cho` | the bytes a microframe each alternate costs, the choice for one camera, the choice for two when they do not fit, the isochronous interval | a block of words the caller names | `[]` |
| negotiation | `src/uvc_neg.cho` | the bytes of PROBE and COMMIT, and the reading of the answer | nothing; byte slices | `[]` |
| stream | `src/uvc_frame.cho` | the payload header of each packet; joining packets into a picture, whole or damaged, late, out of order | a block of words and a picture buffer slice the caller owns | `[]` |
| driver | `src/uvc_cam.cho` *(later)* | asks the layer below, calls the four pure modules, sends nothing else | the layer's handles, buffers | what the layer below's functions need |

Each pure module keeps its state in a block the caller names by a place (a start word and a length), as
`docs/keyboard.md` section 4 does for `kbd_drive`. A test gives a small slice; the kernel gives a run of `k`.

### 3.1 The seam below: what the layer hands up and is asked for

Stated so the layer's people can agree or object. Refusal numbers follow the layer's own form (-2, -3, -10 less the
completion code, -14, -16).

| # | asked of the layer below | answers | status in the checkout |
|---|---|---|---|
| U1 | the **whole configuration** of a device up to 1,155 bytes or more: the room is a parameter, and the layer's bound is not 1,024 but a number it states (this design asks for 4,096, the camera's own total judged against it) | the count, or a refusal | refused at `src/usb_dev.cho:45` and `:625`; **must change** |
| U2 | **Set_Interface**: interface and alternate, no data | done, stalled, gone | not built |
| U3 | **a control request with data out of up to 26 bytes**, for PROBE and COMMIT (GET_CUR not needed in the first round) | the count sent, or a refusal | `src/usb_dev.cho:250` refuses `n > 8`; **must change** |
| U4 | **open an isochronous endpoint in**: its address, its max packet, its alternate's transactions per microframe (1 to 3), and interval 1 (every microframe) | done, or refused | not built; `interval_of` gives 0 for non-interrupt (`src/xhci_ctx.cho:130`) |
| U5 | **an isochronous transfer in**: the frame to start, n bytes, and the answer as the packets that came in the microframes, never waiting longer than a stated count | the packets, each with its length and status | not built; **not known** whether the event ring reports per-packet status in the form the Isoch TRB needs |
| U6 | the **bus frame number** (the controller's microframe counter) | a number | not built |
| U7 | the **bus's room**: the bytes a microframe the layer leaves for isochronous endpoints, as a number the layer states | a number | **not known**: the layer does not measure it; `docs/usb.md` gives no number |
| U8 | **gone**, said by any of the above after the port said so | a refusal | not built (`docs/keyboard.md` section 9.1: "There is no gone") |

The layer hands up, when a device appears: its speed, its slot, its vendor and product numbers (`st[320+slot]`;
`src/usb_dev.cho:121` gives the speed), and the configuration in U1.

What the layer must NOT do for this seam: decide the format, the size or the rate (the pure modules do); decode a
picture; wait for a frame longer than the count given in U5.

Five places in the layer must change: U1, U2, U3, U4, U5. If the layer's people refuse any, the video class cannot work on
that layer, and the design stops there.

### 3.2 The seam above: where the pictures go

A picture is a slice of bytes the driver owns, with its length. Decoding and use are out of this round. The driver hands
over the whole pictures and their size, nothing more.

## 4. The work

Every item is one line of a list that begins with a mark and then the item's name. Host items are pure functions or
changes to one, proven by tests on any machine from bytes. Machine items need QEMU or a board. Decisions are the owner's.

Vectors come from the descriptor file (`in/camera.descriptors.hex`), from a second implementation in Python written from
this section alone, and from the UVC specification where a rule rests on it. A vector never comes from the modules' own
output.

**Spec gate (machine-free, first action of the builder).** The UVC 1.00 specification is not in the checkout or `in/`.
Items H4 and H7 rest on its tables. Those two items are cut only when a copy is given as a file (`in/uvc-1.00-tables.md`,
listing field, offset, size, value for the PROBE/COMMIT layout and the payload header bits). Until then they are
**blocked**, and nothing else waits on them. This is the answer to the cut's questions 1 and 2: the spec table is supplied as
an input file, not stated from memory in this design.

### Host items: built and tested without a camera

- **host** H1, the descriptor walk of a configuration for its video parts: given the configuration's bytes, the count `n`
  a walk may use, and the room `m`, answers the video interfaces (number, alternate, class, subclass), each streaming
  alternate (its alternate number, endpoint address, max packet from bits 0-10, transactions per microframe from bits
  11-12 plus one), and the control interface's interrupt endpoint. Refusals in this order: `n` not within the bytes (-1);
  a descriptor shorter than 2 or past `n` (propagated from `usb_desc.desc_at`: -5, -6); not a configuration (from
  `config_head`); the video class is not 0x0E (answer 0 interfaces, not a refusal); a streaming alternate with an
  endpoint whose attributes are not isochronous (kind 1) (-7). Test: the camera's 1,155 bytes give 2 video interfaces, 7
  alternates 0 to 6 (alternate 0 with no endpoint), packet sizes 128, 256, 800, 800, 800, 1,024 and transactions 1, 1, 1,
  2, 3, 3. Test the same function on truncated and damaged copies of the bytes: each refusal number.

- **host** H2, the format and size table of the streaming interface: given the class part of the streaming interface
  (the bytes the walk hands it), answers each format (MJPEG or uncompressed, from the format descriptor's subtype) with its
  frames (width, height, default frame interval) and each frame's list of frame intervals (100 ns units), in the descriptor's
  order. Refusals: a frame whose count runs past the bytes (-1); more frames than the caller's room (-3). A format the
  design does not use is answered as "not used", not a refusal. Test: the camera's 935 bytes give 2 formats and 10 sizes
  each as in the file's table (the tenth repeats the first), and the rates of each (30 down to 5 frames a second, the
  file's table converted from frame intervals). The table reproduces the file's rows exactly, including the repeat.

- **host** H3, the cost of an alternate: given the bytes a microframe (packet size times transactions per microframe) and
  a picture's bytes (for YUY2: width times height times 2; for MJPEG: the frame's maximum frame size from the descriptor),
  answers the bytes a second the alternate carries (bytes a microframe times 8,000) and the picture rate it can carry
  (bytes a second over the picture's bytes, floored). Refusals: a negative input (-1); a product over 2^40 (-2, judged before
  multiplying). Test: alternate 3 is 6,400,000 a second; alternate 2 is 2,048,000; alternate 5 is 19,200,000 a second
  (2,400 x 8,000); YUY2 at 320 x 240 and 30 a second is 4,608,000 bytes a second, and at 640 x 480 and 30 it is 18,432,000.

- **host** H4, the negotiation bytes, PROBE and COMMIT: given the format index, the frame index, the frame interval asked and
  the answer's fields, answers the 26 bytes of the PROBE request and the reading of an answer. Layout and request type come
  from the spec gate (**blocked** until the table is read). The reading rule is fixed here: the answer's format index, frame
  index and interval must equal what was asked, else refused (-1, the field named by number); the answer's max payload must
  be at least the packet times the transactions of the chosen alternate, else refused (-2). The COMMIT bytes are the PROBE
  answer's bytes with the request changed as the spec says. Test: vectors from the spec's table and a second
  implementation; no camera bytes are invented.

- **host** H5, the choice for one camera: given its formats and sizes (H2's table), the frame rate asked, the room the layer
  states (U7, a number), and the cost of each alternate (H3), answers the format, the size, the rate and the alternate, by
  these rules in this order. (a) The room is negative: refused (-3). (b) No format has the size asked: refused (-1). (c) The
  size has no rate at or below the asked rate (the rate table of that size, in the file's order): refused (-4). (d) The
  rate is the largest rate in that table that is at most the asked rate; a rate above the asked one is never used. (e) The
  alternate is the smallest one whose bytes a second are at least the picture's bytes a second at that rate. (f) The
  alternate's bytes a second must be within the room, else refused (-2, does not fit). The format is the first format in the
  descriptor's order that has the size asked. Test: YUY2 at 640 x 480 and 30 a second needs 18,432,000 a second; alternate 5
  (19,200,000) is the smallest that holds it; with a room of 19,000,000 it is refused (-2). The test gives the room as an
  argument, not a number of the camera.

- **host** H6, the two cameras on one bus: given H5's answer for each camera and the room, answers whether both fit together
  (the sum of their alternates' bytes a second is at most the room) and, when not, which camera gives way, by one fixed rule:
  the camera with the larger alternate bytes a second is lowered first, one step down its rate table at a time (H5 again with
  the next lower rate), until the sum fits or the rate table is exhausted. Ties go to the camera first in the caller's order.
  Refusals: a room negative (-1); exhausted (-2: the lowered camera is refused, the other is kept, the rule's name is
  returned). Test: two cameras at 640 x 480 and 30 a second on a room that holds one and not two: one gives way to 25 a
  second; on a room that holds neither at any rate, both refused. Two identical cameras (the bench's case) break the tie by
  the caller's order.

- **host** H7, the stream's payload header: **blocked** on the spec gate. Once the spec's header table is read, the rule is:
  given the first bytes of a packet, answers the header length (byte 0, from 2 to 12, judged against the packet's length
  first), the frame id bit (byte 1), the end-of-frame bit, the error bit, and the presentation time when present (byte 1's
  flags as the spec gives them). Refusals: a packet shorter than 2 (-1); a header length under 2 or over 12 or over the
  packet (-2). A packet with the error bit set is answered as an error (the picture is damaged). Test: vectors from the
  spec's table and a second implementation; a header running past the packet is refused, never read past.

- **host** H8, joining the packets of one picture: **blocked** on H7 for the bits and on H4 for the picture's bytes. The rules,
  all decided before a byte is copied. The picture's expected size is the frame's bytes from the negotiated format (H4's
  frame, the width times height times bytes a pixel for YUY2, or the frame's maximum frame size for MJPEG): one rule, for both
  formats, from the negotiated answer, not from a second computation. The state: 0 nothing, 1 taking a picture, 2 whole,
  3 damaged. A packet whose frame id is not the expected one starts a new picture; the old one is damaged, not whole. A packet
  with the error bit damages the picture. A packet that would take the bytes past the buffer's length damages the picture and
  is not copied. A picture is whole at the packet whose end-of-frame bit is set when its bytes equal the expected size, else
  damaged. A late packet (more than the stated count of milliseconds after the last one, the clock being an argument) starts
  a new picture. Refusals: a buffer too short for the state words (-1); a packet with a negative length (-2). Test: a picture
  of three packets whole; the same with one dropped (damaged); two pictures interleaved (the frame id rule); a packet at the
  buffer's end (damaged, not copied); the clock moved between packets (late, new picture).

- **host** H9, the layer's sizes for a device: given the bytes each device needs (a control ring page, a streaming ring per
  endpoint, the isochronous transfer buffers: the alternate's packet times the microframes in a transfer, times a stated
  number of transfers in flight), answers whether they fit the region the layer keeps (a number from the layer's state) and
  the total asked. Refusals: any count negative (-1); the total over the region (-2). Test: two cameras at the largest
  alternate (1,024 bytes times 3 transactions, alternate 6) against a region that holds them and one that does not, with the
  numbers given by the test.

- **host** H10, the interval of an isochronous endpoint: `interval_of` (`src/xhci_ctx.cho:129`) gives 0 for every endpoint
  that is not interrupt. The function answers, for speed (high, 3) and the descriptor's bInterval, the controller's interval
  as the exponent of 125 microseconds, by the same high-speed rule as `interval_of`: interval = bInterval, capped 1 to 16,
  minus 1. For the camera's bInterval 1 the answer is 0 (one microframe). Test: interval 1 gives 0; 4 gives 3; 16 gives 15;
  17 gives 15 (capped). Placed in `src/uvc_bus.cho` (decision D2).

Host items are small and one-job. The largest, H5 and H8, hold their rules in the order written, so the builder writes one
check after another.

### Machine items: need QEMU or the board

- **machine** M1, read on the board first: run `usb` on the Pi 5 or Pi 4 with the two cameras plugged in (the robot's real
  port), then the configuration read. The line that matters is the configuration's total length (1,155 expected) and the
  speed (high, 3, behind a high-speed hub). This design depends on: the total length, the speed, and whether the layer refuses
  the configuration with the 1,024 message (the expected line). This is the one reading that replaces "not known" for the
  robot's own cameras, which may not be the bench's (same model is not the same units). Nothing goes to the board until the
  image has booted in QEMU (`docs/load.md`). Owner's yes needed.

- **machine** M2, the layer's U1 and U3: the room for the configuration raised, and the control request with 26 bytes out.
  Shown in QEMU if QEMU has a UVC device (**not known**: `-device help` on the test machine to be read; `hw/usb/` to be read
  for a video device). If not, shown on the board by M1's read and by GET_DESCRIPTOR (which needs no data out). The line:
  the configuration of 1,155 bytes comes back whole.

- **machine** M3, U2 and U4: Set_Interface for alternate 3 of the streaming interface, and the isochronous endpoint 0x81
  opened with its interval and its alternate's packet size. Not shown in QEMU: `usb-kbd` and `usb-serial` are not
  isochronous (`docs/usb.md`, "QEMU's virt machine"). On the board: the endpoint's state after Set_Interface, read back from
  the endpoint context (the line: state "running", not "halted", from the context's word 0).

- **machine** M4, U5 and U6: an isochronous transfer, the bus frame, and the packets' status read back. The only test of the
  Isoch TRB and the frame timing. On the board: the line is a picture of the expected length (alternate 3, 640 x 480 YUY2 at
  15 a second, for example) that the pure H7 and H8 join whole. **Not known** whether the Pi's controller behaves as QEMU's
  qemu-xhci for isochronous; the board is the only judge. Reading `src/xhci_trb.cho` in full is the first action.

- **machine** M5, the driver `src/uvc_cam.cho` and its command (a new command, not in the shell's loop; the owner decides
  where it goes): calls the seam and the pure modules and reports the outcome by rule. Shown on the board by two pictures of
  the robot's two cameras, each whole, on each camera's own alternate. Not in QEMU.

- **machine** M6, the bus's room (U7): the layer states the number. Shown only on the board, by the layer's own measure if it
  has one (none is in `docs/usb.md`). **Not known.** Until stated, H5 and H6 take the room as an argument, and the machine
  side passes what the layer says.

### Decisions: the owner's

- **decision** D1, the room for the bus. Recommendation: the layer states a fixed fraction of the 12,000 bytes a microframe
  the high-speed bus has, minus the periodic reservation the controller reports (xHCI, **from memory**: periodic bandwidth is
  the controller's to reserve; read from the spec). Default until decided: the room is 60% of 480 Mb/s (36,000,000 bytes a
  second), a number this design picks and the owner may change. The pure modules take the room as an argument, so the default
  is a value, not a rule in code. Host items do not wait for it.

- **decision** D2, where the interval function lives: a change to `src/xhci_ctx.cho` (the layer's people), or a new function in
  `src/uvc_bus.cho` (this round's). Recommendation: the new function, so nothing of the layer changes in this round (the
  brief's Out). Default: `src/uvc_bus.cho` (H10).

- **decision** D3, one camera or two first. Recommendation: one camera first, then two (H6 is only needed for two). Default:
  one camera, then two.

- **decision** D4, the memory the layer may give isochronous buffers (H9's region). Recommendation: a new region, uncached like
  `dma` (`docs/usb.md` D6), sized from H9's sum for two cameras at the largest alternate, rounded up. Default: the size H9 gives
  for two cameras at alternate 6, plus one transfer in flight each.

- **decision** D5, the spec gate: whether the owner supplies the UVC 1.00 table as `in/uvc-1.00-tables.md` (recommended, the
  only way H4 and H7 are cut without memory). Default: H4 and H7 stay blocked; every other host item proceeds.

## 5. What this design does not do, and what would show it wrong

It does not decode MJPEG or YUY2 into pixels, and it does not use a picture. It does not reach the camera in this round:
every number of the camera is from its descriptor file, read on another host. It does not change the layer's code; it lists
the changes the layer must make (U1 to U5, plus the asks U6 to U8) as asks, to be agreed or refused by its people.

It does not answer the PROBE layout, the payload header bits, or the H8 picture size rule from memory. H4 and H7 are blocked
until the spec table is supplied as a file (D5). The H8 picture size is one rule: the negotiated frame's bytes, for both
formats.

It is wrong if: the robot's cameras differ from the bench's (M1 shows another total length or other alternates; the functions
still hold, only the tables' numbers change); the UVC PROBE layout in H4 or the header bits in H7 differ from the spec table
once it is read (the spec gate catches it before the build); the isochronous TRB and the frame timing differ on the controller
from the spec (M4 shows it, and H10 and U5 change); the bus room is not what D1's default says (M6 shows it; H5 and H6 take it as
a number, so they are not wrong, only the default); or the descriptor file is wrong about the alternate costs (M1's read of the
packet sizes would show it).

Corrections to the first round: the cost of alternate 5 is 2,400 bytes a microframe (3 transactions of 800), so 19,200,000 a
second; the transactions per microframe come from bits 11-12 of the packet size, as H1 says; the room is the layer's
number, not a figure in the descriptor.
