# The video class's host part, cut into steps (cut 3)

Made from `out/design.1.md` (design revision 2, the answer to `asks/vet.1-to-design.md`), sections 3 and 4, items H1 to H10.
The design is not changed. `set/cut.tsv` holds the build order, the uses and the modules.

Modules: `uvc_desc`, `uvc_budget`, `uvc_probe`, `uvc_frame`. Each step adds functions to one module file. Steps are built in
the order below. Where a step takes a number that an earlier step gives, the caller passes it as a plain number: no call.

## 1. The steps

### 01. The packet's count: H1a (`uvc_desc`)
* Adds one function: a packet field (16 bits) in; the packet size (bits 10..0) and the transactions a microframe (bits
  12..11 plus 1) out. Refusals, each its own number, in this order: size above 1,024 (from memory); bits 12..11 = 3, a count
  of 4, reserved (from memory); a size of 0 on an endpoint with a count. A count is 1 to 3 only.
* Uses: nothing.
* Risk: **low.** Bit arithmetic and three refusals. The two rules "from memory" are labels, to be checked in M0.

### 02. The streaming interface and its alternates: H1 (`uvc_desc`)
* Adds one function: the configuration's bytes and count in; answers the first video streaming interface's number, for each
  alternate 1..n its packet size and transactions (from 01), its endpoint's address and attributes and interval, and the
  class part's start and end (the byte after the 9-byte interface descriptor; the end is the first endpoint descriptor, or
  the next type 4 interface descriptor, or the configuration's end). Refusals in the design's order: header refused (passed
  through from `config_head`); a broken descriptor before the answer; no streaming interface.
* Uses: 01 (packet size and transactions, as numbers the function computes by 01's rule). Calls `desc_at` and `config_head`
  of `usb_desc` (in the checkout).
* Risk: **medium.** One walk with several refusals, a join of 01, and the class part's bounds. Kept as one function because
  the design gives one answer per call. Oracle: `in/camera.descriptors.hex`, interface 1, alternates 1..6, and the class
  part's bounds from the same bytes.

### 03. The formats and frame sizes: H2 (`uvc_desc`)
* Adds one function: the configuration's bytes, and the class part's start and end (from 02) in as numbers. Answers each
  format (subtype 0x04, 0x06) with its index, and each frame (0x05, 0x07) with: index (byte 3), width (5..6), height (7..8),
  bFrameIntervalType (25), default interval (21..24), the maximum buffer dwMaxVideoFrameBufferSize (17..20), and the intervals
  from byte 26 (4 bytes each; with type 0 the min, max, step). The offsets are from memory, labelled to check in M0 against
  UVC 1.00 section 3.9. Refusals: a class item whose length is under 3 or runs past the part's end; a frame with width or
  height 0; a frame before any format; a frame whose intervals run past its length.
* Uses: nothing (it walks its own slice with the same rule; no call to 02).
* Risk: **medium.** A nested walk with an output table of several numbers per frame. The layout is from memory: the step's
  test reads the bytes of the MJPEG 1920x1080 table, and M0 checks the offsets. Kept whole: the design gives one answer.

### 04. The frame arithmetic: H3 (`uvc_budget`)
* Adds one function: a frame's width, height, interval (100 ns), and the format's bytes a pixel (2 for YUY2); for MJPEG the
  frame's dwMaxVideoFrameBufferSize (from 03) is the size in. Answers bytes a second and frames a second (10,000,000 divided
  by the interval, rounded down). Refusals: zero interval; width or height 0; a product over 2^31.
* Uses: nothing.
* Risk: **low.** Arithmetic and three refusals. Oracle: YUY2 640x480 at 30 a second = 18,432,000.

### 05. The bytes a microframe an alternate gives: H4 (`uvc_budget`)
* Adds one function: packet size and transactions a microframe in (from 01); packet times transactions out. Refuses a packet
  size of 0 on a non-zero alternate.
* Uses: nothing (numbers, no call).
* Risk: **low.** One multiplication, one refusal. Oracle: 128, 256, 800, 1600, 2400, 3072 for alternates 1 to 6.

### 06. One camera's choice: H5, first half (`uvc_budget`)
* Adds one function: one camera's candidates (each: bytes a second, bytes a microframe, alternate number, format index, frame
  index, the endpoint's interval) and the bus's bytes a microframe for video (V5, an input). Answers the one candidate that
  is first in the total order and fits the capacity test: fits when its bytes a second is at most the bus's video bytes a
  second (the bus number times 8,000 microframes a second at interval 1; divided by 2^(interval-1) for interval n), and at
  most its alternate's bytes a microframe times the same microframes a second. Alternate 0 is never a candidate. Total order:
  largest bytes a second; then smaller alternate number; then smaller format index; then smaller frame index. Refusals: an
  empty list (its own number); no candidate fits (its own number).
