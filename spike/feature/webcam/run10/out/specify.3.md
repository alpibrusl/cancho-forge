# Specify (run specify.3): the video class host part, 14 requests

Made from `out/design.1.md` (design revision 2, the answer to `asks/vet.1-to-design.md`), `out/cut.3.md` (cut 3) and `set/cut.tsv`. Made again after the `because` pair `asks/vet.1-to-design.md` / `asks/vet.1-to-design.answer.md` (changed: yes). No question is asked of Design or Cut in this run: each point the vet raised is answered by the design's own answer, and the remaining open points are taken as the readings below.

## Requests

| step | file | module | functions named (in the request's signature block) | uses |
|---|---|---|---|---|
| 01 | spec/01.md | uvc_desc | packet_split | nothing |
| 02 | spec/02.md | uvc_desc | video_alternates | usb_desc.desc_at, usb_desc.config_head; 01 |
| 03 | spec/03.md | uvc_desc | formats | nothing |
| 04 | spec/04.md | uvc_budget | rate | nothing |
| 05 | spec/05.md | uvc_budget | microframe_bytes | nothing (numbers from 01, 02) |
| 06 | spec/06.md | uvc_budget | one_camera | nothing (numbers from 04, 05) |
| 07 | spec/07.md | uvc_budget | two_cameras | 06 (one_camera) |
| 08 | spec/08.md | uvc_probe | probe_write | nothing |
| 09 | spec/09.md | uvc_probe | probe_read | nothing |
| 10 | spec/10.md | uvc_probe | next_step | nothing |
| 11 | spec/11.md | uvc_frame | header | nothing |
| 12 | spec/12.md | uvc_frame | begin, append | nothing (11 as numbers) |
| 13 | spec/13.md | uvc_frame | whole | nothing |
| 14 | spec/14.md | uvc_frame | decide | 12 (begin, append), 13 (whole) |

Stubs: `stub/src/usb_desc.cho` (copied from the checkout as it is, `edition 12;`; imported by `uvc_desc`), `stub/src/uvc_desc.cho`, `stub/src/uvc_budget.cho`, `stub/src/uvc_probe.cho`, `stub/src/uvc_frame.cho`. Test shell: `stub/tests/x_test.cho`.

## Readings chosen (where the choice changes an answer a caller can see)

Each is stated in its request; listed here by step.

- **01**: refusals in the order -7 (m short), -1 (field range), -2 (size over 1,024, from memory), -4 (count 4, bits 12..11 = 3, from memory), -5 (size 0 with a count). A count of 3 at a size under 1,024 is accepted: the earlier "under 1,024" rule is withdrawn (vet point 1). Count 4 is refused (-4) as the design's H1a says (vet point 1 asked; from memory).
- **02**: the output layout in `m` (interface number at m[0], then five numbers per alternate); a walk that runs out of room stops and is not a refusal; alternate 0 is not written; an alternate with no endpoint is not written; a broken type-4/type-5 descriptor is refused -10; "cut short" is refused only when the answer needs bytes past the cut. The class part's start and end are not answered here; the caller bounds it as the design's H2 says (the byte after the 9-byte interface descriptor; the first endpoint descriptor, the next type-4 interface descriptor, or the configuration's end), so the alternate-1 interface descriptor is outside alternate 0's class part (vet point 4).
- **03**: frame layout from the design (vet point 4, from memory, to check in M0): index 3, width 5..6, height 7..8, dwMaxVideoFrameBufferSize 17..20, default interval 21..24, bFrameIntervalType 25, intervals from 26 (4 bytes each; with type 0, min/max/step as three numbers). Each frame writes eight numbers (its dwMaxVideoFrameBufferSize is one of them, so H3 can take it, vet point 4). A class item shorter than 3 is refused -2; a frame before any format is refused -2; a frame with width or height 0 is -3; intervals running past the frame's length are -4.
- **04**: bytes a second and frames a second are both written to `m` (one function answers both); MJPEG uses `max_frame` (dwMaxVideoFrameBufferSize, from 03) and bpp 0 is the MJPEG flag; interval under 1 is refused; rounding of frames a second is down.
- **05**: alternate 0 answers 0 whatever packet and trans; the checks are in the order alt, packet, trans. A high-speed microframe is 7,500 bytes; 80% of it is 6,000 bytes (vet point 5: stated in bytes throughout, the budget is an input D2 at 6,000).
- **06**: H5 as revised (vet point 3): a candidate has six numbers (bytes a second, bytes a microframe, alternate, format index, frame index, interval). Capacity test: fits only if its bytes a second is at most bus times the microframes a second of its interval, and at most its bytes a microframe times the same microframes a second (8,000 a second at interval 1, halved per interval step). Total order: largest bytes a second, then smaller alternate, then smaller format index, then smaller frame index; list position does not decide. Alternate 0 is never a candidate. `one_camera` writes nothing and answers the position.
- **07**: camera 2 takes, by the same total order, the first of its candidates that fits the capacity test against the bus minus camera 1's bytes a microframe; "no room for camera 2" is -3, with m[0] the choice kept and m[1] = -1. Refusal order -7, -1, -2, -3.
- **08**: bmHint is written as 1 (the design says "bmHint (2 bytes)" without a value; 1 is the reading, since the interval is significant); the bytes after 7 are not written; interval range checked as 0 to 2^32-1; refusals -1 (len not 26..34), -2 (len > len(p)), -3 (fmt 0 or over 255), -4 (frm 0 or over 255), -5 (interval out of range).
- **09**: D3 (vet point 6, settled): one rule. An answer is accepted when its interval is at least the asked interval, whatever its format and frame; otherwise it is refused -3 (a higher rate). Format and frame indices are reported in `m`. Refusal -1 also covers `m` shorter than 5; -2 when the answer's format or frame index is 0. The step does not compare format or frame with the asked ones (the design's D3 says the changed choice is the device's, at a lower or equal rate).
- **10**: the stop is the answer 4 (after a refusal, or after step 3 succeeds); the next step is `for_step + 1` on success; the answers 0 to 3 name the step to ask; refusals -1, -2, -3.
- **11**: a header length under 2 or over the count is -2; PTS needs header length at least 6, SCR at least 8, both at least 12 (2 plus the field sizes); the 2, 4 and 6 are labelled from `in/uvc-tables.md` (memory), to be checked in M0.
- **12**: the state is **six** words (word 5 DELIVERED, added by the answer to H8). `begin` checks six words; `append` answers 0 when appended (word 4 grows), -4 when no room (word 3 set). Words 1, 2 and 5 are not written by `append`.
- **13**: `whole` answers 1 (whole), 6 (damaged earlier, checked before size), 5 (size wrong); MJPEG is expected 0 (count only). Word 5 (DELIVERED) is not read.
- **14**: H8's rules as answered (vet point 2): rule 1 ERR; rule 2 start; rule 3 different FID (the old picture's fate is the answer, the new picture starts in the same call); rule 4 same FID after EOF or after delivery, -12; rule 5 same FID before begin, -13; rule 6 same FID, begun, not ended, no EOF: append, -10, or -14 on no room (a damaged picture: -16); rule 7 same FID, begun, not ended, EOF: append, judge, whole marks DELIVERED; rule 8 a payload that starts a picture with EOF is judged at once (never -10). The answers: a byte count (whole, delivered), -10 not yet, -11 ERR, -12 same FID after end or delivered, -13 same FID before begin, -14 no room, -15 wrong size, -16 damaged, **-17 old picture not ended when a different FID came** (the design leaves this case open: it says only "delivered if it has ended and is whole, else dropped"; a separate number is the one reading here the design did not state). Refusals -1, -2, -3 are checked first.

## The answer to the vet's points, as the requests carry them

1. H1a: the "under 1,024" rule is gone; count 4 is refused (-4); size over 1,024 refused (-2); size 0 with a count refused (-5). Alternate 5 (packet 0x1320: size 800, count 3) is accepted. (Step 01, oracle.)
2. H8: rules 6 and 7 are disjoint (rule 6 for no EOF, rule 7 for EOF); rule 8 starts a picture with EOF and judges it at once; DELIVERED (word 5) keeps a picture from being handed up twice. (Step 14.)
3. H5: capacity test and total order given. (Step 06, 07.)
4. H2: the class part's bounds given (step 02 said where the caller finds them; step 03 takes the bytes between them); the frame layout with offsets (step 03, from memory); dwMaxVideoFrameBufferSize per frame (step 03, for step 04). The alternate-1 interface descriptor is not inside alternate 0's class part (step 02, and the bounds of step 03's input).
5. Units: bytes throughout; 7,500 bytes a microframe, 6,000 for periodic traffic (the budget D2, an input to steps 06 and 07).
6. D3: one rule (step 09).

## Made again (the because pair `asks/vet.1-to-design.md`, answered `changed: yes`)

The answer changed the design's H1a, H2, H3's MJPEG input, H5, H8 (rules 6, 7 and 8, and DELIVERED), and D3. Parts of the run rested on those and were made again from the design as it now reads:

- **spec/01.md** (packet_split): the refusals (-3 removed; -4 kept; -5 added) and the count-3 rule: made again in full (the vet's point 1).
- **spec/02.md** (video_alternates): the packet refusals now come from step 01's rule, and the class part's bounds (point 4): made again in full.
- **spec/03.md** (formats): the frame layout with offsets, dwMaxVideoFrameBufferSize as an output, the byte-25 gap closed (point 4): made again in full.
- **spec/04.md** (rate): the MJPEG input is max_frame from step 03 (point 4 and H3): made again in full.
- **spec/05.md** (microframe_bytes): did not rest on the change (the packet arithmetic is in 01, and 05's own checks are unchanged); kept as it stood, except its checks' wording was re-read against the answer's units.
- **spec/06.md** (one_camera): the capacity test and the total order (point 3): made again in full.
- **spec/07.md** (two_cameras): camera 2 takes the first in the total order that fits (point 3): made again in full.
- **spec/08.md** (probe_write): did not rest on the change (H6's block layout is unchanged); kept.
- **spec/09.md** (probe_read): D3 as one rule (point 6): made again in full.
- **spec/10.md** (next_step): did not rest on the change; kept.
- **spec/11.md** (header): did not rest on the change (H7 is untouched by the answer); kept.
- **spec/12.md** (begin, append): the six-word state with DELIVERED (word 5) (point 2): made again in full.
- **spec/13.md** (whole): reads the six-word block and does not read word 5 (point 2): made again in full.
- **spec/14.md** (decide): H8's rules 1 to 8 as the answer orders them, the -12, -13 and -17 answers, rule 3's old-picture fate (point 2): made again in full.

The question asked of the earlier stage in this run's `ask` path: none. The file set above is the whole set.

## Compiler's last answer on the stubs

Command: `cancho test --std stub/tests/x_test.cho stub/src/usb_desc.cho stub/src/uvc_desc.cho stub/src/uvc_budget.cho stub/src/uvc_probe.cho stub/src/uvc_frame.cho`

```
running 1 test
test test_x ... ok

test result: ok. 1 passed; 0 failed
```

exit 0.

## Stub files and signatures, by module

- `stub/src/uvc_desc.cho`: `packet_split[&m](field, m)`, `video_alternates[&b, &m](b, n, m)`, `formats[&c, &m](c, n, m)`.
- `stub/src/uvc_budget.cho`: `rate[&m](...)`, `microframe_bytes(alt, packet, trans)`, `one_camera[&c](c, n, bus)`, `two_cameras[&a, &b, &m](a, na, b, nb, bus, m)`.
- `stub/src/uvc_probe.cho`: `probe_write[&p](p, len, fmt, frm, interval)`, `probe_read[&p, &m](p, len, fmt, frm, interval, m)`, `next_step(done, for_step, ok)`.
- `stub/src/uvc_frame.cho`: `header[&p, &m](p, n, m)`, `begin[&s](s, at, fid)`, `append[&s, &p, &q](s, at, pic, src, from, n)`, `whole[&s](s, at, expected)`, `decide[&s, &p, &q](s, at, pic, expected, fid, eof, err, src, from, n)`.

Changed in this run against `out/specify.2.md`: the candidate lists of steps 06 and 07 carry six numbers each (the sixth is the endpoint's interval, so no separate interval argument exists); the state block of steps 12 to 14 has six words, not five (word 5 DELIVERED).

## Files of this run

- `spec/01.md` to `spec/14.md`: one per step, no "## The test" part (the judge adds it).
- `stub/src/usb_desc.cho` (copied as it is), `stub/src/uvc_desc.cho`, `stub/src/uvc_budget.cho`, `stub/src/uvc_probe.cho`, `stub/src/uvc_frame.cho`.
- `stub/tests/x_test.cho`.
- `out/specify.3.md` (this file).

## Question to Design or Cut

None.
