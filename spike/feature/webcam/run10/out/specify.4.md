# Specify (run specify.4): the video class host part, 14 requests

Made from `out/design.1.md` (design revision 3, the answer to `asks/vet.3-to-design.md`), `out/cut.4.md` (cut 4) and `set/cut.tsv`. The `before` output was `out/specify.3.md`. Made again after the `because` pair `asks/vet.3-to-design.md` / `asks/vet.3-to-design.answer.md` (changed: yes). The answer changed H6 (the asked pair plus a candidate list), D3 (one rule against the list), H8 (DELIVERED state as rule 0, damaged-picture rule 1a, rule 3 for an undelivered old picture with reason 7 for an old picture not ended, rule 4 only for undelivered pictures). Parts that rested on those were made again; the rest were kept as they stood.

No question is asked of Design or Cut in this run (`ask` not written): every open point below is taken as a stated reading, and none changes an answer a caller can see beyond what the request states.

## Requests

| step | file | module | functions named (in the request's signature block) | uses |
|---|---|---|---|---|
| 01 | spec/01.md | uvc_desc | packet_split | nothing |
| 02 | spec/02.md | uvc_desc | video_alternates | usb_desc.desc_at, usb_desc.config_head; 01 (rule restated) |
| 03 | spec/03.md | uvc_desc | formats | nothing |
| 04 | spec/04.md | uvc_budget | rate | nothing |
| 05 | spec/05.md | uvc_budget | microframe_bytes | nothing (numbers from 01, 02) |
| 06 | spec/06.md | uvc_budget | one_camera | nothing (numbers from 04, 05) |
| 07 | spec/07.md | uvc_budget | two_cameras | 06 (one_camera) |
| 08 | spec/08.md | uvc_probe | probe_write | nothing |
| 09 | spec/09.md | uvc_probe | probe_read | nothing (asked pair and candidate list as numbers) |
| 10 | spec/10.md | uvc_probe | next_step | nothing |
| 11 | spec/11.md | uvc_frame | header | nothing |
| 12 | spec/12.md | uvc_frame | begin, append | nothing (11 as numbers) |
| 13 | spec/13.md | uvc_frame | whole | nothing |
| 14 | spec/14.md | uvc_frame | decide | 12 (begin, append), 13 (whole) |

Stubs: `stub/src/usb_desc.cho` (copied from the checkout as it is, `edition 12;`; imported by `uvc_desc`; the checkout's own `usb_cfg.cho` is `edition 14;` and is not used), `stub/src/uvc_desc.cho`, `stub/src/uvc_budget.cho`, `stub/src/uvc_probe.cho`, `stub/src/uvc_frame.cho`. Test shell: `stub/tests/x_test.cho`.

## Signatures, as in the stubs (the block the requests name)

```
pub fn packet_split[&m](field: int, m: &!m [int]) -> [] int
pub fn video_alternates[&b, &m](b: &b [byte], n: int, m: &!m [int]) -> [] int
pub fn formats[&c, &m](c: &c [byte], n: int, m: &!m [int]) -> [] int
pub fn rate[&m](width: int, height: int, interval: int, bpp: int, max_frame: int, m: &!m [int]) -> [] int
pub fn microframe_bytes(alt: int, packet: int, trans: int) -> [] int
pub fn one_camera[&c](c: &c [int], n: int, bus: int) -> [] int
pub fn two_cameras[&a, &b, &m](a: &a [int], na: int, b: &b [int], nb: int, bus: int, m: &!m [int]) -> [] int
pub fn probe_write[&p](p: &!p [byte], len: int, fmt: int, frm: int, interval: int) -> [] int
pub fn probe_read[&p, &l, &m](p: &p [byte], len: int, fmt: int, frm: int, interval: int, list: &l [int], nl: int, m: &!m [int]) -> [] int
pub fn next_step(done: int, for_step: int, ok: int) -> [] int
pub fn header[&p, &m](p: &p [byte], n: int, m: &!m [int]) -> [] int
pub fn begin[&s](s: &!s [int], at: int, fid: int) -> [] int
pub fn append[&s, &p, &q](s: &!s [int], at: int, pic: &!p [byte], src: &q [byte], from: int, n: int) -> [] int
pub fn whole[&s](s: &s [int], at: int, expected: int) -> [] int
pub fn decide[&s, &p, &q](s: &!s [int], at: int, pic: &!p [byte], expected: int, fid: int, eof: int, err: int, src: &q [byte], from: int, n: int) -> [] int
```

Changed in this run against `out/specify.3.md`: step 09's signature gains `list: &l [int], nl: int` (the candidate pairs, from the answer's H6). Its stub comment and its request carry the change. No other signature changed.

## The readings chosen, by step

- **01**: refusals in the order -7 (m short), -1 (field range), -2 (size over 1,024, from memory), -4 (count 4, bits 12..11 = 3, from memory), -5 (size 0 with a count). A count of 3 at a size under 1,024 is accepted: the earlier "under 1,024" rule is withdrawn.
- **02**: output layout in `m` (interface number at m[0], then five numbers per alternate); a walk that runs out of room stops and is not a refusal; alternate 0 is not written; an alternate with no endpoint is not written; a broken type-4 (shorter than 4 bytes) or type-5 (shorter than 7 bytes), or a packet field step 01 refuses, is -10; "cut short" is -12 only when the answer needs bytes past the cut. The class part's start and end are not answered here; the caller bounds it (the byte after the 9-byte interface descriptor; the first endpoint descriptor, the next type-4 interface descriptor, or the configuration's end).
- **03**: frame layout from the design (from memory, to check in M0): index 3, width 5..6, height 7..8, dwMaxVideoFrameBufferSize 17..20, default interval 21..24, bFrameIntervalType 25, intervals from 26 (4 bytes each; with type 0, min/max/step as three numbers). Each frame writes eight numbers, including dwMaxVideoFrameBufferSize for step 04. Refusals -1, -2, -3, -4, -7 as in the request.
- **04**: bytes a second and frames a second both written to `m` (one function). MJPEG uses `max_frame` with bpp 0 as the MJPEG flag. Interval under 1 refused (-1). Frames a second rounded down. Check order: -7, -1, -2, -3, -5, -4 (the -5 before -4 stated).
- **05**: alternate 0 answers 0 whatever packet and trans; checks in the order packet range, trans range, zero packet on a non-zero alternate (-1, -2, -3). Bytes throughout: 7,500 a microframe high speed, 6,000 periodic (the bus input D2).
- **06**: the candidate list has six numbers each; capacity test (a) bytes a second at most bus × microframes a second, (b) at most bytes a microframe × the same; total order (larger bytes a second; smaller alternate; smaller format; smaller frame); alternate 0 never a candidate; microframes a second 8,000 / 2^(i-1). Refusals -1, -2, -3.
- **07**: camera 2 takes, by the same total order, the first candidate that fits against the reduced bus (bus minus camera 1's bytes a microframe); refusal order -7, -1, -2, -3; on -3, m[0] keeps camera 1's choice and m[1] = -1.
- **08**: bmHint written as 1 (the design gives no value; 1 is the reading); bytes after 7 not written; interval range 0 to 2^32 - 1; refusals -1 (len not 26..34), -2 (len > len(p)), -3 (fmt 0 or over 255), -4 (frm 0 or over 255), -5 (interval out of range).
- **09**: the rule (D3, as revised): the answer's format index equals fmt or is on the list; the frame index equals frm or is on the list; the interval is at least the asked interval. With an empty list the indices must equal the asked ones. Refusals: -1 (len under 26 or over len(p), m under 5, list shorter than 2 × nl, nl under 0), -2 (format or frame index 0, checked before -3), -3 (rule not met). The list is a numbers input, empty by default.
- **10**: the stop is the answer 4; success gives `for_step + 1` (for_step 0 to 2); a success of step 3 is the stop; refusals -1, -2, -3.
- **11**: header length under 2 or over the count is -2; PTS needs header length at least 6, SCR at least 8, both at least 12; the 2, 4 and 6 labelled from memory, to be checked in M0.
- **12**: the state is **six** words (word 5 DELIVERED, added by the answer). `begin` checks six words; `append` answers 0 when appended (word 4 grows), -4 when no room (word 3 set). Words 1, 2 and 5 are not written by `append`.
- **13**: `whole` answers 1 (whole), 6 (damaged earlier, checked before size), 5 (size wrong); MJPEG expected 0 (count only). Word 5 is not read.
- **14**: H8's rules as the answer orders them: rule 0 (DELIVERED, same FID: -12); rule 1 ERR (-11); rule 1a (damaged, same FID: -16); rule 2 start; rule 3 different FID with an undelivered old picture: the old picture's fate (whole = its byte count, delivered; -15 size wrong; -16 damaged; -17 not ended), the new payload not consumed and presented on the next call; rule 4 same FID after end or delivery (-12, undelivered only); rule 5 same FID before begin (-13); rule 6 same FID, begun, no EOF (-10, or -14 on no room; -16 if damaged); rule 7 same FID, EOF (judge; whole marks DELIVERED); rule 8 a payload starting a picture with EOF is judged at once. Refusals -1, -2, -3 first.
  - **Reading (new in this run, stated in the request)**: a different FID after a DELIVERED old picture is not rule 3 (rule 3 judges only an undelivered old picture); the state is cleared and rule 2 starts the new picture (answer -10, or its fate with EOF). Stated in the request's oracle (a).
  - **-17** (old picture not ended at a new FID): a number of its own, as in cut 4 and the vet's point 2(b) answer (the answer's "reason 7" is the drop reason; -17 is the number this request gives it, so a caller can tell it apart from -15 and -16).

