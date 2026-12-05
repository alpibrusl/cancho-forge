# The video class's host part, cut into steps (cut 5)

Made from `out/design.1.md` (design revision 4, with the answer `asks/vet.4-to-design.answer.md`), sections 3 and 4,
items H1 to H10. The design is not changed. `set/cut.tsv` holds the build order, the uses and the modules.

Modules: `uvc_desc`, `uvc_budget`, `uvc_probe`, `uvc_frame`. Each step adds functions to one module file, in build
order. Where a step takes a number that an earlier step gives, the caller passes it as a plain number: no call.

## 1. The steps

### 01. The packet's count: H1a (`uvc_desc`)
* Adds one function: a packet field (16 bits) in; the packet size (bits 10..0) and the transactions a microframe
  (bits 12..11 plus 1) out. Refusals, each its own number, in this order: size above 1,024; bits 12..11 = 3; a size of
  0 on an endpoint with a count. A count is 1 to 3 only.
* Uses: nothing.
* Risk: **low.** Bit arithmetic and three refusals. The two rules "from memory" are labels, to be checked in M0.

### 02. The streaming interface and its alternates: H1 (`uvc_desc`)
* Adds one function: the configuration's bytes and count in; answers the first video streaming interface's number,
  for each alternate 1..n its packet size and transactions (from 01), its endpoint's address, attributes and interval,
  and the class part's start and end. Refusals in the design's order: header refused (from `config_head`); a broken
  descriptor before the answer; no streaming interface. A cut configuration is refused only if the answer needs bytes
  past the cut.
* Uses: 01. Calls `desc_at` and `config_head` of `usb_desc` (in the checkout).
* Risk: **medium.** One walk with several refusals, a join of 01, and the class part's bounds. Kept as one function
  because the design gives one answer per call. Oracle: `in/camera.descriptors.hex`, interface 1, alternates 1..6.

### 03. The formats and frame sizes: H2 (`uvc_desc`)
* Adds one function: the configuration's bytes, and the class part's start and end (from 02) as numbers. Answers each
  format (subtype 0x04, 0x06) with its index, and each frame (0x05, 0x07) with: index, width, height,
  bFrameIntervalType, default interval, dwMaxVideoFrameBufferSize, and the intervals. Offsets are from memory, labelled
  to check in M0. Refusals: a class item of length under 3 or past the part's end; a frame with width or height 0; a
  frame before any format; a frame whose intervals run past its length.
* Uses: nothing (walks its own slice).
* Risk: **medium.** A nested walk with an output table. Layout from memory; the test reads the MJPEG 1920x1080 table.
  Kept whole: the design gives one answer.

### 04. The frame arithmetic: H3 (`uvc_budget`)
* Adds one function: a frame's width, height, interval (100 ns), the format's bytes a pixel (2 for YUY2); for MJPEG the
  frame's dwMaxVideoFrameBufferSize (from 03) is the size in. Answers bytes a second and frames a second. Refusals: zero
  interval; width or height 0; a product over 2^31.
* Uses: nothing.
* Risk: **low.** Arithmetic and three refusals. Oracle: YUY2 640x480 at 30 a second = 18,432,000.

### 05. The bytes a microframe an alternate gives: H4 (`uvc_budget`)
* Adds one function: packet size and transactions a microframe in (from 01); packet times transactions out. Refuses a
  packet size of 0 on a non-zero alternate.
* Uses: 01 (the values it is given come from 01; the function itself takes numbers).
* Risk: **low.** One multiplication, one refusal. Oracle: 128, 256, 800, 1600, 2400, 3072 for alternates 1 to 6.

### 06. One camera's choice: H5, first half (`uvc_budget`)
* Adds one function: one camera's candidates (each: its reserved bytes a microframe R (from 05), its mean bytes a
  microframe M (from 03/04), alternate number, format index, frame index) and the bus's bytes a microframe for video
  (V5, D2, an input) and the bytes a microframe already reserved by an earlier camera (0 for camera 1). A candidate
  fits when, in order: (i) R is at most the bus minus the reserved bytes; (ii) M is at most R; (iii) M is at most the
  bus minus the reserved bytes. Alternate 0 is never a candidate. Answers the one fitting candidate first in the total
  order: largest M; then smaller alternate; then smaller format index; then smaller frame index. Refusals, each its own
  number: an empty list; no candidate fits. The mean-rate test of the earlier draft (bytes a second against the bus) is
  withdrawn and not written.
