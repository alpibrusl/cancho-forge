# The cameras' host part, cut into steps (cut.4)

Cut from `out/design.1.md` (design.1). The design is not changed. The order and the splits are those of cut.3,
re-checked against design.1 section 4 (H1 to H8, H7a) and section 3 (the modules). `set/cut.tsv` holds the same nine
lines. Nothing here is built; sizes are estimates. No question is asked of Design: every host item is precise
enough to become a request, and the one split the design itself names (H7a's fallback) is kept as a fallback, not
done now.

## 1. The steps

### 01. Video interfaces of a configuration: H1 (module `uvc_desc`)
* Adds `find_interfaces(d, n, total, out)`: walk the configuration's `n` bytes with `usb_desc.desc_at`, answer the
  first control interface number and the streaming interface number(s) in order into a caller's `[int]` (counts in
  its first word). Refusals: `desc_at`'s own answer passes through (-1 .. -7); total below 9 is -8; `n` above the
  bytes is -9; no control interface -20; no streaming interface -21.
* Uses: nothing built earlier; `usb_desc.desc_at`, `usb_desc.config_head` (existing).
* **Risk: medium.** One walk, five refusal paths, numbers fixed by Design. The builder tests each mapping.

### 02. Frame table of the streaming interface: H2 (module `uvc_desc`)
* Adds `frames`: from the streaming interface's class-part bytes, write into a caller's `[int]` the formats in
  order, each with its frames in order, each frame's width, height and intervals (a list, or a flag for a continuous
  range with min, max, step). Dropped frames counted in the answer. Refusals, each dropped and counted, never a read
  past the bytes: a frame before any format; a frame shorter than its own fields; an interval count past the
  descriptor. Formats 0x04/0x05, 0x06/0x07, 0x10/0x11.
* Uses: 01.
* **Risk: medium.** One function over three descriptor layouts. Test expects ten frames per format (the file's own
  note). Fallback if it fails: split into "formats and frames" and "intervals of a frame" (02a, 02b).

### 03. The alternates and what each costs: H3 (module `uvc_desc`)
* Adds `alternates`: from the streaming interface's descriptors with their interface numbers, per alternate: number,
  endpoint address, attributes, packet (bits 0..10), multiplier (bits 11..12, transactions = mult + 1), interval, and
  bytes a microframe for an isochronous IN endpoint (packet x transactions). Alternate 0 has no endpoint. A bulk or
  interrupt alternate is listed with a kind number and not counted. A packet over 1,024 times transactions is refused
  for that alternate with a number.
* Uses: 01.
* **Risk: low to medium.** One bit-field read and one formula. Alternate 4 (mult 2, cost 1,600) is the trap; the
  builder is told the bits decide.

### 04. Rate and picture size of a candidate: H4a (module `uvc_plan`)
* Adds `rate` (frames per second: 10^7 / interval in 100 ns units; a continuous range at its maximum rate) and
  `picture_bytes` (width x height x 2 for YUY2; for MJPEG a flag "to be probed", not a size). Plain numbers in;
  refusal for an interval of zero or less.
* Uses: nothing built earlier.
* **Risk: low.** Two formulae and one refusal.

### 05. Choosing one camera's candidate under a budget: H4b (module `uvc_plan`)
* Adds `choose`: for one camera's candidates, the budget in bytes a second (a number), and the preference order (D2,
  an argument), answer the chosen format, frame, interval, alternate and bytes a microframe, or a refusal number (no
  candidate; budget below the smallest alternate; only uncompressed candidates over budget). Uncompressed: picture
  bytes x rate, the smallest alternate whose bytes a microframe x 8000 is at least that. MJPEG: "to be probed", fits
  any alternate of at least the budget's share, no alternate chosen. Ties go to the first in order.
* Uses: 04.
* **Risk: medium.** A join of the rules of 03 (passed in as candidates) and 04 with several refusals. Fallback if it
  fails: the fit test ("does this candidate fit at which alternate") as its own function first, then `choose`.

### 06. Two cameras, the second reduced when both do not fit: H4c with H8 (module `uvc_plan`)
* Adds `plan_two`: choose the first camera with 05 under the budget; then the second under the budget left; if the
  second has nothing that fits, reduce it to its lowest-rate candidate that fits at any alternate; else refuse it
  with the reason and keep the first. Says which camera was reduced. D3 default: reduce rate before size, then
  refuse. Charges never take the budget below 0.
* Uses: 05.
* **Risk: medium.** Joins 05; the reduction is a second search over the same candidates. Test: two cameras, one YUY2
  640x480 fitting at 15 but not 30 a second, the second reduced and named.

