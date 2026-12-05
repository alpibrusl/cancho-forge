# Specify, run 4: requests and stubs for cut 2 (held here; spec/ and stub/src/ still do not exist)

Status. The per-step files `spec/01.md` to `spec/09.md`, the stub files `stub/src/uvc_*.cho`, and `set/cut.tsv` cannot be written: the run's write tool answers "no such file" (errno 2) for any path whose directory is absent, and creates no directory (re-checked this run with `spec/01.md`). Specify cannot create them. Everything is therefore held in this one file, in the order of the cut, each section headed by the path it belongs to, so the files can be split out verbatim once the directories exist. Asks: `asks/specify.4-to-design.md` (the readings that change what a function answers and are Design's) and `asks/specify.4-to-cut.md` (the directories and the set file). The readings Specify chose itself are listed below and in the write-file summary.

## Readings chosen

Each is stated in the request it concerns. Where a reading changes what a caller can see, it is also in the ask to Design, so Design may settle it.

- R1 (01): a count equal to the header length is allowed; a header length over the count is refused (-4). The ERR bit is answered as a flag only; 02 judges the piece.
- R2 (02): state word values and drop kinds as numbers in the request; the rules are applied in the design's order a to f.
- R3 (03): bytes a second is computed in ints; overflow is refused by comparing with 2^40 before multiplying.
- R4 (05): the probe block is written in table order; the rest is zero.
- R5 (06, 07): the interface number and alternate setting are read at offsets 2 and 3 of the interface descriptor.
- R6 (09): candidate lists are the caller's and are not sorted; "largest pixels" is width times height.
- R7 (D1 to D4): the functions take the order flag, the room and the budget as arguments; defaults are the recommendations.

## spec/01.md (step 01, `uvc_frame`, function `header`)

Adds `header(p, count, out)` to `src/uvc_frame.cho`. Reads a payload's header: out[0] is the header length, out[1] the flags byte (byte 1 of the payload, answered whole). Checks in order: len(out) under 2 gives -7; count negative or over len(p) gives -1; count under 2 gives -2; byte 0 under 2 gives -3; byte 0 over count gives -4. Nothing is written on refusal. A count equal to the header length is allowed. Otherwise answers 0 and writes out[0] and out[1]. The function never traps on any input.

Signature: `pub fn header[&p, &o](p: &p [byte], count: int, out: &!o [int]) -> [] int`

## stub/src/uvc_frame.cho (step 01)

    edition 14;
    module uvc_frame;
    // Step 01 (payload header): see spec/01.md.
    pub fn header[&p, &o](p: &p [byte], count: int, out: &!o [int]) -> [] int { return 0; }

## spec/02.md (step 02, `uvc_frame`, function `piece`): the picture state machine

Adds `piece` to `uvc_frame`. It needs step 01's `header`, called on the piece's payload. The state is an int slice `st` at place `at` (16 words, the block is inside when at >= 0 and at + 16 <= len(st)): word 0 in picture (0 no, 1 yes), word 1 the FID of the picture in hand, word 2 the fill count, word 3 the last PTS (-1 none seen), word 4 the count of dropped pictures, word 5 the count of dropped pieces. Word 3 is set to the piece's PTS when a piece carries one and is not late.

Rules, in this order, for one piece with payload `data` of `count` bytes:
(a) header refused by step 01: drop the picture in hand (dropped piece if none; the count of dropped pictures is raised when a picture was in hand); answer 2.
(b) ERR bit set in the flags: drop the picture in hand as in (a); answer 2.
(c) no picture in hand and no FID flip seen yet: answer 2 (a piece before the first flip is not joined).
(d) FID differs from word 1: a flip. The picture in hand, if not whole, is dropped (word 4 raised); a new picture begins with this piece (word 0 becomes 1, word 1 the new FID, fill count 0).
(e) PTS bit set and the PTS earlier than word 3 (word 3 not -1): drop the piece; answer 3 (late).
(f) otherwise join the data after the header into the room: if the fill count plus the data length passes the room, the picture is dropped (word 4 raised, word 0 becomes 0) and the answer is 4 (too big). Else the data is joined, the fill count rises, and if EOF is set the picture is whole: the fill count is written to `out[0]` and the answer is 1. Else the answer is 0.

