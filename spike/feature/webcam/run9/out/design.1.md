# The cameras: the video class's host part, designed (design.1)

Designed 2026-12-05 from `in/brief.md`, `in/camera-descriptors.md`, `in/uvc-tables.md` and the checkout as read
(cancho-os). Nothing here is built or run. Facts are marked **read** (a file and line of the checkout, or of `in/`),
**table** (`in/uvc-tables.md`, from the Linux header, not the USB-IF document), or **from memory**. Where the two
camera readings and the tables differ, the later reading (`in/camera-descriptors.md`) holds.

## 1. The brief, as I understand it

**In.** Pure modules, named for the class (UVC), that: read a configuration's video parts (control and streaming
interfaces, formats, sizes, alternate settings and what each costs the bus); choose, for two cameras on one bus, a
format, size, rate and alternate setting each, under a budget the layer below states, with a rule for when both do
not fit; give the bytes of the negotiation (probe and commit) and read the answer; take the stream apart (payload
header, pieces into a picture, whole or not, damaged, late or out of order); and state the seam to the machine part.

**Out.** Any change to `xhci*.cho`, `usb*.cho`, `kernel.cho`. Isochronous transfer, if absent, is a seam marked
machine. Decoding MJPEG or YUY2 into pixels. Any use of pictures. A board.

**Done, this round.** This document: the parts, and the work as a list where every item is host, machine or decision.
Host items precise enough to build and test with no camera. First among machine items: the one reading on the board
that would replace "not known" for the parts the layer must still answer.

**Given, and what it settles.** The two cameras are one model, byte for byte (`in/camera-descriptors.md`): device
0x05a3:0x9230, class 0xEF/2/1 with interface association, one configuration of **1,155 bytes**, interface 0 video
control (one interrupt IN endpoint 0x83, 16 bytes), interface 1 video streaming with an **isochronous** IN endpoint
0x81 at alternates 1 to 6 (packet 128, 256, 800, 800, 800, 1,024; 1, 1, 1, 2, 3, 3 transactions a microframe;
interval 1). Two formats (MJPEG and uncompressed YUY2), ten size rows. The brief's "not known" about these is now
known as far as that file says. Nothing may rest on those numbers as constants: the pure functions are tested on
the bytes, and the numbers are what the parser must produce from them (brief, last paragraph).

## 2. What exists and what is missing

**Exists (read).**

- Descriptor walk: `usb_desc.desc_at` steps one descriptor (`src/usb_desc.cho:15`); `usb_desc.config_head` judges a
  configuration's 9-byte header and answers its total length (`src/usb_desc.cho:48`). It refuses a bad length or
  type (`src/usb_desc.cho:58-66`). It does not walk interfaces, so it stays as it is.
- Endpoint finder: `usb_cfg.find` returns the first endpoint of a kind (2 bulk, 3 interrupt) in a direction, or -1
  (`src/usb_cfg.cho:17`). It accepts only kinds 2 and 3 in its contract (comment at `src/usb_cfg.cho:14`); an
  isochronous endpoint (attribute 1 or 5) is never found. `usb_cfg.packet` masks the packet size to 11 bits
  (`src/usb_cfg.cho:57`), so the high-bandwidth multiplier (bits 12:11) is dropped.
- Controller endpoint type: `xhci_ctx.kind_of` already maps attribute 1 and 5 to the controller's codes 1 and 5
  (`src/xhci_ctx.cho:120-124`, comment "1 and 5 are isochronous"). The number exists; nothing uses it for transfer.
- Interval: `xhci_ctx.interval_of` returns 0 for any endpoint that is not an interrupt endpoint (`src/xhci_ctx.cho:129-131`).
  So an isochronous endpoint would be given interval 0, which is wrong for a periodic endpoint (from memory, xHCI
  6.2.3.6: interval is a power of two of 125 microseconds for isochronous too). This is a machine-side fact to
  confirm; it is not decided here.
- Open: `usb_dev.open` takes one IN endpoint and an optional bulk OUT (`src/usb_dev.cho:107`). It refuses a packet
  below 1 or above 1,024 (`src/usb_dev.cho:115`). It sets the context's endpoint and ring for that kind
  (`src/usb_dev.cho:132`), and sets the ring's ask size from the packet for interrupt and the 512-byte rule for bulk
  (`src/usb_dev.cho:159-165`). An isochronous endpoint has no ask rule and no transfer path.
