# Specify, round 2: the camera's host side, eight steps

Made from `out/design.1.md` as changed in place by `asks/vet.1-to-design.answer.md`, and `out/cut.2.md`, with `set/cut.tsv` as the order. Steps 01 to 08 are in `spec/01.md` to `spec/08.md`. Stubs in `stub/src/` (`uvc_ctl.cho`, `uvc_pay.cho`, `uvc_check.cho`; `uvc_frame.cho` as in the checkout). Test shell `stub/tests/x_test.cho`.

## Changes this round (answers to vet round 1)

- Step 04 (`drop_interval`), kind 2 (error): an error interval is not a drop. Words 3 and 4 are not changed; word 0 becomes 2 only if it was 1; answer -21. The request (`spec/04.md`) and the stub comment are changed. Changed by the answer to vet 1, item 4.
- Step 05 (`take`), the example for an error interval: the state after is 2 (damaged), words 3 and 4 unchanged. `spec/05.md` changed; its signature (with the caller's scratch `m`) and rules were already as the answer gives them.
- Step 08 (`judge`): the full answer table (rules 1 to 5 in `spec/08.md`) was already in the round-1 request and matches the answer; the stub comment is brought in line with it. No change of signature.
- Steps 01, 02, 03, 06, 07: rest on nothing the answers changed; kept as in round 1.

## Readings chosen (where the design is silent, or two readings were possible but change nothing a caller can see)

Step 01 (`uvc_ctl`):
- `answer_meaning`: rule order is "equal to want" first, then "0 or more and under want", then -16, -10, else 4. A count over `want` falls to 4.
- `buffer_rule`: `n` outside 26..34 is -1 before the count is judged; a count below `n` (including negative) is 1 (short).

Step 02 (`uvc_ctl`), `setup`:
- Kinds 0 to 4 (probe-set, probe-get, commit-set, alternate-set, stop); kind 5 is refused (-1), as the answer to vet 1 says.
- Kinds 3 and 4 use request type `0x01`, request `0x0B` (SET_INTERFACE), value = alternate (kind 3) or 0 (kind 4), index = interface, length 0 (USB 2.0 standard request; from memory, per the design). Kind 4 ignores `alt`.
- A negative `interface` is refused as -2 (a negative value cannot be a byte). A negative `alt` is refused as -4.
- A slice `out` of fewer than 8 bytes is refused as -5, first. The design gives no refusal for it; the reading avoids a trap.

Step 03 (`uvc_pay`), `interval_kind`: the design's rule is kept in order; a negative `n` (-2) is met before a bad status (-1).

Step 04 (`uvc_pay`), `drop_interval`:
- The "block inside" test is stated inline (`at >= 0` and `at + 5 <= len(s)`). No function `inside` is in the checkout; the rule is the one `whole` and `append` use. Nothing a caller sees changes.
- Kind 2 (error): per the answer, not a drop (see Changes).

Step 05 (`uvc_pay`), `take`:
- Signature takes `m` as a fourth slice argument the caller owns (3 words), per the answer to vet 1, item 3. Changes what a caller passes, not any answer.
- A refusal of `header` is `-30 + h` (-31 to -34), as the design says.
- The payload's `decide` gets `from = h`, `n = n - h`.

Step 06 (`uvc_check`), `markers`: a count `n` over `len(pic)` is refused -1 (the design gives only the under-4 refusal). No byte past the slice is read.

Step 07 (`uvc_check`): `size_ok` follows the design's rule with `expected` under 0 refused first (-2). `crc32`: bitwise, reflected, IEEE; the check value `0xCBF43926` for `123456789` is in the request; the CRC is from memory (design item D2, owner's choice, default CRC-32).

Step 08 (`uvc_check`), `judge`:
- Signature `judge(s, at, pic, expected, out, at_out)`: the CRC goes to `out[at_out]`, the cut's form.
- Two checks not in the design, both this function's own, answered before anything is read or written: `n` (word 2) under 0 or over `len(pic)` is -3; `at_out` not inside `out` is -4. These protect the reads and the write from trapping; the design names no refusal for either.
- `whole`'s answers 5 and 6 are returned as themselves, per the answer to vet 1, item 2 (a damaged picture answers 6, a size-mismatch 5, not 0).

## Decisions for the owner (D1 to D3 of the design)

Unchanged: D1 (the status mapping) and D3 (seam 2) are the machine's and the layer's; the host items do not wait. D2 (CRC-32) is the default taken by step 07.

## Compiler's last answer on the stubs

Command: `cancho test --std stub/tests/x_test.cho stub/src/uvc_frame.cho stub/src/uvc_ctl.cho stub/src/uvc_pay.cho stub/src/uvc_check.cho`
Answer (exit 0): `running 1 test` / `test test_x ... ok` / `test result: ok. 1 passed; 0 failed`

## Made again

- Step 04 (`spec/04.md`, and its stub comment): made again because of vet 1 item 4 (answer: an error interval is not a drop). Rule 3, its example, and the stub comment changed.
- Step 05 (`spec/05.md`): made again because of vet 1 item 4 through its example of an error interval (the state after is now 2 with words 3 and 4 unchanged). Its rules and signature (with `m`) were already as the answer gives them.
- Step 08 (`stub/src/uvc_check.cho` comment only): the stub comment brought in line with the round-1 request's full table (vet 1 item 2). The request `spec/08.md` already had it; no part of step 08 rested on a changed answer otherwise.
- Steps 01, 02, 03, 06, 07: no part rested on a changed answer; kept as they are.

## Files

- `spec/01.md` … `spec/08.md`: the eight requests (no "The test" part). Changed: `spec/04.md`, `spec/05.md`.
- `stub/src/uvc_ctl.cho`, `stub/src/uvc_pay.cho`, `stub/src/uvc_check.cho`, `stub/src/uvc_frame.cho`: the stubs. Changed: comments in `uvc_pay.cho` (step 04) and `uvc_check.cho` (step 08).
- `stub/tests/x_test.cho`: the compile check (unchanged).