* Uses: nothing as a call (the candidates' numbers come from 03, 04 and 05).
* Risk: **medium.** One function, a capacity test with two parts, a total order. Not split: the design gives one choice rule
  per camera.

### 07. Two cameras together: H5, second half (`uvc_budget`)
* Adds one function: the two candidate lists and the bus number (D2, 6,000 as an input). Camera 1 is chosen by 06's function
  over the whole bus. Camera 2 takes, by 06's total order, the first candidate of its list that fits against the bus minus
  camera 1's bytes a second; if none fits, the answer is the refusal "no room for camera 2" and camera 1 keeps its choice. A
  camera with no candidate at all is refused first, with its own number.
* Uses: 06 (calls its choice function).
* Risk: **high.** A two-camera join, three refusals, the total order again. What lowers it: 06 is built and tested first, so
  this step adds only the join. The oracle: the two bench cameras at a bus of 6,000 bytes a microframe must not both be at
  alternate 6. If the builder fails twice, the split to try is a function "camera 2's first fitting candidate" (a loop with
  one refusal), then the join. The design does not state that split, so it is not made here.

### 08. The probe block, written: H6, first half (`uvc_probe`)
* Adds one function: a slice of 26 bytes (or 34 for protocol 1.10 or 1.50, the caller's length), the format index, the frame
  index and the interval asked for; writes the request block little-endian (bmHint 2 bytes, bFormatIndex, bFrameIndex,
  dwFrameInterval, the rest as given). Refusals: a block shorter than 26; a format or frame index of 0.
* Uses: nothing.
* Risk: **low to medium.** Field layout and byte order. Oracle: the offsets of `in/uvc-tables.md`.

### 09. The probe answer, read: H6, second half (`uvc_probe`)
* Adds one function: the answer's slice and the asked format index, frame index and interval (as numbers). Answers the
  format index, frame index, interval, dwMaxVideoFrameSize and dwMaxPayloadTransferSize. One rule (D3): the answer's format
  index and frame index must both be the asked ones, or ones among the candidates asked (the caller gives them as numbers),
  and its interval must be at least the asked interval (lower or equal rate). Anything else is refused, with its own number,
  including a higher rate with the same format and frame. Refusals also: an answer shorter than 26.
* Uses: nothing (the asked values are numbers, not 08's function).
* Risk: **medium.** One comparison rule more than 08. D3 is settled in the design and the answer.

### 10. The negotiation's order: H9 (`uvc_probe`)
* Adds one function: given the answers so far, answers the next step (GET_INFO, PROBE set, PROBE get, COMMIT set, as numbers)
  or the stop; refuses an answer that does not match the step asked.
* Uses: nothing.
* Risk: **low.** A short fixed sequence with one check per answer.

### 11. The payload header: H7 (`uvc_frame`)
* Adds one function: one payload's bytes and count; answers the FID, EOF and ERR bits and the offset of the data. Byte 0 is
  the header length (at least 2, no more than the count); byte 1 the flags (FID 0x01, EOF 0x02, PTS 0x04, SCR 0x08, ERR 0x40,
  EOH 0x80); PTS adds 4 bytes, SCR adds 6; a header too short for its flags is refused. The minimum and the PTS/SCR sizes are
  from memory, labelled, checked in M0.
* Uses: nothing.
* Risk: **medium.** Byte layout with several refusals. Kept whole because the answer is one record.

### 12. The picture's state, begun and appended: H8, part A (`uvc_frame`)
* Adds two functions over a state block the caller owns (FID held, begun, ended, damaged, DELIVERED, bytes so far).
  (a) `begin`: a payload with a FID starts the picture (state: FID held, begun). (b) `append`: the payload's data is appended
  if it fits the room; if not, the picture is marked damaged and the payload dropped; answers "not yet" when appended, "no
  room" otherwise. These are H8's rules 2 and 6 as functions, and they carry the new DELIVERED flag as a state word (set by
  step 14, never cleared here).
* Uses: 11 (the payload's FID, data offset and count, as numbers).
* Risk: **medium.** Two small functions over a state block. Split from 13 and 14 so each is built and tested alone.

### 13. The whole-picture test: H8, part B (`uvc_frame`)
* Adds one function: the picture's byte count, its damaged flag, and the expected whole-picture size (the caller's: H3's
  bytes for uncompressed; 0 for MJPEG, count only); answers whole (true) or the reason number (5 size wrong, 6 damaged
  earlier). This is the test of rule 7, with no state change.
* Uses: nothing (the byte count and flags are numbers).
* Risk: **low.** One test with two outcomes.

### 14. The picture's decision over a payload: H8, part C (`uvc_frame`)
* Adds one function: the state of the picture, one payload from 11 (FID, EOF, ERR, data, count), the expected size and the
  room. Applies H8's rules 1 to 8 as the design now orders them, first match wins: (1) ERR set: damaged, dropped; (2) the
  picture not begun and no FID held: begin; (3) a different FID: the old picture is delivered (whole, not yet delivered: marked
  DELIVERED) only if ended and whole, else dropped; the new picture begins with this payload; (4) same FID after EOF or a
  DELIVERED picture: contradicts, damaged, dropped; (5) same FID before begin: contradicts, damaged, dropped; (6) same FID,
  begun, not ended, no EOF: append, "not yet"; (7) same FID, begun, not ended, EOF set: append, mark ended, judge with 13,
  whole marks DELIVERED; (8) a payload that starts a picture with EOF set: its data taken, marked ended, judged by 13. Answers
  "whole" with its byte count, "not yet", or "dropped" with its number (1 ERR, 2 contradicts FID after end, 3 contradicts
  FID before begin, 4 no room, 5 size wrong, 6 damaged earlier). Never writes past the room. The JPEG end marker is not
  checked here (D6).
* Uses: 12 (begin, append), 13 (whole-picture test). Rule 8 is judged right after the begin of rules 2 and 3, so it has no
  separate function.
* Risk: **high.** Eight ordered rules, a state block with a DELIVERED flag, and the old-picture fate. What lowers it: the
  state's functions and the whole test are built first (12, 13), so this step adds only the rule order; the oracle is a
  hand-made stream of payloads for each rule, with the answers stated, including the rule 6 against rule 7 split and the
  rule 8 start with EOF. If the builder fails twice, the split to try is rule 3 (the change of FID, with the old picture's
  fate) as its own function, called by the rest. The design does not state that split, so it is not made here.

## 2. What is left out

Machine items and decisions are not cut. They are listed here with why.

- **M0** (numbers from the USB 2.0 and UVC documents): needs the document, which is not in the checkout. Its checks are folded
  into the host steps as labels (01, 03, 04, 05, 11); it has no step of its own.
- **M1** (the configuration read on the board, `usb uvc`): machine; needs the board and the owner's yes.
- **M2** (the probe on the board): machine; the first write to a camera. Needs the layer's data stage (V3).
- **M3** (isochronous in, V4): machine; the layer's isochronous work, owned by the layer's people. Not designed here.
- **M4** (a whole picture from a real camera): machine; needs the board.
- **M5** (two cameras at once): machine; needs the board.
- **H10** (the stream's test with recorded data, `tests/uvc/`): a test, not a module function. Written after steps 11 to 14 by
  the test stage, from the Python writer's stream. It adds no function, so it is not a builder step.
- **D1** (configuration room, 1,024 to 4,096): decision; the host steps take the total and the room as inputs, so no step waits.
- **D2** (bus budget, 6,000 bytes a microframe): decision; steps 06 and 07 take the number as an input.
- **D3** (the device's changed PROBE answer): decision, settled in the design and the answer; applied in step 09.
- **D4** (what "out of order" means): decision, settled; applied in steps 12 to 14. No separate out-of-order rule exists.
- **D5** (host first, then M1, then the isochronous seam): decision; this cut is the host-first part.
- **D6** (MJPEG decoding): out of this round; no step decodes.
- **V1 to V5** (the layer's seam): machine, owned by the layer's people; the host steps take their numbers as inputs.

## 3. What changed from cut 2

- Step 01: its refusals now follow the answer to the vet: size above 1,024, count 4 (bits 12..11 = 3), size 0 with a count.
  The "transaction count 3 at a size under 1,024" refusal is gone.
- Step 02: now also answers the class part's start and end (the design's H2 input), so step 03 has its bounds.
- Step 03: the frame layout is the design's, with dwMaxVideoFrameBufferSize as an output (for step 04's MJPEG input) and the
  byte-25 gap closed; the frame's offsets are labelled from memory.
- Step 04: MJPEG takes dwMaxVideoFrameBufferSize (from 03), not width times height.
- Step 06: the capacity test and the total order replace the list-position rule; the tie rule is the design's.
- Step 07: camera 2 takes the first candidate in the same total order among those that fit the bus minus camera 1's choice.
- Steps 08 to 09: D3 is one rule (format and frame among those asked, interval at least the asked one).
- Steps 12 to 14: the H8 rules are the revised 1 to 8 (rules 6 and 7 disjoint; rule 8 for a picture-start with EOF; the
  DELIVERED state). Step 14 is still high, with the same fallback split.
- The module of each step and the uses are in `set/cut.tsv` (unchanged from cut 2: 03 and 09 use nothing by call, as before).

## 4. Risks, together

| risk | steps |
|---|---|
| low | 01, 04, 05, 10, 13 |
| low to medium | 08 |
| medium | 02, 03, 06, 09, 11, 12 |
| high | 07, 14 |

None measured.

## 5. Question to Design

None. The design's revised rules are precise enough to cut as above; the question of cut 2 that the vet raised is answered in
the design and in its answer.

## Made again

Made again because of the `because` pair (`asks/vet.1-to-design.md`, answered `changed: yes`): the answer changed the design's
H1a (the refusals; no "under 1,024"), H2 (the class part's bounds, the layer's dwMaxVideoFrameBufferSize, the frame layout with
its offsets), H3's MJPEG input, H5 (the capacity test and the total order), H8 (rules 6, 7 and 8 disjoint, the DELIVERED state),
and D3 (one rule). The parts of cut 2 that rested on those were made again: steps 01, 02, 03, 04, 06, 07, 09, 12, 13 and 14.
Steps 05, 08, 10 and 11 rest on nothing the answer changed (the packet arithmetic is in 01; 08's block layout and 10's
sequence are unchanged), so they are kept as they were. The `set/cut.tsv` is unchanged, as the uses are unchanged.