Answer kinds: 0 piece joined, 1 whole picture (its count written to out[0]), 2 dropped piece, 3 late, 4 too big. Errors: -1 state block not inside st; -2 header refused by its own check (the function passes this on only when the header check itself refused, as a number); -3 a state word that is no state (word 0 not 0 or 1, word 3 below -1). Each refusal changes nothing. Dropped pictures are counted in word 4 and never printed. The function never traps.

Worked piece sequence (room 1,000 bytes, state zeros with word 3 = -1): piece FID 0, no EOF, 100 data bytes: answer 0 (FID 0 is the first flip, the picture begins). Piece FID 0, EOF, 50 bytes: answer 1, count 150. Piece FID 1 with ERR set: answer 2, word 4 raised by 0 (no picture in hand). Piece FID 1, no EOF, PTS earlier than word 3: answer 3.

Signature: `pub fn piece[&s, &h, &p, &o](st: &!s [int], at: int, hdr: &h [int], data: &p [byte], count: int, out: &!o [int]) -> [] int`

## stub/src/uvc_frame.cho (step 02)

    // Step 02 (picture state machine): see spec/02.md.
    pub fn piece[&s, &h, &p, &o](st: &!s [int], at: int, hdr: &h [int], data: &p [byte], count: int, out: &!o [int]) -> [] int { return 0; }

## spec/03.md (step 03, `uvc_bus`, functions `payload_rate` and `micro_bytes`)

Adds to `src/uvc_bus.cho`. Both are pure.

`payload_rate(micro, rate, size, largest)`: bytes a second needed = size times rate. Checks in order: rate or size zero or negative gives -1; rate over 8000 gives -2; size over `largest` gives -3; the product over 2^40 (compared before multiplying) gives -4. Otherwise answers bytes a second. The caller takes the ceiling over 8000 for bytes a microframe; `micro` is the caller's and is not read here, but a negative `micro` gives -1.

`micro_bytes(speed, binterval)`: the controller's interval for an isochronous endpoint. Checks: speed outside 1..4 gives -1; binterval outside 1..16 gives -2. For speeds 3 and 4 the answer is binterval minus 1. For speeds 1 and 2 the answer is the power of two of 8 times binterval, held to 3..10 as `interval_of` does (`src/xhci_ctx.cho:126-140`): the exponent is binterval minus 1 clamped to 0..7, the answer is 8 shifted left by it, and the result is the exponent plus 3, in 3..10. The interrupt case must agree with `interval_of`: for interrupt endpoints the answer is the same as `interval_of` gives on the same bytes (the builder reads `interval_of` and copies its rule for the interrupt kind).

Signatures:
    pub fn payload_rate(micro: int, rate: int, size: int, largest: int) -> [] int
    pub fn micro_bytes(speed: int, binterval: int) -> [] int

## stub/src/uvc_bus.cho (step 03)

    // Step 03 (arithmetic): see spec/03.md.
    pub fn payload_rate(micro: int, rate: int, size: int, largest: int) -> [] int { return 0; }
    pub fn micro_bytes(speed: int, binterval: int) -> [] int { return 0; }

## spec/04.md (step 04, `uvc_bus`, function `fits`)

Adds to `uvc_bus`. Needs nothing. Checks in order: budget negative gives -1; cost_a or cost_b 0 or below gives -2. Otherwise answers a bitmask: bit 0 set when cost_a is at most budget (A fits alone); bit 1 set when cost_b is at most budget (B fits alone); bit 2 set when cost_a + cost_b is at most budget (both fit). Answers 0 to 7. Never traps.

Signature: `pub fn fits(budget: int, cost_a: int, cost_b: int) -> [] int`

## stub/src/uvc_bus.cho (step 04)

    // Step 04 (budget test): see spec/04.md.
    pub fn fits(budget: int, cost_a: int, cost_b: int) -> [] int { return 0; }

