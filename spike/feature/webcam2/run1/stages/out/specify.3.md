# Specify, round 3: the camera's host side, eight steps

Made from `out/design.1.md` as changed by `asks/vet.2-to-design.answer.md`, and `out/cut.3.md`, with `set/cut.tsv` as the order. Steps 01 to 08 are in `spec/01.md` to `spec/08.md`. Stubs in `stub/src/` (`uvc_ctl.cho`, `uvc_pay.cho`, `uvc_check.cho`; `uvc_frame.cho` as in the checkout). Test shell `stub/tests/x_test.cho`.

The two `ask` paths (`asks/specify.3-to-design.md`, `asks/specify.3-to-cut.md`) were not written: nothing blocks this stage. The answer to vet round 2 settles the points it raised.

## Changes this round (answers to vet round 2)

- Step 08 (`judge`), `spec/08.md` and the stub comment: rule 2 says `whole` 1 is the only answer that goes on; -1, -2, 5, 6 are returned as themselves (answer 1, item 1). A new rule 3: word 0 not 3 gives -5 (answer item 2); word 2 under 0 or over `len(pic)` gives -3 and `at_out` outside `out` gives -4 (answer item 3). The refusal order is: `expected` under 0 (-2), `whole`'s, -5, -3, -4, the marker refusal (-40 + r).
- Step 04 and step 05: rest on nothing this answer changed; kept as round 2 made them (the error interval is not a drop, answer to vet 1).
- Steps 01, 02, 03, 06, 07: rest on nothing the answer changed; kept.

## Readings chosen (where the design is silent, or two readings were possible but change nothing a caller can see)

Step 01 (`uvc_ctl`):
- `answer_meaning`: rule order is "equal to want" first, then "0 or more and under want", then -16, -10, else 4. A count over `want` falls to 4.
- `buffer_rule`: `n` outside 26..34 is -1 before the count is judged; a count below `n` (including negative) is 1 (short).

Step 02 (`uvc_ctl`), `setup`:
- Kinds 0 to 4; kind 5 is refused (-1).
- Kinds 3 and 4 use request type `0x01`, request `0x0B` (SET_INTERFACE), value = alternate (kind 3) or 0 (kind 4), index = interface, length 0 (USB 2.0 standard request; from memory, per the design). Kind 4 ignores `alt`.
- A negative `interface` is refused as -2. A negative `alt` is refused as -4.
- A slice `out` of fewer than 8 bytes is refused as -5, first. The design gives no refusal for it; the reading avoids a trap.

Step 03 (`uvc_pay`), `interval_kind`: the design's rule is kept in order; a negative `n` (-2) is met before a bad status (-1).

Step 04 (`uvc_pay`), `drop_interval`:
- The "block inside" test is stated inline (`at >= 0` and `at + 5 <= len(s)`). No function `inside` is in the checkout; the rule is the one `whole` and `append` use. Nothing a caller sees changes.
- Kind 2 (error): not a drop (see round 2).

Step 05 (`uvc_pay`), `take`:
- Signature takes `m` as a fourth slice argument the caller owns (3 words). Changes what a caller passes, not any answer.
- A refusal of `header` is `-30 + h` (-31 to -34), as the design says.
- The payload's `decide` gets `from = h`, `n = n - h`.

Step 06 (`uvc_check`), `markers`: a count `n` over `len(pic)` is refused -1 (the design gives only the under-4 refusal). No byte past the slice is read.

Step 07 (`uvc_check`): `size_ok` follows the design's rule with `expected` under 0 refused first (-2). `crc32`: bitwise, reflected, IEEE; the check value `0xCBF43926` for `123456789` is in the request; the CRC is from memory (design item D2, owner's choice, default CRC-32).

Step 08 (`uvc_check`), `judge`:
- Signature `judge(s, at, pic, expected, out, at_out)`: the CRC goes to `out[at_out]`, the cut's form. (The design writes `crc_out`; the cut's form is kept.)
- The -3, -4 checks and the word-0 check -5 are this function's own, answered before anything is read or written; the design names -3/-4 only as the caller's job for `at_out`, and -5 as "not delivered" (answer to vet 2, items 2 and 3).
- `expected` under 0 is -2, checked first (from `whole`, kept as the design says).

## Decisions for the owner (D1 to D3 of the design)

Unchanged: D1 (the status mapping) and D3 (seam 2) are the machine's and the layer's; the host items do not wait. D2 (CRC-32) is the default taken by step 07.

## Compiler's last answer on the stubs

Command: `cancho test --std stub/tests/x_test.cho stub/src/uvc_frame.cho stub/src/uvc_ctl.cho stub/src/uvc_pay.cho stub/src/uvc_check.cho`
Answer (exit 0): `running 1 test` / `test test_x ... ok` / `test result: ok. 1 passed; 0 failed`

## Requests and the functions each names

- step 01 (`spec/01.md`): `answer_meaning`, `buffer_rule` (module `uvc_ctl`)
- step 02 (`spec/02.md`): `setup` (`uvc_ctl`)
- step 03 (`spec/03.md`): `interval_kind` (`uvc_pay`)
- step 04 (`spec/04.md`): `drop_interval` (`uvc_pay`)
- step 05 (`spec/05.md`): `take` (`uvc_pay`)
- step 06 (`spec/06.md`): `markers` (`uvc_check`)
- step 07 (`spec/07.md`): `size_ok`, `crc32` (`uvc_check`)
- step 08 (`spec/08.md`): `judge` (`uvc_check`)

## Made again

- Step 08 (`spec/08.md`, and the stub comment in `stub/src/uvc_check.cho`): made again because of vet 2 item 1 (`whole` 1 is the only answer that goes on; the word-0 rule -5 is new) and item 2 (the -5 for word 0 not delivered) and item 3 (the -3 and -4 checks, named as this function's own). The rule list, the notes, and the examples changed; the signature did not.
- Steps 01 to 07: no part rested on a changed answer; kept as they are.

## Files

- `spec/01.md` to `spec/08.md`: the eight requests (no "The test" part). Changed this round: `spec/08.md`.
- `stub/src/uvc_ctl.cho`, `stub/src/uvc_pay.cho`, `stub/src/uvc_check.cho`, `stub/src/uvc_frame.cho`: the stubs. Changed this round: the step 08 comment in `uvc_check.cho`.
- `stub/tests/x_test.cho`: the compile check (unchanged).
