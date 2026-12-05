# A USB camera: the design (design.1)

Status: design only. Nothing here is built. Nothing was run on QEMU or on a board. Every fact is read from the
checkout (file:line) or marked "from memory" with the step that would settle it. "Not measured" means nothing was
measured. "Not known" means the brief says so.

## 1. The brief, as I understand it

**The sentence.** "cancho-os gives the robot pictures from its two USB cameras."

**In.** New pure modules, named for the class (USB Video Class, UVC), not for a camera or a board:
- reading a configuration descriptor for its video parts: the control and streaming interfaces, the formats and
  picture sizes offered, the alternate settings of the streaming interface and what each costs the bus;
- choosing, for two cameras on one bus, a format, a size, a rate and an alternate setting for each, under a budget
  the layer below states, with a rule for when both do not fit;
- the bytes of the negotiation a camera expects before it sends (what is written, what the answer means, when it
  is a refusal);
- taking the stream apart: the header in front of each piece, putting pieces into one picture, knowing a picture
  is whole, and what is done with a piece that is damaged, late or out of order;
- the seam: what the machine part hands these functions and does with their answers.

(brief.md:21-31)

**Out.** Any change to `src/xhci*.cho`, `src/usb*.cho`, `src/kernel.cho`. Decoding a compressed picture (MJPEG)
into pixels. Any use of the pictures. A board. An isochronous endpoint, if the checkout has none, is a seam marked
machine. (brief.md:33-35)

**Facts the brief fixes.**
- The cameras' descriptors are NOT KNOWN. On another machine, weeks ago, cameras of this bench answered as webcams
  at 640x480 in MJPEG. Whether these are the same two is not known. Nothing may rest on a camera number that is not
  read from its descriptor at run time. (brief.md:12-16)
- The cameras are taken to be UVC; anything else is refused by name. (brief.md:18-19)

**Done, in this round.** The design document: the parts, and the work as a list where every item is host, machine
or decision, host items precise enough to build and test without a camera. Listed first among the machine items:
the one reading that would replace "not known": what to run on the board and which lines of its answer the design
then depends on. (brief.md:37-40)

**Owner's decisions this design leans on** (from docs/usb.md "Decisions", accepted 2026-12-02): D2 (a class's
test device is FTDI in QEMU; the robot's adapters are CDC-ACM), D3 (hubs out of the earlier tasks), D4 (waiting is
polled, every wait has a stated end), D5 (a gone line is refused), D6 (controller memory is a bounded region,
not `dma`), D7 (a program is lent a line, not a device), D8 (writing to the arm stays refused). (docs/usb.md:87-127)

## 2. What exists and what is missing

**Exists, and read.**

- The descriptor walker's one step: `desc_at` reads one descriptor's length and type and answers the offset of
  the next; refuses with -1..-7 (src/usb_desc.cho:11-41). `config_head` judges a configuration header (total
  length, configuration value, interface count) (src/usb_desc.cho:43-79). Both are pure. Neither reads an
  interface, an alternate setting, or a class-specific descriptor by type; the walk is the caller's.
- `usb_cfg.find` finds the first endpoint of a kind (2 bulk, 3 interrupt) in a direction, and returns -1 otherwise.
  It takes no kind 1 (isochronous) and no kind 5 (the 0x05 type is an endpoint descriptor; kind 1 is not
  accepted by any function there) (src/usb_cfg.cho:14-36). `address`, `attributes`, `packet` (11 bits), `interval`
  read an endpoint at an offset (src/usb_cfg.cho:47-62).
- `xhci_ctx.kind_of` names the controller's endpoint types, and its comment says 1 and 5 are isochronous
  (src/xhci_ctx.cho:120-124). That names the number; no code opens an isochronous endpoint.
- `xhci_ctx.interval_of` returns 0 for any endpoint whose attributes are not interrupt (src/xhci_ctx.cho:129-131).
  So a isochronous interval is not computed anywhere.
- The layer's class-driver calls (src/usb_dev.cho:287-335): `configuration` copies a whole configuration into an
  output slice with a room (287-300); `open` sets a configuration value and opens one endpoint in, and a bulk
  endpoint out when asked (304-317); `request` is a control request with up to a stated number of bytes out
  (320-333); `receive` (336), `send` (352), `slot_at` (369), `what` (380), `exchange` (432). These are the seam the
  camera driver would stand on.