## spec/05.md (step 05, `uvc_probe`, functions `write_block` and `read_block`)

New file `src/uvc_probe.cho`. Pure. The block is 26 bytes, the first 26 of the 34 of `in/uvc-tables.md` lines 28-47.

`write_block(out, format, frame, interval, payload)`: checks in order: out shorter than 26 gives -2; format or frame 0 (or negative) gives -1. Otherwise writes the 26 bytes: bytes 0-1 bmHint 0; byte 2 format; byte 3 frame; bytes 4-7 interval little-endian; bytes 8-21 zero; bytes 22-25 the payload (max payload transfer size, little-endian) as the caller gives it; the rest zero. Answers 0. Nothing is written on refusal. Offsets are from the tables file and the session's memory, marked as such in the design.

`read_block(answer, count, format, frame, interval, need)`: checks in order: count under 26 gives -2; answer's format index (byte 2) differs from format gives -3; frame index (byte 3) differs gives -4; interval (bytes 4-7 little-endian) differs gives -5; max payload (bytes 22-25 little-endian) under `need` gives -6. Otherwise answers 0 (agreed). Never traps.

Signatures:
    pub fn write_block[&o](out: &!o [byte], format: int, frame: int, interval: int, payload: int) -> [] int
    pub fn read_block[&a](answer: &a [byte], count: int, format: int, frame: int, interval: int, need: int) -> [] int

## stub/src/uvc_probe.cho (step 05)

    // Step 05 (probe and commit block): see spec/05.md.
    pub fn write_block[&o](out: &!o [byte], format: int, frame: int, interval: int, payload: int) -> [] int { return 0; }
    pub fn read_block[&a](answer: &a [byte], count: int, format: int, frame: int, interval: int, need: int) -> [] int { return 0; }

## spec/06.md (step 06, `uvc_desc`, function `iso_endpoint`)

Adds to `src/uvc_desc.cho`. Pure. Given the configuration bytes `cfg`, its count `n`, an interface number and an alternate setting: answers the offset of the endpoint descriptor of kind 1 (isochronous: attributes low bits 1) in that interface and alternate setting, or -1 when there is none. Walk as `usb_cfg.find` (`src/usb_cfg.cho:17-35`): the count is held to len(cfg); a descriptor whose length is under 2, or that runs past the count, ends the walk and gives -1. An interface descriptor (type 4) has its number in byte 2 and its alternate setting in byte 3; the walk tracks the current interface and alternate, and endpoints (type 5, length at least 7) count only in the current pair. The first kind-1 endpoint in the pair is the answer; an endpoint of kind 1 going out or coming in: either direction, the first found. Uses `usb_desc.desc_at` (`src/usb_desc.cho:15`) for the walk. Never traps.

Signature: `pub fn iso_endpoint[&c](cfg: &c [byte], n: int, iface: int, alt: int) -> [] int`

## stub/src/uvc_desc.cho (step 06)

    // Step 06 (isochronous endpoint search): see spec/06.md.
    pub fn iso_endpoint[&c](cfg: &c [byte], n: int, iface: int, alt: int) -> [] int { return 0; }

## spec/07.md (step 07, `uvc_desc`, function `config_video`): the largest walk

Adds `config_video` to `uvc_desc`. Pure. Given the configuration bytes `cfg`, its count `n` and the room `room` (the most list entries `out` can hold): answers the video control interface number, the streaming interface number, and the list of alternate settings of the streaming interface, written into `out` in descriptor order.

Layout of `out`: out[0] the control interface number, out[1] the streaming interface number, out[2] the number of alternate settings listed; from out[3], each listed setting is 5 ints: alternate setting, endpoint address, attributes, packet size, interval.

Uses `usb_desc.config_head` for the header (its refusal is passed on as its own number) and `usb_desc.desc_at` for the walk. Interface descriptor bytes 2 and 3 are the interface number and the alternate setting (R5). Class 0x0E subclass 1 is control; subclass 2 is streaming.

