# Specify (run specify.2): the video class host part, 14 requests

Made from `out/design.1.md` (as changed by the answer to `asks/specify.1-to-design.md`) and `out/cut.2.md` (cut 2). `set/cut.tsv` holds the same order. No question is asked of Design or Cut in this run: the one earlier question (Q1 reading of "out of order"; Q2 the expected-size input) was answered by `asks/specify.1-to-design.answer.md`, and both answers are taken as they stand.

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

Stubs: `stub/src/usb_desc.cho` (copied from the checkout, as it is, with `edition 12;`; it is imported by `uvc_desc`), `stub/src/uvc_desc.cho`, `stub/src/uvc_budget.cho`, `stub/src/uvc_probe.cho`, `stub/src/uvc_frame.cho`. Test shell: `stub/tests/x_test.cho`.

## Readings chosen (where the choice changes an answer a caller can see)

Each is stated in its request; listed here by step.

- **01**: the check order is size length first (m), then field range, then size over 1,024, then count 4, then count 3 at a size under 1,024. Count 4 (bits 12..11 = 3) is refused; the design gave no answer for it.
- **02**: the output layout in `m` (interface number at m[0], then five numbers per alternate); a walk that runs out of room stops and is not a refusal; alternate 0 is not written; an alternate with no endpoint is not written; a broken type-4/type-5 descriptor is refused -10; "cut short" is refused only when the answer needs bytes past the cut.
- **03**: frame intervals are read from byte 27 as four bytes each; a continuous range (count 0) writes no intervals; a class-part descriptor shorter than 3 bytes is refused -2; a frame before any format is refused -2.
- **04**: bytes a second and frames a second are both written to `m` (one function answers both); MJPEG uses `max_frame` and bpp 0 is the MJPEG flag; interval under 1 is refused.
- **05**: alternate 0 answers 0 whatever packet and trans; the checks are in the order alt, packet, trans.
- **06**: `one_camera` writes nothing; the candidate layout is three numbers each; the choice is the most bytes a second among fitting candidates; ties on bytes a second go to the larger bytes a microframe (the alternate's share), then the lower index (the design's H5 order).
- **07**: the refusal order is camera 1 (-1), camera 2 has no candidate (-2), no room (-3, with m[0] set and m[1] = -1). Camera 2 takes the lowest fitting index.
- **08**: bmHint is written as 1 (the design says "bmHint (2 bytes)" without a value; 1 is the reading, since the interval is significant); the bytes after 7 are not written; interval range checked as 0 to 2^32-1.
- **09**: the D3 rule: a changed format or frame is accepted when the device's interval is at least the asked interval; the answer is written to m[0..4] and the fields are at the offsets the design lists (2, 3, 4, 18, 22). Refusal -1 also covers m shorter than 5.
- **10**: the stop is the answer 4 (after a refusal or after step 3 succeeds); the next step is for_step + 1; the answers 0 to 3 name the step to ask.
- **11**: a header length under 2 or over the count is -2 (no separate code for byte 0 at n = 0: -2 also); PTS needs header length at least 6, SCR at least 8, both at least 12 (2 plus the field sizes), the 4 and 6 and the minimum 2 are labelled from `in/uvc-tables.md` (memory), to be checked in M0.
- **12**: append answers 0 when appended ("not yet" is the caller's reading of 0); no room is -4 and marks damage; word layout is five words in the caller's block.
- **13**: whole answers 1, 5 (size wrong), 6 (damaged earlier); MJPEG is expected 0.
- **14**: the answer codes: a count of 0 or more is a delivered whole picture; -10 not yet; -11 ERR; -12 same FID after EOF; -13 same FID before begin; -14 no room; -15 size wrong at end; -16 damaged at end. **Added code -17** (old picture not ended when a different FID came): the design leaves this case open (it says only "delivered if it has ended and is whole, else dropped"), and a separate code makes it distinguishable; it is the one reading here that the design did not state. Rule 2 starts a picture only when it is not begun and no FID is held (word 1 = 0 and word 0 = 0).

## Made again (the answer to `asks/specify.1-to-design.md`)

The answer (changed: yes) changed design H8 and D4: "out of order" as a separate rule is withdrawn; a different FID is rule 3 (never a refusal); the same FID is refused only after EOF (rule 4) or before a begin (rule 5); the expected size is an input (0 for MJPEG). Parts of this run that rest on that change, made again from the design as it now reads:

- **spec/14.md** (decide): the rules 1 to 7 and their order, the refusal answers -12 and -13, and rule 3 (the FID change and the old picture's fate) were written from the answer: made again in full.
- **spec/13.md** (whole): the expected-size input (0 for MJPEG, count only) is the answer's Q2: made again in full.
- **spec/12.md** (begin, append): the state block and the no-room answer -4 for the picture's room follow H8 rule 6: made again in full.
- **spec/11.md** (header): did not rest on the change (H7 is untouched by the answer); kept as it stood.
- Steps 01 to 10 did not rest on H8 or D4; kept as they stood.

Since the write of this run was made against the answer, no earlier `write` output of this run was carried forward unchanged; the file set above is the whole set.

## Compiler's last answer on the stubs

Command: `cancho test --std stub/tests/x_test.cho stub/src/usb_desc.cho stub/src/uvc_desc.cho stub/src/uvc_budget.cho stub/src/uvc_probe.cho stub/src/uvc_frame.cho`

```
running 1 test
test test_x ... ok

test result: ok. 1 passed; 0 failed
```
exit 0.

(Two errors were met and mended during the run, and the requests changed with them: `uvc_probe.probe_read` needed its region list `[&p, &m]`; `uvc_frame.whole` needed `[&s]` and `s: &s [int]`. Both are in the signature blocks as stubbed.)
