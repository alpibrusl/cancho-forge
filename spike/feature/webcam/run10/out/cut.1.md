# The video class's host part, cut into steps (cut 1)

Made from `out/design.1.md` (design 1), sections 3 and 4, the host items H1 to H10. Machine items and decisions
are not cut (see the last part). The design is not changed. Names, signatures and rules are the design's; this
cut adds only the order and the split points. `set/cut.tsv` holds the same order for `forge feature check`.

Modules: `uvc_desc`, `uvc_budget`, `uvc_probe`, `uvc_frame`. Each step is one request to add one or more
functions to one module file; none imports anything but the caller's named modules (`usb_desc` for the walk, used
by step 02 and 03 only if Specify makes that a call; see the note on 02).

## 1. The steps

### 01. The packet's transaction count — H1a (`uvc_desc`)
* Adds one function that takes a packet field (the 16-bit endpoint packet bytes as a number) and answers two
  numbers: the packet size (bits 10..0) and the transactions a microframe (bits 12..11 plus 1), refusing a size
  above 1,024 for isochronous (from memory, to be checked in M0; the refusal is a number).
* Needs: nothing.
* Risk: **low.** One function, bit arithmetic, two refusals. The rule "from memory" is carried as a label, not a
  decision.

### 02. The configuration's video streaming interface and its alternates — H1 (`uvc_desc`)
* Adds one function: input the configuration's bytes and their count (from `config_head`), answers the first
  video streaming interface's number and, for each alternate (1..n), its endpoint's address, attributes, packet
  size and interval; refusals as the design lists, in its order (header passed through; broken descriptor; no
  streaming interface). Uses 01 for the packet's size and transactions.
* Needs: 01. Calls `desc_at` and `config_head` of `usb_desc` (already in the checkout; the request says so).
* Risk: **medium.** One walk with several refusals and a join of 01. Kept as one function because the design
  gives one answer per call; the alternates' table is written into a slice the caller owns, so the shape of the
  answer must be stated exactly in the request. Oracle: the bench's 1,155 bytes (`in/camera.descriptors.hex`).
* If the builder fails twice, the next cut would separate the endpoint read (one alternate, with its refusals)
  from the walk over alternates. The design does not state that split, so it is not made here.

### 03. The formats and sizes — H2 (`uvc_desc`)
* Adds one function: input the configuration's bytes and the streaming interface's class-specific part (the
  bytes between its descriptor and its first endpoint); answers, for each format (subtype 0x04, 0x06) its index
  and for each frame (0x05, 0x07) its index, width, height, default and frame intervals; refusals: a class part
  whose length runs past its end; a frame with width or height 0.
* Needs: nothing (it walks with the same descriptor rule but does not call 02; it reads its own slice).
* Risk: **medium.** A nested walk of the class part with an output table. Oracle: the bench's MJPEG 1920x1080
  table, checked from the bytes, not written as constants.

