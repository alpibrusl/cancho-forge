# Specify, run 3: requests and stubs for cut 2 (held here; the directories spec/ and stub/src/ do not exist)

The per-step files `spec/<step>.md` and `stub/src/<module>.cho` cannot be written: the directories are absent and the run's tools cannot create them (asks/specify.3-to-cut.md). The content is held below, one section per file, in the order of the cut. Each section's first line is the path it belongs to.

## Readings chosen (where the design is silent or two readings exist, and the choice changes nothing a caller can see, or where a default already exists)

- R1 (step 01): a count of exactly the header length is allowed; header length over count is refused (-4).
- R2 (step 01): ERR is answered as byte 1's bit only; the header function does not judge the piece (step 02 does).
- R3 (step 02): the state word values and the drop kinds are the numbers given in the request, in the design's rule order.
- R4 (step 03): the bytes-a-second product is computed in ints; overflow is refused by comparing against 2^40 before multiplying.
- R5 (step 05): the probe block's 26 bytes are written in the table's order; the rest of the block is zero.
- R6 (step 07): the interface and alternate bytes are read at offsets 2 and 3 of the interface descriptor.
- R7 (step 09): candidate lists are the caller's and are not sorted; "largest pixels" is compared as width times height.
- R8 (decisions D1 to D4): the functions take the order flag, the room and the budget as arguments; defaults are the recommendations.

## spec/01.md (step 01, `uvc_frame`, function `header`)

Adds `header(p, count, out)` to `src/uvc_frame.cho`. Reads the payload's header: out[0] the header length, out[1] the flags. Refusals in order: len(out) under 2 (-7); count over len(p) or negative (-1); count under 2 (-2); byte 0 under 2 (-3); byte 0 over count (-4). Nothing written on refusal. Worked cases: count equal to the header length is allowed; byte 1 only is answered; no other effect.

Signature: `pub fn header[&p, &o](p: &p [byte], count: int, out: &!o [int]) -> [] int`

## stub/src/uvc_frame.cho (step 01)

    edition 14;
    module uvc_frame;
    // Step 01 (payload header): see spec/01.md.
    pub fn header[&p, &o](p: &p [byte], count: int, out: &!o [int]) -> [] int { return 0; }

## spec/02.md (step 02, `uvc_frame`, function `piece`) -- the picture state machine

Adds `piece(st, hdr, hlen, data, room)`-style single function `piece` (signature below) to `uvc_frame`. Needs step 01's `header`. State held in an int slice `st` at place `at`: word 0 in picture (0 no, 1 yes), word 1 the FID of the picture in hand, word 2 the fill count, word 3 the last PTS (-1 none), word 4 the count of dropped pictures, word 5 the count of dropped pieces. Rules, in order: (a) header refused by step 01 drops the picture in hand (dropped piece); (b) ERR set: drop the picture in hand, dropped piece; (c) no picture in hand and no FID flip seen yet: dropped piece; (d) FID differs from the picture's FID: a flip, the picture in hand if not whole is dropped and a new one begins with this piece; (e) PTS set and earlier than the last PTS: dropped piece, "late"; (f) otherwise join the data after the header; if EOF set, the picture is whole (answer whole picture with its fill count). A join that would pass the room drops the picture ("too big"). Answers a kind code: 0 piece joined, 1 whole picture (count written to out), 2 dropped piece, 3 late, 4 too big, -1 state too short, -2 header refused in its own check, -3 bad state word. Dropped pictures are counted in word 4, not printed.

Signature: `pub fn piece[&d, &p](st: &!s [int], at: int, hdr: &h [int], data: &p [byte], count: int, out: &!o [int]) -> [] int`

## stub/src/uvc_frame.cho (step 02)

    // Step 02 (picture state machine): see spec/02.md.
    pub fn piece[&s, &h, &p, &o](st: &!s [int], at: int, hdr: &h [int], data: &p [byte], count: int, out: &!o [int]) -> [] int { return 0; }

## spec/03.md (step 03, `uvc_bus`, functions `payload_rate` and `micro_bytes`)

