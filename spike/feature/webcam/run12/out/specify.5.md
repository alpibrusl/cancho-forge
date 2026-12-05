# Specify (run specify.5): the video class host part, 14 requests

Made from `out/design.1.md` (design revision 4, with the answer `asks/vet.4-to-design.answer.md`, changed: yes), `out/cut.5.md` (cut 5) and `set/cut.tsv`. The `before` output was `out/specify.4.md`. Made again after the `because` pair `asks/vet.4-to-design.md` / `asks/vet.4-to-design.answer.md` (changed: yes). The answer changed H5 (the capacity test is per microframe: R, M, the remaining budget; the bytes-a-second test withdrawn; camera 2 against R), and H8 (the DELIVERED state, rule 1 with no picture held, rule 1b, rule 3 empties the held picture and does not consume the payload, rule 3a, rule 4 unreachable with a held state, rule 5 withdrawn). The parts resting on those were made again; the rest were kept as they stood.

No question is asked of Design or Cut in this run (`ask` not written): every open point below is taken as a stated reading, and none changes an answer a caller can see beyond what the request states. (The answer to vet.4 settled the H5 and H8 points; the readings below are the ones the answer left unstated.)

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

Changed in this run against `out/specify.4.md`: step 06's signature is unchanged (its body and text changed); step 07's signature unchanged (its text changed); steps 12 and 14 unchanged in signature; their texts changed. No signature changed.

## The readings chosen, by step

- **01**: refusals in the order -7 (m short), -1 (field range), -2 (size over 1,024, from memory), -4 (count 4, bits 12..11 = 3, from memory), -5 (size 0 with a count). A count of 3 at a size under 1,024 is accepted.
- **02**: output layout in `m` (interface number at m[0], then five numbers per alternate); a walk that runs out of room stops and is not a refusal; alternate 0 is not written; an alternate with no endpoint is not written; a broken type-4 or type-5, or a packet field step 01 refuses, is -10; "cut short" is -12 only when the answer needs bytes past the cut. The class part's start and end are not answered here; the caller bounds it.
- **03**: frame layout from the design (from memory, to check in M0). Each frame writes eight numbers, including dwMaxVideoFrameBufferSize for step 04. Refusals -1, -2, -3, -4, -7 as in the request.
- **04**: bytes a second and frames a second both written to `m`. MJPEG uses `max_frame` with bpp 0 as the MJPEG flag. Interval under 1 refused (-1). Frames a second rounded down. Check order: -7, -1, -2, -3, -5, -4.
- **05**: alternate 0 answers 0 whatever packet and trans; checks in the order packet range, trans range, zero packet on a non-zero alternate (-1, -2, -3). Bytes throughout: 7,500 a microframe high speed, 6,000 periodic (the bus input D2).
- **06** (revised for the answer): the candidate list has six numbers each (M, R, alternate, format index, frame index, interval); the capacity test is per microframe: (i) R at most bus, (ii) M at most R, (iii) M at most bus; the bytes-a-second test (a) of the earlier draft is withdrawn. Alternate 0 and an interval under 1 are passed over (not refused). Total order: larger M; then smaller alternate; then smaller format; then smaller frame. Refusals -1 (n under 1 or short list), -2 (bus under 0), -3 (no candidate). Reading: "passed over" for an interval under 1 is a reading (the design says only that such a candidate is not a candidate); it changes which candidate is chosen only for a candidate with a bad interval, which a caller cannot otherwise produce.
- **07** (revised for the answer): camera 2 is judged against the remaining budget bus minus camera 1's R (its reservation), with step 06's three-part test; refusal order -7, -1, -2, -3; on -3, m[0] keeps camera 1's choice and m[1] = -1. Reading: a bus under 0 reaches camera 1 through step 06 and is answered -1 here (camera 1's refusal first).
- **08**: bmHint written as 1 (the design gives no value; 1 is the reading); bytes after 7 not written; interval range 0 to 2^32 - 1; refusals -1 (len not 26..34), -2 (len > len(p)), -3 (fmt 0 or over 255), -4 (frm 0 or over 255), -5 (interval out of range).
- **09**: the rule (D3, as revised): the answer's format index equals fmt or is on the list; the frame index equals frm or is on the list; the interval is at least the asked interval. With an empty list the indices must equal the asked ones. Refusals: -1 (len under 26 or over len(p), m under 5, list shorter than 2 × nl, nl under 0), -2 (format or frame index 0, checked before -3), -3 (rule not met).
- **10**: the stop is the answer 4; success gives `for_step + 1` (for_step 0 to 2); a success of step 3 is the stop; refusals -1, -2, -3.
- **11**: header length under 2 or over the count is -2; PTS needs header length at least 6, SCR at least 8, both at least 12; the 2, 4 and 6 labelled from memory, to be checked in M0.
- **12** (revised for the answer): the state is **six** words (word 5 DELIVERED, written only by step 14). `begin` checks six words; `append` answers 0 when appended (word 4 grows), -4 when no room (word 3 set). Words 1, 2 and 5 are not written by `append`.
- **13**: `whole` answers 1 (whole), 6 (damaged earlier, checked before size), 5 (size wrong); MJPEG expected 0 (count only). Word 5 is not read.
- **14** (revised for the answer): the rules as the answer orders them: 0 (DELIVERED, same FID: -12); 1 (ERR, no picture held: -11, state none); 1a (damaged, same FID: -16); 1b (ERR into a held picture of the same FID: -11, damaged); 2 (start: -10, or -14 on no room; rule 8 with EOF); 3 (different FID, undelivered: the old picture's fate, the picture emptied, the payload NOT consumed: -17 not ended, -16 damaged, -15 size wrong, whole = its byte count, delivered); 3a (delivered, different FID: emptied with no answer, the payload not taken: -19); 4 (same FID, ended or delivered, undelivered: damaged, -12); 5 withdrawn; 6 (same FID, begun, no EOF: -10, or -14 with damage); 7 (same FID, EOF: whole marks DELIVERED, else -15/-16); 8 (a payload that starts a picture with EOF is judged at once).
  - **Readings (stated in the request)**: (a) -17 is the number for an old picture not ended at a new FID (the design's reason 7; a number of its own so a caller can tell it from -15 and -16). (b) -19 is the number for "not taken" under rule 3a, where the design gives no answer value (the design says the payload is returned as "not taken"; the number is this request's). (c) A different FID after a DELIVERED picture is rule 3a (empty, not taken), not rule 3; the next call starts the new picture by rule 2. (d) Rule 4 is kept with its damage-and-drop effect and noted as reachable only from a state the caller holds as ended.
  - Rule 3 "ended and whole" emits the byte count and marks the old picture DELIVERED and then empties it; the state after the call is none. This is the design's text ("delivered; its state stays as it is (the caller clears it on the next call's start)") read as: marked delivered for the count of the call, cleared by the call's end. Reading (e): the design's words allow both; the request states the emptied state, since a delivered picture cannot be emptied twice.