Checks, in order:
1. `usb_desc.config_head` refuses: its number is the answer.
2. a descriptor whose length is under 2 is met before the streaming interface is found: -7.
3. no video control interface (class 0x0E subclass 1) before the walk ends: -8.
4. no streaming interface (class 0x0E subclass 2): -9.
5. the configuration is cut before the streaming interface ends (a descriptor runs past `n`): -10.
Also: `room` below 3 gives -3 (no room for the header), and more listed settings than the room holds gives -3.

Per streaming alternate setting: its endpoint (type 5) has attributes low bits 1, 2 or 3 (isochronous, bulk, interrupt); an endpoint whose low bits are none of these drops that setting only (the setting is not listed and not counted; the rest are kept). Alternate setting 0 with no endpoint is listed with address, attributes, packet size and interval all 0 (it is a setting with no endpoint, as in the camera's interface 1). The packet size is bytes 4 and 5 masked to 11 bits, as `usb_cfg.packet`; the interval is byte 6.

Answers 0 when all checks pass; out holds the answers. Nothing is trusted beyond the bytes; the function never traps.

Signature: `pub fn config_video[&c, &o](cfg: &c [byte], n: int, room: int, out: &!o [int]) -> [] int`

## stub/src/uvc_desc.cho (step 07)

    // Step 07 (video parts): see spec/07.md.
    pub fn config_video[&c, &o](cfg: &c [byte], n: int, room: int, out: &!o [int]) -> [] int { return 0; }

## spec/08.md (step 08, `uvc_fmt`, function `formats`)

New file `src/uvc_fmt.cho`. Pure. Given the streaming part's bytes `part` (the bytes the streaming interface's descriptors occupy, as step 07 found them, from the streaming interface descriptor on, with `count` bytes), and the room `room` (the most format and frame entries `out` can hold): per format its index and type (1 uncompressed, from subtype 0x04; 2 MJPEG, from subtype 0x06); per frame its index, width, height, default interval, its allowed intervals in descriptor order and the largest frame size. The frame rate is 10,000,000 divided by an interval; it is computed by the caller (the function answers the intervals).

Descriptor walk: each descriptor begins with its length and type; a class-specific descriptor (type 0x24) with subtype 0x04 or 0x06 is a format; subtype 0x05 or 0x07 is a frame and belongs to the last format before it. A format of another type (subtype neither 0x04 nor 0x06) is skipped and not counted; its frames, if any, are skipped too. Offsets within a frame descriptor (discrete form): index at 3, width (16-bit little-endian) at 5, height at 7, default interval (32-bit little-endian) at 21, the interval count at 25, the interval list from 26 (each 32-bit little-endian).

Layout of `out`: out[0] the number of formats listed. Then for each format in order: its index (from 1 in descriptor order), its type, its frame count; then for each of its frames: its index (from 1 within the format), width, height, default interval, its interval count, the intervals in descriptor order, the largest frame size (32-bit little-endian, offset 17). Every number is one int; the layout is: format index, type, frame count, then per frame: index, width, height, default, largest, interval count, then the intervals. Answers the number of ints written, or a refusal.

Refusals, in order: a format or frame descriptor whose length is under 3 or runs past `count` gives -1; a frame before any format gives -2; a continuous-range frame (interval count 0) gives -4; an interval of 0 or below gives -5; more formats or frames than `room` gives -3. A frame with interval count 0 is refused (-4) because this design does not use the range form. Refusals change nothing the caller reads: the function answers the refusal alone.

Signature: `pub fn formats[&c, &o](part: &c [byte], count: int, room: int, out: &!o [int]) -> [] int`

## stub/src/uvc_fmt.cho (step 08)

    // Step 08 (formats and sizes): see spec/08.md.
    pub fn formats[&c, &o](part: &c [byte], count: int, room: int, out: &!o [int]) -> [] int { return 0; }

## spec/09.md (step 09, `uvc_choose`, function `choose`): the high-risk one