Adds to `src/uvc_bus.cho`. `payload_rate(micro, rate, size, largest)`: bytes a second = size times rate (size is the picture size in bytes; `largest` is the camera's largest frame size, the cap on size); bytes a microframe are ceil(bytes a second / 8000) (the caller takes the ceiling of this answer); answers bytes a second. Refusals: rate or size zero or negative (-1); rate over 8000 (-2); size over the camera's largest (-3, the caller passes the largest); product over 2^40 (-4). Answers bytes a second. `micro_bytes(speed, binterval)`: the controller's interval, speeds 1..4; refusal -1 for speed outside 1..4, -2 for interval outside the endpoint's range (1..16 for speeds 3 and 4; 1..16 for 1 and 2 too). Speeds 3 and 4: bInterval minus 1. Speeds 1 and 2: the power of two of 8 times the interval held to 3..10 as `interval_of` does (`src/xhci_ctx.cho:126-140`). The request gives a test vector for the interrupt case that must agree with `interval_of`.

Signatures:
    pub fn payload_rate(micro: int, rate: int, size: int, largest: int) -> [] int
    pub fn micro_bytes(speed: int, binterval: int) -> [] int

## stub/src/uvc_bus.cho (step 03)

    // Step 03 (arithmetic): see spec/03.md.
    pub fn payload_rate(micro: int, rate: int, size: int, largest: int) -> [] int { return 0; }
    pub fn micro_bytes(speed: int, binterval: int) -> [] int { return 0; }

## spec/04.md (step 04, `uvc_bus`, function `fits`)

Adds to `uvc_bus`. `fits(budget, cost_a, cost_b)`, checked in order: budget negative -1; cost_a or cost_b 0 or below -2. Otherwise answers a bitmask: bit 0 set when cost_a is at most budget (A fits alone), bit 1 set when cost_b is at most budget (B fits alone), bit 2 set when cost_a + cost_b is at most budget (both fit). Answers 0 to 7. Needs nothing.

Signature: `pub fn fits(budget: int, cost_a: int, cost_b: int) -> [] int`

## stub/src/uvc_bus.cho (step 04)

    // Step 04 (budget test): see spec/04.md.
    pub fn fits(budget: int, cost_a: int, cost_b: int) -> [] int { return 0; }

## spec/05.md (step 05, `uvc_probe`, functions `write_block` and `read_block`)

New file `src/uvc_probe.cho`. `write_block(out, format, frame, interval, payload)` writes the 26-byte block: bmHint 0 (bytes 0-1), bFormatIndex byte 2, bFrameIndex byte 3, dwFrameInterval little-endian bytes 4-7, rest zero. Refused: format or frame 0 (-1); out under 26 (-2); nothing written. `read_block(answer, count, format, frame, interval, need)`: count under 26 refused (-2); answer format index differs (-3); frame index differs (-4); interval differs (-5); max payload (bytes 22-25, little-endian) under `need` (-6); else answers 0 (agreed). Offsets from the tables file (in/uvc-tables.md 28-47; session's memory for the offsets, marked in the design).

Signatures:
    pub fn write_block[&o](out: &!o [byte], format: int, frame: int, interval: int, payload: int) -> [] int
    pub fn read_block[&a](answer: &a [byte], count: int, format: int, frame: int, interval: int, need: int) -> [] int

## stub/src/uvc_probe.cho (step 05)

    // Step 05 (probe and commit block): see spec/05.md.
    pub fn write_block[&o](out: &!o [byte], format: int, frame: int, interval: int, payload: int) -> [] int { return 0; }
    pub fn read_block[&a](answer: &a [byte], count: int, format: int, frame: int, interval: int, need: int) -> [] int { return 0; }

## spec/06.md (step 06, `uvc_desc`, function `iso_endpoint`)

Adds to `src/uvc_desc.cho`. Given the configuration bytes, the count, interface number and alternate setting: answers the offset of the endpoint descriptor of kind 1 in that interface and alternate, or -1. Walk as `usb_cfg.find` (`src/usb_cfg.cho:17-35`): a descriptor under length 2 or past count ends the walk. Interface descriptor (type 4) bytes 2 and 3 give the interface number and alternate. Uses `usb_desc.desc_at`.

Signature: `pub fn iso_endpoint[&c, &m](cfg: &c [byte], count: int, iface: int, alt: int, m: &!m [int]) -> [] int`

## stub/src/uvc_desc.cho (step 06)

    // Step 06 (isochronous endpoint search): see spec/06.md.
    pub fn iso_endpoint[&c, &m](cfg: &c [byte], count: int, iface: int, alt: int, m: &!m [int]) -> [] int { return 0; }

## spec/07.md (step 07, `uvc_desc`, function `video_parts`) -- the largest walk

Adds `video_parts` to `uvc_desc`. Given the configuration bytes, count and room: answers the video control interface number, the streaming interface number, and a list of alternate settings (alternate, endpoint address, attributes, packet size, interval) written into an int slice in descriptor order. Uses `usb_desc.config_head` and `usb_desc.desc_at`. Refusals in order: config_head's own refusal passed on; a broken descriptor before the streaming interface (-7); no control interface (-8); no streaming interface (-9); a configuration cut before the streaming interface ends (-10). A streaming alternate setting whose endpoint attributes low bits are not 1, 2 or 3 is dropped for that setting only. Interface descriptor bytes 2 and 3 are the interface number and alternate. Class 0x0E subclass 1 is control, subclass 2 is streaming.

Signature: `pub fn video_parts[&c, &m, &o](cfg: &c [byte], count: int, room: int, m: &!m [int], out: &!o [int]) -> [] int`

## stub/src/uvc_desc.cho (step 07)

    // Step 07 (video parts): see spec/07.md.
    pub fn video_parts[&c, &m, &o](cfg: &c [byte], count: int, room: int, m: &!m [int], out: &!o [int]) -> [] int { return 0; }

## spec/08.md (step 08, `uvc_fmt`, function `formats`)

New file `src/uvc_fmt.cho`. Given the streaming part's bytes (as step 07 read them), the part's length, and the room: per format its index and type (1 uncompressed 0x04, 2 MJPEG 0x06); per frame its index, width, height, default interval, its allowed intervals in descriptor order and the largest frame size; the frame rate is 10,000,000 divided by an interval. Refusals: a format or frame descriptor under length 3 or past the part (-1); a frame before any format (-2); a continuous-range frame (-4); an interval of 0 or below (-5); more formats or frames than the room (-3). Formats of another type are skipped and not counted. Byte offsets: frame width at 5, height at 7, default interval at 21, interval count at 25, the list from 26 (discrete form). Format type from subtype 0x04 or 0x06.

Signature: `pub fn formats[&c, &o](part: &c [byte], count: int, room: int, out: &!o [int]) -> [] int`

## stub/src/uvc_fmt.cho (step 08)

    // Step 08 (formats and sizes): see spec/08.md.
    pub fn formats[&c, &o](part: &c [byte], count: int, room: int, out: &!o [int]) -> [] int { return 0; }

## spec/09.md (step 09, `uvc_choose`, function `choose`) -- the high-risk one

New file `src/uvc_choose.cho`. Uses step 04's `fits`. Two cameras' candidate lists, each candidate a record of 5 ints in the caller's slice: format type (1 or 2), width, height, rate, cost in bytes a microframe, and the D2 order number (six ints per record in the layout the request states). Given the budget and the order flag (1: MJPEG first; 0: uncompressed first). Rules, in order: (a) a camera with no candidate fitting alone is refused with its index (camera 0 before camera 1); (b) for each camera, the choice is the largest picture (width times height), then highest rate, then the D2 order, then the lower index; (c) if the two choices together fit, answer both; (d) otherwise lower camera 1 one candidate at a time to the next that fits with camera 0's choice, until it fits or none is left; if none, refuse camera 1 and keep camera 0's choice. Answers two candidate indices, or one refusal with its camera index (the refusal is negative: -1 camera 0, -2 camera 1). The worked two-camera example with a short bus is in the request.

Signature: `pub fn choose[&a, &b, &o](cams: &a [int], n0: int, n1: int, budget: int, order: int, out: &!o [int]) -> [] int`

## stub/src/uvc_choose.cho (step 09)

    // Step 09 (the camera's choice): see spec/09.md.
    pub fn choose[&a, &b, &o](cams: &a [int], n0: int, n1: int, budget: int, order: int, out: &!o [int]) -> [] int { return 0; }

## Summary for the write file

Step to file: 01 uvc_frame header; 02 uvc_frame piece; 03 uvc_bus payload_rate, micro_bytes; 04 uvc_bus fits; 05 uvc_probe write_block, read_block; 06 uvc_desc iso_endpoint; 07 uvc_desc video_parts; 08 uvc_fmt formats; 09 uvc_choose choose. Functions named by their step: as above. Stub files: stub/src/uvc_frame.cho, uvc_bus.cho, uvc_probe.cho, uvc_desc.cho, uvc_fmt.cho, uvc_choose.cho.

Blockers: spec/ and stub/src/ cannot be created (asks/specify.3-to-cut.md). The cut's set/cut.tsv is also missing (asked before).
