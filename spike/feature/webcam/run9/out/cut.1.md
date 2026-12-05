# The cameras' host part, cut into steps (cut.1)

Cut from `out/design.1.md` (design.1). The design is not changed. `set/cut.tsv` holds the same order for
`forge feature check`. Nothing here is built. Sizes are estimates: no request exists yet, so no byte count is known.

Host items H1 to H8 are cut. Machine items M1 to M6 and decisions D1 to D6 are left out (section 3).
Nine steps in four modules; the one split the design did not make is H4, which is too large for one request.

## 1. The steps

### 01. Video interfaces of a configuration — H1 (module `uvc_desc`)
* Adds `find_interfaces`: walk a configuration's bytes with `usb_desc.desc_at`; answer the first control
  interface number and the streaming interface number(s) in order (written into a caller's `[int]`, counts
  in its first word, or as the answer with the place given). Answers -20 with no control interface, -21 with
  no streaming interface. A `desc_at` refusal passes through as the answer, negated, with the same number.
  A total below 9 refused; `n` above the bytes refused.
* Needs: nothing from earlier steps; uses `usb_desc.desc_at` and `usb_desc.config_head` (existing).
* Why one step: one function with one walk and a few refusals.
* **Risk: medium.** One walk with four or five refusal paths. Reason for medium: the design says the
  `desc_at` refusal numbers are "stated in the file" and the H1 test expects "the -5 mapping", but the design
  never lists them. Taken default: the refusal is `desc_at`'s own answer, negated. Not asked of Design because
  the design's own rule ("the same numbers") settles it; the builder should state the mapping in its test.

### 02. Frame table of the streaming interface — H2 (module `uvc_desc`)
* Adds `frames`: from the streaming interface's class-part bytes (from 01's answer), write into a caller's
  `[int]` the formats in order, each with its frames in order, each frame's width, height, and its intervals
  (a list, or a flag for a continuous range with min, max, step). Count of dropped frames in the answer.
  Refuses: a frame before any format; a frame shorter than its own fields; an interval count past the
  descriptor's length (frame dropped, counted, never read past the bytes).
* Needs: 01 (the class part is taken from `find_interfaces`' answer; the walk helpers).
* Why one step: one function, but it is a parser of three descriptor subtypes with three layouts (uncompressed
  0x04/0x05, MJPEG 0x06/0x07, frame-based 0x10/0x11). If the builder fails it, split into "formats and frames
  as records" and "intervals of a frame" — the second is then step 02a. Not split now: the design gives one
  rule set.
* **Risk: medium.** Byte offsets are given exactly (width bytes 5..8, interval bytes 21..24, count byte 25,
  intervals from 26, continuous range 26..37). Test vector is the camera's bytes; the design says the test
  expects ten frames per format (the file's own note).

### 03. The alternates and what each costs — H3 (module `uvc_desc`)
* Adds `alternates`: from the streaming interface's descriptors (with their interface numbers) write per
  alternate: number (byte 3), endpoint address, attributes, packet (bits 0..10 of bytes 4..5), multiplier
  (bits 11..12, transactions = mult + 1), interval (byte 6), and bytes a microframe for an isochronous IN
  endpoint = packet * (mult + 1). Alternate 0 has no endpoint. An alternate with a bulk or interrupt endpoint
  is listed with a kind number, not counted. Refuses: a packet over 1,024 times transactions, for that
  alternate, with a number.
* Needs: 01 (finding the streaming interface number).
* Why one step: one function, a bit-field read, one cost formula, a refusal per alternate.
* **Risk: low to medium.** Test reads the multiplier from bits; the table's alternate 4 is the trap (mult 2,
  cost 1,600). The builder is told the bits decide.

### 04. Rate and size of a candidate — H4a (module `uvc_plan`)
* Adds `rate` (frames per second at a frame's interval: 10^7 / interval, where a continuous range takes its
  maximum rate; the interval in 100 ns units) and `picture_bytes` (width x height x 2 for uncompressed YUY2;
  for MJPEG a flag "to be probed", not a size). Each takes plain numbers, not the 01–03 records.
* Needs: nothing (takes numbers; it does not call 01–03).
* Why one step: two small independent functions of numbers.
* **Risk: low.** Two formulae and their refusals (interval zero or negative refused).

### 05. Choosing one camera's candidate under a budget — H4b (module `uvc_plan`)
* Adds `choose`: for one camera's candidates (its records as 02 and 03 write them, plus rate and size from
  04) and the budget in bytes a second (V5), and the preference order as an argument (D2), decide: an
  uncompressed candidate needs `picture_bytes * rate` bytes a second, and the alternate is the smallest whose
  bytes a microframe times 8000 is at least that; an MJPEG candidate is "to be probed" and fits any alternate
  of at least the budget's share, as the design states; the preference picks among fitting candidates, ties
  to the first in order. Answers the chosen format, frame, interval, alternate, bytes a microframe, or a
  refusal number (no candidate; budget below the smallest alternate; only uncompressed candidates over budget).
* Needs: 04 (`rate`, `picture_bytes`).
* Why one step: one function, but with the choice rule and the fit rule joined. If the builder fails it,
  split the fit test ("does this candidate fit at which alternate") into its own function first, then `choose`.
