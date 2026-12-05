# The camera: the video class over the USB layer, as far as bytes reach

Design, round 1 (run design.1), 2026-12-05. Nothing here is built or run. Every fact says where it came from: **read** (a file
of this checkout, with its line), **in the bench's reading** (`in/camera-descriptors.md`, the two cameras' bytes as read on
another host), **in the class's tables** (`in/uvc-tables.md`, from the Linux header, not from the USB-IF document), or **from
memory** (not checked, with the step that would settle it).

## 1. The brief, as I understand it

**In.** Pure modules, named for the class (USB Video Class, "UVC"), not for a camera or a board:
- reading a configuration's video parts (the control and streaming interfaces, the formats and picture sizes, the
  alternate settings of the streaming interface and what each costs the bus);
- choosing, for two cameras on one bus, a format, a size, a rate and an alternate setting each, under a budget the layer
  below states, with a rule for when both do not fit;
- the bytes of the negotiation (probe and commit): what is written, what the answer means, when it is a refusal;
- taking the stream apart: the payload header, pieces joined into one picture, knowing a picture is whole, and what is
  done with a piece that is damaged, late or out of order;
- the seam: what the machine part hands these functions and does with their answers.

**Out.** Changes to `xhci*.cho`, `usb*.cho`, `kernel.cho`. Isochronous transfers, if the checkout has none, are a seam
marked machine. Decoding MJPEG or YUY2 into pixels. Any use of the pictures. A board.

**Done, in this round.** This document; the work as a list of host, machine and decision items; the first machine item
is the one reading on a board that would replace what the descriptors cannot say.

**The fixed points.** The cameras are UVC (decided). Nothing may rest on a camera's number that is not read from its
descriptor at run time. The bytes in `in/camera.descriptors.hex` are what the pure functions are tested on, not constants
for them.

## 2. What exists and what is missing