- The room for a configuration is 1024 bytes (usb_dev.cho:290, 287 signature). A configuration longer than that
  is refused with "no room" (docs/usb.md:853).
- Hubs are walked, up to five deep (src/usb.cho:12-13); the hub's ports are reset and named (src/usb.cho:452-526).
- The controller's ring and TRB builders (`xhci_trb.cho`: `normal`, `setup`, `data`, `status`, `configure_endpoint`,
  `evaluate_context`, ...; src/xhci_trb.cho:129-192) and the ring state (src/xhci_ring.cho:16-71) are pure.

**Missing, and this is the work.**

- **Isochronous endpoints.** No code opens, configures, schedules or receives on one. `open` takes bulk or
  interrupt only (usb_dev.cho:304, usb_cfg.cho:14). Isochronous transfers differ: they have no handshake and no
  retry, they are scheduled in a frame (xHCI: "Isoch TRB", the frame id, the interval in 125 us microframes), and a
  packet may be empty. The layer hands up no isochronous transfer. (from memory for the transfer semantics; the
  xHCI specification is not in the checkout and is not read here. Step: read the xHCI section on isochronous
  transfers and the Isoch TRB before the seam is agreed.)
- **Alternate settings.** `open` sets one configuration value and one endpoint; nothing selects an interface's
  alternate setting (SET_INTERFACE, a standard request). `request` could send it as a control request with
  `what` and `value`, if the layer's `request` takes the right fields (usb_dev.cho:320). Not checked against the
  controller's "Configure Endpoint" path for an alternate setting (from memory: a new alternate needs the endpoint
  context rebuilt; the layer does not do it).
- **Bandwidth.** Nothing in the layer computes or reports bus budget. The budget must come from the layer (a total
  per microframe, or a per-port figure). Not known what the layer will state; this is the seam, below.
- **Class-specific descriptors.** A UVC device's control and streaming interfaces carry class-specific descriptors
  (type 0x24, with subtypes for the header, formats, frames, and the streaming header). Nothing reads them: `desc_at`
  reads any descriptor's length and type, so the walk can reach them, but nothing parses the video subtypes.
- **The UVC negotiation** (VS_PROBE_CONTROL, VS_COMMIT_CONTROL, GET_CUR/GET_MIN/GET_MAX, the probe block of a fixed
  size). Nothing here. (from memory: UVC 1.1 probe blocks are 26 bytes; 1.5 is 34 bytes. Step: read UVC 1.1 and 1.5
  section 4 and the probe-block layout before a host item is written against it.)
- **The stream's payload headers** (the header in front of each packet: length, flags for frame id, end of frame,
  error, PTS, SCR). Nothing here. (from memory: a header of at least 2 bytes, the first is the length.)
- **Picture assembly**, whole/damaged/late/out-of-order rules. Nothing here.
- **Whether either camera is UVC at all.** Not known. The checkout cannot say; only the board can (see the machine
  item M1).

## 3. The parts

Names are by what a thing is. No file is named for a camera or a board. None reads `k[1]` (the board).

| part | file (proposed) | what it is | state | effect row |
|---|---|---|---|---|
| UVC descriptor reader | `src/uvc_desc.cho` | the video parts of a configuration: control and streaming interfaces, formats, frames (sizes and rates), alternate settings and what each costs; the class-specific walk | none; words of a slice it is handed | `[]` |
| UVC choice | `src/uvc_pick.cho` | for two cameras, one format, size, rate and alternate each, under a budget; the refusal when both do not fit | none; a slice of its answers | `[]` |
| UVC negotiation bytes | `src/uvc_probe.cho` | the probe and commit blocks: what is written, what an answer means, when it refuses | none; a slice of 34 bytes | `[]` |
| UVC stream | `src/uvc_frame.cho` | the payload header; joining pieces into a picture; whole, damaged, late, out of order | words of a slice it is handed (a picture buffer and its index) | `[]` |
| isochronous transfer (layer) | in the layer below (`src/usb_dev.cho` or a new function beside it) | open an isochronous endpoint, schedule its transfers in frames, hand up each packet's bytes and status | the layer's | the layer's |
| camera driver | `src/uvc_cam.cho` (later) | asks the layer, calls the four pure modules, puts nothing on the console | `xh`, `k`, buffers | the layer's functions it needs, never `con` |