### 04. The frame arithmetic — H3 (`uvc_budget`)
* Adds one function: a frame's width, height, a frame interval (100 ns units), a format's bytes a pixel (2 for
  YUY2; for MJPEG the frame's maximum buffer size instead, as the design says); answers bytes a second and frames
  a second (10,000,000 divided by the interval, rounded down); refusals: zero interval, width or height 0, a
  product over 2^31.
* Needs: nothing.
* Risk: **low.** One function, arithmetic and three refusals. Oracle: YUY2 640x480 at 30 a second = 18,432,000.

### 05. The bytes a microframe an alternate gives — H4 (`uvc_budget`)
* Adds one function: an alternate's packet size and transactions a microframe; answers packet size times
  transactions; refuses packet size 0 on a non-zero alternate.
* Needs: nothing (its inputs are numbers that 02 answers; no call).
* Risk: **low.** One multiplication and one refusal. Oracle: 128, 256, 800, 1600, 2400, 3072 for alternates 1 to 6.

### 06. One camera's choice under the bus — H5, first half (`uvc_budget`)
* Adds one function: for one camera, its list of candidates (each with its bytes a second and its bytes a
  microframe, the latter from 05's answer), and the bus's bytes a microframe left for video (V5, an input);
  answers the one candidate with the most picture bytes a second that fits, with the tie rule (larger alternate
  share, then the lower index of the list), or a refusal "no candidate" when the list is empty or none fits.
* Needs: nothing as a call (05's answer is an input number).
* Risk: **medium.** One function, ordered outcomes, a tie rule. Not split further: the design gives one choice
  rule per camera.

### 07. Two cameras together — H5, second half (`uvc_budget`)
* Adds one function: the two cameras' lists, the bus's number (D2, default 6,000 as an input); the first camera
  is chosen by 06's function; the second is given the lowest candidate of its list that fits what the first left;
  if none fits, the refusal "no room for camera 2" and the first keeps its choice; a camera with no candidate is
  refused first, each refusal its own number.
* Needs: 06 (calls its choice function).
* Risk: **high.** Two-camera join with three refusals and an ordering rule ("refused first"). What lowers it: 06
  is built and tested first, so this step only adds the join; the oracle is stated (two bench cameras, 6,000
  bytes: not both at alternate 6). If the builder fails twice, the split to try is: a function for "the second
  camera's lowest fitting candidate" (a loop with one refusal) and the join (the first and the second with the
  refusals). The design does not state that split, so it is not made here.

### 08. The probe and commit block, written — H6, first half (`uvc_probe`)
* Adds one function: input a slice of 26 (or 34, by protocol version 1.00 or 1.10/1.50), the format index, frame
  index and interval to ask for; writes the request block (bmHint 2 bytes, bFormatIndex, bFrameIndex,
  dwFrameInterval, the rest as the device gave it), little-endian; refusals: a block shorter than 26; a format or
  frame index of 0.
* Needs: nothing.
* Risk: **low to medium.** Field layout with byte-order, and the length rule. Oracle: the offsets of
  `in/uvc-tables.md` (0, 2, 3, 4, 8, 10, 12, 14, 16, 18, 22).

### 09. The probe answer, read — H6, second half (`uvc_probe`)
* Adds one function: input the answer's slice and what was asked (the format and frame index); answers the
  format index, frame index, interval, dwMaxVideoFrameSize, dwMaxPayloadTransferSize; refusals: answer shorter
  than 26; an answer whose format or frame is not the one asked, per D3, accepted only when the device chose a
  lower-or-equal rate, else refused.
* Needs: nothing (it takes the asked values as numbers, not 08's function).
* Risk: **medium.** The D3 rule is a comparison of the interval with the asked one; one refusal more than 08.
  Settled in the design, not left open; the request states D3's default.

### 10. The negotiation's order — H9 (`uvc_probe`)
* Adds one function: given the answers so far (a list of step numbers and their refusals), answers the next step
  (GET_INFO, PROBE set, PROBE get, COMMIT set, as numbers) or the stop; refuses an answer that does not match the
  step asked.
* Needs: nothing.
* Risk: **low.** A short fixed sequence with one check per answer.

### 11. The payload header — H7 (`uvc_frame`)
* Adds one function: input one payload's bytes and its count; answers the FID, EOF and ERR bits and the offset of
  the data; refusals: header length under 2 or over the count; a header too short for its flags (PTS 4 more,
  SCR 6 more). The sizes 4 and 6 and the minimum 2 are the design's "session's memory", checked in M0; they are
  stated as the design gives them, with the label.
* Needs: nothing.
* Risk: **medium.** Several refusals and two conditional sizes; no join.

### 12. The picture being built — H8 (`uvc_frame`)
* Adds one function: input the picture's state (its bytes so far, the FID last seen, whether begun) and one
  payload's bytes (from 11's header reading); the rules in their order (ERR drops and damages; a new FID starts a
  new picture, delivering the old only if it ended with EOF; a payload before any FID start is dropped; EOF ends
  and the picture is whole only at the frame's expected size; out-of-order is FID contradiction, D4); never writes
  past the room; answers a whole picture (its byte count), "not yet", or "dropped" with a number.
* Needs: 11 (calls its header reading).
* Risk: **high.** One function, the most rules in the stream part (ordered: damaged, new picture, before-start,
  EOF size, room), joins 11, and the picture state is a value it returns. What lowers it: 11 built first; the
  rules are numbered in the design and the request copies that order; the whole-picture size is stated (H3's
  bytes for YUY2; for MJPEG the count only, JPEG end marker checked later, not here). If the builder fails twice,
  the split to try is: "update the state for one payload" (ERR, FID, room) and "decide EOF" (the size test) as two
  functions. The design gives one answer, so this is not split here.

## 2. The risks, together

| risk | steps |
|---|---|
| low | 01, 04, 05, 08 (low to medium), 10 |
| medium | 02, 03, 06, 09, 11 |
| high | 07, 12 |

None measured. The two high steps are the two joins (07 over 06; 12 over 11), each built after its
helper, each with a named split if it fails twice.

## 3. Left out (not built by the builder)

- **M0**, the numbers from the USB 2.0 and UVC 1.00 documents (machine: needs the document, not in the
  checkout). Left out: the host tests of 01, 05, 07 and 11 carry the "from memory" labels until it is done.
- **M1** to **M5**, the board and QEMU work (machine: the first camera read, probe on the board, isochronous
  transfer, a whole picture, two cameras). Left out: each needs a board and the owner's yes.
- **V1 to V5**, the layer's changes (configuration copy with room, configure with alternate, data stage of 26
  bytes both ways, isochronous ring, per-microframe bytes). Left out: changes to the layer's code, owned by the
  layer's people (machine).
- **H10**, the stream test with recorded data from an independent Python writer. Left out: it needs a Python
  program written from the class document and recorded bytes, which a builder request does not give; it is a
  test to write after 12, not a step.
- **D1** (the configuration's room, 1,024 or 4,096): decision. Left out. The host steps take the room as the
  caller's input, so no step waits on it.
- **D2** (the bus budget for video, default 6,000): decision. Left out. Step 07 takes it as an input number.
- **D3** (the device's changed PROBE answer, default: accept lower-or-equal rate): decision. Left out, but its
  default is written into step 09 because the design gives it as the default.
- **D4** (out of order, default: FID contradiction drops and damages): decision. Left out, default written into 12.
- **D5** (host first, then M1, then the layer's isochronous work): decision. Left out; it sets the order of
  this cut and is followed.
- **D6** (MJPEG decoding): decision, out of this round. Left out.

Nothing is asked of Design: every host item could be cut as stated. The two joins (07, 12) and the 02 walk are
high or medium and carry their splits above, which are not in the design and so are named, not made.