New file `src/uvc_choose.cho`. Pure. Uses step 04's `fits` (`uvc_bus.fits`), called for each fit. Two cameras' candidate lists are int slices `cams`: camera 0's candidates first, `n0` of them, then camera 1's, `n1` of them, each candidate a record of 6 ints in this layout: format type (1 or 2), width, height, rate, cost in bytes a microframe, and the D2 order number. Camera 1's records begin at index 6 * n0. The lists are the caller's and not sorted (R6). `budget` is the bytes a microframe the video class may spend. `order` is the D2 flag: 1 MJPEG first (type 2 ahead of type 1 in the order rule), 0 uncompressed first.

Checks first: n0 or n1 below 1 gives -3; 6 * (n0 + n1) larger than len(cams) gives -3; budget negative gives -1 as `fits` does; order not 0 or 1 gives -4. Nothing written on a refusal.

Rules, in order:
(a) a camera with no candidate that fits alone (`uvc_bus.fits` bit 0, on the candidate's cost) is refused with its index: camera 0 is checked before camera 1. Answer -1 for camera 0, -2 for camera 1. A cost of 0 or below is treated as not fitting.
(b) for each camera the choice is the best candidate: largest width times height, then highest rate, then the order rule (the candidate whose type ranks first under `order`ranks first: with order 1, type 2 before type 1; with order 0, type 1 before type 2), then the lower candidate index. Only candidates that fit alone are considered.
(c) if the two choices together fit (`uvc_bus.fits` bit 2 on the two costs), answer both.
(d) otherwise lower camera 1 one step at a time to the next candidate of camera 1 (in the order of (b), from its best downwards) that fits with camera 0's choice (bit 2), until one fits or none is left. If one fits, answer both. If none is left, refuse camera 1 with -2 and keep camera 0's choice, which is answered alone as the refusal's second part: the answer is -2 only (camera 0's choice is then not returned; the refusal is the answer).

Answers: a two-number answer written to `out`: out[0] camera 0's candidate index, out[1] camera 1's candidate index, and the function returns 0; or a refusal, returning -1 or -2 with nothing written. Candidate indices are within each camera's own list (from 0).

Worked example, budget 12000 bytes a microframe, order 1 (MJPEG first): camera 0 candidates: (type 2, 1920x1080, rate 30, cost 4000), (type 2, 640x480, rate 30, cost 1200), (type 1, 640x480, rate 30, cost 9000); camera 1 the same three. For each camera the best that fits alone: (2,1920x1080) costs 4000 <= 12000, fits. Both together: 4000 + 4000 = 8000 <= 12000, so both fit: answer out = [0, 0], return 0. With budget 6000 instead: together 8000 > 6000, so step (d): camera 1 lowered from candidate 0 (cost 4000) to candidate 1 (2,640x480 cost 1200): 4000 + 1200 = 5200 <= 6000: answer out = [0, 1], return 0.

Signature: `pub fn choose[&a, &o](cams: &a [int], n0: int, n1: int, budget: int, order: int, out: &!o [int]) -> [] int`

## stub/src/uvc_choose.cho (step 09)

    // Step 09 (the camera's choice): see spec/09.md.
    pub fn choose[&a, &o](cams: &a [int], n0: int, n1: int, budget: int, order: int, out: &!o [int]) -> [] int { return 0; }

## Summary for the write file

Step to file: 01 `uvc_frame` header; 02 `uvc_frame` piece; 03 `uvc_bus` payload_rate, micro_bytes; 04 `uvc_bus` fits; 05 `uvc_probe` write_block, read_block; 06 `uvc_desc` iso_endpoint; 07 `uvc_desc` config_video; 08 `uvc_fmt` formats; 09 `uvc_choose` choose. Stub files: stub/src/uvc_frame.cho, uvc_bus.cho, uvc_probe.cho, uvc_desc.cho, uvc_fmt.cho, uvc_choose.cho. Spec files: spec/01.md to spec/09.md (held in this file until the directories exist).

Blockers: spec/, stub/src/ and set/ cannot be created by any tool here (asks/specify.4-to-cut.md, asks/specify.4-to-design.md).