Pure modules have row `[]`: no capability, no import of the kernel, no heap, no trap on any bytes (as the keyboard
design's rule, docs/keyboard.md:133-136). Every number from outside is judged before arithmetic is done on it.
Refusals are numbers that say why.

**State.** Every function that keeps anything takes a slice and the place in it where its words begin, and judges
that the words it needs are inside the slice before it touches one (as docs/keyboard.md:126-131). The kernel gives
it a run of `k`; a test gives it a small slice. Nothing goes in `sshd.word`'s list.

**Clock.** Milliseconds since the start, an argument (as docs/keyboard.md:138). Frame time for isochronous is a
count the layer gives, not a clock the pure modules read.

**The seam to the layer below.** The layer must hand up and be asked for the following. Stated so its people can
agree or object.

| # | asked of the layer below | answers |
|---|---|---|
| U1 | the configuration of a device, whole (already built: `configuration`, usb_dev.cho:287; 1024-byte room) | the count; or refused as now |
| U2 | a control request with data in as well as out (for GET_CUR, GET_MIN, GET_MAX, and the probe block's answer: data IN, up to 34 bytes) | done; stalled; no answer in time; gone |
| U3 | select an alternate setting of an interface (SET_INTERFACE) on an open device | done; refused; stalled; gone |
| U4 | **the budget**: the bus's total periodic bandwidth in bytes per microframe the device can use, and the speed of the device; the layer says what is left after the devices it has opened | a number; refused if unknown |
| U5 | open an isochronous IN endpoint at an alternate setting: its address, its packet size (and the number of transactions per microframe, from the endpoint's bits 12:11, from memory), and its interval | done; refused with its rule (no room, not isochronous, no bandwidth) |
| U6 | receive isochronous: the packets of the last frames copied into a slice, each packet's length and status | a count of packets copied; 0 nothing yet; refused |
| U7 | gone: any of the above after the port said so (usb.md D5) | |

U2 has the same shape as `request` with a data stage going in. U3 is `request` with a standard value; if the layer's
`request` can carry it, U3 is a call, not a new function. U4 and U5 are the new ones; U5 carries the endpoint's
packet bits and the interval as numbers, so the pure module computes the interval (host item H6) and the layer does
not.

Every answer is a number. Nothing waits longer than a stated count (usb.md D4). Bytes are copied into a slice the
caller owns, never lent in place (the rings are device memory; usb.md D6).

**Memory.** The layer finds memory for the isochronous rings and buffers; the design asks for a size per camera
stated by the pure module (H9), so the layer's region count is computed, not guessed. Not known whether the region
(usb.md D6) fits two cameras' frame buffers on `virt` (64 KB dma is shared; the new region is the layer's).

## 4. The work

Every item begins with exactly one mark: **host**, **machine** or **decision**. Host items are pure functions and
are proved by a test on any machine from numbers and bytes. Vectors come from a second implementation or a
specification, never from the module's own output (CLAUDE.md:32). Sources named: the UVC 1.1 and 1.5 class
specifications and the USB 2.0 and xHCI 1.2 specifications, none in the checkout, so every vector from them is
**from memory** until its step (M0, below) reads the spec and writes the vector.

### Machine first

**machine M0. Read the specifications.** Not a run. The UVC specification's sections on the descriptors, the
probe and commit controls, and the payload header; the USB 2.0 section on isochronous endpoints; the xHCI section on
isochronous transfer descriptors and frame ids. Output: the vectors for the host items below, written from the spec
and recorded in the test file with their section numbers. Shown by: the host tests of H1 to H9 passing against
those vectors. (This replaces "from memory" with "read" for every fact in section 2.)

**machine M1. The reading that replaces "not known".** On the board, the owner's yes is needed. Run on the Pi 4
(the board that is seen; docs/usb.md "A device named, as built"): `usb` (names the devices, through hubs), then, for
each camera's place, `usb read <place>` and a new `usb cfg <place>` that prints the whole configuration as bytes
(this is a new command in a later step, not in this design; it reads, moves nothing). Lines the design depends on:
- the device's class at the device and its interfaces: class 0x0E (video) at the interface, subclasses 1 (control)
  and 2 (streaming). If the cameras are not 0x0E, the design's "UVC only" rule refuses them by name, and the work
  stops there (decision D-cam-1 below).
- the streaming interface's alternate settings: which have an endpoint, and its packet size and type (isochronous
  is type 1 in bmAttributes bits 1:0). Whether any camera offers only bulk: then the isochronous seam is not needed
  for it, and U5 narrows.
- the format descriptors (type 0x24, subtypes 4 MJPEG or 6 uncompressed, from memory) and frame descriptors (subtype
  7 or 5): the sizes and rates a camera offers.
- the total length of the configuration (under 1024 bytes or refused as no room).
The design depends on: the class code, the subclasses, the isochronous endpoint's packet size per alternate, and
the total length. Everything else follows from the host items.

**machine M2. Isochronous on QEMU's `virt`.** Only if the checkout gains a device QEMU can run as UVC. QEMU 8.2.2 has
`usb-kbd`, `usb-serial` (FTDI, not CDC; docs/usb.md:63-71), `usb-storage` and `usb-hub`; none is a video device (from
memory: QEMU's `usb-video` exists in newer releases; not read here). So QEMU can show nothing of a camera until a UVC
device model exists, and that is outside this repository (decision D-cam-2). Stated, not planned.

**machine M3. The seam, once built, on the board.** The layer's isochronous path (U4 to U6) run on the Pi 4 with one
camera, the kernel run from memory, the card untouched (the procedure of docs/usb.md "#97, as built"). Shown by: the
packet count and status per frame printed by `usb iso <place>` over 10 s; a non-zero count of packets with data.
Not known whether the Pi 4's VL805 gives isochronous at all (from memory: the xHCI controller does; the hub's
translator does for full speed; not read).

### Host items (pure; each proven by a test on any machine)

Rules are for two people to write the same function. "Refusal" answers are negative numbers; the order is as listed.

**H1. `uvc_desc`: the class of an interface.** Inputs: a configuration's bytes and its length `n` (as `config_head`
gives), an interface index. Answer, for the interface descriptor (type 4) with that index and alternate 0: its class,
subclass and protocol, found by walking with `desc_at` (usb_desc.cho:15). Refusals, in order: slice `m` shorter than 3
-> -6; `n` not within the bytes -> -1; the walk refuses -> the walk's own number, passed on; no such interface -> -2.
Answer when found: class*65536 + subclass*256 + protocol, as one int. Vectors: a configuration of a QEMU `usb-kbd`
(34 bytes, docs/keyboard.md:97), whose interface is class 3; a two-interface composite with the video class in the
second; a cut configuration.