**What the descriptors say now (the later reading; it holds over the brief's "not known").** Two cameras, one model
(maker 0x05a3, product 0x9230, high speed, class 0xEF/2/1 with an interface association), one configuration of 1,155
bytes, two interfaces: video control (0x0E/1, one interrupt-in endpoint 0x83 of 16 bytes) and video streaming (0x0E/2),
whose pictures come on endpoint 0x81, **isochronous** (attributes 0x05), with six alternate settings of packet size 128 to
1,024 (in the bench's reading, `in/camera-descriptors.md` 19-33). Two formats (MJPEG, uncompressed YUY2), ten picture
sizes each (in the bench's reading, lines 35-47). The largest picture a camera says it may send: 4,147,789 bytes (MJPEG,
1920 x 1080). Not read: the strings, the probe and commit answers, whether the camera sends what it says.

**What the USB layer has, with file:line.**
- It refuses the cameras before any video code is reached. `src/usb_dev.cho:45` answers -3 when the configuration total is
  over 1,024, and `src/usb_dev.cho:624-627` (the serial path's `ping`, which uses `configuration(..., 1024)`) says so in
  words. The camera's 1,155 bytes exceed that. **Missing: a configuration of more than 1,024 bytes, read whole.** The
  limit is a number of the layer, not of the standard; the standard's own limit (65,535) is what `total` reads. Raising it
  is a machine change to `usb_dev` and its buffers (`alloc_slice ... 1024`, `src/usb_dev.cho:549-550`, `:624-625`,
  `src/usb_kbd.cho:57-64`).
- It finds endpoints of two kinds only. `src/usb_cfg.cho:17-35` (`find`) looks for kinds 2 (bulk) and 3 (interrupt), and
  says so in its comment (`:14`). **Missing: finding an isochronous endpoint (kind 1) and its alternate settings.** The
  finder reads `attributes & 3`, so kind 1 is representable in the code that writes contexts: `src/xhci_ctx.cho:120-124`
  names "1 and 5 are isochronous" and `kind_of` maps them. What is absent is the search and the walk over alternate
  settings (the camera's interface 1 has seven: alternate 0 with no endpoint, then six with one).
- It configures one endpoint that comes in, and a bulk one that goes out (`src/usb_dev.cho:104-137`, `open_in`). The
  interval is computed for interrupt endpoints only: `src/xhci_ctx.cho:126-140` (`interval_of` returns 0 for any kind but
  3). **Missing: the interval of an isochronous endpoint** (for high speed the descriptor's bInterval is an exponent:
  from memory, the xHCI interval is 2^(bInterval-1) microframes for isochronous endpoints; to be settled by the xHCI
  specification, section 6.2.3.6, which is not in the checkout, or by QEMU's xhci source if one is read).
- No isochronous transfer ring is built. Transfers are a Normal TRB on a ring and a wait for its event
  (`src/usb_dev.cho:59` onward, the one Normal TRB onto a ring; `:80` and `:176`: "what came in on the endpoint that comes
  in" for one transfer, asked and waited for). An isochronous endpoint needs a stream of TRBs with frame ids, a ring kept
  full, and events read per frame. **Missing: an isochronous transfer, anywhere in the checkout.** No file of the checkout
  contains the word "isoch" other than `docs/usb.md:604` and `:783`, which list it as not done.
- No video class code exists. No file of the checkout names the video class (0x0E). The only class code the layer reads
  is the hub's (9) and HID's (3): `src/usb.cho` (hub, class 9, `:452`) and `src/hid_kbd.cho` (class 3).
- The class-specific requests (SET_CUR, GET_CUR and the rest, the probe and commit selector) are not built. The layer's
  control transfer takes a request type, request, value, index and length: `src/usb_dev.cho:41` (`usb.control(...,
  0x80, 6, 0x0200, 0, 9)`) shows the shape. A class request is that call with type 0x21 or 0xA1 (from memory, the tables
  file says "session's memory"; to be settled by the USB 2.0 specification, chapter 9, or by the UVC 1.0 document).
- The keyboard driver's shape is the pattern for the seam: `docs/keyboard.md` section 4 (pure modules that hold nothing
  but a slice the caller owns, with a place in it; no capability; refusals as numbers) and section 9 (the driver, which
  asks the layer and calls the pure modules).

**What the layer's bus budget is.** Not measured. `docs/usb.md` says nothing of bytes a microframe for isochronous work.
The camera's own arithmetic (in the bench's reading, lines 52-55): YUY2 at 640 x 480 and 30 a second needs 18,432,000
bytes a second; alternate 5 carries 19,200,000 bytes a second (3,000 bytes a microframe at 8,000 microframes a second).
Two cameras behind one high-speed hub share one bus. The layer's number for what is left is **not known**.

## 3. The parts

Each module is pure unless marked. Each keeps no state of its own: a function that keeps anything takes a slice the caller
owns and the place in it where its words begin (the keyboard's rule, `docs/keyboard.md` section 4). Effect row for every
pure module: `[]`. No import of the kernel, no capability, no heap, no trap on any bytes or numbers.

**P1. `src/uvc_desc.cho` (pure, `[]`).** The configuration's video parts, read from bytes.
- Holds: nothing; reads a slice of the configuration (copied whole by the machine part) and writes its answers to a slice
  of ints the caller owns.
- Reads: the control interface (class 0x0E, subclass 1) and its class part (its length, its header with the clock and
  the interface numbers); the streaming interface(s) (class 0x0E, subclass 2), its alternate settings, each endpoint's
  address, attributes, packet size (bits 10..0; bits 12..11 are extra transactions per microframe, from memory), interval;
  the format and frame descriptors of the streaming part (subtypes 0x04 to 0x07 of the table in `in/uvc-tables.md` 60-63).
- Uses `usb_desc.desc_at` (`src/usb_desc.cho:15`) for the walk and `usb_desc.config_head` (`:48`) for the header. It must
  not re-implement the walk.

**P2. `src/uvc_fmt.cho` (pure, `[]`).** The formats and picture sizes a camera offers, as numbers. Its rules are the host
item H8a in section 4: for each format, its index and its type (uncompressed or MJPEG); for each frame, its index, width,
height, default interval, the list of intervals (frame rates) it allows, and the largest frame size it says. Pure
arithmetic over P1's answers. The frame rate is the interval in units of 100 ns: pictures a second = 10,000,000 / interval
(the tables file, line 36; the intervals of the descriptor are in those units). P2 is a host item, not a machine part.

**P3. `src/uvc_bus.cho` (pure, `[]`).** The bus cost of one choice and the budget test.
- For one (alternate setting, packet size): bytes a microframe = packet size times the transactions per microframe
  (1 for the bench's camera, as the endpoint's descriptor says; the rule must read it, not assume 1).
- For one picture: bytes a second = picture size in bytes times pictures a second (YUY2: 2 bytes a pixel; MJPEG: the
  largest size the camera says, from its frame's maximum frame size, since a JPEG's size is not known in advance).
- The budget: the layer gives a number of bytes a microframe it may spend on the video class (the seam, section 3 below).
  A choice fits when its bytes a microframe are not more than the budget left. For two cameras: the sum fits or not.
- Answers: the bytes each choice costs, whether it fits alone, whether the two together fit.

**P4. `src/uvc_choose.cho` (pure, `[]`).** For two cameras on one bus, one format, one size, one rate and one alternate
setting each. Given P2's and P3's answers for each camera and the budget. Rule, in order: (a) a camera with no format
that fits alone is refused with its rule (no camera fits); (b) for each camera the choice is the one that delivers the
largest picture the camera allows which fits with the other camera's best-case choice at its smallest size, tried in the
order: uncompressed then MJPEG when the bus is short, MJPEG first otherwise (the rule is a choice and the owner may change
it, see decision D2); a frame rate is the highest allowed by the frame; (c) when both cannot fit at their best, the second
camera is lowered by the same rule, and if it still cannot fit, it is refused with its rule and the first camera keeps its
choice. Every tie is broken by the lower index. The function answers the two choices, or one refusal with the camera's
number. **Order of refusals:** the first camera with nothing fitting alone, then the second; then the two-camera case.

**P5. `src/uvc_probe.cho` (pure, `[]`).** The probe and commit block, as bytes (the 26-byte block, the first 26 of the 34 of
the tables file, lines 28-47: `in/uvc-tables.md`).
- Writes a block for a choice (bmHint 0 or 1 as the rule decides; format index; frame index; interval; the rest zero),
  and reads a camera's answer block (its max video frame size, max payload transfer size).
- Judges an answer against the request: refused when the answer's format or frame index differs from the request's (the
  camera changed the choice); refused when its max payload transfer size is below the payload the choice needs (P3); the
  answer's interval is taken as the frame rate actually given.
- Answers: the block to write (26 bytes), or a refusal with its number; and for a read answer, the agreed choice or a
  refusal. The 34-byte form is for UVC 1.1+ and the cameras say 1.00: `uvc_probe` refuses a version field above 1.00 only
  when the bytes say so (not a decision; the tables file does not give the rule, so the 26-byte form is used for both).

**P6. `src/uvc_frame.cho` (pure, `[]`).** The stream, taken apart and put together.
- Payload header: byte 0 is the header's length, which must be at least 2 and not more than the payload's own length
  (from memory for the minimum; the tables file says "at least 2", `in/uvc-tables.md:11`, session's memory). Byte 1 the
  bits of the table at `in/uvc-tables.md:13-22`: FID (0x01), EOF (0x02), PTS (0x04: 4 bytes follow), SCR (0x08: 6 bytes),
  RES (0x10), STI (0x20), ERR (0x40), EOH (0x80). A header whose ERR bit is set is a damaged piece.
- A picture: the payloads of one FID value, from the first with FID changed (or the first after an EOF) to the payload
  with EOF set. A picture is whole when it has EOF and every payload since the last FID flip (the rule: a flip starts a
  picture; a piece before the first flip of a stream is dropped, not joined).
- Pieces: a piece's data is its payload minus its header; pieces join in the order they came, into a slice the caller
  owns, with a fill count. A piece that would pass the slice's end is refused (the picture is too big for the room).
- **What is done with a piece that is damaged, late or out of order.** Damaged (ERR set, or a header length that runs past
  the payload): the whole picture it belongs to is dropped; the next picture starts at the next FID flip. Late: a payload
  whose PTS is set and earlier than the last picture's PTS is dropped (the PTS is a counter the caller gives in clock
  units; the rule compares only; the clock is an argument, as in `docs/keyboard.md` section 4). Out of order: a payload
  that arrives with a FID that does not match the picture in hand, and no EOF, starts a new picture and drops the old one.
  Dropped pictures are counted, not printed.
- Answers, per call: the state after the piece (in picture, whole picture, dropped picture, dropped piece) and the fill
  count of the picture in hand. A whole picture is handed to the caller as a count of bytes; it is never decoded here.

**P7. `src/uvc_cam.cho` (the machine part, effect row `[cpu, mmio of the controller]` as the keyboard driver's; it puts
nothing on the console itself).** It asks the layer below, calls P1 to P6, and keeps no state of
its own: its state is words of `k` at a place the kernel names (the rule of `docs/keyboard.md` section 4). Its functions:
configure a camera (read the configuration whole, P1, P2, P4, P5 probe, the class request SET_CUR, GET_CUR, commit,
configure the endpoint's alternate setting); and read pictures (ask the isochronous transfers, hand each piece to P6). It
is the only module that touches the layer. A machine part with no test on the board may not claim anything about the
picture it gives.

**The seam to the layer below** (stated so its people can agree or object, as `docs/keyboard.md` 4 states its own).
- Hands up, per device: its slot (a small number, kept from one poll to the next, as `docs/keyboard.md` S0 asked);
  its configuration, copied whole into a slice the caller owns, **with room for more than 1,024 bytes (the camera needs
  1,155; the design asks for a room the caller names, not a constant in the layer; the room of 2,048 is the number this
  design proposes, to be agreed)**; its speed.
- Asked of it: (S-a) configure with an alternate setting of an interface (set the configuration, then set the interface's
  alternate setting, which the layer must send as a standard request, not a class one; from memory: SET_INTERFACE, USB 2.0
  chapter 9, to be settled there); (S-b) an isochronous endpoint open, with its packet size, its interval as the layer
  computes it (the layer owns the interval, as `interval_of` does for interrupt endpoints today, `src/xhci_ctx.cho:126`);
  (S-c) a class control request: type, request, value, index, and up to 26 bytes out or in, answered with the count and
  the bytes (the probe and commit need data in, which `usb.control` gives only for a read: `src/usb_dev.cho:41`, length
  taken from the caller); (S-d) isochronous transfers: ask a transfer of n microframes of a given packet size on the
  endpoint, and receive back, per packet, its bytes and its status (the layer's events, read for the frame, which the
  xHCI spec says carry the frame id and a residual; from memory, to be settled).
- Handed up to the bus budget (the seam for P3): the bytes a microframe the layer can give to the video class. The layer
  does not know this number; it is **not known** until it is measured on a board (machine item M1).
- Refusals the layer must give, each as a number: no such device; configuration over the room; no such endpoint open; a
  transfer that did not finish in its time (usb.md D4: "every wait has an end"); the device was taken away (usb.md D5).

## 4. The work

Every item is one line of a list that begins with its mark. Host items are provable from bytes on any machine. Their rules are
the lines marked **host** below, each stated so two people would write the same function. Order: H1 before H2, and so on;
M items need a board or QEMU. Decisions are the owner's, each with a recommendation and a default.

The list of work, in order: M1 (the board's first reading), then the host items H1 to H9 with H8a inserted after H8 (H8a is P2: it takes P1's answer, which is H8's output, and
H6 takes its candidates, so H8a precedes H6 in the order of work; H6 is listed after H9 as before), then M2 to M5, then D1 to D4. H1 and H2 are the stream's two functions (H2 is the state machine; the first-flip and drop
rules are its rules a to f).

- **machine** M1, first and the one reading that replaces "not known": on the board (the Pi 4 the owner names, with the two
  cameras behind its hub), run the existing `usb` command, which today refuses the cameras at `usb_dev.cho:627`, so first
  read the configuration with a build that prints the bytes (no layer change). Shown by: the bytes the board reads equal
  `in/camera.descriptors.hex` (1,173 bytes, the same as the bench's), or they say otherwise and this document is changed.
  The bus budget is not in that reading; it is measured by M4's first picture. Until then H5 answers only for the budget
  it is given.
- **machine** M2, the configuration read whole past 1,024 bytes: the layer's configuration buffers and `usb_dev.cho:45`,
  `:549`, `:624` raised to the room the design asks (section 3's seam), shown in QEMU by a device whose configuration is
  over 1,024 bytes (QEMU's `usb-serial` is 9-byte-cut; a test device with a long configuration is not in QEMU 8.2.2 (read:
  `docs/usb.md:63-71`); so shown on the board, with the cameras, and the existing QEMU runs must still pass).
- **machine** M3, the isochronous endpoint open and its interval, in the layer (S-b): shown in QEMU only as far as the
  controller accepts the context (QEMU's `qemu-xhci` accepts an isochronous endpoint context, from memory; to be settled by
  the run), and on the board with the cameras (the line that shows it: the endpoint's state in the device context reads
  "running" after the configure, not "disabled").
- **machine** M4, the isochronous transfers (S-d): a ring of TRBs per isochronous endpoint with frame ids, events read per
  frame. Shown on the board only: the cameras send pictures, and the first whole picture of the expected size (P6's
  count, from the descriptor's frame size) reaches the kernel's buffer. QEMU has no isochronous device (`docs/usb.md`
  "usb-serial is not CDC-ACM"; the same reasoning covers `usb-video`, which is not in QEMU 8.2.2 as far as the checkout
  says; not measured here).
- **machine** M5, the class requests (S-c): the probe and commit, with the camera's answer read on the board. Shown by the
  camera's answer block being read and P5 accepting it, and by the camera sending a picture after the commit. Nothing on
  QEMU.
- **decision** D1, which camera is which: the two cameras are one model, so their order on the bus, and which is "left",
  is a question for the owner (the robot's use). Recommendation: the one on the lower port number is camera 0. Default: as
  recommended, until the owner says. Host work does not wait: P4 takes the cameras by index.
- **decision** D2, the choice rule of P4 under a short bus (MJPEG first, or uncompressed first). Recommendation: MJPEG first
  whenever it fits (it is what the bench's cameras were seen to send, and it costs the bus less); uncompressed only when
  MJPEG is not offered. Default: as recommended. Host work does not wait: P4 takes the order as an argument, and the test
  is written for both.
- **decision** D3, whether a dropped picture is an error the robot's programs see, or a skipped one. Recommendation: a
  skipped one, counted (P6 says so); the programs see the count. Default: as recommended. Host work does not wait: P6
  answers the count and the kind of drop, not a word.
- **decision** D4, the room for a configuration (section 3's seam, 2,048 bytes proposed). Recommendation: 2,048, the first
  power of two over 1,155 with the layer's own style of buffers. Default: as recommended. Host work does not wait: P1
  takes the room as an argument.

**Host items.** Each has its rules; two people must write the same function from them. Inputs and every refusal, in order.

- **host** H1, the payload header (P6): given a payload's bytes and its count, answers the header's length, its flags and
  the offset of the data. Rules, in order: refuse when the count is over the slice's length (-1); refuse when the count is
  under 2 (-2); byte 0 is the header length: refuse when it is under 2 (-3) or over the count (-4); byte 1 is the flags, the
  table at `in/uvc-tables.md:13-22`; answer the header length and the flags (two numbers, held in an out slice of two). The
  offset of the data is the header length. Refusals are numbers, nothing trapped.
- **host** H2, the picture state machine (P6), one piece at a time. Its answer kinds: whole picture, dropped picture, dropped piece, late piece, damaged piece (a piece refused by H1, or with ERR set; kept apart from other drops so a count of damaged pieces exists), fill (joined, not yet whole), too big. The state is 16 words at a place the caller names, of which six are used: word 0 in picture, 1 FID, 2 fill count, 3 last PTS, 4 dropped pictures, 5 dropped pieces; words 6 to 15 are reserved and zero: given the state (in picture or not, the FID of the
  picture in hand, the fill count, the last PTS), the piece's header (H1's answer), and its data count. Rules, in order:
  (a) a header refused by H1 drops the picture in hand and answers "damaged piece" (no state change beyond the drop);
  (b) ERR set: drop the picture in hand, answer "damaged piece" (the next flip starts the next picture); (c) no picture in
  hand and no FID flip yet: answer "dropped piece" (a piece before the first flip is not joined); (d) FID differs from the
  picture's FID: a flip, so the picture in hand, if not whole, is dropped and a new one begins with this piece; (e) PTS set
  and earlier than the last PTS: drop the piece (answer "late"); (f) otherwise join the data (the answer says the fill count
  after it); if EOF is set, the picture is whole (answer "whole picture" and its count). A join that would pass the slice's
  end drops the picture ("too big", its own number).
- **host** H3, the stream's payload count per frame (P3's arithmetic): given the bytes a microframe the choice takes, the
  frame rate in pictures a second, and the picture size in bytes, answers the bytes a second needed (the product, refused
  when the product would overflow 2^40) and the bytes a microframe (ceil of the second's bytes over 8,000). Refusals:
  a zero or negative rate or size; a rate over 8,000 (not more than one picture a microframe); a size over the largest
  the camera says (its own refusal).
- **host** H4, the interval of an isochronous endpoint for the controller (P3's seam with the layer, S-b): given the speed
  (1 to 4), the descriptor's bInterval (1 to 16 for speeds 3 and 4; from memory: an isochronous high-speed endpoint's
  bInterval is 1 to 16, and the controller's interval is bInterval minus 1; to be settled by the xHCI specification section
  6.2.3.6, the table of the controller's interval fields). Rules: refuse a speed outside 1..4 (-1) and an interval
  outside the endpoint's range (-2); answer bInterval minus 1 for speeds 3 and 4. For speeds 1 and 2 the interval is in
  frames of 1 ms: answer the power of two of 8 times the interval, held to 3..10 as `interval_of` does
  (`src/xhci_ctx.cho:126-140`, which this must agree with on the interrupt case: H4 says so in its own test vector).
  One formula serves both kinds for speeds 1 and 2: the interrupt rule and the isochronous rule are the same power of two of 8 times the interval, held to 3..10. The test vector for the interrupt case is taken from `interval_of`'s own rule as read; if `interval_of` differs, H4 changes and `interval_of` does not (Specify's question 3 is answered so).
- **host** H5, the bus budget test (P3): given the budget (bytes a microframe the video class may spend, a number the layer
  gives), and the cost of each choice in bytes a microframe, answers whether one fits and whether two fit. Rules: refuse a
  negative budget (-1); a choice of cost 0 or below is refused (-2); fits alone when cost is not more than the budget;
  fits with the other when the sum is not more than the budget. The answer for "both" is refused when either is refused.
- **host** H6, the camera's choice (P4): given two cameras' lists of candidate choices (each candidate: format type, size in
  pixels, frame rate, cost in bytes a microframe, the order number from D2), the budget, and the order flag from D2. Rules,
  in order: (a) a camera with no candidate fitting alone (H5) is refused with its index (the first such, camera 0 before
  camera 1); (b) for each camera, the candidate chosen is the one of largest picture (pixels times rate are not compared:
  largest pixels, then the highest rate, then the order rule of D2, then the lower candidate index); (c) if the two choices
  together fit (H5), answer both; (d) otherwise lower camera 1 to its next candidate that fits with camera 0's choice, one
  step at a time, until it fits or none is left; if none is left, refuse camera 1 with its index alone. The answer: the two
  candidate indices, or one refusal with its camera index. Camera 0's choice is not returned with the refusal (Specify's
  question 4, confirmed). The order flag is 1 (MJPEG first) or 0 (uncompressed first); any other value is refused (-4)
  before rule (a) (question 5, confirmed). Every choice of a candidate is
  its index in the list; the list is the caller's and is not sorted here.
- **host** H7, the probe block (P5): given a choice (format index, frame index, interval, payload size), writes the 26-byte
  block: bmHint 0 (zero), bFormatIndex, bFrameIndex, dwFrameInterval little-endian, the rest zero. Refuses a format index
  or frame index of 0 (format and frame indices are from 1 in the descriptors; from memory, to be settled by the UVC 1.0
  document; the tables file gives the field, not the base) and writes nothing. Second function: reads a camera's answer
  block (26 bytes; a shorter one is refused, -2): its format index, frame index, interval, max video frame size, max payload
  transfer size; compares them with the request (H7's second rule): refuse when the format index, frame index or interval
  differ from the request's (-3, -4, -5; the camera changed the choice); refuse when its max payload transfer size is under
  the payload the choice needs (-6). Answers the agreed choice or the refusal's number.
- **host** H8, the configuration's video parts (P1): given the configuration's bytes and count, and the room: answers the
  video control interface's number, the streaming interface's number, the list of its alternate settings (alternate 0 is an entry, with zeros for address, attributes, packet size and interval, not counted for the kind check: question 6, confirmed; alternate
  setting, endpoint address, attributes, packet size, interval), and the list of formats and frames (from P2). Walks with
  `usb_desc.desc_at` (H1 of `docs/keyboard.md`). Refusals, in order: `usb_desc.config_head` refuses (its number passed on);
  a broken descriptor (a length under 2) met before the streaming interface is found (-7); no video control interface
  (-8); no streaming interface (-9); a streaming alternate setting with an endpoint whose attributes low bits are not 1
  (isochronous) or 2 (bulk) or 3 (interrupt) is refused for that setting only (the setting is not counted; the rest are
  kept). A configuration that is cut before the streaming interface ends is refused (-10), not parsed further. The
  interface number and the alternate setting are read from each interface descriptor's bytes 2 and 3 (usb.org chapter 9
  layout, from memory; the walk must read them there).
- **host** H8a, the formats and picture sizes (P2), a pure function over H8's answer. Layout of the out slice of ints (question 7, confirmed): format count; then per format, in index order: index, type, frame count; then per frame, in index order: index, width, height, default interval, largest frame size, interval count. The walk over the streaming part's
  format and frame descriptors; the subtypes are `in/uvc-tables.md:62-63`: FORMAT_UNCOMPRESSED 0x04, FRAME_UNCOMPRESSED
  0x05, FORMAT_MJPEG 0x06, FRAME_MJPEG 0x07). Inputs: the streaming part's bytes as H8 read them, and the room for the
  answers. Each format descriptor is a format; each frame descriptor belongs to the last format before it. Refusals, in
  order: a format or frame descriptor whose length is under 3 or runs past the part (-1); a frame before any format
  (-2); a format whose type is neither uncompressed nor MJPEG is skipped and not counted (not a refusal); more formats or
  frames than the room holds (-3). Answers, per format: its index (from 1, in descriptor order), its type (1 uncompressed,
  2 MJPEG); per frame: its index (from 1 within its format), width and height (16-bit, little-endian), default interval
  (32-bit, little-endian), the list of its allowed intervals in descriptor order, and the largest frame size (32-bit,
  little-endian). The frame's byte offsets (width at 5, height at 7, default interval at 21, the interval count at 25, the
  list from 26 for the discrete form; the continuous form with a range is refused, -4, as this design does not use it)
  are from memory (the USB Video Class frame layout); to be settled by the UVC 1.0 document, and H8a's test vectors are
  checked against `in/camera.descriptors.hex` by the second implementation. Rate: pictures a second = 10,000,000 divided
  by an interval; an interval of 0 or negative is refused (-5) and the rate is not computed. The camera's frame list is
  not sorted here.
- **host** H9, the isochronous endpoint search (`usb_cfg`'s missing piece, a pure function over bytes): given the bytes, the
  count, the interface number and the alternate setting, answers the offset of the endpoint descriptor of kind 1 that
  comes in in that interface and alternate setting, or -1. Rules as `usb_cfg.find` (`src/usb_cfg.cho:17-35`): a
  descriptor whose length is under 2 or runs past the count ends the walk. Kept separate from `usb_cfg.find` so the
  keyboard's and the serial line's answers do not change (a second function, not a flag).

Test vectors for the host items come from the bytes of `in/camera.descriptors.hex` (read by a second implementation in
Python, written from this section alone, as `tests/wifi/oracle.py` does for the keyboard), from the UVC tables in
`in/uvc-tables.md`, and from hand-made piece sequences (a flip, an EOF, a damaged header, a late PTS, a cut picture). A vector
is never taken from the function's own output.

## 5. What this design does not do, and what would show it wrong

- It does not decode a picture, and does not say what the robot does with one.
- It does not measure the bus. Its budget is a number the layer gives later; until M1 is run, P4's answer for two cameras
  is a rule, not a fact about the robot.
- It does not know the cameras will send what their descriptors say (in the bench's reading: "not read"). M4 is where that
  is shown, on the board only. If the camera sends fewer bytes a second, the budget is looser; if more, the design's
  picture sizes are wrong and H3's refusal would catch it only when the stream is read.
- It rests on two facts from the table file that are the session's memory, not the document's: the payload header's minimum
  length and the PTS/SCR sizes (`in/uvc-tables.md:11`, `:24`). H1 and H2 are tested against them; if the UVC 1.0 document
  says otherwise, H1 changes. Settling: the document, or a capture from M4.
- The isochronous interval (H4) is from memory for the high-speed case. Settling: the xHCI specification's interval table,
  checked against `interval_of` for the interrupt case, which must not change.
- It assumes the layer's control transfers can carry a data stage in (S-c). Today `usb_dev.cho:41` shows a data stage in
  for descriptors only; if the layer cannot, S-c is a machine change to the layer, marked M5.
- What would show it wrong on the board: the cameras refuse the commit (M5), the picture count H6 chose does not fit the
  bus (M4 shows dropped pictures), or the configuration over 1,024 bytes is not read whole even with the room raised (M2).
  Any of these is a change to this document before a line of code.
