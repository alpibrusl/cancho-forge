# The cameras: UVC for two cameras on one bus, as pure rules first (design, round 2)

Status: design, revised after the cut's questions (asks/cut.1-to-design.md). Nothing built or run. Read from the
checkout and from `in/`. The camera's bytes are the bytes of `in/camera.descriptors.hex`, read on another host
(`in/camera-descriptors.md`); they are test vectors, never constants in the code.

## 1. The brief, as I understand it

In. Pure modules, named for the class (UVC), not for a camera or a board:

- read a configuration descriptor for its video parts: the control and streaming interfaces, the formats and picture
  sizes, the streaming alternate settings and what each costs the bus;
- choose, for two cameras on one bus, a format, a size, a rate and an alternate setting for each, under a budget the
  layer below states, with a rule for when both do not fit;
- the bytes of the negotiation a camera expects before it sends (what is written, what the answer means, what is a
  refusal);
- take the stream apart: the header of each piece, joining pieces into one picture, knowing a picture is whole, and
  what is done with a piece that is damaged, late or out of order;
- the seam: what the machine part must hand these functions and do with their answers.

Out. Nothing of `src/xhci*.cho`, `src/usb*.cho` or `src/kernel.cho` is changed in this round. An isochronous endpoint,
which the checkout does not have, is a seam marked machine. Decoding a compressed picture into pixels. Any use of the
pictures. A board.

Done, in this round. This document: the parts, and the work as a list where every item is host, machine or decision.
The host items are precise enough to build and test without a camera. First among the machine items: the one reading
that replaces "not known" for the cameras, and which lines of its answer this design depends on.

What the two readings settle. The cameras are the same model, maker 0x05a3, product 0x9230, class 0xEF/2/1 with an
interface association. Their configuration is 1,155 bytes with two interfaces (video control, interface 0; video
streaming, interface 1). Pictures come on an isochronous endpoint 0x81, alternates 1 to 6 with packets of 128, 256,
800, 800, 800, 1,024 bytes, interval 1. Two formats (MJPEG, YUY2) and ten sizes each. The rule stays: nothing may rest
on a number of a camera that is not read from its descriptor at run time.

Not known: the strings; the probe and commit answers (they need a camera asked); whether the camera sends what its
descriptor says; anything on cancho-os; whether the bus has room for two of these cameras at once. The arithmetic in
the descriptor file is arithmetic on the descriptor, not a measurement.

Not known, and not in any file in hand: the UVC specification's tables (the PROBE/COMMIT layout, the payload header
bits). They are "from memory" below until a copy is supplied. See decision D5.

## 2. What exists and what is missing

What exists (read in the checkout):

