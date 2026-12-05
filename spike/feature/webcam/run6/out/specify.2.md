# Specify, round 2 (run specify.2): status, readings, and functions by step

## Status

Not complete on disk. The run's write tool cannot create directories, and `spec/` and `stub/src/` do not exist
(`run_write spec/01.md` answered "no such file", errno 2). So none of these are written:

- `spec/01.md` to `spec/09.md` (the requests, one per step of the cut);
- `stub/src/uvc_frame.cho`, `uvc_bus.cho`, `uvc_desc.cho`, `uvc_fmt.cho`, `uvc_choose.cho`, `uvc_probe.cho`.

The cut's `set/cut.tsv` also does not exist; the table of steps is taken from `out/cut.2.md` lines 11 to 19.
The blocker is raised in `asks/specify.2-to-cut.md`. This file is the record of what Specify decided, so that the
requests and stubs can be written as soon as the directories exist without re-deciding anything.

## The steps (the cut, as taken)

| step | function(s) it adds | module |
|---|---|---|
| 01 | `uvc_frame_header` (H1) | uvc_frame |
| 02 | `uvc_frame_piece` (H2), uses 01 | uvc_frame |
| 03 | `uvc_bus_cost` (H3), `uvc_bus_interval` (H4) | uvc_bus |
| 04 | `uvc_bus_fits` (H5) | uvc_bus |
| 05 | `uvc_probe_write` (H7 write), `uvc_probe_read` (H7 read) | uvc_probe |
| 06 | `uvc_iso_endpoint` (H9) | uvc_desc |
| 07 | `uvc_config_video` (H8) | uvc_desc |
| 08 | `uvc_formats` (H8a), takes 07's answer as data | uvc_fmt |
| 09 | `uvc_choose_pair` (H6), uses 04 | uvc_choose |

Signatures, as the stubs will carry them (the syntax of `src/usb_cfg.cho`: `pub fn name[&c](cfg: &c [byte], n: int) -> [] int`
with effect row `[]`; slices of int are `[int]`, of byte `[byte]`; `int_of` converts a byte):

    pub fn uvc_frame_header[&p](p: &p [byte], n: int, out: &o [int]) -> [] int          (step 01)
    pub fn uvc_frame_piece[&d](d: &d [int], st: &s [int], hdr: int, flags: int, n: int) -> [] int   (step 02)
    pub fn uvc_bus_cost[](bytes_micro: int, rate: int, size: int) -> [] int            (step 03)
    pub fn uvc_bus_interval[](speed: int, binterval: int) -> [] int                    (step 03)
    pub fn uvc_bus_fits[](budget: int, cost_a: int, cost_b: int) -> [] int             (step 04)
    pub fn uvc_probe_write[&b](b: &b [byte], at: int, fmt: int, frm: int, interval: int, payload: int) -> [] int   (step 05)
    pub fn uvc_probe_read[&b](b: &b [byte], n: int, fmt: int, frm: int, interval: int, payload: int) -> [] int     (step 05)
    pub fn uvc_iso_endpoint[&c](cfg: &c [byte], n: int, iface: int, alt: int) -> [] int   (step 06)
    pub fn uvc_config_video[&c](cfg: &c [byte], n: int, out: &o [int]) -> [] int          (step 07)
    pub fn uvc_formats[&s](s: &s [byte], n: int, out: &o [int]) -> [] int                 (step 08)
    pub fn uvc_choose_pair[&a](a: &a [int], na: int, b: &b [int], nb: int, budget: int, order: int, out: &o [int]) -> [] int   (step 09)

The signatures are settled here; the request of each step will say which of these it adds, and the stub carries the
same names. (Argument order and the slice forms are Specify's choice; the design names the inputs, not their order.)

## Readings chosen (where the design is silent or two readings give the same answer to a caller)

These are the choices Specify made. None changes what a function answers for an input the design covers; each is a
default that the owner may change, and each is listed so that the requests can be written from it.

- **Step 01, the payload header.** A header length of 2 is the minimum (the design's H1 rule; the tables file gives
  "at least 2" from session's memory). The length is read from byte 0 and checked against the count; the flags are byte 1.
- **Step 02, ERR and the first piece.** An ERR header is a damaged piece: the picture in hand is dropped. A piece before
  the first flip is dropped, not joined (design P6, rule c).
- **Step 02, a late piece with an equal PTS.** Design says "earlier than the last PTS" drops it. An equal PTS is not late:
  it is joined. (The design says earlier; equal is therefore kept.)
- **Step 03, H3 and H4.** H3's "pictures a second" argument is taken as the frame rate in pictures a second (an integer),
  and the size is in bytes. H4 for speeds 1 and 2: the power of two of 8 times the interval, with the exponent clamped to
  3..10 as `interval_of` (`src/xhci_ctx.cho:126-140`) does; the request says to read that file.
- **Step 04, H5.** "Fits alone" and "fits with the other" are as the design says; a choice of cost exactly equal to the
  budget fits.
- **Step 05, H7.** The write refuses a format index or frame index of 0 and writes nothing; the block is 26 bytes at
  offsets from `in/uvc-tables.md`; bmHint is zero. The read compares format index, frame index and interval, in the
  order -3, -4, -5, and refuses max payload under the payload the choice needs with -6. A read answer block shorter
  than 26 is -2, checked before the others.
- **Step 06, H9.** The walk is `usb_cfg.find`'s rule, with the kind 1 test and the interface and alternate setting
  matched from interface descriptors (type 4) as they are walked; the endpoint answered is the first that matches.
- **Step 07, H8.** Interface number and alternate setting are bytes 2 and 3 of each interface descriptor (usb.org
  chapter 9 layout, session's memory, stated in the design as such). An endpoint whose attributes low bits are not
  1, 2 or 3 drops only its setting.
- **Step 08, H8a.** The frame's interval count is at byte 25 and the list from byte 26 (discrete form); the continuous
  form is refused (-4). Formats of another type are skipped and not counted.
- **Step 09, H6.** The order number of D2 is taken as the argument `order`: 0 means MJPEG first, 1 means uncompressed
  first. Ties break by the lower candidate index, as the design says.

## Functions by step (the `write` file of this stage)

- step 01: `uvc_frame_header`
- step 02: `uvc_frame_piece`
- step 03: `uvc_bus_cost`, `uvc_bus_interval`
- step 04: `uvc_bus_fits`
- step 05: `uvc_probe_write`, `uvc_probe_read`
- step 06: `uvc_iso_endpoint`
- step 07: `uvc_config_video`
- step 08: `uvc_formats`
- step 09: `uvc_choose_pair`

## Questions to Design

None. The readings above are defaults the design allows, and none changes what a caller can see beyond the
stated answer. Specify did not `ask` Design.

## Left for the next round

Once `spec/` and `stub/src/` exist (see asks/specify.2-to-cut.md), Specify writes the nine requests and six stubs in
the form of in/patterns/request-02.md (everything before "## The test"), and each stub carries the signatures above.