- **Refusals in the shared numbers**: -1 (block not inside `s`), -2 (from/n outside src; in 14 also a block or a count), -3 (expected under 0; in 14 only). The numbers -4 (no room, step 12), -10 to -19 (step 14) are not overlapping in meaning.

## Compiler's last answer on the stubs

Command: `cancho test --std stub/tests/x_test.cho stub/src/usb_desc.cho stub/src/uvc_desc.cho stub/src/uvc_budget.cho stub/src/uvc_probe.cho stub/src/uvc_frame.cho`

```
running 1 test
test test_x ... ok

test result: ok. 1 passed; 0 failed
```

exit 0.

## Files of this run

- `spec/01.md` to `spec/14.md`: one per step, no "## The test" part (the judge adds it). Made again in this run: `spec/06.md`, `spec/07.md`, `spec/12.md`, `spec/14.md`. Kept as they were: `spec/01.md` to `spec/05.md`, `spec/08.md` to `spec/11.md`, `spec/13.md`.
- `stub/src/usb_desc.cho` (copied as it is), `stub/src/uvc_desc.cho`, `stub/src/uvc_budget.cho` (made again), `stub/src/uvc_probe.cho`, `stub/src/uvc_frame.cho` (made again); `stub/tests/x_test.cho`.

## Made again

The `because` pair (`asks/vet.4-to-design.md`, answered `changed: yes`). The answer changed H5 (the per-microframe capacity test; camera 2 against R), H8 (the DELIVERED state, rule 1 and 1b, rule 3 empties and does not consume, rule 3a, rule 5 withdrawn, rule 4 for undelivered only). The parts resting on those were made again:

- **spec/06.md** (one_camera): the capacity test is per microframe (R, M, bus); the bytes-a-second test withdrawn; made again in full. Stub comment changed to match; `stub/src/uvc_budget.cho` recompiled, exit 0.
- **spec/07.md** (two_cameras): camera 2 judged against bus minus camera 1's R, with step 06's test; made again in full. Stub comment changed to match.
- **spec/12.md** (begin, append): six words; word 5 owned by step 14; made again in full (the earlier draft had a stale phrase "zero block" which is kept as "cleared block").
- **spec/14.md** (decide): the revised rule table (0, 1, 1a, 1b, 2, 3, 3a, 4, 5 withdrawn, 6, 7, 8); -19 for rule 3a; -17 kept; made again in full. Stub comment changed to match; `stub/src/uvc_frame.cho` recompiled, exit 0.
- **spec/13.md** (whole): does not rest on the change (it reads only words 3 and 4; the six-word layout is the one stated in the step 12 request). Kept as it stood, re-read against the answer.
- **spec/01.md to 05.md, 08.md to 11.md**: rest on nothing the answer changed (H1a, H2, H3, H4, H6, H7, H9 untouched by the answer). Kept as they stood.
- **stub/src/uvc_desc.cho, uvc_probe.cho**: unchanged; the signatures and comments of steps 01 to 03, 08 to 10 are not touched by the answer.
