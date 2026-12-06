# Specify: isochronous IN host items (#195)

Source: `out/cut.1.md` (steps 01 to 06, `set/cut.tsv`), `out/design.1.md`. One module, `src/xhci_iso.cho`, edition 12,
no imports, effect rows `[]`.

## Requests and stubs

| step | request | functions named (signature in the request) |
|---|---|---|
| 01 | `spec/01.md` | `slot_size`, `tds_in_ring`, `td_buffer` |
| 02 | `spec/02.md` | `isoch_trb` |
| 03 | `spec/03.md` | `iso_endpoint` |
| 04 | `spec/04.md` | `stop_endpoint`, `input_flags` |
| 05 | `spec/05.md` | `event_kind` |
| 06 | `spec/06.md` | `event_intervals` |

Stub: `stub/src/xhci_iso.cho` (all nine functions, bodies `return 0;`, each under a comment naming its step).
Test stub: `stub/tests/x_test.cho`.

## Readings chosen (each is in its request)

- Step 01: `tds_in_ring` checks `slot < 1` (answer -3, rule 2 of the numbered list: after the `room` check, before the
  division). The design gives no refusal for it. No caller-visible change, since `slot_size` never answers 0.
- Step 02: no mask on `(t - 1) << 16`; the design's formula is written as it stands. No refusal for a large `t`.
- Step 04, `input_flags`: the slice length is checked last (-3), after `dci` (-1) and `drop` (-2), so the design's
  answers for `dci` and `drop` hold for every length; nothing is written on a refusal. Its codes are per function, counted from 1 (`stop_endpoint` -1..-4, `input_flags` -1..-3); the same
  rule for every function in the module.
- Step 05 (`event_kind`): the code is classified before any TD is checked (design section 5, Q1, reading taken).
- Step 06 (`event_intervals`): the TD search for `i` is repeated here (from `event_kind`); `w[5]` is unchanged for
  answer 2; `w[5]` is set to 1 for answer 1 whatever `skipping` was (design section 5, Q2 and Q3, readings taken).

## Compiler's last answer on the stubs

`cancho test --std stub/tests/x_test.cho stub/src/xhci_iso.cho`: exit 0.

```
running 1 test
test test_x ... ok

test result: ok. 1 passed; 0 failed
```

## Questions

None sent. Every choice above changes no answer in the design that the design leaves open; where the design is silent
(the input_flags length check and the per-function codes) the choice is listed and is local to its function. No
ask file was written.

## Made again

Answer to `vet.2` (`asks/vet.2-to-specify.answer.md`, `changed: yes`):

- Question 3 (input_flags): the length check moved to last; `spec/04.md` and the readings above were made again.
- Question 4 (tds_in_ring): the `slot < 1` -3 is rule 2 of the numbered list; `spec/01.md` and the stub comment were made again.
- Question 2 (call form): stated in `spec/06.md` step 1; checked by compiling `stub/tests/callcheck.cho` (passes).
- Question 1 (Stopped events): no change; no part rested on it.

Compiler's last answer on the stubs after the change: `cancho test --std stub/tests/x_test.cho stub/src/xhci_iso.cho`: exit 0, `test test_x ... ok`, 1 passed.