- The layer refuses this camera before any video class is reached. `src/usb_dev.cho:45` refuses a configuration whose
  total is over 1,024 (`total > 1024`). `src/usb_dev.cho:624-627` gives the console message ("its configuration is
  longer than 1024 bytes: not a serial adapter"). The camera's 1,155 bytes are over that. The bound is in the layer and
  is the first thing the machine side must change, or the video class never sees a camera.
- The configuration is read whole into a slice of 1,024: `src/usb_dev.cho:624` allocates `alloc_slice[r](1024, ...)`
  and `:625` calls `configuration(..., 1024)`. `src/usb_dev.cho:40` `configuration_in` reads the total at `:44` and
  refuses with -3 when `total < 9 || total > room || total > len(out) || total > 1024` (`:45`); -2 is no such device.
- The layer's descriptor walker is generic: `src/usb_desc.cho:15` `desc_at` takes one step and refuses with numbers -1
  to -7 (order in its header, `src/usb_desc.cho:11-14`). `src/usb_desc.cho:48` `config_head` reads the configuration
  header with refusals -1 to -6 (`:46-47`). `src/usb_desc.cho:81` `interval` computes the interval field for speeds 1
  to 4.
- The endpoint reader is for serial only. `src/usb_cfg.cho:17` `find` looks for the first endpoint of kind 2 or 3 (bulk,
  interrupt) in one direction. It does not know kind 1 (isochronous) and does not know interfaces or alternate
  settings. `src/usb_cfg.cho:40` `total` reads the total length; `:48-62` read address, attributes, packet (11 bits,
  `:57`) and interval of an endpoint at an offset.
- The controller's endpoint type: `src/xhci_ctx.cho:122` `kind_of` maps attributes and direction to the controller's
  number; its header (`src/xhci_ctx.cho:120-121`) says 1 and 5 are isochronous. The type value exists.
- Nothing opens an isochronous endpoint. `src/xhci_ctx.cho:129` `interval_of` returns 0 for any endpoint whose
  attributes are not interrupt (`:130-132`). `src/usb_dev.cho:132` `open` takes no interval other than the one
  `interval_of` gives. The transfer side has one ring kind: Normal TRBs (`src/usb_dev.cho:59-60`).
- A search for the word `isoch` in `src/xhci_trb.cho`, `src/xhci.cho`, `src/xhci_ring.cho` and `src/usb_dev.cho` found
  nothing (`src/xhci_ctx.cho:121` only, a comment). `src/xhci_trb.cho` was not read in full; the absence is the search's
  result. The Isoch TRB is not built, as far as the checkout shows.
- `src/usb_dev.cho:249-250` `request_in` refuses a control request with data in when `n > 8` (`:250`); S3 carries at
  most 8 bytes out. The UVC probe and commit are control requests with 26 bytes out. A gap in the layer.
- No `Set_Interface` anywhere: a search of `src/usb_dev.cho`, `src/usb.cho`, `src/usb_desc.cho`, `src/usb_cfg.cho`
  found none. The streaming interface's alternate is never selected. Interface 0's interrupt endpoint 0x83 is not
  opened either.
- Nothing for video. `src/` has no UVC, video or camera module.

What is missing, in one line each: a configuration of more than 1,024 bytes; Set_Interface; a control request with 26
bytes out; an isochronous endpoint with its interval and its Isoch TRBs; the ring for a second endpoint of the
streaming interface; memory for two cameras' rings and the isochronous transfer buffers (the layer keeps one ring page
per device today; the memory budget is the layer's to state).

## 3. The parts

Names are by what a thing is. None is named for a camera or a board. Every pure module imports nothing, holds no
capability, traps on no bytes, and judges every length or count before arithmetic on it (CLAUDE.md, and as
`docs/keyboard.md` section 4 states). The clock is an argument (milliseconds, or microframes where the isochronous
rate needs them).

| part | file | what it is | holds (state) | row |
|---|---|---|---|---|
| video descriptor reader | `src/uvc_desc.cho` | the video parts of a configuration: control and streaming interfaces, formats, sizes, rates, alternates and packet sizes | nothing; reads a slice the caller owns and writes into a small `m` array the caller gives | `[]` |
| bus budget | `src/uvc_bus.cho` | bytes a second each alternate costs; the choice for one camera; the sum over cameras when they do not fit | a block of words the caller names | `[]` |
| negotiation | `src/uvc_neg.cho` | the bytes of PROBE and COMMIT, and the reading of the answer | nothing; byte slices | `[]` |
| stream | `src/uvc_frame.cho` | the payload header of each packet; joining packets into a picture; whole, damaged, late, out of order | a block of words and a picture buffer slice the caller owns | `[]` |
| driver | `src/uvc_cam.cho` *(later)* | asks the layer below, calls the four pure modules, sends nothing else | `xh`, `k`, buffers | what the layer below's functions need |

Each pure module keeps its state in a block the caller names by a place (a start word and a length), as
`docs/keyboard.md` section 4 does for `kbd_drive`. A test gives a small slice; the kernel gives a run of `k`.

### 3.1 The seam below: what the layer hands up and is asked for

Stated so the layer's people can agree or object. Numbers in the layer's own form (`src/usb_dev.cho`'s refusals: -2, -3,
-10 less the completion code, -14, -16).

| # | asked of the layer below | answers | status in the checkout |
|---|---|---|---|
| U1 | the **whole configuration** of a device up to 1,155 bytes or more: the room is a parameter, not 1,024 | the count, or a refusal | refused at `src/usb_dev.cho:45` and `:625`; **must change** (this design asks for 4,096 as the room, the camera's own total judged against it) |
| U2 | **Set_Interface**: interface and alternate, no data | done, stalled, gone | not built (no such word in the layer) |
| U3 | **a control request with data out of up to 26 bytes**, for PROBE and COMMIT (GET_CUR not needed in the first round) | the count sent, or a refusal | `src/usb_dev.cho:250` refuses `n > 8`; **must change** |
| U4 | **open an isochronous endpoint in: its address, its max packet, its alternate's microframe count (1 to 3 transactions), and the interval 1 (every microframe)** | done, or refused | not built; `interval_of` gives 0 for non-interrupt (`src/xhci_ctx.cho:130`) |
| U5 | **an isochronous transfer in: the frame to start, n bytes, and the answer as the packets that came in the microframes**, never waiting longer than a stated count | the packets, each with its length and status | not built; **not known** whether the controller's event ring reports per-packet status in the form the Isoch TRB needs (to read in `src/xhci_trb.cho` and the spec) |
| U6 | the **bus frame number** (the controller's microframe counter) | a number | not built; needed to start an isochronous transfer ahead of the controller |
| U7 | the **bus's room**: the bytes a microframe the layer has left for isochronous endpoints, as a number the layer states | a number | **not known**: the layer does not measure it; `docs/usb.md` gives no number |
| U8 | **gone**, said by any of the above after the port said so | a refusal | not built (`docs/keyboard.md` section 9.1: "There is no gone") |

The layer hands up, when a device appears: its speed, its slot, its vendor and product numbers (already in
`st[320+slot]`; `src/usb_dev.cho:121` gives the speed), and the configuration in U1.

What the layer must NOT do for this seam: decide the format, the size or the rate (the pure modules do); decode a
picture; wait for a frame longer than the count given in U5.

### 3.2 The seam above: where the pictures go

A picture is a slice of bytes the driver owns, with its length. Decoding (MJPEG to pixels) and use are out of this round.
The driver hands over the whole pictures and their size, nothing more.

## 4. The work

Every item is one line of a list that begins with a mark and then the item's name. Host items are pure functions or
changes to one, proven by tests on any machine from bytes. Machine items need QEMU or a board. Decisions are the owner's.

Vectors come from the descriptor file (`in/camera.descriptors.hex`), from the UVC specification (**from memory** until
a copy is read), and from a second implementation written from this section alone. A vector never comes from the
modules' own output. The arithmetic in the tests is checked by hand against the numbers in this section.

Host items that do not need the specification (H1, H2, H3, H5a to H5c, H6, H8's joining rules, H9, H10) can be built now.
H4 and H7 wait for decision D5 (a spec copy, or the owner's statement of the tables). The builder builds the others first.

- **host** H1, the descriptor walk of a configuration for its video parts: given the configuration's bytes and the
  count `n` a walk may use, answers the list of the video interfaces (number, alternate, class, subclass), the
  streaming interface's alternates (each: its alternate number, its endpoint address, its max packet, its transactions
  per microframe from bits 11-12 of the packet size), and the control interface's interrupt endpoint.
  Refuses, in this order: `n` is not within the bytes (-1); a descriptor is shorter than 2 or runs past `n`
  (propagated from `usb_desc.desc_at`'s own numbers, -5, -6); the configuration is not a configuration (from
  `config_head`); the video class is not 0x0E (answer 0 interfaces, not a refusal); a streaming interface has an
  endpoint whose attributes are not isochronous (kind 1) (-7). Test: the camera's 1,155 bytes give 2 video interfaces,
  alternates 0 to 6 (alternate 0 with no endpoint), packet sizes 128, 256, 800, 800, 800, 1,024 and transactions 1, 1,
  1, 2, 3, 3 read from bits 11-12 (so alternate 4's 800 bytes at 2 transactions is 1,600 a microframe, as the file
  says). Test the same function on truncated and damaged copies of the bytes: each refusal number.

- **host** H2, the format and size table of the streaming interface: given the class part of the streaming interface
  (its bytes, as H1 hands them), answers each format (MJPEG or uncompressed YUY2, from the format descriptor types)
  with its frames (width, height, default frame interval) and each frame's list of frame intervals (in 100 ns units),
  in the order the descriptor gives them. Refuses: a frame whose count runs past the bytes (-1); more frames than the
  caller's room (-3). A format type the design does not use is answered "not used", not a refusal, so an unknown
  format is skipped by name, not read. Test: the camera's 935 bytes give 2 formats and 10 sizes each as in the table
  in the file (the tenth repeats the first), and the rates of each (30 down to 5 frames a second, the file's table
  converted from frame intervals). The table must reproduce the file's rows exactly, including the repeat.

- **host** H3, the cost of an alternate: given the bytes a microframe (packet size times transactions per microframe)
  and a picture's bytes (for YUY2 at a size: width times height times 2; for MJPEG: the frame's maximum frame size as
  the descriptor gives it, the rule of D6), answers the bytes a second the alternate carries (bytes a microframe times
  8,000) and the picture rate it can carry for that picture (bytes a second over the picture size, floored). Refuses: a
  negative input (-1); a product over 2^40 (-2, judged before multiplying). Test: alternate 3 is 6,400,000 a second;
  alternate 2 is 2,048,000; YUY2 at 320 x 240 needs 4,608,000 a second at 30 (alternate 3 carries it, alternate 2 does
  not); YUY2 at 640 x 480 at 30 needs 18,432,000 (alternate 5 carries 19,200,000; alternate 4 carries 12,800,000).

- **host** H4, the negotiation bytes, PROBE and COMMIT: given the format index, the frame index, the frame interval asked
  (100 ns units), and the answer the device gave to the PROBE (its `dwMaxVideoFrameSize` and `dwMaxPayloadTransferSize`),
  answers the 26 bytes of the PROBE request. The byte layout is taken from the UVC specification, not from this design's
  memory; **from memory** until read (decision D5). The rule for reading the answer: the answer's format index, frame
  index and interval must equal what was asked, else the camera has changed its mind and the answer is refused (-1, with
  the field named by number); the answer's max payload must be at least the packet times the transactions the chosen
  alternate gives, else refused (-2). The COMMIT bytes are the PROBE answer's bytes with the request changed, to be
  checked against the spec. Test: the camera's PROBE answer is not in hand (not read); the test uses the spec's table
  and a second implementation's bytes. No camera bytes are invented.

- **host** H5a, the alternate for one camera: given the picture's bytes a second at the asked rate, and the cost of each
  alternate (H3), answers the smallest alternate whose bytes a second are at least the picture's bytes a second. If none
  is, refused (-1). Test: YUY2 at 640 x 480 at 30 needs 18,432,000: alternate 5 (19,200,000) is the answer; alternate 4
  (12,800,000) is too small.

- **host** H5b, the format, size and rate for one camera: given the formats and sizes (H2's table), the size asked and the
  rate asked, answers the format, the size and the rate used. The format is the first in the descriptor's order that has
  the size. The rate is the rate asked if that size has it; else the nearest lower in that size's rate list (never higher).
  If the size has no rate at or below the asked one, refused (-4). If no format has the size, refused (-1). Test: YUY2 at
  640 x 480 at 30 gives 30; MJPEG is first in the descriptor, so a size both formats have is answered in MJPEG, and the
  test states that rule.

- **host** H5c, the choice for one camera with a room: given H5b's and H5a's answers and the room the layer states (U7),
  answers the alternate, or refuses. Order of checks: the room is negative (-3); the format and size are not found or
  have no rate (-1 or -4, from H5b); no alternate carries the picture (-1, from H5a); the chosen alternate's bytes a second
  exceed the room (-2: does not fit). Test: YUY2 at 640 x 480 and 30 a second needs 18,432,000 a second. Alternate 5
  carries 19,200,000 (2,400 a microframe times 8,000) and is the smallest that carries it. With a room of 19,000,000 it is
  refused (-2). Alternate 6 (3,072 a microframe, 24,576,000 a second) is larger and is refused too. The room is given by
  the test, not read from the camera. (The cut's question 4: the "1,024 x 3" in that question is alternate 6's
  per-microframe cost; alternate 5 is 800 x 3 = 2,400, as the file's table says.)

- **host** H6, the two cameras on one bus: given H5c's answer for each camera and the room, answers whether both fit
  together (the sum of their alternates' bytes a second is at most the room), and when not, which one gives way, by one
  fixed rule: the camera with the larger bytes is lowered first, one step down its rate table at a time (H5b and H5c again
  with the next lower rate), until the sum fits or the rate table is exhausted (then -2: the second camera is refused, the
  first is kept, with the rule's name). Refuses: a room negative (-1); exhausted (-2). Test: two cameras, each at 640 x
  480 and 30 a second, on a room that holds one and not two: one gives way, to 25 a second; the rule is exactly as stated.
  On a room that holds neither at any rate, the second is refused. Two identical cameras (the bench's case) do not depend
  on which is the first: the tie breaks by the first in the caller's order.

- **host** H7, the stream's payload header: given the first bytes of a packet, answers the header's length (its second
  byte, from 2 to 12 bytes, judged against the packet's length first), the frame id bit (toggles on each new picture),
  the end-of-frame bit, the error bit, and the presentation time when present. Refuses: a packet shorter than 2 (-1); a
  header length under 2 or over 12 or over the packet (-2). A packet with the error bit set is answered as an error (the
  picture is damaged; the answer says so). The bit positions are taken from the UVC specification's payload header table;
  **from memory** until read (decision D5). Test: a packet from the spec's table and a second implementation's bytes; a
  header that runs past the packet is a refusal, never a read past it.

- **host** H8, joining the packets of one picture: a block of words in the caller's slice (the picture buffer's length,
  the bytes so far, the frame id expected, the state: 0 nothing, 1 taking a picture, 2 whole, 3 damaged), fed one packet
  at a time (H7's answer and the payload's bytes). The picture's size is the rule of D6. Rules, all decided before a byte is
  copied: a packet whose frame id is not the expected one, with the bytes so far, starts a new picture (the old one is
  damaged, not whole); a packet with the error bit damages the picture; a packet that would take the bytes past the buffer's
  length damages the picture and is not copied; a picture is whole at the packet whose end-of-frame bit is set and whose
  bytes equal the picture's size, else damaged. A late packet (the clock argument says it is more than the stated count of
  milliseconds after the last one) starts a new picture. Refuses: a slice too short for the words (-1); a packet with a
  negative length (-2). Test: a picture of three packets whole; the same with one packet dropped (damaged); the same with two
  pictures interleaved (the frame id rule); a picture with a packet at the buffer's end (damaged, not copied); the clock
  argument moved between packets (late, new picture). H8 is built against a test double for H7 until D5 is met.

- **host** H9, the layer's sizes for a device: given the bytes each device needs (a control ring page, a streaming ring
  per endpoint, the isochronous transfer buffers: the alternate's packet times the microframes in a transfer, times a
  stated number of transfers in flight), answers whether they fit the region the layer keeps (a number, from the layer's
  state), and the bytes asked in total. Refuses: any count negative (-1); the total over the region (-2). Test: two
  cameras at the largest alternate (1,024 bytes times 3 transactions, the file's alternate 6) against a region that does
  and one that does not hold them, with the numbers given by the test.

- **host** H10, the interval of an isochronous endpoint: `interval_of` (`src/xhci_ctx.cho:129`) gives 0 for every endpoint
  that is not interrupt. An isochronous endpoint's interval is 1 (every microframe) as the file says for each alternate.
  The function answers, for speed (high, 3) and the descriptor's bInterval, the controller's interval as an exponent of
  125 microseconds, by the same rule as `interval_of`'s high-speed branch: interval = bInterval, capped 1 to 16, minus 1.
  This is the host half of U4. Test: bInterval 1 gives 0 (one microframe); 4 gives 3; 16 gives 15; 17 gives 15 (capped), as
  `interval_of` does. Placed in `src/uvc_bus.cho` (decision D2).

Host items are small and one-job. The largest, H8, holds its rules in the order written so the builder writes one check
after another.

### Machine items: need QEMU or the board

- **machine** M1, read on the board, first: run `usb` on the Pi 5 or the Pi 4 with the two cameras plugged in (the robot's
  real port), then the configuration read (`usb` already prints the configuration length, `src/usb_dev.cho:624-627`).
  The line that matters is the configuration's total length (1,155 expected, from the descriptor file) and the speed.
  What this design depends on from the answer: the total length, the speed (high, 3, behind a high-speed hub), and
  whether the layer refuses the configuration with the 1,024 message (the expected line). This is the one reading that
  replaces "not known" for the robot's own cameras, which may not be the bench's (the brief says the same model, not the
  same units). Nothing goes to the board until the image has booted in QEMU (`docs/load.md`). Owner's yes needed
  (`in/brief.md`: a run on the board needs the owner's yes).

- **machine** M2, the layer's U1 and U3: the room for the configuration raised, the control request with 26 bytes out.
  Shown in QEMU if QEMU has a video device: **not known whether QEMU 8.2.2 has a UVC device** (`-device help` on the test
  machine, and `hw/usb/` in the QEMU source, to be read). If it has none, M2 is shown on the board by M1's read and by a
  GET_DESCRIPTOR request, which needs no data out. The line: the configuration of 1,155 bytes comes back whole.

- **machine** M3, U2 and U4: Set_Interface for alternate 3 of the streaming interface, and the isochronous endpoint 0x81
  opened with its interval and its alternate's packet size. Not shown in QEMU: `usb-kbd` and `usb-serial` are not
  isochronous (`docs/usb.md`, "QEMU's virt machine", lists none). On the board: the endpoint's state after Set_Interface,
  read back through the controller's endpoint context (the line: endpoint state "running", not "halted", from the
  context's word 0).

- **machine** M4, U5 and U6: an isochronous transfer, the bus frame, the packets' status read back. The only test of the
  Isoch TRB and the frame timing. On the board: the line is a picture of the expected length (alternate 3, 640 x 480 YUY2
  at 15 a second, for example) that the pure H7 and H8 join whole. **Not known** whether the Pi 4's or Pi 5's controller
  behaves as QEMU's qemu-xhci for isochronous; the board is the only judge.

- **machine** M5, the driver `src/uvc_cam.cho` and its command (a new shell command, not in the shell's loop; the owner
  decides where it goes): calls the seam and the pure modules and reports the outcome by rule. Shown on the board by two
  pictures of the robot's two cameras, each whole, on each camera's own alternate. Not in QEMU.

- **machine** M6, the bus's room (U7): the layer states the number. Shown only on the board, by the layer's own measure if
  it has one (none is in `docs/usb.md`). **Not known.** Until it is stated, H5c and H6 take the room as an argument (the
  test value), and the machine side passes what the layer says.

### Decisions: the owner's

- **decision** D1, the room for the bus: what the layer states as the room for isochronous endpoints on one controller.
  Recommendation: the layer states a fixed fraction of the 12,000 bytes a microframe the high-speed bus has, minus the
  periodic reservation, as the controller reports it (xHCI, **from memory**: periodic bandwidth is the controller's to
  reserve, read from the spec). Default until decided: the room is 60% of 480 Mb/s (36,000,000 bytes a second), a number
  this design picks and the owner may change. The pure modules take the room as an argument, so the default is a value,
  not a rule in code.

- **decision** D2, where the interval function lives: a change to `src/xhci_ctx.cho` (the controller's layer, its people),
  or a new function in `src/uvc_bus.cho` (this round's). Recommendation: the new function, so nothing of the layer is
  changed in this round (the brief's Out). Default: the new function (H10 sits in `uvc_bus`).

- **decision** D3, one camera or two first: the robot has two cameras and the bench has two; M1 reads both, but the
  streaming item M4 may be tried on one camera first. Recommendation: one camera first, then two (H6 is only needed for
  two). Default: one camera, then two.

- **decision** D4, the room the layer may give the controller's memory for isochronous buffers (H9's region).
  Recommendation: a new region, uncached like `dma` (`docs/usb.md` D6), sized from H9's sum for two cameras at the largest
  alternate, rounded up. Default: the size H9 gives for two cameras at alternate 6, plus one transfer in flight each.

- **decision** D5, the UVC specification's tables, which H4 and H7 need. The checkout and `in/` hold no copy, and this
  design does not state those bytes as fact. This answers the cut's questions 1 and 2. Recommendation: the owner supplies a
  copy of the UVC 1.00 specification (or the table: field, offset, size, value, for the PROBE/COMMIT request and the payload
  header). Default until supplied: H4 and H7 are not built; every other host item is built and tested without them. H8 is
  built against a test double for H7, and its picture size takes the descriptor's value (D6) until H4 exists.

- **decision** D6, the picture size for the joiner and the cost of an alternate (the cut's question 3): one rule, for H3 and
  H8. For YUY2 the picture is width times height times 2 bytes (16 bits a pixel), from the frame descriptor. For MJPEG, the
  frame's maximum frame size as the descriptor gives it (for 1920 x 1080 that is 4,147,789 bytes, from the file). When the
  PROBE answer is in hand, its `dwMaxVideoFrameSize` replaces the descriptor's value for that negotiated frame (H4's
  answer; the later reading holds). Recommendation: this rule. Default: this rule, with the descriptor's value until H4 exists.

## 5. What this design does not do, and what would show it wrong

It does not decode MJPEG or YUY2 into pixels, and it does not use a picture. It does not reach the camera at all in this
round: every number of the camera is from its descriptor file, read on another host. It does not change the layer's code,
and it lists the changes the layer must make (U1 to U8) as asks, to be agreed or refused by its people. It does not state
the UVC specification's bytes as fact (H4 and H7 wait for D5).

It is wrong if: the robot's cameras differ from the bench's (M1 would show another total length or other alternates; then
H1 and H2 are right by construction and only the tables' numbers differ, which come from the descriptor, so the functions
still hold); the UVC PROBE layout in H4 is not the one in the spec (checked against the spec when D5 is met); the isochronous
TRB and the frame timing differ on the controller from the spec (M4 shows it, and H10 and U5 change); the bus room is not
what D1's default says (M6 shows it; H5c and H6 take the room as a number, so they are not wrong, only the default); or the
descriptor file is wrong about the camera's own alternate costs (M1's read of the packet sizes would show it).

The design says the layer must change in five places (U1, U2, U3, U4, U5). If the layer's people refuse any, the video
class cannot work on that layer and the design stops there, not here.