**H2. `uvc_desc`: the streaming interface's alternate settings.** Inputs: the bytes, `n`, the interface number of a
video streaming interface (class 0x0E, subclass 2). For each alternate setting (interface descriptors with the same
number and alternate 0..255), the endpoint descriptor that follows it (type 5), its address, attributes (type
bits 1:0), packet size (11 bits; the transactions per microframe are bits 12:11, from memory), and whether it comes in.
Answer: the count of alternate settings found, and their list in a slice (at most 16 alternates; more -> refused
with -3). Refusals in order: the slice too short for 16 alternates x 4 values -> -7; `n` not in bytes -> -1; the walk
refuses -> passed on. Rule: an alternate with no endpoint is listed with type 0 (it costs nothing). Vectors: from the
UVC spec's example configuration, and a second implementation (Python, from this item's rules only) on
configurations made here, including a cut one.

**H3. `uvc_desc`: the formats and frames.** Inputs: the bytes, `n`, the video control interface number. Walks the
class-specific descriptors (type 0x24) that follow the streaming interface's header, and answers each format
(subtype 4, MJPEG, or 6, uncompressed) with the frames under it (subtype 7 or 5): width, height, the default frame
interval in 100 ns units, and the list of the frame intervals offered (or the min/max/step). Refusals in order: slice
too short -> -7; `n` not in bytes -> -1; a frame before any format -> -8; more formats than 8 or frames than 32 under
one -> -3. A descriptor of another subtype is skipped, not refused. Format identity is the subtype and the index.
Vectors: the UVC spec's sample; a second implementation.