## Compiler's last answer on the stubs

Command: `cancho test --std stub/tests/x_test.cho stub/src/usb_desc.cho stub/src/uvc_desc.cho stub/src/uvc_budget.cho stub/src/uvc_probe.cho stub/src/uvc_frame.cho`

```
running 1 test
test test_x ... ok

test result: ok. 1 passed; 0 failed
```

exit 0.

## Files of this run

- `spec/01.md` to `spec/14.md`: one per step, no "## The test" part (the judge adds it).
- `stub/src/usb_desc.cho` (copied as it is), `stub/src/uvc_desc.cho`, `stub/src/uvc_budget.cho`, `stub/src/uvc_probe.cho`, `stub/src/uvc_frame.cho`; `stub/tests/x_test.cho`.

## Made again

The `because` pair (`asks/vet.3-to-design.md`, answered `changed: yes`). The answer changed H6 (the asked pair and a candidate list), D3, and H8 (rule 0, rule 1a, rule 3 with reason 7 for an old picture not ended, rule 4 for undelivered only, the DELIVERED state). The parts resting on those were made again:

- **spec/09.md** (probe_read): the candidate list input (the stub signature changed too) and D3 as the answer's rule: made again in full.
- **spec/12.md** (begin, append): six words; DELIVERED owned by step 14: made again in full.
- **spec/13.md** (whole): reads the six-word block and does not read word 5: made again in full.
- **spec/14.md** (decide): rules 0 to 8 in the answer's order, -12, -13, -17, reason 7 as -17, the reading for a different FID after a DELIVERED picture: made again in full.
- **spec/01.md, 02.md, 03.md, 04.md, 06.md, 07.md**: rested on the earlier vet answer (H1a, H2, H3's MJPEG input, H5), which this run rewrote in full from the design as it reads; each was re-read against the design and rewritten in full where the text had drifted (the step 02 -10 bound is now 4 bytes, as the stub states).
- **spec/05.md** (microframe_bytes): did not rest on the change; re-read against the answer's units and kept in substance.
- **spec/08.md** (probe_write): did not rest on the change (H6's block layout is unchanged); re-read and kept in substance.
- **spec/10.md** (next_step): did not rest on the change; kept, with its oracle line corrected (the earlier oracle line was unclear and is now stated plainly).
- **spec/11.md** (header): did not rest on the change (H7 is untouched by the answer); re-read and kept in substance; its oracle line made plain.
- **Stub** `stub/src/uvc_probe.cho`: the step 09 signature and its comment changed (the list input); recompiled, exit 0.
