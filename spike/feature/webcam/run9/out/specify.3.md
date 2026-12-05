# Requests for the cameras' host part, nine steps (specify.3)

Written from `out/design.1.md` (design.1), `out/cut.3.md` (cut.3), `asks/specify.2-to-design.answer.md` and
`asks/specify.2-to-cut.answer.md`. Each step's request is `spec/<step>.md`; the stubs are `stub/src/<module>.cho`.
No question is open to Design or Cut from this stage: no `asks/specify.3-*` file is written.

## Readings chosen, by step

* **01 find_interfaces** (uvc_desc): `desc_at`'s refusals pass through unchanged (-1 .. -7, settled by Design). Other
  answers: -8 (configuration total under 9, or not a configuration), -9 (`n` above the bytes), -10 (`out` shorter than 2
  words), -20 (no control interface), -21 (no streaming interface). The total length is the count `usb_desc.config_head`
  gives (its answer, the smaller of total and `n`). The interface number, class and subclass are read from bytes 2, 5, 6
  of an interface descriptor of length 9 or more; shorter interface descriptors are ignored. A repeated streaming
  interface number is recorded again (appended), not de-duplicated. When `out` is too short for the streaming list, the
  list is cut to the entries that fit and the count says how many were written. Answer 0. (Choice: no caller-visible
  difference beyond the count.)
* **02 frames** (uvc_desc): the format is recorded with its subtype (4, 6 or 16); each frame keeps its first interval
  and count, and for a continuous range its minimum (flag 1); the max and step are not written. A frame with an
  interval list keeps the first interval only (the plan reads the default rate). Dropped descriptors are counted and
  the answer is that count. Refusals -50 (`n` out of `b`), -51 (`out` under 2 words), -53 (no room; the formats kept
  whole). Choice: per-frame record of 6 words (not the design's full list of intervals), because the plan (step 04/05)
  takes one rate per candidate; the full list is not needed by any later step. Stated in the request.
* **03 alternates** (uvc_desc): cost = packet (bits 0..10) times (bits 11..12 plus 1) for an isochronous IN endpoint;
  0 for no endpoint, bulk, interrupt or isochronous OUT. A packet over 1,024 refuses that alternate with cost -62, the
  record kept, counted in the answer. Answer is the count of refused alternates; refusals -60, -61, -63 (no room).
  Choice: the alternate's record keeps the endpoint address and kind so the caller can tell them apart.
* **04 rate, picture_bytes** (uvc_plan): `picture_bytes` takes the format subtype (4, 6, 16) rather than a flag, so
  that an unknown format is refused (-2) rather than read as uncompressed. MJPEG answers 0, meaning "to be probed"
  (the design's rule: no size is assumed). Overflow above 2,000,000,000 is -3. `rate` answers -1 for an interval of
  0 or less. Choice: these error numbers are this stage's; no caller in the cut depends on other values.
* **05 choose** (uvc_plan): unchanged from the earlier request (`spec/05.md`): the candidate record is 8 words; MJPEG
  fits when its alternate's cost times 8000 reaches the budget; uncompressed needs width x height x 2 x rate; the order
  is 0 (MJPEG first) or 1 (uncompressed first) (decision D2 default). Refusals -80 .. -86. The MJPEG rule uses the
  budget (no size); step 06 uses the alternate's full bandwidth for the first camera's MJPEG choice. Taken as written.
* **06 plan_two** (uvc_plan): unchanged from `spec/06.md`: the second camera is reduced to its lowest-rate candidate
  that fits, the same format and frame size first (decision D3 default: reduce rate, then refuse); word 15 says which.
  Choice: when the first camera's MJPEG choice is judged for budget, its alternate's full bandwidth is taken (as the
  spec says).
* **07 probe_write, probe_read** (uvc_probe): unchanged from `spec/07.md`: bmHint is written as 1; the camera's
  dwMaxVideoFrameSize and dwMaxPayloadTransferSize are not written; the count checks against `nformats` and `nframes`
  are on (decision D4 default). Read takes 26 bytes; a longer answer is read by its first 26. Refusals -100 .. -105.
* **08 header** (uvc_frame): unchanged from `spec/08.md`: four refusals -111, -112, -113 (ERR), -114 (field past h),
  -110 (out too short); check 3 (header length) precedes check 4 (ERR). Choice: none beyond the spec's own.
* **09 picture_add, picture_state** (uvc_frame): unchanged from `spec/09.md`: reading (a) of specify.1 Q1 (a picture is
  open from its first payload with data; a FID flip while open and no EOF is a lost picture, counted, and a new one
  starts at the flipped payload) and the Q2 default (a damaged payload discards the open picture whatever its FID).
  Design has not answered those two readings in writing; they are taken as the spec states (and design.1 H7a says so).

## Functions, by request

Each name is the function a request first adds (its step), and each request's stub is in `stub/src/`.

| step | request | module | functions named (signatures in the request's last block) |
|---|---|---|---|
| 01 | spec/01.md | uvc_desc | find_interfaces |
| 02 | spec/02.md | uvc_desc | frames |
| 03 | spec/03.md | uvc_desc | alternates |
| 04 | spec/04.md | uvc_plan | rate, picture_bytes |
| 05 | spec/05.md | uvc_plan | choose |
| 06 | spec/06.md | uvc_plan | plan_two |
| 07 | spec/07.md | uvc_probe | probe_write, probe_read |
| 08 | spec/08.md | uvc_frame | header |
| 09 | spec/09.md | uvc_frame | picture_add, picture_state |

Stubs: `stub/src/uvc_desc.cho` (find_interfaces, frames, alternates), `stub/src/uvc_plan.cho` (rate, picture_bytes,
choose, plan_two), `stub/src/uvc_probe.cho` (probe_write, probe_read), `stub/src/uvc_frame.cho` (header, picture_add,
picture_state). Each body returns 0; each comment names its step.

## Notes for the judge

* The spec of 01 says `usb_desc.config_head` is used with a local 3-word `m`; the stub imports `usb_desc`.
* Step 02's layout is six words per frame record, not the design's list; step 04 reads rate from the first interval.
* Requests 05 to 09 were not rewritten by this stage (their text was already current with the design); they are
  listed here only so that the file is complete.
