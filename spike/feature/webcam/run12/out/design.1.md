# Two USB cameras: the video class's host part (design 1)

Status: design only. Nothing here is built or run. Facts are marked **read** (a file of this checkout, with
file:line, or the bench's descriptor reading in `in/`), **from memory** (not yet checked against a document), or
**not measured**. The camera numbers are the bench's reading of 2026-12-05 (`in/camera-descriptors.md`), not
constants: every pure function takes the bytes, and the numbers below are what the tests use.

Revision 4 (after the vet's questions, `asks/vet.4-to-design.md`): H5's capacity test is per microframe (the reserved
bytes of each alternate, against the bus minus earlier reservations; the mean-rate test (a) withdrawn). H8: the picture
state is named (none, begun, ended, damaged, delivered); a dropped picture is emptied at its drop; rule 1 with no
picture held, rule 1b (ERR into a held picture), rule 3 (begun or damaged, answered by fate, payload not consumed),
rule 3a (delivered, emptied with no answer), rule 5 withdrawn (unreachable), rule 4 noted as unreachable with a
held state. The rules are disjoint, in order, first match wins.

Revision 3 (after the vet's questions, `asks/vet.3-to-design.md`): H8 made a disjoint rule table with a DELIVERED
state (rule 0), a damaged-picture rule (1a, reason 6), rule 3 that answers the old picture's fate and does not consume
the new payload, reason 7 for an old picture not ended; rule 4 never marks a delivered picture; H6 takes the asked
pair and a candidate list; D3 compares against those. The open points remaining are listed under the rules above.

Revision 2 (after the vet's questions, `asks/vet.1-to-design.md`): H1a's refusal rule corrected (the packet's
transaction count, the count-4 refusal, the 1,024 maximum); the bus unit fixed to bytes (7,500 bytes a microframe,
6,000 for periodic); H5 gets a capacity test and a total order; H2 gets the class part's bounds, the layer's
dwMaxVideoFrameBufferSize output, and the frame layout (from memory, to check in M0); H8 rules 6/7/8 made disjoint with
DELIVERED state; D3 one rule. "Out of order" stays withdrawn (D4).

## 1. The brief, as I understand it

**Sentence.** cancho-os gives the robot pictures from its two USB cameras.

**In (this round, host only).** New pure modules named for the class, not for a camera or a board:
- read a configuration descriptor for its video parts: the control and streaming interfaces, the formats and
  picture sizes, the alternate settings of the streaming interface and what each costs the bus;
- for two cameras on one bus, choose a format, size, rate and alternate setting for each, under a budget the
  layer states, with a rule for when both do not fit;
- the bytes of the negotiation (PROBE, then COMMIT): what is written, what the answer means, what is a refusal;
- take the stream apart: the payload header, pieces into one picture, knowing a picture is whole, and what is
  done with a piece that is damaged, late or out of order;
- the seam: what the machine part hands these functions and does with their answers.

**Out.** Nothing of `xhci*.cho`, `usb*.cho` or `kernel.cho` is changed in this round. An isochronous endpoint is
designed as a seam and marked machine. Decoding a compressed picture (MJPEG) into pixels. Any use of the pictures.
A board.

**Done, this round.** This document: the parts, and the work as a list where every item is host, machine or
decision. Listed first among the machine items: the one reading on the board that would replace what is still
not known.

**Known now (read, `in/camera-descriptors.md`).** Both cameras are one model, byte for byte (maker 0x05a3,
product 0x9230, USB 2.0 high speed; device class 0xEF/2/1 with an interface association). One configuration of
1,155 bytes, two interfaces: interface 0 video control (0x0E/1, one interrupt endpoint 0x83, 16 bytes, interval
6); interface 1 video streaming (0x0E/2) with isochronous endpoint 0x81 (attributes 0x05) and alternates 1 to 6
(packet 128, 256, 800, 800, 800, 1024; 1, 1, 1, 2, 3, 3 transactions a microframe; interval 1). Two formats:
MJPEG and uncompressed YUY2, with the picture sizes and rates in that file's table. The largest picture: 4,147,789
bytes (MJPEG 1920x1080). The strings, the PROBE and COMMIT answers, and whether a camera sends what its descriptor
says are **not read**. The rule of the brief stands: nothing may rest on a camera number not read from its
descriptor at run time.

**Video-class numbers and their source.** `in/uvc-tables.md` gives them from the Linux header, with the parts
marked "session's memory" that are in neither source. Those parts are: the payload header length's minimum (2),
the PTS and SCR sizes (4 and 6), the 26-byte cut of a UVC 1.00 probe block, and the request's byte layout (type
0x21/0xA1, selector in the high byte of the value, index is the interface number, length 26). Each of these is
a host test's expectation only after the step in section 4 that checks it against the USB-IF document.

## 2. What exists and what is missing

**Exists (read).**
- Configuration walk, first endpoint of a kind: `src/usb_cfg.cho:17-36` (`find`, kinds 2 and 3 only, the
  direction bit as `comes_in`). `src/usb_cfg.cho:40-45` (`total`), `:48-62` (address, attributes, packet, interval
  of an endpoint at an offset).
- One walk step and the configuration header: `src/usb_desc.cho:15-41` (`desc_at`), `:48-79` (`config_head`,
  which answers the walk's count and whether the bytes were cut). `:81` (`interval`, the xHCI interval for a
  speed).
- Endpoint context helpers: `src/xhci_ctx.cho:116` (`index_of`), `:122-124` (`kind_of`: the controller's type,
  with 1 and 5 named isochronous but never produced), `:129` (`interval_of`, line 130 rejects non-interrupt).
- Whole configuration read: `src/usb_dev.cho:40-57` (`configuration_in`): reads 9 bytes, then the total, and
  refuses a total over `room` or over 1,024 (`:45`), and copies `total` bytes.
- The 1,024 refusal is also the caller's: `src/usb_dev.cho:549-550` and `:624-627`, where the `usb ping` path
  says "its configuration is longer than 1024 bytes: not a serial adapter, nothing is sent to it".
- Endpoints opened: `src/usb_dev.cho:568` (`find(cfg, n, 3, 1)`), `:632-633` (`find(cfg, n, 2, 0)` and
  `(cfg, n, 2, 1)`). Only interrupt (3) and bulk (2) are asked for. Isochronous is not in any open path.
- The layer's own description: `docs/usb.md` "Endpoints, as built" (around line 793) and its table of the class
  driver's requests (around line 801-808): `configuration`, `open`, `request`, `receive`, `send`. `docs/usb.md:853`
  records that a camera was refused for its 1,024 bytes on the board. The controller's rings and TRBs are
  described for bulk and interrupt (`docs/usb.md` around 696-764; `src/xhci_trb.cho`, `src/xhci_ring.cho`).

**Missing (checked: no match in the checkout).**
- Isochronous transfers of any kind: no TRB, no ring use, no frame timing. `src/xhci_ctx.cho:121` is a comment
  only. `docs/usb.md:783` and `:604` list "isochronous anything" as not in it.
- A configuration of more than 1,024 bytes. Both the layer's buffer (`src/usb_dev.cho:549`, `:624`) and the
  refusal at `:45` stop the camera before any video byte is read. Note: the 1,024 limit is the layer's choice,
  not the standard's; whether to raise it is decision D1.
- Alternate settings: `open` takes no alternate, and `set interface` (SET_INTERFACE) is not in the list of
  requests (`docs/usb.md:801-808`).
- A reader of the video class's descriptors and of the probe/commit block; the video class's request codes and
  selectors (in `in/uvc-tables.md` only).
- Any bus budget. The layer states no per-microframe number (the bus's own, from memory, below).

**Bus arithmetic (read from the descriptor; the bus limit from memory).** Alternate 6 carries 1,024 bytes in each
of 3 transactions a microframe, 3,072 bytes a microframe per camera. Two cameras at alternate 6: 6,144 bytes a
microframe. From memory, a high-speed microframe is 7,500 bytes (60,000 bits), and a periodic (isochronous) endpoint
budget is at most 80% of it: 6,000 bytes a microframe for all periodic traffic. (Units: bytes throughout.) So the two cameras together do not fit at alternate 6, and do fit at
alternate 5 (2,400 each, 4,800 total). The layer's free share of the bus is not measured. The per-microframe
budget and the 80% rule are **from memory**: settled by the USB 2.0 specification (section 5.2 and 9.6.6) before
any host test relies on them.

## 3. The parts

Names are by what a thing is. None of these is named for a camera or a board. No module reads `k[1]` (the board).

| part | file | what it is | holds | effect row |
|---|---|---|---|---|
| video descriptors | `src/uvc_desc.cho` | the video parts of a configuration: interfaces (control, streaming), the streaming interface's alternates and their endpoint, the format and frame descriptors | words of a slice it is handed (the parse result, at a place the caller names) | `[]` |
| video budget | `src/uvc_budget.cho` | the bus arithmetic: bytes a microframe per alternate, the choice for two cameras, the refusal when both do not fit | nothing | `[]` |
| video negotiation | `src/uvc_probe.cho` | the probe and commit blocks: what is written, how the answer is read, which answers are refusals | a 26-byte slice (or 34, if the device is UVC 1.1) the caller owns | `[]` |
| payload | `src/uvc_frame.cho` | the payload header, the pieces of one picture, whole-picture test, damaged/late/out-of-order rule | words of a slice (the picture being built, at a place the caller names) | `[]` |
| class driver (machine) | `src/uvc_dev.cho` | asks the layer below, calls the four pure modules, puts nothing on the console | `xh`, `k`, buffers (the probe block, the picture) | what the layer below's functions need |
| console/robot (later) | not in this round | the programs that use a picture | | |

Each pure part has the rule of `docs/keyboard.md` section 4: state is the caller's, a slice plus the place where
its words begin; every number from outside is judged before arithmetic on it; no trap on any bytes; no
capability, no kernel import, no heap; refusals are numbers, never words printed.

**Seam to the layer below** (to be agreed or objected to by the layer's people, as keyboard.md section 4 did).
The layer hands up, per device: its speed and class (already: `what(slot, which)`), its configuration whole
(`configuration`, copied into the caller's slice, room 1,024 or more: decision D1), and its endpoints by address.
It is asked for:
- **V1** a configuration copied whole, with room for the camera's 1,155 bytes (a room parameter, not a constant);
- **V2** configure with an alternate setting: SET_CONFIGURATION, then SET_INTERFACE to the chosen alternate, and
  Configure Endpoint for an isochronous-in endpoint with its packet size and interval (and its context's type
  1, isochronous in, which `kind_of` already names). It is one request, as `open` is;
- **V3** a control request with data **in** (the probe answer: 26 bytes in, device to host), and with data out
  (PROBE set, COMMIT set). The layer has data out for up to 8 bytes (`request`); a 26-byte block needs a data stage
  of 26 bytes both ways. This is a change to the layer's data stage (not designed here: a machine item);
- **V4** isochronous-in transfers: a ring of TRBs for the endpoint, each TRB a fixed count of microframe packets,
  the picture's bytes copied out, and the count per transfer. A transfer that is not served in its frame is
  missing data, which the layer says as a count (the payload rule decides what that means). Timing: the layer
  must schedule against the controller's frame counter. This is the largest item and is entirely machine;
- **V5** the per-microframe bytes the layer can still give the video class: the budget's input (decision D2).

Nothing is asked for the video class's requests beyond V3; the request codes are the class driver's, as are the
selectors (in the probe part).

## 4. The work

Each item is one line, marked by what can prove it. Host items name their inputs and their exact answers.

- **host** H1, the configuration's video parts (`uvc_desc`): input: the configuration's bytes and their count
  (the count `usb_desc.config_head` answers). Walk the descriptors with `usb_desc.desc_at`. An interface is type 4.
  A video control interface: class 0x0E, subclass 1. A video streaming interface: class 0x0E, subclass 2. Answer,
  for the first video streaming interface: its number; its alternate settings (byte 3) with, for each, its
  endpoint (type 5, length at least 7; address byte 2, attributes byte 3, packet bytes 4..5 low 11 bits, interval
  byte 6). Refusals, each its own number, in this order: the header refused (passed through from
  `config_head`); a broken descriptor met before the answer (length under 2, a short type 4 or 5, a length past
  the count when not cut); no video streaming interface at all. A configuration cut short is refused only if the
  answer needs bytes past the cut. Oracle: the bench's 1,155 bytes (`in/camera.descriptors.hex`) must give
  interface 1 and alternates 1..6 with packets 128, 256, 800, 800, 800, 1024 and transactions 1, 1, 1, 2, 3, 3
  (from the packet's bits 12..11, which the cancho module must read: see H1a). Packet size is bits 10..0 of the packet field, and the packet field of alternate 5 is 0x1320: size 800, bits 12..11 = 2, so 3 transactions.
- **host** H1a, the packet's transaction count (`uvc_desc`): a high-speed isochronous endpoint's packet size is
  bits 10..0 and its transactions a microframe are bits 12..11 plus 1 (from memory, USB 2.0 9.6.6; to be checked
  in the specification, step M0). Refusals, in this order, each its own number: a size above 1,024 (from memory:
  the largest high-speed isochronous packet); bits 12..11 = 3 (a count of 4: reserved, from memory, refused); a
  size of 0 on an endpoint with a count. The rule is about the maximum, not a minimum: a size times the count is
  the bytes a microframe, which H4 takes, and the count is 1 to 3 only. Pure; answers the size and the count.
  Oracle: 128, 256, 800, 800, 800, 1024 with counts 1, 1, 1, 2, 3, 3 (bench table, `in/camera-descriptors.md`).
- **host** H2, the formats and sizes (`uvc_desc`): input: the configuration's bytes and the streaming interface's
  class part's start and length, which H1 answers (the start is the byte after that interface's 9-byte descriptor;
  the length runs to the first endpoint descriptor or the next interface descriptor, type 4, whichever comes first,
  or to the end of the configuration; the alternate-1 interface descriptor is therefore outside the class part of
  alternate 0 and is not read as class data; a class part is taken from the first streaming interface only).
  Each class item is a length, a type 0x24 and a subtype in byte 2; a length under 3 or a length past the part's end
  is refused. Subtypes 0x04 (uncompressed format) and 0x06 (MJPEG format) open a format; 0x05 and 0x07 are frames of
  the format opened last. Answer, for each format: its index, and for each frame: its index, width, height,
  bFrameIntervalType, the default interval, the maximum buffer (dwMaxVideoFrameBufferSize), and the list of frame
  intervals (in 100 ns). A frame before any format is refused.
  Frame layout (from memory, to be checked in M0 against UVC 1.00 section 3.9 and the header in `in/uvc-tables.md`
  which gives no offsets): byte 3 bFrameIndex, 4 bmCapabilities, 5..6 wWidth, 7..8 wHeight, 9..12 dwMinBitRate,
  13..16 dwMaxBitRate, 17..20 dwMaxVideoFrameBufferSize, 21..24 dwDefaultFrameInterval, 25 bFrameIntervalType,
  26.. intervals (4 bytes each; when bFrameIntervalType is 0 the list is min, max, step, 12 bytes after byte 25).
  Refuses a frame whose width or height is 0, and a frame whose intervals run past its length.
  Refuses a class part whose length runs past its end, and a frame whose width or height is 0. The bench's file
  gives: MJPEG 1920x1080 at 30, 25, 20, 15, 10, 5 frames a second, etc. (the table of `in/camera-descriptors.md`);
  its test checks these values exactly, read from the bytes, not written as constants in the code.
- **host** H3, the frame arithmetic (`uvc_budget`): input: a frame's width, height and a frame interval (100 ns
  units), and a format's bytes-per-pixel (YUY2 is 2; MJPEG has no fixed size, so it is judged by the largest
  picture the frame descriptor says, `dwMaxVideoFrameBufferSize`, not by width times height). Answer: bytes a
  second, the frames a second (10,000,000 divided by the interval, rounded down). Refuses a zero interval, a width
  or height of 0, and a product over 2^31. Oracle: YUY2 640x480 at 30 a second is 18,432,000 (in
  `in/camera-descriptors.md`).
- **host** H4, the bytes a microframe an alternate gives (`uvc_budget`): input: the alternate's packet size and
  transactions a microframe (H1a). Answer: packet times transactions, the bytes a microframe. Refuses packet size
  0 on a non-zero alternate. Oracle: alternates 1 to 6 of the bench's camera give 128, 256, 800, 1600, 2400 and 3072
  bytes a microframe (from `in/camera-descriptors.md`: packet times transactions).
- **host** H5, the choice for two cameras (`uvc_budget`): input: for each camera, the list of its candidate
  (format, size, rate, alternate) with the bytes a second it needs and the bytes a microframe its alternate gives;
  the bus's bytes a microframe for video (V5; an input, not a constant); a rule for ties. Answer: for each camera
  one candidate, chosen by the CAPACITY TEST and the ORDER below. The units are bytes a microframe throughout.
  Each candidate has: R = the alternate's reserved bytes a microframe (H4; the alternate reserves this every
  microframe whatever the stream's mean rate, so R is what the bus is charged); M = the stream's mean bytes a
  microframe (its bytes a second, H3, divided by the microframes a second, which is 8,000 at interval 1 and
  8,000 divided by 2^(n-1) for an endpoint interval n). Alternate 0 is never a candidate.
  CAPACITY TEST (a candidate fits only if all three hold, checked in this order; the first that fails is its refusal):
  (i) R is at most the bus's bytes a microframe for video (V5, D2) minus the bytes a microframe already reserved
  by the earlier camera (0 for camera 1); (ii) M is at most R (the stream fits its own alternate); (iii) M is at
  most the bus's bytes a microframe for video minus the bytes already reserved (the same figure as (i), so it adds
  no new limit when R is the reservation; it is kept only so that a candidate whose mean rate exceeds the bus is
  refused by its rate, not by its reservation). Test (a) of the earlier draft, a bytes-a-second comparison
  with the bus, is withdrawn: it compared a mean rate with the bus and let an alternate reserve more than the bus.
  ORDER (a total order, so list position matters not): among fitting candidates prefer the largest M; then the
  smaller alternate number; then the smaller format index; then the smaller frame index. Camera 1 takes the first
  in that order. Camera 2 takes the first in that order among its candidates that fit against the bus minus the
  bytes a microframe camera 1 reserved (R of camera 1's choice, not its M); if none fits, the answer is the refusal
  "no room for camera 2" and camera 1 keeps its choice. A camera with no candidate at all is refused first (its own
  number). Each refusal its own number. Answers the chosen candidate per camera, or a refusal number.
  Oracle: the bench's camera (MJPEG 1920x1080 at 5 a second: 20,738,945 bytes a second, so M = 2,592 bytes a
  microframe; YUY2 at 5 a second: 20,736,000, M = 2,592) with a bus of 6,000 bytes a microframe (D2). Alternate 6
  reserves R = 3,072: camera 1 takes alternate 6 (3,072 is at most 6,000, and M is at most R). Camera 2 then has
  6,000 minus 3,072 = 2,928 bytes a microframe; alternate 6 (3,072) does not fit, alternate 5 (2,400) does, so
  camera 2 takes alternate 5. The answer must not be both at alternate 6 (6,144 is over 6,000). A second test with a bus of
  2,000 bytes a microframe: the alternates' R are 128, 256, 800, 1,600, 2,400, 3,072 (H4, alternates 1 to 6). Those
  with R at most 2,000 fit (alternates 1 to 4); alternates 5 and 6 are refused by (i). Among the fitting ones camera
  1 takes the largest M, which is the one whose stream rate is largest and is at most its R. The expected answer is
  computed from the H4 values in the test, not written from memory.
- **host** H6, the probe and commit block (`uvc_probe`): input: a 26-byte slice (the block the device answered, or
  the one to send), and the protocol version (1.00: 26 bytes; 1.10 and 1.50: 34 bytes; the block's length is the
  caller's). Writes a request block: bmHint (2 bytes), bFormatIndex, bFrameIndex, dwFrameInterval, the rest as
  the device gave it; fields little-endian. Reads an answer: the format and frame index the device chose, the
  interval, dwMaxVideoFrameSize and dwMaxPayloadTransferSize. Refusals: a block shorter than 26; a format or frame
  index of 0. H6 takes as input the one asked pair (format index, frame index, interval, the asked interval being the
  one H6 wrote), and compares the answer with that pair only: the answer's format and frame index must each equal
  the asked one or be one of the candidates the caller passes as a list (the list is an input, empty by default:
  the asked pair alone). An answer outside that set is refused. The interval rule is D3's. A request does not compare
  nothing: with an empty list, the answer's indices must equal the asked ones. Oracle: the field offsets of
  `in/uvc-tables.md` (0,2,3,4,8,10,12,14,16,18,22). Not checked against a camera: the answers are unknown.
- **host** H7, the payload header (`uvc_frame`): input: one payload's bytes and its count. Byte 0 is the header's
  length; it must be at least 2 and no more than the count (refused otherwise, and the payload is dropped). Byte 1
  is the flags: FID 0x01, EOF 0x02, PTS 0x04, SCR 0x08, ERR 0x40, EOH 0x80. The header's length is the offset of
  the payload's data. If PTS is set the header carries 4 more bytes; if SCR, 6 more; a header too short for its
  flags is refused. Answers: the FID, EOF, ERR bits, and the offset of the data. Refuses as above. Oracle: a
  hand-made payload of the class's table. Note the open point: the sizes of PTS and SCR and the minimum length
  are "session's memory" in `in/uvc-tables.md`; step M0 checks them.
- **host** H8, the picture (`uvc_frame`): input: the state of the picture being built (its bytes so far, its FID,
  whether it has begun (a FID-start seen: a payload with FID set to the current value after the picture was reset),
  whether it has ended (EOF seen), whether it is damaged), one payload from H7 (its FID, EOF, ERR bits, data bytes
  and count), the expected whole-picture size in bytes (the caller's; H3's bytes for uncompressed; 0 means MJPEG:
  count only, no size test), and the picture's room. Rules, in this order, first match wins:
  PICTURE STATE (the caller's): none (no picture held), begun (FID held, undelivered, not ended), ended (EOF seen,
  undelivered, not damaged), damaged (undelivered, a payload was refused into it), delivered (answered "whole"; kept
  only to refuse a repeat). A picture that is dropped is EMPTIED at the drop: its state becomes none, so it is
  answered once and never again. A delivered picture is kept until a new FID arrives (rule 3 empties it).
  The rules are disjoint: each payload meets exactly one, tried in this order, first match wins.
  (0) the state is delivered and the payload's FID equals the delivered picture's FID: dropped, reason 2; state
  unchanged. (A repeat of a whole picture is not handed up again.)
  Answer "dropped" with reason 2. A payload with another FID is not this rule: it goes to rule 2 with an empty held picture.
  (1) state none and the payload has ERR: nothing is held, so nothing is damaged; the payload is dropped. Answer
  "dropped" with reason 1. State stays none.
  (1a) state damaged and the payload's FID matches the damaged picture's FID: the payload is dropped, the picture
  stays damaged, with or without EOF. Answer "dropped" with reason 6. This rule comes before rules 4 and 5.
  (1b) state begun, ended or damaged, the payload's FID matches, and the payload has ERR: the picture is marked
  damaged and the payload is dropped. Answer "dropped" with reason 1. (A picture "begun" or "ended" is held; ERR
  damages it, it does not drop it.)
  (2) state none: the payload starts a picture (state: FID = payload's FID, begun; with EOF set, see (8)). Payload
  taken. Answer "not yet", or the picture's fate under (7)/(8).
  (3) state begun or damaged, and the payload's FID differs from the held picture's FID. The held picture is answered
  once by its fate and EMPTIED (state becomes none in the same call). (A state delivered with a payload of another
  FID is rule 3a below.)
  (3a) state delivered, the payload's FID differs from the delivered picture's: the delivered picture was answered
  when it was handed up, so it is EMPTIED with no answer (state becomes none in the same call); the payload is NOT
  consumed and is returned as "not taken", and rule 2 applies to it at the next call. This is the only way a
  delivered picture leaves the state, so every whole picture is handed up once and only once.
  For rule 3 (begun or damaged) the payload is NOT consumed: it is returned as "not taken" and the caller presents it
  again on the next call, where the state is none and rule 2 applies. So a call answers the old picture's fate, or
  one payload's effect, never both. The fate, complete:
  - state begun (FID held, not ended): "dropped" with reason 7 (old picture not ended; discarded).
  - state damaged: "dropped" with reason 6 (damaged earlier; discarded). A damaged picture was answered by no
    earlier call (only the payload that damaged it was dropped, with its own reason), so this is its one answer.
  A picture in state ended never reaches rule 3: rules (7) and (8) judge an ended picture in the call that ends it,
  and empty it there (whole: state delivered; dropped: state none). So rule 3 has exactly two answers, 7 and 6.
  Counting: every "dropped" answer is one dropped PAYLOAD with its reason. A dropped PICTURE is counted once, at its
  answer that empties it: rule 3 (reasons 6 or 7), or (7) and (8) when the picture was judged dropped (reasons 5 or
  6). A caller that counts pictures uses only those; one that counts payloads uses every "dropped" answer.
  (4) state ended (undelivered, not damaged, EOF seen) and the payload's FID matches: the payload contradicts the
  FID: the picture is marked damaged and the payload is dropped. Answer "dropped" with reason 2. NOTE: a picture is
  never held in state ended between calls: (7) and (8) leave a whole picture delivered and empty a dropped one. So rule 4 cannot fire
  with a state the caller holds; it is kept as the state a caller would see if it were handed one, and tested as
  such. A same-FID payload after a picture was emptied is rule 2 (a new picture starts), not a contradiction.
  (5) state begun or damaged cannot be "not begun", so a held picture always has its FID begun: rule 5 is the case
  "state none with a same-FID payload", which is rule 2 (the payload starts the picture). Rule 5 as a contradiction
  is withdrawn; reason 3 (contradicts FID before begin) is therefore never given. Kept in the numbers so that the
  reasons do not renumber: the tests assert that reason 3 is not produced.
  (6) same FID, begun, undelivered, not ended, not damaged, and the payload has no EOF: the payload's data is appended if it fits
  the room; if it does not fit, the picture is marked damaged and the payload is dropped. Answer "not yet" when the
  payload was appended.
  (7) same FID, begun, undelivered, not ended, not damaged, and the payload has EOF: its data is appended (if it fits the room,
  else damaged and dropped as in (6)), the picture is marked ended, and it is judged: whole only if not damaged and
  (expected size is 0 (MJPEG, count only) or the byte count equals the expected size). Answer "whole" with its byte
  count, else "dropped" with its reason number (damaged, or size wrong). A whole picture is marked DELIVERED at once.
  (8) a payload that starts a picture with EOF set (rule 2 with EOF; the payload is re-presented by rule 3 or 3a and
  then starts a picture by rule 2): it is the picture's only payload; its data is taken, the picture is marked ended, and it is judged by (7).
  Its answer is the picture's fate, never "not yet". Rule 6 is only for a payload without EOF. Rule 8 is reached only
  by a payload that starts a picture, so it cannot overlap rules 6 and 7, which need a begun picture.
  Rule 3 never consumes its payload: it answers the old picture's fate and the payload is re-presented (see rule 3),
  so no picture is marked DELIVERED without having been handed up.
  A DELIVERED picture is never answered again: a payload whose FID matches it is rule 0 (dropped, reason 2, state
  unchanged); a payload with a new FID is rule 3a, which empties it with no answer and returns the payload as "not
  taken". So the same whole picture is handed up once only, and a picture marked DELIVERED has been handed up.
  There is no third "out of order" rule: a payload whose FID does not match is rule 3, not a refusal (reading (c) is
  not used; rule 4 and rule 5 are the contradictions, and they are the only ones). Never writes past the room.
  The JPEG end marker is not checked here (the decoder's, D6). Answers: "whole" with byte count, "not yet", or
  "dropped" with a number (1 ERR, 2 contradicts FID after end or payload for a delivered picture, 3 contradicts FID
  before begin, 4 no room, 5 size wrong, 6 damaged earlier, 7 old picture not ended at a new FID). Reason 7 is the
  number the vet asked for, for the old picture discarded in rule 3. Pure: state is the caller's.
- **host** H9, the negotiation's order (`uvc_probe`): the list of steps a camera is taken through, as numbers: GET_INFO
  (a device is asked what it supports), PROBE set, PROBE get, COMMIT set; each answer's refusal is a number. Given
  the answers so far, answers the next step or the stop. Pure. Refuses an answer that does not match the step asked.
- **host** H10, the stream's test with recorded data (`tests/uvc/`): a test that feeds H7 and H8 a stream of
  payloads (a hand-made one from the class's rules, and a second from an independent writer in Python written from
  the class document, not from H7's output) and reads the picture out.

- **machine** M0, the numbers from the document: read the USB 2.0 and UVC 1.00 documents (or the Linux header
  as its oracle, `in/uvc-tables.md`) for the three items marked "from memory" in H1a, H3's interval rule, H4's
  per-microframe rule and the 80% periodic limit, and for the payload header's PTS/SCR sizes. Shown by: a host test
  whose expectations cite the document's section. This is host work with a document in hand: it is listed as
  machine only because it needs the document, which is not in the checkout. If the document is not obtainable,
  the three numbers stay "from memory" and the host tests carry that label.
- **machine** M1, the first read on the board, the one that would replace "not known": `usb` names the two cameras
  (already possible: the bench's maker/product is known), and a new command `usb uvc <place>` reads the whole
  configuration (V1, with room for 1,155 bytes, the layer's 1,024 decision D1 settled first) and prints its bytes,
  the way `usb read` prints. Shown by: the printed configuration equals `in/camera.descriptors.hex`, byte for byte,
  for the same model on the robot's hub. This needs the owner's yes for a board run (the brief).
- **machine** M2, the probe on the board: H6 writes PROBE (V3, the 26-byte data stage) and the camera's answer is
  printed. Shown by: the answer's format and frame indices are what H6 reads; the commit (COMMIT set) is accepted
  (no stall). This is the first thing that writes to a camera; it is safe in that the camera's stream is off.
- **machine** M3, isochronous in (V4): a ring of isochronous TRBs on endpoint 0x81 at alternate 1 (the smallest),
  started, picture bytes copied out, counted per microframe. Shown by: in QEMU, a `usb-kbd` is not isochronous, so
  QEMU needs a device with isochronous in (QEMU's `usb-camera`? from memory: QEMU has `usb-video` in some builds;
  not known here: check `-device help` as the first step of M3). If QEMU has none, the first shown is on the board,
  and the design says so. The line that would show it: the frame counter advances and the transfers' byte counts
  add up to the packets the endpoint's alternate gives per microframe.
- **machine** M4, a whole picture from a real camera: H7/H8 fed the bytes M3 copied out, a picture of 640x480 YUY2
  or MJPEG at its rate, counted by frame, whole pictures a second matching H3. Shown by: a picture file the
  checker (`python` on the host) reads: for YUY2, a width times height times 2 bytes; for MJPEG, the JPEG start and
  end markers (FF D8 ... FF D9). Machine: needs the board, and the owner's yes.
- **machine** M5, two cameras at once (H5's choice), on the board: both cameras on the hub, each at the alternate
  H5 gives, both sending. Shown by: both streams whole at their rates; a refusal shown when the choice does not fit
  (the second camera at alternate 6 with the first at 6).

- **decision** D1, the configuration's room. Recommendation: raise the layer's 1,024 to 4,096 bytes for a
  configuration (the bench's 1,155 is the reading; a camera with more interfaces would be cut at 4,096 and say so).
  Default: 1,024 stays for the serial and keyboard drivers, and the video class asks with room 4,096 once the layer
  supports it. Host work does not wait: H1 takes `total` as its input and the room is the caller's.
- **decision** D2, the bus budget for video. Recommendation: state the bus's bytes a microframe for video as one
  number in the budget part, default 6,000 (80% of 7,500, from memory, pending M0), and let the layer's measured free
  share replace it when measured. Host work does not wait: H5 takes the number as its input.
- **decision** D3, the device's changed answer to PROBE. Recommendation: accept the device's choice when it is one
  of the candidates asked (the device may lower the rate; UVC allows it), and refuse a choice not among them.
  Default (one rule, applied to every answer, whether the format and frame are unchanged or not): the answer's format
  index and frame index must both be among the candidates H6 was given (the asked pair, plus any list the caller
  passes: see H6), and its interval must be at least the asked interval
  (a lower-or-equal rate, a larger interval); anything else is refused, with its own number. An answer with the asked
  format and frame and a higher rate (a smaller interval) is refused. Host work does not wait: H6 returns the answer as data.
- **decision** D4, what "out of order" means for a picture: with no sequence number, the only contradiction left is
  H8's rule 4 (a same-FID payload into a held picture that has ended), which no held state reaches; a different FID
  is a new picture (rule 3 or 3a), never a refusal. "Out of order" as a separate rule is withdrawn. Recommendation: that. Default:
  as stated in H8. Host work does not wait.
- **decision** D5, whether to build the camera driver before the isochronous seam is built: recommendation no; the
  host parts (H1 to H10) and their tests can be built and judged with no change to the layer, and M1 only needs the
  configuration read, which the layer has once D1 is settled. Default: host first, then M1, then the layer's
  isochronous work (V2 to V4), owned by the layer's people.
- **decision** D6, MJPEG decoding: out of this round (the brief); recommendation: a later round, after a picture
  is seen whole (M4). Default: no decoding here.

## 5. What this design does not do, and what would show it wrong

**Does not.** It does not build anything, nor change the layer. It does not decode pictures. It does not take the
cameras' strings, their PROBE/COMMIT answers, or whether they send what they say: those are unread. It does not
rely on any number of a camera except as the bench's reading, and every host test that uses one takes it from the
descriptor bytes, not from a constant in the code. The isochronous transfer (V4) is designed as a seam only.

**Would show it wrong.**
- If a camera's configuration read on the board (M1) differs from `in/camera.descriptors.hex`, the bytes are not
  the same model's and the host parts' oracle is wrong: stop and redo H1 on the board's bytes.
- If M0's document gives a transaction-count rule different from H1a, or a bus limit other than 80% of 7,500 bits,
  H1a and H5 change; the budget examples in this document are then wrong.
- If the layer cannot schedule an isochronous transfer against the frame counter (M3), the stream cannot be
  delivered whole and the camera feature stops at the probe: the design says so and stops there.
- If H8's rules let a damaged picture through as whole (M4 finds a picture whose byte count is right but whose
  content is not), the rules for ERR and FID are wrong and the whole-picture test needs the JPEG markers or the
  frame's size from the probe, not the count.
- If a camera answers PROBE with a format or size that is not among its descriptor's (H6 refuses it), the descriptor
  reading is not the camera's: stop and read the camera's answers before going on.