* Uses: 04, 05 (the candidates' values are their results, given as numbers).
* Risk: **medium.** One function, a three-part capacity test, a total order. Not split: the design gives one choice
  rule per camera.

### 07. Two cameras together: H5, second half (`uvc_budget`)
* Adds one function: the two candidate lists and the bus number (D2, 6,000 as an input). Camera 1 is chosen by 06's
  function over the whole bus. Camera 2 takes, by 06's order, the first candidate of its list that fits against the bus
  minus camera 1's R (its reservation, not its mean rate); if none fits, the refusal "no room for camera 2" and camera 1
  keeps its choice. A camera with no candidate at all is refused first, with its own number.
* Uses: 06 (calls its choice function).
* Risk: **high.** A two-camera join, three refusals, the total order again. What lowers it: 06 is built and tested first,
  so this step adds only the join. The oracle: the bench camera at a bus of 6,000 bytes a microframe takes alternate 6
  (R 3,072) for camera 1 and alternate 5 (2,400) for camera 2; not both at alternate 6. If the builder fails twice, the
  split to try is "camera 2's first fitting candidate" (a loop with one refusal), then the join. The design does not state
  that split, so it is not made here.

### 08. The probe block, written: H6, first half (`uvc_probe`)
* Adds one function: a slice of 26 bytes (or 34 for protocol 1.10 or 1.50, the caller's length), the format index, the
  frame index and the interval asked for; writes the request block little-endian. Refusals: a block shorter than 26; a
  format or frame index of 0.
* Uses: nothing.
* Risk: **low to medium.** Field layout and byte order. Oracle: the offsets of `in/uvc-tables.md`.

### 09. The probe answer, read: H6, second half (`uvc_probe`)
* Adds one function: the answer's slice; the asked format index, frame index and interval; and the candidate list of
  format and frame index pairs the caller passes (may be empty). Answers the format index, frame index, interval,
  dwMaxVideoFrameSize and dwMaxPayloadTransferSize. Rule (D3): the answer's format index and frame index must each equal
  the asked one or be on the list; with an empty list the indices must equal the asked ones; the answer's interval must
  be at least the asked interval. Anything else refused with its own number, including a higher rate with the same format
  and frame. Refusal also: an answer shorter than 26.
* Uses: nothing (the asked values and the list are numbers).
* Risk: **medium.** One comparison rule more than 08, plus the list. D3 is settled in the design.

### 10. The negotiation's order: H9 (`uvc_probe`)
* Adds one function: given the answers so far, answers the next step (GET_INFO, PROBE set, PROBE get, COMMIT set, as
  numbers) or the stop; refuses an answer that does not match the step asked.
* Uses: nothing.
* Risk: **low.** A short fixed sequence with one check per answer.

### 11. The payload header: H7 (`uvc_frame`)
* Adds one function: one payload's bytes and count; answers the FID, EOF and ERR bits and the offset of the data. Byte 0
  is the header length (at least 2, no more than the count); byte 1 the flags (FID 0x01, EOF 0x02, PTS 0x04, SCR 0x08,
  ERR 0x40, EOH 0x80); PTS adds 4 bytes, SCR adds 6; a header too short for its flags is refused. The minimum and the
  PTS/SCR sizes are from memory, labelled, checked in M0.
* Uses: nothing.
* Risk: **medium.** Byte layout with several refusals. Kept whole because the answer is one record.

### 12. The picture's state, begun and appended: H8, part A (`uvc_frame`)
* Adds two functions over a state block the caller owns (FID held, state, bytes so far). The state is one of: none,
  begun, ended, damaged, delivered (as the design names them).
  (a) `begin`: a payload with a FID starts the picture (state begun, FID held). Used by rule 2.
  (b) `append`: the payload's data is appended if it fits the room; if not, the picture is marked damaged and the
  payload dropped; answers "not yet" when appended, "no room" otherwise.
  Neither tests or sets the delivered state; a dropped picture is emptied by the decision in 14, not here.
* Uses: 11 (the payload's FID, data offset and count, as numbers).
* Risk: **medium.** Two small functions over a state block. Split from 13 and 14 so each is built and tested alone.

### 13. The whole-picture test: H8, part B (`uvc_frame`)
* Adds one function: the picture's byte count, its damaged flag, and the expected whole-picture size (the caller's; 0 for
  MJPEG, count only); answers whole (true) or the reason number (5 size wrong, 6 damaged earlier). No state change.
* Uses: nothing (the byte count and flags are numbers).
* Risk: **low.** One test with two outcomes.

### 14. The picture's decision over a payload: H8, part C (`uvc_frame`)
* Adds one function: the state of the picture, one payload from 11 (FID, EOF, ERR, data, count), the expected size and the
  room. Applies H8's rules as the revised design orders them, first match wins, the rules disjoint:
  (0) state delivered, payload FID equals the delivered FID: dropped, reason 2, state unchanged;
  (1) state none and ERR set: nothing held; dropped, reason 1, state stays none;
  (1a) state damaged, FID matches: dropped, reason 6, stays damaged (before rules 4 and 5);
  (1b) state begun, ended or damaged, FID matches, ERR set: marked damaged, dropped, reason 1;
  (2) state none: begin with this payload, taken; answer "not yet", or the fate under (7)/(8);
  (3) state begun or damaged, FID differs: the held picture is answered once by its fate (begun: dropped 7; damaged:
      dropped 6) and EMPTIED (state none) in the same call; the payload is NOT consumed (answered "not taken");
  (3a) state delivered, FID differs: EMPTIED with no answer; the payload is NOT consumed ("not taken");
  (4) state ended with FID match: marked damaged, dropped, reason 2 (noted unreachable with a state the caller holds);
  (6) state begun, same FID, not ended, not damaged, no EOF: append, answer "not yet", or damaged and dropped reason 4
      when no room;
  (7) state begun, same FID, not ended, not damaged, EOF set: append (or damaged, dropped, reason 4), mark ended, judge
      with 13: whole marks DELIVERED at once; else dropped (5 size wrong, 6 damaged), state none;
  (8) state none with a payload that starts a picture with EOF set: data taken, ended, judged as (7).
  Rule 5 is withdrawn (reason 3 is never produced). Answers "whole" with byte count, "not yet", or "dropped" with its
  number. Never writes past the room. The JPEG end marker is not checked (D6). Pure: state is the caller's.
* Uses: 11 (the payload's FID, EOF, ERR, offset), 12 (begin, append), 13 (whole-picture test).
* Risk: **high.** Nine ordered outcomes, a DELIVERED state, the old-picture fate that does not consume its payload,
  a state emptied in the same call. What lowers it: the state functions and the whole test are built first (12, 13), so
  this step adds only the rule order; the oracle is a hand-made stream of payloads for each rule, with the answers
  stated, including rule 0, 1a, the rule 3 "not taken then re-presented" pair, and the rule 8 start with EOF. If the
  builder fails twice, the split to try is rule 3 (the change of FID, with the old picture's fate) as its own function,
  called by the rest. The design does not state that split, so it is not made here.

## 2. What is left out

Machine items and decisions are not cut. They are listed here with why.

- **M0** (numbers from the USB 2.0 and UVC documents): needs the document, which is not in the checkout. Its checks are
  folded into the host steps as labels (01, 03, 04, 05, 11); it has no step of its own.
- **M1** (the configuration read on the board, `usb uvc`): machine; needs the board and the owner's yes.
- **M2** (the probe on the board): machine; the first write to a camera. Needs the layer's data stage (V3).
- **M3** (isochronous in, V4): machine; the layer's own work, owned by the layer's people.
- **M4** (a whole picture from a real camera): machine; needs the board and the owner's yes.
- **M5** (two cameras at once on the board): machine; needs the board.
- **D1** (configuration room, 1,024 or 4,096): decision; the host steps take the room as a caller's input.
- **D2** (bus budget, 6,000 bytes a microframe): decision; an input to 06 and 07, not a constant.
- **D3** (device's changed PROBE answer): decision, settled in the design; implemented as step 09's rule.
- **D4** (out of order): decision; withdrawn as a rule, nothing to cut.
- **D5** (order of host, then board): decision; no step.
- **D6** (MJPEG decoding): decision; out of this round, no step.

## 3. What changed from cut 4, and why

The design answer changed H5 and H8. Made again:
- Step 06: its capacity test is the per-microframe three-part test (R, M, the remaining budget), not the withdrawn
  bytes-a-second test; the total order is unchanged.
- Step 07: camera 2 is judged against the bus minus camera 1's R, not its mean rate; the oracle is alternate 6 then 5.
- Step 12: the state names (none, begun, ended, damaged, delivered) are stated; dropping empties a picture.
- Step 14: the rule table is the revised one (0, 1, 1a, 1b, 2, 3, 3a, 4, 6, 7, 8); rule 3 empties the held picture and
  does not consume the payload; rule 5 is withdrawn; the risk and the split are unchanged.
- Set file: uses corrected (05 uses 01; 06 uses 04 and 05; 14 uses 11, 12 and 13, not 12 and 13 only).
Steps 01 to 05, 08 to 11 and 13 rest on nothing the answer changed and are kept as they were.

## Made again

- Step 06 (the capacity test), because of vet.4 question 1 and its answer.
- Step 07 (camera 2 against R), because of vet.4 question 1 and its answer.
- Step 12 (state names and emptying), because of vet.4 questions 2 and 4 and their answer.
- Step 14 (the rule table, rule 3 empties and does not consume, rule 5 withdrawn), because of vet.4 questions 2, 3 and 4
  and their answer.
- `set/cut.tsv`, the uses of 06 and 14, for the same reasons.
