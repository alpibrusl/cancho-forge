# Requests for the cameras' host part, nine steps (specify.6)

Written from `out/design.1.md` (design.1), `out/cut.6.md` (cut.6), and `set/cut.tsv` (nine lines). Design and cut have not
changed since specify.5 (cut.6 is the same cut as cut.5; the inputs read in this run match those of specify.5). So the
requests of specify.5 stand, and the stubs of specify.5 stand: they were checked again in this run and compile.

No question is open to Design or Cut: no `asks/specify.6-*` file is written. The answers already on file
(`asks/specify.1-to-design.answer.md`, `asks/specify.2-to-design.answer.md`, `asks/specify.2-to-cut.answer.md`) are
settled and used as stated in each request.

## State of the outputs

* `spec/01.md` to `spec/09.md`: one request per step (the nine lines of `set/cut.tsv`). None has a "## The test" part.
* `stub/src/usb_desc.cho`: the checkout's module, verbatim (imported by the step 01 stub).
* `stub/src/uvc_desc.cho`, `stub/src/uvc_plan.cho`, `stub/src/uvc_probe.cho`, `stub/src/uvc_frame.cho`: every new function
  of steps 01 to 09, each body returning 0, each comment naming its step.
* `stub/tests/x_test.cho`: the one-test file that imports the five modules.

## Readings chosen, by step

Unchanged from specify.5 (the readings are stated in each request; the choices that change no caller-visible answer are
listed there). In short:

* 01 find_interfaces: `desc_at` refusals -1 .. -7 pass through; -8, -9, -10, -20, -21 as the request states; a repeated
  streaming number is appended; a short `out` cuts the list and the count says how many were written.
* 02 frames: six words per frame record; first interval only; dropped frames counted; refusals -50, -51, -53.
* 03 alternates: cost = packet x (mult + 1) for isochronous IN only; refusals -60, -61, -63; a packet over 1,024 refused
  with -62 (record kept, counted).
* 04 rate, picture_bytes: format subtype (4, 6, 16) as argument; MJPEG answers 0 ("to be probed"); overflow -3; interval
  of 0 or less -1; unknown format -2.
* 05 choose: MJPEG first or uncompressed first (order argument, D2 default); refusals -80 .. -86; ties go to the first.
* 06 plan_two: second camera reduced to its lowest-rate fitting candidate (D3 default); the first camera's MJPEG choice
  takes its alternate's full bandwidth.
* 07 probe_write, probe_read: bmHint written as 1; dwMaxVideoFrameSize and dwMaxPayloadTransferSize not written; count
  checks on (D4 default); read takes 26 bytes; refusals -100 .. -105.
* 08 header: refusals -110, -111, -112, -113, -114; check 3 precedes check 4.
* 09 picture_add, picture_state: reading (a) of specify.1 Q1 and the Q2 default, as the design's H7a states them.

## Functions, by request

| step | request | module | functions named |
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

## Compiler's last answer on the stubs

Command: `cancho test --std stub/tests/x_test.cho stub/src/usb_desc.cho stub/src/uvc_desc.cho stub/src/uvc_plan.cho stub/src/uvc_probe.cho stub/src/uvc_frame.cho`

```
{"ok":true,"command":"run","schema":"run.v1","data":{"program":"cancho","exit":0,"signal":null,"timed_out":false,"truncated":{"stdout":false,"stderr":false},"stdout":"running 1 test\ntest test_x ... ok\n\ntest result: ok. 1 passed; 0 failed\n","stderr":"","milliseconds":728},"meta":{"version":"0.1.0"}}
```

Exit 0: `test test_x ... ok`, 1 passed, 0 failed.