- Configuration size: `usb_dev.configuration_in` refuses a total over 1,024 bytes (`src/usb_dev.cho:45`). The
  `read`/`ping` commands allocate 1,024 bytes (`src/usb_dev.cho:549-550`, `:624-625`). The camera's configuration is
  **1,155 bytes**, so today the layer refuses this camera before any video code runs (`src/usb_dev.cho:627` gives the
  message for a serial adapter; `docs/usb.md` says so at its line 853 in the camera readings).
- Ring page: a ring is one 4 KiB page of 128 TRBs (`src/usb_dev.cho:59-60`, `push_at`). The ask path and transfer
  event matching are for one ring per endpoint.
- The layer's own list of what is not built: "isochronous anything (a camera)" (`docs/usb.md:783`), and "isochronous
  anything" in "What QEMU can show" (`docs/usb.md:604`).

**Missing.**

- A configuration larger than 1,024 bytes (`src/usb_dev.cho:45`, `:549`, `:624`). **Machine change**: the buffer size
  and the refusal, in the layer, and the page budget (`docs/usb.md` memory section, "1 for each further endpoint").
- An isochronous endpoint: its context (interval, max ESIT payload, Mult, max burst, and the transfer ring's rules for
  a periodic endpoint: a TRB per microframe, Frame ID not used by the controller in the same way), its transfer and its
  event handling. Not in `src/`.
- Setting the alternate interface (SET_INTERFACE, request 0x0B, to the streaming interface, and the endpoint's
  configuration change through Configure Endpoint with a new context, from memory xHCI 4.6.6). Not in `src/`.
