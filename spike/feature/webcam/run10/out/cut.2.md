# The video class's host part, cut into steps (cut 2)

Made from `out/design.1.md` (design 1), sections 3 and 4, items H1 to H10, as the design now reads after the answer to
`asks/specify.1-to-design.md` (H8 rules 1 to 7, first match wins; the expected size as an input; D4). The design is
not changed. `set/cut.tsv` holds the same order.

Modules: `uvc_desc`, `uvc_budget`, `uvc_probe`, `uvc_frame`. Each step adds functions to one module file and imports
nothing but what it is named to call. Steps are built in the order below.

## 1. The steps

### 01. The packet's transaction count: H1a (`uvc_desc`)
* Adds one function: the endpoint's packet field (16 bits) to two numbers: packet size (bits 10..0) and transactions
  a microframe (bits 12..11 plus 1). Refusals: size above 1,024 for isochronous; transaction count 3 at a size under
  1,024 (both from memory, carried as labels, to be checked in M0).
* Uses: nothing.
* Risk: **low.** One function, bit arithmetic, two refusals. The "from memory" rules are labels, not decisions.

### 02. The configuration's video streaming interface and its alternates: H1 (`uvc_desc`)
* Adds one function: the configuration's bytes and count, answers the first video streaming interface's number and,
  for each alternate 1..n, its endpoint's address, attributes, packet size and interval. Refusals in the design's
  order: header refused (passed through from `config_head`); broken descriptor before the answer; no streaming
  interface. Oracle: `in/camera.descriptors.hex`, interface 1, alternates 1..6.
* Uses: 01 (packet size and transactions). Calls `desc_at` and `config_head` of `usb_desc` (in the checkout).
* Risk: **medium.** One walk with several refusals and a join of 01. Kept as one function because the design gives one
  answer per call. If the builder fails twice, the next cut would separate one alternate's endpoint read from the walk
  over alternates; the design does not state that split, so it is not made here.

### 03. The formats and sizes: H2 (`uvc_desc`)
* Adds one function: the configuration's bytes and the streaming interface's class part; answers each format (subtype
  0x04, 0x06) with its index and each frame (0x05, 0x07) with its index, width, height, default and frame intervals.
  Refusals: a class part whose length runs past its end; a frame with width or height 0.
* Uses: nothing (walks with the same descriptor rule on its own slice; does not call 02).
* Risk: **medium.** A nested walk with an output table. Oracle: the MJPEG 1920x1080 table, read from the bytes.

