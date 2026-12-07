# Judge output, run judge.1 (xhci_iso, steps 01-06): INCOMPLETE, not handed on

## Status

This stage is NOT complete. No held-out test file has been generated, no reference
module has been written, and no test has been run through the compiler. I am not
claiming a passing test result. Nothing below should be read as a verified judgement.

## What exists

- `judge/oracle.py`: a Python oracle with the rules of steps 01-06 transcribed from
  spec/01.md to spec/06.md. Step 01 and step 02 are transcribed; step 03 has a
  generator helper but its refusal table has at least one wrong comment (the row
  `(1, 0x80, 3, 1025, ...)` is labelled as a -5 case, but 1025 & 0x7ff = 1, so it is
  not a refusal). Steps 04 to 06 have oracle functions but no test generators. The
  generator does not yet write `set/proofs/*`.
- Nothing is in `judge/ref/src/`.

## Readings taken (from the requests; not yet tested)

- step 04: `input_flags` checks `len(o) < 2` last (the request says so explicitly).
- step 05: order is length (-1), ranges (-2), code classification (-5), then the TD
  check (-3) for kinds 0 and 3 only. Taken as the request states.
- step 06: `-4` (Success/Short Packet with `r > asked`) is checked before any word
  is written. Words are computed first and written only on a non-negative answer.
- step 06: kind 1 writes `w[5] = 1`; kind 2 leaves `w[5]` alone; kind 0 and 3
  leave `w[2]`/`w[3]` alone where the request says so.

## Could not test

- Nothing has been compiled or run. The reference implementations are absent, so
  no `test result:` line exists for any step.
- Step 03's check values (the design's section 4 inputs) are not given in the
  request text itself; they are referenced to a design I was not given. They are
  therefore not tested here, and the step-03 worked values are untested.
- Step 02 worked values are taken as the request's own inputs
  (buffer 0x1048000, length 800, packet 800, cycle 1 gives o[3] = 0x80001425).
  These are checked only in the oracle's head, not by a compiled test.

## Asserts per test

- None generated yet. The oracle's `Tests` class counts asserts; no file was written.

## Compiler's last answer

- None. The compiler was never run on a judge test or reference.

## Recommendation

This stage should be re-run to finish: (1) fix the step-03 refusal table, (2) add
the step 04-06 generators, (3) write `judge/ref/src/xhci_iso.cho` implementing the
six requests with the stub signatures, (4) run `cancho test --std` on each generated
proof file with the reference, and (5) iterate until each file ends `test result: ok`.
Do not hand this on as a finished judgement.