- The class requests to the camera: class-specific control requests to the streaming and control interfaces (type
  0x21/0xA1, selectors PROBE 0x01 and COMMIT 0x02, GET_* requests), which `request` may carry (`src/usb_dev.cho:61`
  area; the layer's control path takes a data stage out, 8 bytes at most per `docs/usb.md:725`). **A data stage IN of
  26 bytes is not built**: the layer's `request` takes data out only (`docs/usb.md:810`). That is a machine item.
- Anything that reads a configuration's video parts. Nothing reads interface descriptors at all.

**Not known** (the layer's numbers, not measured here): bytes the bus has left for two cameras behind one high-speed
hub with the servo adapters; whether the camera sends what its descriptor says; the probe and commit answers.

## 3. The parts

Names are by what a thing is (UVC, the video class), not by the camera or the board. Every pure module takes bytes
and numbers and makes no trap on any of them (`docs/keyboard.md` section 4 rule, CLAUDE.md on pure modules). Every
module that keeps words takes a slice and the place where its words begin.

| part | file | what it is | holds | effect row |
|---|---|---|---|---|
| video walk | `src/uvc_desc.cho` | the video class's parts of a configuration: find the control and streaming interfaces, the formats and frames of the streaming interface, the endpoint of each alternate, each alternate's cost | nothing (answers into a caller's slice) | `[]` |
| video budget | `src/uvc_plan.cho` | choose format, frame, rate and alternate for each camera under a bus budget; the rule for when both do not fit | nothing | `[]` |
| negotiation bytes | `src/uvc_probe.cho` | the 26-byte probe/commit block: write it for a format, frame, interval; read the answer; say a refusal | words of a caller's byte slice | `[]` |
| payload | `src/uvc_frame.cho` | a payload's header (length, FID, EOF, ERR, EOH, PTS, SCR, STI); assemble pieces into one picture; a picture is whole; discard damaged, late, out-of-order pieces | words of a caller's slice (the picture's buffer and state) | `[]` |
| the driver (later) | `src/uvc_dev.cho` *(later, machine)* | asks the layer below, calls the four pure modules, owns the machine's isochronous and class requests | the layer's state and the picture buffers | the layer's `xh` and `k`; the `con` only in its command |

Names are for this design; the builder may rename, not merge.

### 3.1 The state of each pure module

- **`uvc_desc`**: none. Its answer is written into a caller's `[int]` (one record per format, frame, alternate),
  counts in its first word.
- **`uvc_plan`**: none; takes the candidate list (as `uvc_desc` writes it) and the budget as numbers.
- **`uvc_probe`**: a `[byte]` of 26 bytes, given by the caller; the caller's slice holds the request's bytes.
- **`uvc_frame`**: a caller's `[int]` of fixed size, holding for one stream: the current picture's fill count, the
  picture's FID, whether a picture is open, the last FID seen (or none, for the stream's start), the `skip FID` and the
  `skipping` flag (S1 to S3), the last sequence number taken, and a count of discards by reason (damaged, lost,
  over room) and of deliveries. The
  picture's bytes are in a caller's `[byte]` (its room is a number the caller gives).

None of these holds a word of `k`, a session, or the console.

### 3.2 The seam to the layer below (for its people to agree or object)

The layer below is `usb.cho`, `usb_dev.cho`, `xhci*.cho`. This stage asks it for:

- **V1, the configuration, whole and beyond 1,024 bytes.** Its room is set by the caller, up to 1,280 bytes (the
  camera's 1,155 plus margin, and no more). Answers the count, or refuses: longer than the room, stall, no answer in
  time, gone. *Today's refusal at `src/usb_dev.cho:45` changes to this room.* The layer's page budget for that buffer
  is theirs.
- **V2, the isochronous endpoint, open and read.** Given the descriptor's address, its attributes (type 1 or 5 for
  isochronous), its packet size as the full 11-bit field and its multiplier (bits 12:11, for the 3-transaction
  alternates), and an interval taken from the descriptor's bInterval for a high-speed endpoint (xHCI 6.2.3.6:
  interval = bInterval - 1, from memory). The layer opens it (Configure Endpoint with an isochronous context). Then:
  one transfer per microframe kept asked (one TRB per microframe of `packet * mult` bytes is the controller's business:
  from memory, a periodic endpoint with Mult takes one TRB per burst). The layer hands up the bytes of each completed
  microframe with its status, and never waits longer than a stated count.
- **V3, the alternate setting.** SET_INTERFACE to the streaming interface with the chosen alternate, then the endpoint
  reconfigured to that alternate's packet (the layer's Configure Endpoint). Answers done, or refused as V1.
- **V4, class requests.** A control request with data OUT of up to 26 bytes (PROBE/COMMIT SET_CUR) and with data IN of
  26 bytes (GET_CUR, GET_MIN, GET_MAX, GET_DEF, GET_LEN, GET_INFO). The data IN is **not built** (see section 2); the
  layer makes it or this stage's request is refused. Answers the count, a stall, no answer, gone.
- **V5, the bus budget.** The layer states, for the bus (the root port's high-speed budget shared by every device
  behind the hub), the bytes a microframe left for isochronous endpoints, as one number in **bytes a microframe**
  (the same unit as H3's cost column). **Not measured. Not known.** One unit only: the seam conversion is this stage's
  to make, not the plan's. The plan's argument is **bytes a second**: `budget_bps = V5 * 8000`, computed once, at the
  seam, by the caller (the machine part), never inside the plan. The plan, H4, H8 and every test take bytes a second.
  The default for the host tests is a stated number (decision D1, given in bytes a second, 19,200,000, which is
  alternate 5's 2,400 bytes a microframe x 8,000: a per-camera figure read as the bus's, flagged as an assumption;
  the bus figure is the layer's). The real number is machine item M1.

What the layer must hand up when a camera appears: its speed, configuration bytes (V1), and the place it sits on
the bus. What this stage must hand down: the endpoint to open (V2), the alternate (V3), the requests (V4), and nothing
else. Neither side names a camera model.

## 4. The work

### Host: pure, proven on any machine from bytes

Vectors. Never from the modules' own output (CLAUDE.md, on `inet`: a second implementation). Sources: `in/camera.descriptors.hex`
(the two cameras' 1,173 bytes, read on another host, `in/camera-descriptors.md`), a second implementation written
in Python from the video class document's section headings only (as `tests/wifi/oracle.py` in `docs/keyboard.md`'s
pattern), made with cut, composite and wrong configurations, and the values of `in/uvc-tables.md` (from the Linux header,
the USB-IF document not yet opened: where they differ, the document holds). Lines in `in/uvc-tables.md` marked as
session memory are unchecked and are used only where a test says so.

- **host** H1, `uvc_desc`: find the video control and streaming interfaces of a configuration. Input: the bytes (`n`
  of them count), the configuration's total length. Rules: walk with `usb_desc.desc_at` (its refusals pass through
  as the answer, unchanged: -1 .. -7, the same numbers `src/usb_desc.cho:12-14` gives). An interface descriptor is type 4; its class 14 (0x0E), subclass 1
  is control, 2 is streaming, else not video. Answers the first control interface's number and the streaming
  interface's number(s) found, in order of appearance; a configuration with no control interface answers -20; with no
  streaming interface, -21. A class part of an interface is the descriptors after it up to the next interface
  descriptor (type 4) or the end. Refuses: any `desc_at` refusal (passed through unchanged, -1 .. -7; the caller
  sees the same number `usb_desc` gives); a total below 9 (answer -8); `n` above the bytes (answer -9). Test: the 1,155-byte configuration of `in/camera.descriptors.hex`
  answers control 0 and streaming 1; the same bytes with the length cut at 500 refuse with the `desc_at` answer for
  the cut; a byte of length 0 refuses with the -5 mapping.
- **host** H2, `uvc_desc`: the streaming interface's frame table. Input: the bytes of the streaming interface's class
  part (from H1's answer). Rules: a format descriptor (class-specific, subtype 0x04 uncompressed, 0x06 MJPEG, 0x10 frame
  based) opens a format; a frame descriptor (subtype 0x05 uncompressed, 0x07 MJPEG, 0x11 frame based) belongs to the
  format before it; a frame's width and height are bytes 5..8 (16-bit each, little-endian), its default interval
  bytes 21..24 (32-bit), and its interval list is bytes 26 onward: the count is byte 25, each interval 4 bytes; a count
  of 0 means a continuous range (bytes 26..37: min, max, step; answered as a flag, not expanded). Output: formats in
  order, each with its frames in order, each with width, height, the intervals as a list or a range. Refuses: a frame
  before any format; a frame whose length is shorter than its own fields; an interval count past the descriptor's
  length (each a number, and the frame is dropped with a count, never a read past the bytes). Test: the camera's
  bytes give two formats (MJPEG and uncompressed), each with ten frames as `in/camera-descriptors.md` lines 37-47
  (the tenth repeats the first, as the file says: that is the file's own note, so the test expects ten, not nine).
- **host** H3, `uvc_desc`: the alternates. Input: the streaming interface's descriptors with their interface numbers.
  Rules: each interface descriptor with the streaming number and alternate setting n (byte 3) gives an alternate; its
  endpoint descriptor (the one after it, type 5, before the next interface) gives address, attributes, packet
  (11-bit field, byte 4 and 5 low three bits: bits 0..10), multiplier (bits 11..12: transactions per microframe =
  mult + 1), interval (byte 6). Alternate 0 has no endpoint. Cost, in bytes a microframe for an isochronous IN
  endpoint: packet * (mult + 1), as the table in the camera readings gives (1,024 at 3 transactions -> 3,072). Output:
  per alternate: number, address, bytes a microframe. Refuses: an alternate with an endpoint of another kind (bulk or
  interrupt) is listed with a kind number and not counted in a budget; a packet over 1,024 (times transactions) is
  refused for that alternate with a number. Test: the camera's bytes answer alternates 1..6 with bytes a microframe
  128, 256, 800, 1,600, 2,400, 3,072 (the file's own column: packet 800 at mult 1 to 3, 1,024 at 3; **the multiplier
  is read from bits 11..12, not assumed**).

  Note for the builder: the multiplier of alternate 4 is 2 in the table ("packet 800, a microframe 2"). Its bytes
  a microframe 1,600 is packet x transactions, which fits H3's rule. The rule holds only if the bits say so; the test
  reads the bytes.
- **host** H4, `uvc_plan`: choose each camera's format, frame and alternate under a budget. Inputs: for each camera its
  candidates (H2 and H3 output, one list per camera); the budget in **bytes a second** the bus has left for
  isochronous (`V5 * 8000`, converted at the seam, never here); a preference order (decision D2). Rules, in order, each step a function of its own:
  (a) a candidate needs its rate: frames per second at its interval (10^7 / (interval in 100 ns) per second, from the
  frame's interval list; a continuous range is taken at its maximum rate);
  (b) a candidate needs bytes a second of the picture: frame bytes per picture (width x height x 2 for uncompressed
  YUY2; for MJPEG, the frame's `dwMaxVideoFrameSize` is not in the descriptor and cannot be known before a probe: MJPEG
  candidates are judged by the probe's answer, and the plan carries them as "to be probed", not as a size. This rule is
  the consequence of "nothing rests on a number not read from the descriptor" and of the probe's field, not an
  assumption);
  (c) for uncompressed: need in bytes a second = picture bytes x rate. The alternate given to the candidate is the
  smallest whose charge (its bytes a microframe x 8000) is at least the need; none reaches it = refusal for that
  candidate. **One fit rule, used by H4, H8 and plan_two alike: a choice charges the charge of the alternate it is
  given, and it fits only if that charge is at most the budget left.** The need is never what is charged; the
  alternate's charge is. The budget is never compared with a microframe figure.
  (d) for MJPEG (the plan does **not** choose an alternate for MJPEG): the candidate is carried as "to be probed",
  with its format and frame indices, its rate, and no alternate. It charges **no budget** at planning. Its alternate and
  its bytes a second are fixed only after the probe (H5 answer's `dwMaxPayloadTransferSize`, the camera's own figure),
  and then the caller runs the same step (c) against the budget left. The covering test is in **one unit, bytes a
  microframe**: the probe's payload figure (bytes a microframe, as the camera states it) is the need, and the chosen
  alternate is the smallest whose cost (bytes a microframe, from H3) is at least that need. Only then is the charge
  (cost x 8000, bytes a second) compared with the budget left, as in (c). Worked: a probe figure of 3,072 gives
  alternate 6 (cost 3,072), never alternate 1 (cost 128, which the old wording compared in the wrong unit). If none is, the
  MJPEG candidate is refused for that camera at probe time, with the reason, and the plan is run again without it.
  The plan's output for an MJPEG choice is therefore: format, frame, interval, "to be probed", and no alternate
  number until the probe answers.
  Choice: among candidates that fit, the preference order (D2) decides; ties go to the first in order of appearance.
  Two cameras: the plan is chosen for the first camera, then the second under the budget left; if the second has
  nothing that fits, the rule for when both do not fit (D3) applies. Refusals: no candidate; budget below the smallest
  alternate; a camera whose only candidates are uncompressed and need more than the budget. Output: per camera a
  format, frame, interval, alternate and its bytes a microframe, or a refusal number. Test: with the camera's bytes
  and a budget of 19,200,000 bytes a second (the file's alternate 5 figure) two cameras each at YUY2 640x480 and 30 a
  second need 18,432,000 bytes a second each: the plan must refuse the second one, and say so; with MJPEG at 30 a
  second the plan's decision is "to be probed". Every number is taken from the test's inputs, not from constants in
  the module.
- **host** H5, `uvc_probe`: the 26-byte block. Rules: fields at the offsets of `in/uvc-tables.md` lines 31-42, each
  little-endian (bmHint 2 bytes at 0, bFormatIndex at 2, bFrameIndex at 3, dwFrameInterval 4 bytes at 4, wKeyFrameRate
  at 8, wPFrameRate at 10, wCompQuality at 12, wCompWindowSize at 14, wDelay at 16, dwMaxVideoFrameSize 4 bytes at 18,
  dwMaxPayloadTransferSize 4 bytes at 22). Write: the caller gives format index, frame index, interval, and the
  camera's answer's fields are kept as read; the write never sets dwMaxVideoFrameSize or dwMaxPayloadTransferSize
  (they are the camera's answer). Read: from a GET_CUR answer of 26 bytes, the fields as above. A refusal when the
  block's length is not 26 (or 34 for a 1.1 device: the camera says 1.00, so 26; a 34-byte answer is read by its first 26
  and the rest is not used). The answer's meaning: "the probe's dwMaxVideoFrameSize and dwMaxPayloadTransferSize are the
  camera's; the caller takes the frame and the payload from them, not from the descriptor". A refusal in the answer
  when the format or frame index is 0 or beyond the counts H2 gave (decision D4 covers whether this stage checks it).
  Test: a block written from the second implementation's rules for the camera's MJPEG 640x480 at 30 a second (interval
  333,333 in 100 ns units) round-trips through write and read, and the offsets are checked against the bytes of the
  second implementation, not against this module's output.
- **host** H6, `uvc_frame`: the payload header. Rules, for one payload (its bytes `p`, its length `n`): byte 0 is the
  header's length `h`; `h` must be at least 2 and at most `n`; a payload whose header length is 0 or 1, or past `n`, is
  damaged (refused, counted). Byte 1 holds the bits of `in/uvc-tables.md` lines 13-22. The optional fields follow in
  order: PTS (4 bytes, when bit 2), SCR (6 bytes, when bit 3); the header is `h` bytes, so its fields must fit inside
  `h`: a field that runs past `h` is damage. The data is `n - h` bytes. ERR set (bit 6): the payload is damaged; the
  picture it belongs to is discarded. Output: the header's bits, the FID, EOF, the data's place (offset `h`) and length.
  Refusals, one number each: header length below 2; past `n`; a field past `h`; ERR.
- **host** H7, `uvc_frame`: the picture. SUPERSEDED RULES, see the next bullet (kept only so the reader sees the change): a picture starts at the first payload whose FID differs from the last
  one taken (the flip) and carries data; it grows with each payload's data, in order of arrival; it is whole at a
  payload with EOF set, and the picture is delivered with the size it has. Late or out of order: the controller's
  microframes come in order within one ring, so a payload whose FID has flipped twice (back to the picture's own) with
  no EOF in between is a lost picture: discarded with a count. A picture that would grow past its room is discarded
  (room is the caller's number). A payload with no data (the header only) changes nothing but the FID. Output:
- **host** H7a, `uvc_frame` (rules for H7, which supersedes the rules above; specify.1 Q1 reading (a), Q2 default): a picture is open from its first payload with data. Steps, in order, for each payload that passes H6: (1) no picture open: start one at this payload if it carries data, its FID being the payload's FID; (2) a picture open and the payload's FID differs from the picture's FID: the open picture is lost (count `lost`); start a new picture at this payload if it carries data; (3) a picture open and the same FID: append the payload's data in arrival order; if the appended size would exceed the caller's room, discard the picture (count `over room`); (4) a picture still open after step 3 with EOF set on the payload is whole: deliver it with the size it has and close it. A payload with no data changes only the FID state, as in steps 1 and 2. A damaged payload (H6 refusal) first discards the open picture, whatever its FID (count `damaged`); the damaged payload contributes nothing. Output: delivered picture (its size) or nothing, and a count per reason (damaged, lost, over room). Test as H7 below.
  delivered picture (its size) or nothing, and a count per reason (damaged, lost, over room). Test: a sequence of
  payloads built by the second implementation from a picture of known bytes, split at the microframe sizes of the
  camera's alternate 5 (800 bytes and so on).
  **Added rules (closing the H7a gap; state in `uvc_frame`: a `skip` flag, the discarded FID, and a `skipping` flag;
  all three are words of the caller's `[int]`):**
  (S1) when a picture is discarded (by damage, lost, or over room), the discarded picture's FID is recorded as
  `skip FID` and `skipping` is set. While `skipping` is set, every payload with the `skip FID` contributes nothing
  and is **not counted** (it belongs to the discarded picture, which is counted once). `skipping` clears at the first
  payload whose FID differs from `skip FID` (the flip); that payload is then handled by steps (1) to (4) as if no
  picture were open. A damaged payload whose own FID is unreadable (it is refused by H6 before its FID is read)
  is counted `damaged` once; if a picture was open, that picture is discarded by it (the same one count), and if none
  was open it is counted alone. A damaged payload does not change `skipping` and does not change the FID state.
  (S2) the stream's first picture: a picture is taken only from a payload whose FID has been seen to flip (a payload
  whose FID differs from the last FID seen, with the last FID seen initialised to "none"). A first payload with no
  prior FID is recorded as the last FID and does not open a picture. Thus a stream that begins mid-picture
  (no flip yet seen) opens its first picture at the first flip, never at the middle of a picture.
  (S3) a flip with no EOF: the open picture is lost (count `lost`), its FID becomes `skip FID`, and the new picture
  is not opened on the flip payload while `skipping` (the flip payload has the new FID and therefore clears
  `skipping`, then opens one if it carries data).
  Test, with FID values and expected counts computed from these rules, not from the module:
  Fixed sequence, FIDs given, the stream's first payload P0 (FID 1, header only): under S2 it only records FID 1.
  Then A = P1 (FID 0, data, no EOF): the flip from 1 to 0 opens picture A (S2 is met: a flip has been seen).
  P2 (FID 0, ERR): damaged; A is discarded, count `damaged` 1, `skip FID` 0, `skipping` set.
  P3 (FID 0, EOF, data): under S1 it is ignored and not counted.
  P4 (FID 1, data, EOF): the flip clears `skipping`; picture B opens and, with EOF, is delivered whole at once.
  **Expected: delivered 1 (picture B only), `damaged` 1, `lost` 0, `over room` 0.**
  The damaged payload P2 is counted once; no picture was open after P3's skip, so no second count.
  Picture C (FID 0, data, no EOF) followed by a flip P5 (FID 1, data, no EOF) under S3: `lost` 1, picture C is not
  delivered, P5 opens picture D; a later EOF on D delivers D. Expected counts therefore: `lost` 1; delivered 2
  overall with D.
  The test's expected counts are these numbers; the module's own output is not the source.
- **host** H8, `uvc_plan` (the rule for when both do not fit, D3 default). Budget charge: a camera's uncompressed choice
  charges the charge of its alternate (bytes a microframe x 8,000, the smallest-covering alternate, as H4 (c)), and
  fits only if that charge is at most the budget left (the same single rule as H4 (c)); an MJPEG choice charges **0**
  when it is planned (no alternate is chosen, so Specify drops the "alt_cost * 8000 >= budget" fit rule and the
  full-alternate charge for MJPEG); an MJPEG
  choice charges nothing until its probe (H4 (d)); the budget left is the budget minus the charges, in bytes a second,
  and may not go below 0 (a charge that would take it below 0 is not made, and that candidate does not fit). Refusals
  of the second camera do not undo the first. Reduction, defined so that it can arise: let the second camera's
  **full choice** be the choice H4 gives it under the full budget (the first camera's charge not yet taken, i.e. the
  budget minus nothing: this is the bus budget the plan was given, the same rule). The second camera is **reduced**
  when its choice under the budget left (the budget minus the first camera's charge) is a candidate of lower rate than
  its full choice, or when it has a full choice and none under the budget left. Reduction rule, in order:
  (i) if the full choice fits the budget left, it stands (not reduced);
  (ii) else, among the second camera's candidates that fit the budget left (charge at most the budget left, the single
  rule), take the one of highest rate; ties go to the preference order (D2), then to order of appearance. That
  candidate's size is the one H4 would choose at its own rate, so the rate, not the size, is what drops (D3);
  (iii) if no candidate fits, refuse the second camera with the reason (no fit under the budget left), and keep the
  first camera's choice.
  The plan answers, for the second camera: its choice, `reduced = yes` or `no`, the full choice's rate, and the rate
  it was given (the "reduced rate"); and it answers which camera was reduced (camera 2, or none). Test: two
  cameras, YUY2 640x480, budget **28,000,000 bytes a second**. Camera 1 at 30 a second needs 18,432,000, is given
  alternate 5 (charge 19,200,000), and leaves 8,800,000. Camera 2 at 15 a second needs 9,216,000; its smallest
  alternate that covers the need is 4 (charge 12,800,000), more than 8,800,000, so it does not fit and is reduced to
  a candidate whose charge is at most 8,800,000, or refused. The plan says which camera was reduced and answers the
  reduced rate. The bus is never charged above its budget.

### Machine: needs QEMU or the board

- **machine** M1, the one reading the brief asks for first: on the board, `usb` with the two cameras behind the hub
  (the same bench as the keyboard and the adapters), the configuration read in full (V1: 1,155 bytes, the bytes
  equal to `in/camera.descriptors.hex`). Shown by: `usb read` (or a new command) prints a total of 1,155 and the same bytes.
  This replaces "not known" for the bytes of the camera on cancho-os. It also shows the bus budget (V5) only if the layer
  can state it: by no means measured here. Requires: the owner's yes for a run on the board (the brief). The default if
  the board says otherwise: the plan takes the budget from the layer's number, and the camera is refused if the
  configuration is still over the room.
- **machine** M2, V1 in QEMU: a configuration of 1,155 bytes read by the layer, through a stub device whose descriptor
  is the camera's bytes (QEMU's `usb-*` device cannot replay this; a stub is to be written in the test harness,
  decision D5). Shown by: the same bytes come back and the count is 1,155. In CI, both backends.
- **machine** M3, V2 and V3: an isochronous endpoint opened and read in QEMU: the layer's context for the endpoint,
  the TRB per microframe, the bytes of one microframe to the H6 parser. Shown by: a picture of known bytes sent by the
  stub, delivered by H7 as the same bytes. QEMU's xHCI does support isochronous transfer (from memory; to settle: the
  QEMU version in use and its `hw/usb/hcd-xhci.c`). If not, M3 moves to the board.
- **machine** M4, V4: a class request with 26 bytes in (GET_CUR). Shown by: the stub returns the probe block and H5 reads
  its fields. Needs the data-IN stage (section 2): built in the layer first.
- **machine** M5, the first picture on the board: one camera, one format, one size, one alternate, one picture to a
  file on the host through the serial line (`board/send.py` pattern, docs/load.md). Shown by: the picture's bytes
  arrive and H7 delivers a picture whose size is the camera's frame. **Not known**: whether the camera sends what its
  descriptor says (`in/camera-descriptors.md`, "Not read"). Requires the owner's yes.
- **machine** M6, both cameras at once: the plan's answer (H4) carried out on the board; the bus's real left-over
  shown by a count of pictures per second for each camera, against the plan's rate. Not measured. Requires the owner's
  yes.

### Decision: the owner's

- **decision** D1, the bus budget for host tests and before M1: recommendation: the test takes a budget as an input,
  in bytes a second; the default for planning is **the layer's V5 number times 8,000, once M1 or the layer gives it,
  and until then 19,200,000 bytes a second**. That 19,200,000 is alternate 5's 2,400 bytes a microframe x 8,000, one
  camera's alternate, read as the whole bus's budget: an assumption, stated as such, and the owner's to replace. It
  is a bus figure, not a per-camera one, in both H4's test and plan_two's `budget_left`. Default: the rule is written
  for any budget; the number is the owner's.
- **decision** D2, the preference order: recommendation: MJPEG first at the largest size that its rate allows at the
  budget (the bus carries the compressed picture; the decoder of the robot's programs is later), YUY2 when MJPEG is
  not on offer. Default: MJPEG first, then YUY2, largest size first, then highest rate. This is the owner's taste;
  the plan's code takes the order as an argument so it can change.
- **decision** D3, when both cameras do not fit: recommendation: reduce the second camera's rate, not its size, first;
  then refuse it, with the reason, and keep the first. Default: as H8.
- **decision** D4, whether the plan checks the probe's indices against the descriptor (H5): recommendation: yes, at
  this stage, so the machine part is given only indices that exist. Default: yes.
- **decision** D5, the stub device for M2 to M4 (QEMU has no camera): recommendation: a host test harness that replays
  the camera's bytes, in the test directory, never in `src/`. Default: yes, written after H1 to H7 pass.
- **decision** D6, whether the layer's room of 1,280 bytes (V1) is the right size: recommendation: 1,280, the camera's
  1,155 and margin. The layer's people may object (page budget, section 2). Default: 1,280, to be agreed with the layer.

## 5. What this design does not do, and what would show it wrong

- It does not make a camera work. It makes the bytes the layer must carry and the choice the robot's programs will
  read. Nothing is shown on a camera until M1 and M5.
- It does not decode MJPEG or YUY2. A picture is delivered as its compressed bytes, or as YUY2 bytes; the decoder is a
  later host item.
- It does not use a number of the camera that is not read from its descriptor at run time: the test bytes are the
  camera's, the code takes its numbers from the bytes. The probe's `dwMaxVideoFrameSize` is the camera's to say (H5).
- The bus budget is not known. The plan's answer for two cameras is only as good as D1 and M6.
- **What would show this wrong.** (a) H3 gives a different bytes-a-microframe than the table for any alternate: the
  multiplier reading or the 11-bit mask is wrong. (b) H2 finds a different count of formats or frames than the
  camera's ten sizes and two formats in `in/camera-descriptors.md`: the walk is wrong. (c) M1 shows the configuration
  read on the board is not 1,155 bytes, or not the same bytes: `in/camera.descriptors.hex` does not describe these
  cameras, and this design is void until it is read again. (d) M3 shows the layer's isochronous endpoint does not
  deliver one microframe per TRB; the layer's interval arithmetic (`src/xhci_ctx.cho:129`, which gives 0 for
  isochronous) is then the first thing to change. (e) M5 shows the camera's pictures are not the frame its
  descriptor names: the descriptor-first rule is then not enough and the probe's answer must be the source.
- **Changes to the layer below, named:** `src/usb_dev.cho:45` and its two callers at `:549`, `:624` (room of 1,280);
  `src/usb_cfg.cho` (a kind for isochronous, the full packet field with its multiplier); `src/xhci_ctx.cho:129-131`
  (interval for isochronous, if M3 says so); the data-IN request (V4); SET_INTERFACE (V3). Each of these is the layer's
  to build; this stage only asks.