### 04. The frame arithmetic: H3 (`uvc_budget`)
* Adds one function: a frame's width, height, interval (100 ns), and the format's bytes a pixel (2 for YUY2; for MJPEG
  the frame's `dwMaxVideoFrameBufferSize` is the input instead); answers bytes a second and frames a second. Refusals:
  zero interval, width or height 0, product over 2^31.
* Uses: nothing.
* Risk: **low.** Arithmetic and three refusals. Oracle: YUY2 640x480 at 30 = 18,432,000.

### 05. The bytes a microframe an alternate gives: H4 (`uvc_budget`)
* Adds one function: packet size and transactions a microframe in; packet times transactions out; refuses packet size 0
  on a non-zero alternate.
* Uses: nothing (its inputs are numbers that 01 and 02 give; no call).
* Risk: **low.** One multiplication, one refusal. Oracle: 128, 256, 800, 1600, 2400, 3072 for alternates 1 to 6.

### 06. One camera's choice under the bus: H5, first half (`uvc_budget`)
* Adds one function: one camera's candidate list (each with bytes a second and bytes a microframe) and the bus's bytes a
  microframe for video (V5, an input); answers the one candidate with the most picture bytes a second that fits, tie
  rule: larger alternate share, then lower list index; refusal "no candidate" when the list is empty or none fits.
* Uses: nothing as a call (the microframe bytes are numbers from 05).
* Risk: **medium.** One function, ordered outcomes, a tie rule. Not split further: the design gives one choice rule per
  camera.

### 07. Two cameras together: H5, second half (`uvc_budget`)
* Adds one function: the two lists and the bus number (D2, 6,000 as an input). The first camera is chosen by 06's
  function; the second takes the lowest candidate of its list that fits what the first left; if none fits, refusal
  "no room for camera 2" and the first keeps its choice. A camera with no candidate is refused first, each refusal its
  own number.
* Uses: 06 (calls its choice function).
* Risk: **high.** Two-camera join, three refusals, an ordering rule. What lowers it: 06 is built and tested first, so
  this step adds only the join; the oracle is stated (two bench cameras at 6,000 bytes: not both at alternate 6). If the
  builder fails twice, the split to try is: a function for "the second camera's lowest fitting candidate" (a loop with one
  refusal), then the join. The design does not state that split, so it is not made here.

### 08. The probe and commit block, written: H6, first half (`uvc_probe`)
* Adds one function: a slice of 26 (or 34 for protocol 1.10/1.50), the format index, frame index and interval asked for;
  writes the request block little-endian (bmHint 2 bytes, bFormatIndex, bFrameIndex, dwFrameInterval, the rest as given).
  Refusals: block shorter than 26; format or frame index 0.
* Uses: nothing.
* Risk: **low to medium.** Field layout and byte order. Oracle: the offsets of `in/uvc-tables.md`.

### 09. The probe answer, read: H6, second half (`uvc_probe`)
* Adds one function: the answer's slice and the asked format and frame index; answers the format index, frame index,
  interval, dwMaxVideoFrameSize, dwMaxPayloadTransferSize. Refusals: answer shorter than 26; an answer whose format or
  frame is not the one asked is accepted only when the device chose a lower-or-equal rate (D3), else refused.
* Uses: nothing (takes the asked values as numbers, not 08's function).
* Risk: **medium.** One comparison rule more than 08. D3 is settled in the design.

### 10. The negotiation's order: H9 (`uvc_probe`)
* Adds one function: given the answers so far, answers the next step (GET_INFO, PROBE set, PROBE get, COMMIT set, as
  numbers) or the stop; refuses an answer that does not match the step asked.
* Uses: nothing.
* Risk: **low.** A short fixed sequence with one check per answer.

### 11. The payload header: H7 (`uvc_frame`)
* Adds one function: one payload's bytes and count; answers the FID, EOF and ERR bits and the offset of the data. Byte 0
  is the header length (at least 2, no more than the count); byte 1 the flags (FID 0x01, EOF 0x02, PTS 0x04, SCR 0x08,
  ERR 0x40, EOH 0x80); PTS adds 4 bytes, SCR adds 6; a header too short for its flags is refused.
* Uses: nothing.
* Risk: **medium.** Byte layout with several refusals. The PTS, SCR and minimum sizes are "session's memory" in
  `in/uvc-tables.md`; M0 checks them. The function is kept whole because the answer is one record.

### 12. The picture's state, begun and appended: H8, part A (`uvc_frame`)
* Adds two functions. (a) `begin`: a payload with a FID starts the picture (state: FID held, begun), given the state and
  the payload's FID. (b) `append`: a payload's data is appended to the picture if it fits the room, else the picture is
  marked damaged and the payload dropped; answers "not yet" when appended, "no room" otherwise. These are H8's rules 2
  and 6 in their own functions, the state as the caller's block of numbers.
* Uses: 11 (the payload's FID, data offset and count, as numbers).
* Risk: **medium.** Two small functions over a state block. Split from 13 and 14 so that the append and the start are
  built and tested on their own.

### 13. The whole-picture test: H8, part B (`uvc_frame`)
* Adds one function: the picture's byte count, its damaged flag, and the expected whole-picture size (the caller's:
  H3's bytes for uncompressed; 0 for MJPEG, count only); answers whole (true) or the reason number (5 size wrong, 6
  damaged earlier). This is the test of rule 7, with no state change.
* Uses: nothing (the byte count and flags are numbers).
* Risk: **low.** One test with two outcomes.

### 14. The picture's decision over a payload: H8, part C (`uvc_frame`)
* Adds one function: the state of the picture, one payload from 11 (FID, EOF, ERR, data and count), the expected size, and
  the room. Applies H8's rules 1 to 7 in order, first match wins, using 12's functions and 13's test; answers "whole" with
  the byte count, "not yet", or "dropped" with its number (1 ERR, 2 contradicts FID after end, 3 contradicts FID before
  begin, 4 no room, 5 size wrong, 6 damaged earlier). Rule 3 (a different FID): the old picture is delivered only if it
  has ended and is whole, else dropped; the new picture starts with this payload. Never writes past the room. The JPEG
  end marker is not checked here (D6).
* Uses: 12 (begin, append), 13 (whole-picture test).
* Risk: **high.** Seven ordered rules, a state block, and the old-picture fate. What lowers it: the state's functions
  and the whole test are built first (12, 13), so this step adds only the rule order; the oracle is a hand-made stream
  of payloads for each of the seven rules, with the answers stated. If the builder fails twice, the split to try is
  rule 3 (the change of FID, with the old picture's fate) as its own function, called by the rest. The design does not
  state that split, so it is not made here.

## 2. What is left out

Machine items and decisions are not cut. They are listed here with why.

- **M0** (numbers from the USB 2.0 and UVC documents): needs the document, which is not in the checkout. Its checks are
  folded into the host steps as labels (01, 04, 05, 11); it has no step of its own.
- **M1** (the configuration read on the board, `usb uvc`): machine; needs the board and the owner's yes.
- **M2** (the probe on the board): machine; the first write to a camera. Needs the layer's data stage (V3).
- **M3** (isochronous in, V4): machine; the layer's isochronous work, owned by the layer's people. Not designed here.
- **M4** (a whole picture from a real camera): machine; needs the board.
- **M5** (two cameras at once): machine; needs the board.
- **H10** (the stream's test with recorded data, `tests/uvc/`): a test, not a module function. It is written after steps
  11 to 14 by the test stage, from the Python writer's stream. It is not a builder step because it adds no function.
- **D1** (configuration room, 1,024 to 4,096): decision; the host steps take the total and the room as inputs, so no step
  waits for it.
- **D2** (bus budget, 6,000 bytes a microframe): decision; step 06 and 07 take the number as an input.
- **D3** (the device's changed PROBE answer): decision, settled in the design; applied in step 09.
- **D4** (what "out of order" means): decision, settled by the answer and in the design; applied in steps 12 to 14. No
  separate out-of-order rule exists.
- **D5** (host first, then M1, then the isochronous seam): decision; this cut is the host-first part.
- **D6** (MJPEG decoding): out of this round; no step decodes.
- **V1 to V5** (the layer's seam): machine, owned by the layer's people; the host steps take their numbers as inputs.