### 07. The 26-byte probe block: H5 (module `uvc_probe`)
* Adds `probe_write` (the 26-byte block for a format index, frame index and interval; other fields as given;
  dwMaxVideoFrameSize and dwMaxPayloadTransferSize never set) and `probe_read` (fields little-endian at the design's
  offsets; refuse a length other than 26; a longer answer is read by its first 26 bytes). Refusal when the format or
  frame index is 0 or beyond the counts given as numbers (D4 default: yes; the module takes the counts as numbers and
  does not call 02).
* Uses: nothing built earlier.
* **Risk: low.** Fixed offsets, checked against the second implementation's bytes.

### 08. The payload header: H6 (module `uvc_frame`)
* Adds `header`: one payload's bytes and length `n`. Header length `h` at byte 0 (refused below 2 and past `n`); bits
  from byte 1; PTS (4 bytes, when bit 2) and SCR (6 bytes, when bit 3) must fit inside `h`; answers the bits, FID,
  EOF, data offset `h`, data length `n - h`. ERR (bit 6) is refused as damage. Four refusals, one number each.
* Uses: nothing built earlier.
* **Risk: medium.** One function of fixed rules, four refusals; no state, no picture.

### 09. The picture from its payloads: H7a (module `uvc_frame`)
* Adds `picture_add` (one payload, through `header`'s rules, to the stream's state, under specify.1 Q1 reading (a)
  as settled by Design: a picture opens at its first payload with data; a FID flip while open with no EOF makes it
  lost (counted) and a new picture starts at the flipped payload; a same-FID payload appends, over the room is
  discarded (counted); EOF with the picture open delivers it whole and closes it; a payload with no data changes only
  the FID state; a damaged payload discards the open picture whatever its FID (counted), and contributes nothing) and
  `picture_state` (reads the stream's counts and FID). State is a caller's `[int]` of fixed size; picture bytes a
  caller's `[byte]`; room a number given. Output: the delivered picture's size (or nothing) and counts per reason
  (damaged, lost, over room).
* Uses: 08.
* **Risk: high.** The state, the flip, the lost rule, the room rule and the damage rule are in one function; it is the
  largest host item. What lowers it: 08 is built first; the state layout is fixed by the design (named words); the
  rules are an ordered list (H7a steps 1 to 4). Fallback if the builder fails it: split into 09a (state record and the
  no-flip add, with the room and damage rules) and 09b (the flip and the lost rule), which is the design's own split.
  Not split now: the design gives one function, and splitting means rewriting a built function, which Specify may not
  choose.

## 2. Order and needs

| step | module | uses | risk |
|---|---|---|---|
| 01 find_interfaces | uvc_desc | - | medium |
| 02 frames | uvc_desc | 01 | medium |
| 03 alternates | uvc_desc | 01 | low to medium |
| 04 rate, picture_bytes | uvc_plan | - | low |
| 05 choose | uvc_plan | 04 | medium |
| 06 plan_two | uvc_plan | 05 | medium |
| 07 probe_write, probe_read | uvc_probe | - | low |
| 08 header | uvc_frame | - | medium |
| 09 picture_add, picture_state | uvc_frame | 08 | high |

Build order is the table's. 02 and 03 are independent of each other; 04, 07 and 08 need nothing built and may be built
at any point after 01 if the order must change.

## 3. Left out (not cut), with why

- **M1 to M6** (machine: the board, QEMU, a stub device, the first picture, both cameras at once): they need QEMU or
  the board and the owner's yes; a host step cannot do them.
- **The layer's changes** (V1 room of 1,280 bytes at `src/usb_dev.cho:45`, the isochronous endpoint V2, SET_INTERFACE
  V3, the data-IN request V4, the isochronous interval): machine work in `usb*.cho`, `xhci*.cho`; the brief puts it out
  of this stage.
- **D1** (bus budget number): the owner's; the code takes the budget as an argument (step 05), so no step needs it.
- **D2** (preference order): the owner's; an argument of `choose` (step 05).
- **D3** (when both do not fit): default written into step 06; the owner may change step 06.
- **D4** (probe indices checked against counts): default yes, built in step 07 as a count check.
- **D5** (stub device for M2 to M4, a test harness): test-directory work, machine; left out.
- **D6** (room 1,280): the layer's to agree; the host code takes the room as a number (step 09).
- **Decoding MJPEG or YUY2, use of pictures, any board work**: out of scope in the design (section 1).

## 4. Questions for Design

None. The cut needed no answer that the design does not give. No file is written to `asks/` for this stage.
