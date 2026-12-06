# Specify, round 1: the camera's host side, eight steps

Made from `out/design.1.md` (round 1) and `out/cut.1.md`, with `set/cut.tsv` as the order. Steps 01 to 08 are written in `spec/01.md` to `spec/08.md`. Each step's request names its functions and gives their signatures; each signature is in the stub. Stubs in `stub/src/` (`uvc_ctl.cho`, `uvc_pay.cho`, `uvc_check.cho`, with `uvc_frame.cho` copied as it stands in the checkout, since `uvc_pay` and `uvc_check` import it) and the test shell `stub/tests/x_test.cho`.

## Readings chosen (where the design is silent, or two readings were possible but change nothing a caller can see)

Step 01 (`uvc_ctl`):
- `answer_meaning`: rule order is "equal to want" first, then "0 or more and under want", then -16, -10, else 4. A count over `want` falls to 4.
- `buffer_rule`: `n` outside 26..34 is -1 before the count is judged; a count below `n` (including negative) is 1 (short).

Step 02 (`uvc_ctl`), `setup`:
- The design names five kinds in its text and says "kind 0 to 5"; cut step 02 took five codes 0 to 4 and refused 5 (-1). Kept: codes 0 to 4 (probe-set, probe-get, commit-set, alternate-set, stop); code 5 is refused. Flagged for Design by the cut; the step does not wait for it.
- Kinds 3 and 4 use request type `0x01`, request `0x0B` (SET_INTERFACE), value = alternate (kind 3) or 0 (kind 4), index = interface, length 0 (USB 2.0 standard request; from memory, per the design). Kind 4 ignores `alt`.
- A negative `interface` is refused as -2 (the design's rule says "over 255"; a negative value cannot be a byte, so it is refused by the same answer). A negative `alt` is refused as -4.
- A slice `out` of fewer than 8 bytes is refused as **-5**, first. The design gives no refusal for it; the reading avoids a trap.

Step 03 (`uvc_pay`), `interval_kind`: the design's rule is kept in order; a negative `n` (-2) is met before a bad status (-1) (the design's own "refusals first" with `n` first, as the design's list gives it).

Step 04 (`uvc_pay`), `drop_interval`:
- The "block inside" test is stated inline (`at >= 0` and `at + 5 <= len(s)`). The design and the cut say "per `inside`, built", but no function `inside` is in the checkout (it is absent from `src/uvc_*.cho`, `usb_*.cho`); the rule is the same one `whole` and `append` use. Nothing a caller sees changes.
- Kind 2 (error): the design's H6 rule 3 says word 0 becomes 2 and the picture is dropped only when its EOF comes. The cut's wording ("as missed, but word 0 set to 2 first") would drop it at once. The spec follows the design: only word 0 changes; the drop comes later through `decide`. Its `drop_held` is private to `uvc_frame` and cannot be called from here, which is the other reason this is not done here.
- A kind other than 1, 2, 3 is answered -23 (the cut is silent); nothing written.
- A kind other than 1, 2, 3 is answered -23 (the cut is silent); nothing written.

Step 05 (`uvc_pay`), `take`:
- Signature: the design gives `take(s, at, pic, expected, src, n, status)` with no scratch. A payload's flags need three words of scratch for `header`, and an array literal does not convert to the `&!m [int]` parameter (checked by compiling a probe). So `take` takes `m` as a fourth slice argument the caller owns (3 words). This is a change of signature, recorded here; it changes what a caller passes, not any answer.
- A refusal of `header` is `-30 + h`. Its refusal -4 (m shorter than 3) therefore arrives as -34 only when `take` passes its own scratch of 3 words, which it always does.
- The payload's `decide` gets `from = h`, `n = n - h`, as the design says.

Step 06 (`uvc_check`), `markers`: a count `n` over `len(pic)` is refused -1 (the design gives only the under-4 refusal). Reading kept: no byte past the slice is read.

Step 07 (`uvc_check`): `size_ok` follows the design's rule with `expected` under 0 refused first (-2). `crc32`: bitwise, reflected, IEEE; the check value `0xCBF43926` for `123456789` is in the request; the CRC is from memory (design item D2, owner's choice, default CRC-32).

Step 08 (`uvc_check`), `judge`:
- Signature `judge(s, at, pic, expected, out, at_out)`: the design says the CRC goes "in a word the caller names"; the cut's form is kept, with `out` and an index `at_out`.
- Two checks not in the design, both this function's own and both answered before anything is read or written: `n` (the picture's byte count, from word 2) under 0 or over `len(pic)` is -3; `at_out` not inside `out` is -4. These protect the reads and the write from trapping; the design names no refusal for either.
- `whole`'s answers 6 and 5 are returned as they are (the design's H10 says "the first refusal's number"; 6 and 5 are not refusals of `judge`'s own, so they are answered as `whole` gives them). Flagged: a damaged picture answers 6, a size-mismatch 5, in place of a plain 0.

## Decisions for the owner (D1 to D3 of the design)

Unchanged: D1 (the status mapping) and D3 (seam 2) are the machine's and the layer's; the host items do not wait. D2 (CRC-32) is the default taken by step 07.

## Compiler's last answer on the stubs

Command: `cancho test --std stub/tests/x_test.cho stub/src/uvc_frame.cho stub/src/uvc_ctl.cho stub/src/uvc_pay.cho stub/src/uvc_check.cho`
Answer (exit 0, run twice, last as follows): `running 1 test` / `test test_x ... ok` / `test result: ok. 1 passed; 0 failed`

Note on the kind-2 reading (step 04), for Design to confirm: the cut's text would drop the held picture at once on an error; the design's H6 rule 3 says the picture is dropped only when its EOF comes. The spec follows the design. The reading changes what a call of `drop_interval` leaves in word 3 and word 4, so it is listed here for confirmation rather than asked, since the design's own words are explicit.

Note: `stub/src/probe_local.cho` was written as a probe of the local-array question (it failed: an array literal is not accepted as `&!m [int]`). It is not one of the stubs and is not passed to the compiler; it should be ignored.

## Made again

Not applicable: round 1, no earlier output to correct.

## Files

- `spec/01.md` … `spec/08.md`: the eight requests (no "The test" part).
- `stub/src/uvc_ctl.cho`, `stub/src/uvc_pay.cho`, `stub/src/uvc_check.cho`, `stub/src/uvc_frame.cho`: the stubs (`uvc_frame` as in the checkout, per its own name).
- `stub/tests/x_test.cho`: the compile check.