**H4. `uvc_pick`: one camera's choice.** Inputs: the formats and frames listed by H3 for one camera, the alternates
listed by H2, and the requested format (MJPEG first if the camera has it, else uncompressed; a rule, not a request:
the caller says which of the two it prefers, default MJPEG). Answer: the chosen (format index, frame index, frame
interval in 100 ns units, alternate number), in that order of preference: format as requested, then the frame of the
largest width*height not larger than the caller's bound (the bound is an input; no default number is in this
design), then the smallest frame interval not below the caller's minimum rate, then the alternate with the least
bytes per microframe that is at least the frame's size per interval. Refusal when none: -1 no format; -2 no frame
within the bound; -3 no alternate carries the frame (the frame's size is larger than the widest alternate's packet).
The frame size per microframe is computed from width, height and the bits-per-pixel the format states (from memory
for MJPEG: a variable size; the rule is then the bound given as bytes per frame by the caller, not computed. Stated so
the builder does not invent a formula).

**H5. `uvc_pick`: two cameras on one bus.** Inputs: the two cameras' H4 answers, the bus budget (U4) in bytes per
microframe, and each camera's speed. Answer: the two alternates, or a refusal. Rule, in order: if either H4 answer is
a refusal, the refusal passes on; if the sum of the two alternates' bytes per microframe is at most the budget, both
are kept; otherwise the camera listed second is stepped down (to its next smaller alternate that carries a frame; a
frame of smaller interval is not chosen by this item) and the sum tested again; if no step fits, -4 (both do not fit,
and the rule says which to drop: the second). Vectors: two cameras and a budget at the exact sum (fits), one over
(steps), and both at the minimum (refused).

**H6. `uvc_iso`: the endpoint's interval.** Inputs: the device speed (1 full, 2 low, 3 high, 4 super, as xHCI numbers
them), the endpoint's bInterval. Answer: the value the controller's context takes for an isochronous endpoint, from
the xHCI rule: high and super speed, the power of two of 125 us as (bInterval - 1) (usb_cfg / xhci_ctx pattern;
xhci_ctx.cho:133-140 does this for interrupt, and the isochronous rule is the same for high speed; from memory for the
isochronous detail, to be checked against the spec in M0); full speed, bInterval (1..16) is in frames of 1 ms,
turned to the power of two of 125 us. Refusals: speed outside 1..4 -> -1; bInterval 0 for high speed -> -2. Vectors:
the spec's table, with a second implementation.

**H7. `uvc_probe`: the probe and commit block.** Inputs: a slice of the block's bytes (34 bytes, the UVC 1.5 size;
the 1.1 size is 26 and is accepted by the same item, from memory), a format index, a frame index, a frame interval.
Answer: the block's bytes written into the slice (bmHint, the format and frame index, the frame interval, the
rest 0 unless given), and, for a reply, the decoded fields. Refusals in order: slice too short for the size given ->
-7; format index 0 or frame index 0 -> -2 (1-based in the spec, from memory); interval 0 -> -3. Reading a reply: a
reply whose format or frame index differs from the one asked -> -4 (the camera chose otherwise: the caller decides
whether to accept it; the item does not). A reply with its length different from the size asked -> -5. Vectors: the
spec's layout table; a second implementation.

**H8. `uvc_frame`: the payload header.** Input: a packet's bytes and its length `n`. Answer: the header's length (its
byte 0), its flags (byte 1: frame id bit 0, end of frame bit 1, error bit 6, from memory; to be checked in M0), and the
offset of the payload. Refusals in order: `n` not within the bytes -> -1; n = 0 -> -2 (an empty packet is a refusal
for this item, not an error the picture takes: the caller decides); byte 0 below 2 or above `n` -> -3; error bit set
-> -4 (the packet is damaged; the item says so and does not decide what to do). Vectors: packets made by hand from the
spec, and from a second implementation's rules.

**H9. `uvc_frame`: joining the pieces.** Inputs: a picture buffer (a slice, with the place where its words begin), its
size, a sequence of packets (each: the H8 answer and the payload). Rule: a packet with a different frame id from the
one being built starts a new picture, and the picture in progress is then judged: whole if it ended with an
end-of-frame packet and no packet of it was damaged; damaged if any packet was refused by H8 or the picture overflowed
the buffer (-5); not whole otherwise (a picture with no end-of-frame, dropped by the next frame id: counted as late).
A packet that arrives after its picture was judged whole or damaged is out of order: counted and dropped (no
picture is changed). Answers: the count of whole pictures, damaged pictures, late pictures, dropped packets, held in a
counter slice the caller owns. Refusals: buffer too small to hold one payload -> -6. The buffer is never more than its
size: a write is judged before it is made. Vectors: a hand-made sequence of packets with each case (whole, damaged,
late, out of order, overflow), and expected counts from the rules, checked by a second implementation.

