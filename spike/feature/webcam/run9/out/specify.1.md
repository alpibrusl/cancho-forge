# Specify (specify.1): requests and stubs for the nine steps

Made from `out/design.1.md` (design.1) and `out/cut.1.md` (cut.1). `set/cut.tsv` is not in the checkout nor the run
directory; the order and the uses are taken from `out/cut.1.md` section 2, which gives the same table.

## Files

- `spec/01.md` .. `spec/09.md`: the requests (no "## The test" part).
- `stub/src/uvc_desc.cho`, `stub/src/uvc_plan.cho`, `stub/src/uvc_probe.cho`, `stub/src/uvc_frame.cho`: the stubs.
- `asks/specify.1-to-design.md`: two questions for Design (step 09). Not blocking: the defaults are taken (below).
- Not asked of Cut: no step cannot be specified as cut.

## Functions named, by step (the `fn` line of each request)

| step | module | functions named |
|---|---|---|
| 01 | uvc_desc | find_interfaces |
| 02 | uvc_desc | frames |
| 03 | uvc_desc | alternates |
| 04 | uvc_plan | rate, picture_bytes |
| 05 | uvc_plan | choose |
| 06 | uvc_plan | plan_two |
| 07 | uvc_probe | probe_write, probe_read |
| 08 | uvc_frame | header |
| 09 | uvc_frame | picture_add, picture_state |

## Readings chosen (each changes a caller-visible answer; listed so the judge and Design can see them)

**Step 01.** `desc_at` refusals pass through unchanged as the answer (not negated again: they are already negative).
Refusal numbers -40 (out too short), -41 (total under 9), -42 (n or total out of range), -20 (no control), -21 (no
streaming), -43 (room). The cut's "-5 mapping" test is answered by `desc_at`'s own -5 (length under 2), unchanged.
Taken from the design's rule "the same numbers"; no question needed.

**Step 02.** Layout of `out`: word 0 formats, word 1 frames dropped, then per format its subtype word and per frame a
marker word 1 plus fields. Refusal numbers -50..-53 are the request's own choice (the design gives none). Design's
"frame dropped and counted" is kept.

**Step 03.** Alternate 0 is written as a record of zeros with kind 0 (the design says alternate 0 has no endpoint).
Bulk/interrupt alternates are listed with their kind and cost 0 (not counted). A packet over 1,024 refuses only that
alternate (-64), the walk goes on; the function's own answer stays 0. This is the reading of the design's "refused for
that alternate with a number". Refusal -65 for room.

**Step 04.** `picture_bytes` for MJPEG answers -1 ("to be probed"), as the design says the MJPEG size is not in the
descriptor. `rate` for interval 0 or under answers -70.

**Step 05.** The fit rule: a record fits when `alt_cost * 8000 >= needed`, with needed = `budget` for MJPEG (the design's
"fits any alternate of at least the budget's share" read as the alternate's bandwidth reaching the budget) and
`width * height * 2 * rate` for uncompressed. This MJPEG rule is the one reading the design leaves open ("the budget's
share" in H4 is not defined); the builder must not add another. Preference order 0 is the design default (MJPEG first,
then size, then rate); order 1 is the reverse of the subtype preference only. Refusals -80..-86, distinguishing "no
candidate" (-84) from "uncompressed over budget" (-85) and "nothing fits at all" (-86).

**Step 06.** Reduction rule (D3 default): the second camera is given its lowest-rate candidate that fits at any
alternate under the budget left, among records of the same format and frame size as its first candidate; if none,
refused, word 15 = 2, answer 1. The first camera's bytes a second for an MJPEG choice are taken as the alternate's full
bandwidth (`cost * 8000`), since the probe's size is unknown here. Refusals -90..-92 are the request's own choice.

**Step 07.** Probe write: bmHint is 1 (little-endian bytes 1, 0) and all other fields but format, frame, interval are 0;
bytes 18..25 are not written (the design says the camera fills them). Indices are checked against counts passed as
numbers (D4 default: yes). Refusals -100..-105 are the request's own choice.

**Step 08.** Refusal order: `out` too short -110, `n` -111, header length -112, ERR -113 (checked after -112), optional
fields past `h` -114. (Design lists four refusals; the request adds `out` and `n` checks, which are required by the
bounds.)

**Step 09.** Q1 (lost picture: a flip while a picture is open and no EOF, counted lost, new picture starts) and Q2
(ERR discards the open picture whatever its FID): both are the defaults stated in `asks/specify.1-to-design.md`, taken
because they are the only readings where "lost" and "discarded" have an event; Design may answer otherwise and step 09
changes. The "delivered size" answer conflates an empty delivered picture with nothing; the caller uses `st[7]` to tell
them apart (chosen; the design does not say). Refusals -120..-123 are the request's own choice.

## Two readings not taken from the design (none changes a function's answer for a caller that follows its request)

- Step 06 word layout and step 05 `out` layout: words are the request's own choice; the design names records but not
  word offsets.
- The MJPEG budget share in step 05 is the one place the design is silent; the chosen rule is stated in the request.

No other reading needed a question. Nothing in the design needed a change to the cut.