* **Risk: medium.** A join of 02, 03 and 04's rules, several refusals.

### 06. Two cameras, the second reduced when both do not fit — H4c with H8 (module `uvc_plan`)
* Adds `plan_two`: choose the first camera with 05 under the budget; then the second under the budget left;
  if the second has nothing that fits, reduce it: its lowest-rate candidate that fits at any alternate; else
  refuse it with the reason, and keep the first. Answers both choices and says which camera was reduced (D3
  default: reduce rate before size, then refuse).
* Needs: 05 (`choose`).
* Why its own step: H8 is the design's rule for "both do not fit"; it is a function of 05 only. The design
  lists it as H8 separately, so it is separate here.
* **Risk: medium.** Joins 05; the reduction is a second search over the same candidates. Test: two cameras,
  one YUY2 640x480 fitting at 15 but not 30 a second, reduced second camera named.

### 07. The 26-byte probe block — H5 (module `uvc_probe`)
* Adds `probe_write` (write the 26-byte block for a format index, frame index and interval, with the other
  fields as the caller gives, and dwMaxVideoFrameSize and dwMaxPayloadTransferSize left as the camera's; the
  block's bytes as the caller's slice) and `probe_read` (read a 26-byte answer, fields little-endian at the
  design's offsets, and refuse a length other than 26 — a longer answer is read by its first 26 bytes). A
  refusal when the format or frame index is 0 or beyond the counts from 02 (D4 default: yes; the counts are
  passed as numbers, so the module does not call 02).
* Needs: nothing (takes numbers and a byte slice).
* Why one step: two functions of fixed offsets; the offsets are in `in/uvc-tables.md` lines 31-42.
* **Risk: low.** Fixed layout; the test checks against the second implementation's bytes, as the design says.

### 08. The payload header — H6 (module `uvc_frame`)
* Adds `header` (one payload's bytes and length `n`: byte 0 header length `h` (refused below 2 and past `n`);
  byte 1 bits (as `in/uvc-tables.md` lines 13-22); PTS (4 bytes, when bit 2) and SCR (6 bytes, when bit 3),
  each must fit inside `h`; answers the bits, FID, EOF, data offset `h` and data length `n - h`; ERR (bit 6)
  refused as damage.) Four refusals, one number each.
* Needs: nothing.
* Why one step: one function of fixed rules; no state, no picture.
* **Risk: medium.** Four refusals, field offsets within `h`. Each refusal is a comparison.

### 09. The picture from its payloads — H7 (module `uvc_frame`)
* Adds `picture_add` (one payload to the stream's state: a picture starts at a payload whose FID differs from
  the last taken; grows with the data; is delivered whole at EOF; a second flip with no EOF between is a lost
  picture, discarded with a count; over the room, discarded; a header-only payload changes only the FID; a
  damaged payload is discarded with a count) and `picture_state` (read the stream's counts and FID). State is a
  caller's `[int]` of fixed size, picture bytes in a caller's `[byte]`; room is a number given. Output:
  delivered picture (its size) or nothing, and the counts per reason (damaged, lost, over room).
* Needs: 08 (`header`, to take a payload apart).
* Why one step: the one function with state and several outcomes. **Split if it fails**: first the state
  record and the one-payload add for the no-flip case (09a), then the flip, lost and over-room rules (09b).
* **Risk: high.** The stream state, the flip, the lost-picture rule, and the room rule all in one function;
  the largest of the host items. What lowers it: the header is a built function (08), the state layout is
  fixed by the design (named words), and the split above is ready if the builder fails it twice.

## 2. Order and needs, together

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

Build order is the order of the table. Steps 02 and 03 are independent of each other; 04 needs nothing built;
07 and 08 need nothing and may be built at any point after 01 if the order must change.

## 3. Left out (not cut), with why

- **M1 to M6** (machine: the board, QEMU, a stub device, the first picture, both cameras at once): these
  need QEMU or the board and the owner's yes; a builder's host step cannot do them.
- **The layer's changes** (V1 room of 1,280 bytes at `src/usb_dev.cho:45`, the isochronous endpoint V2, SET_INTERFACE
  V3, the data-IN request V4, interval for isochronous): machine work in `usb*.cho`, `xhci*.cho`; the brief puts
  it out of this stage.
- **D1** (the bus budget number): the owner's; the code takes the budget as an argument (step 05), so no step
  needs the number.
- **D2** (preference order): the owner's; it is an argument of `choose` (step 05).
- **D3** (when both do not fit): a default is written into step 06 (reduce rate, then refuse); the owner may
  change it, in step 06 only.
- **D4** (probe indices checked against the descriptor): default yes, built in step 07 as a count check.
- **D5** (stub device for M2 to M4, a test harness): test-directory work, machine; left out.
- **D6** (room 1,280): the layer's to agree; the host code takes the room as a number (step 09).
- **Decoding MJPEG or YUY2, use of pictures, any board work**: out of scope in the design (section 1).

## 4. Questions for Design

None block the cut. The refusal numbers of `desc_at` (step 01) and the "-5 mapping" the H1 test names are not
listed in the design; the cut takes `desc_at`'s own answer, negated, as the design says. Design may confirm that
default; if it wants other numbers, say so and the step 01 request changes, not the order.