**H10. `uvc_frame`: the one-way use of the counters.** Not a separate function: the counters of H9 are read by the
caller. (Listed so the builder does not make a function for it.)

**H11. `uvc_desc` and `uvc_pick` on real bytes.** A test that takes the bytes of M1's answer (when recorded in
`tests/uvc/`) and runs H1 to H5 over them. Not built until M1 has been run; shaped now so the test file has a place.
This item is host once its bytes exist.

### Decisions (the owner's)

**decision D-cam-1. What a camera that is not UVC does.** Recommendation: refuse by name, `uvc-unsupported-class`, as
the brief decides, with no further work on it. Default: refuse. The design works for UVC only and does not wait for
the answer: H1 returns the class and the caller refuses what is not 0x0E/subclass 2.

**decision D-cam-2. Whether a UVC test device enters QEMU.** Recommendation: no, until a device model exists outside
this repository; the test of isochronous is the board (M3). The owner would have to add a UVC device to QEMU, which is
a QEMU patch (as docs/usb.md D2c). Default: not in CI; the pure host items are the CI proof. The host items do not
wait for the answer.

**decision D-cam-3. The bus budget's source (U4).** Recommendation: the layer computes it from the speed and the
periodic bandwidth of what is open (the xHCI rule), and states a number, not a policy. Default: the layer states a
single number, the periodic bytes per microframe for a full-speed bus (from memory: 1,023 bytes per frame, 90% usable
for periodic, to be read in USB 2.0 section 5.11 in M0). H5 takes the number as an input and does not know its
source, so the host work does not wait.

**decision D-cam-4. The picture's bound.** The brief does not give a size. Recommendation: the caller passes the
largest picture it wants and the largest bytes per frame it can hold; default 640x480 at the caller's choice, which
the design does not assume: H4 takes both as inputs. Nothing in the host work waits.

**decision D-cam-5. Two cameras, one controller.** Recommendation: both open at once on the one controller (the
brief's "for two cameras on one bus"), with H5's rule. Default: yes, as H5 says; if the board says the controller
cannot hold two isochronous endpoints at the chosen alternates, D-cam-5 becomes "one at a time" and H5's answer for a
second camera is -4.

## 5. What this design does not do, and what would show it wrong

**Does not do:**
- It does not decode MJPEG, uncompressed or any other format into pixels.
- It does not build the isochronous path in the layer (U4 to U6 are the layer's, and M3 shows them).
- It does not read the cameras. Their class, formats, sizes, endpoints and packet sizes are NOT KNOWN until M1.
- It does not use any number of a camera (640x480, MJPEG, a rate) except as an input the caller gives, and it names
  no camera.
- It does not write any code, test or step list; the next stage cuts the host items into builder-sized steps.
- It does not claim the xHCI isochronous rules or the UVC probe layout. Those are "from memory" until M0 reads them.
- It does not add a camera driver to the console; nothing reaches the kernel's output.

**What would show this design wrong:**
- M1 shows the cameras are not class 0x0E. Then H1 to H5 are the wrong answer and the design stops (D-cam-1).
- M1 shows the cameras offer only bulk streaming. Then U5 and H6 are not needed for them and the isochronous seam
  is dropped for that camera; the design says so rather than building it.
- M0 shows the probe block is laid out differently from H7 (the size, the field order), or the payload header's
  flags differ from H8. Then H7 or H8 is wrong and its vectors from the spec decide, not this document.
- M0 shows the xHCI interval rule for isochronous (H6) differs from the rule above. Then H6's rule is replaced by the
  spec's, and the test is the spec's table.
- M3 shows the layer cannot hold two isochronous endpoints (D-cam-5). Then H5 becomes one camera at a time.
- M3 shows the budget (U4) is not what the layer states (D-cam-3). Then H5 is run with the measured number and the
  design is corrected by it.
- The pure host items pass their vectors but fail on the board's bytes (M1 recorded in H11): the vectors were wrong,
  not the code, and the vectors come back to M0.
