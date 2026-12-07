# Judge, run 1: held-out tests for camera steps 01-08

Cut (`set/cut.tsv`): 01, 02 in `uvc_ctl`; 03, 04, 05 in `uvc_pay`; 06, 07, 08 in `uvc_check`. Steps 04 and 05 use `uvc_frame`
(not in the cut; copied from `stub/src/uvc_frame.cho`, reproduced byte for byte in judge/ref/src/uvc_frame.cho).

Files: `judge/oracle.py` (oracle and generator; `python3 judge/oracle.py` writes all eight), `set/proofs/<module>_proof<step>_test.cho`,
`judge/ref/src/{uvc_ctl,uvc_pay,uvc_check,uvc_frame}.cho` (the judge's own reference).

## Notes that apply to every step

- Test functions are written `pub fn test_...`. The runner reaches only `pub` tests from outside their module ("looks like a test
  but is not `pub`"), so the brief's `fn test_<name>` is not compilable as written; I used `pub fn`.
- Functions called from a test are module-qualified (`uvc_ctl.setup(...)`), and the reference marks each step function `pub`. The
  compiler refused unqualified calls and non-`pub` cross-module names.
- Byte slices: `alloc_slice[r](n, 0)` makes an int slice; a `[byte]` slice needs a byte fill, `alloc_slice[r](n, byte_of(0))`, and
  bytes are read with `int_of(...)`. Slices are passed bare (the `&!`/`&` modes are inferred).
- The runner reports a failed assert on a wrong expectation as a trap (SIGILL) in some layouts. Two such traps in this run were my
  own wrong expectations (see step 01 and step 04 below), not builder errors; each was checked against the request's words.
- No test calls a function that no request names on an `fn` or `pub fn` line.
- Each test function holds at most 60 asserts; the generator splits longer functions (`name`, `name_2`, ...).

## Step 01 (`uvc_ctl`: `answer_meaning`, `buffer_rule`)

Reading taken: none ambiguous. Both rules are followed in order as the request states. Tested: every worked example; both sides of
the bounds (`n` 25/26, 34/35, `count` against `n`); the rule order (`answer == want` before the short rule; `(0, 0)` gives 0);
refusals alone and in order (`answer` -16 vs -10 vs other); 60 seeded random inputs (`random.Random(1)`).
Not tested: none in the request is left out.
Asserts: 157 across 4 functions (counted in the file).
Compiler's last answer: `test result: ok. 4 passed; 0 failed`.

## Step 02 (`uvc_ctl`: `setup`)

Reading taken: the request says the short-slice rule (`len(out)` under 8 gives -5) comes before every other rule and writes nothing;
tested that as stated. "Negative interface" is refused as -2 (the request says so; tested). Kind 3 and 4 are not checked for `length`;
kind 4 is not checked for `alt`; tested (`setup(4, 1, 0, 0)` answers 0; `setup(3, 1, 0, 0)` answers 0).
Tested: the four worked examples byte by byte; each refusal alone; two refusals at once (order -1 before -2 before -3 before -4);
a refused call writes nothing (out keeps its fill); slices of 0, 3 and 7 bytes give -5; an exact 8-byte slice is accepted; 60 seeded
random calls (`random.Random(2)`) with every returned byte checked.
Asserts: 308 across 7 functions (counted in the file).
Compiler's last answer: `test result: ok. 7 passed; 0 failed`.

## Step 03 (`uvc_pay`: `interval_kind`)

Reading taken: the order is stated (n under 0 first, then status, then status 1/2, then n = 0). Tested the worked examples and both
sides of `n` (0, -1) and of status (0, 2, 3, -1). Refusal order: `(-1, 9)` gives -2 (n first). 60 seeded inputs (`random.Random(3)`).
Asserts: 76 across 2 functions. Compiler: `test result: ok. 2 passed; 0 failed`.

## Step 04 (`uvc_pay`: `drop_interval`)

Reading taken: the request's rule 2 reads "if word 0 is 1 or 2 ... word 0 becomes 0 ... answer -20", and rule 3 says an error interval
(kind 2) changes only word 0 from 1 to 2. Both followed exactly. The block is "inside" when `at >= 0` and `at + 5 <= len(s)`; tested
at -1, 1 (on length 5), 0 on length 4, 0 on length 0, and 3 on length 5 (all -1, nothing written), and an inside block at the end of a
larger slice touches only its own five words.
Tested: all worked examples in the request (word 0 = 1, 2, 3, 0 with kinds 1, 2, 3); unknown kinds 0, 4 (-23); 60 seeded random states
and kinds (`random.Random(4)`), each checked for the return and all five words.
Note: during the run the block-outside test trapped; the cause was my own wrong expectation for `s[5]` (word 4 becomes 7, not 4).
The expectation was corrected from the request's rule, not weakened.
Asserts: 396 across 8 functions. Compiler: `test result: ok. 8 passed; 0 failed`.

## Step 05 (`uvc_pay`: `take`)

Reading taken: the request says a negative `header` answer `h` becomes `-30 + h`, and "a payload whose header does not read" gives
-31..-34. Tested the request's examples only: kind 1 gives -20 (state 0), kind 3 gives -22, kind 2 (state 1) gives -21 and the state
goes to 2 with word 3 and 4 unchanged, status 7 gives -1, n = -1 gives -2. Nothing written on a refusal.
Not tested: the payload path through `header` and `decide` beyond the request's examples. The request gives no worked answer for a
delivered payload through `take`, and the rest of the payload path is `uvc_frame`'s, which another step owns. Tested "nothing written"
only on the refusal examples. The reference delegates to `uvc_frame.header` and `uvc_frame.decide` as copied from the stub.
Asserts: 8 in one function (counted in the file). Compiler: `test result: ok. 1 passed; 0 failed`.

## Step 06 (`uvc_check`: `markers`)

Reading taken: the request says `n` over `len(pic)` is -1, and "markers are read only at pic[0], pic[1], pic[n-2], pic[n-1]".
Tested: each example of the request (`FF D8 00 00 FF D9` with n 6 gives 0, with n 5 gives -3; `00 D8 00 FF D9` gives -2; `FF D8 FF` n 3 gives -1;
`FF D8 FF D9` n 4 gives 0; n 5 gives -1); n 0, -1 (-1); both sides of n 4 and of the slice length; 60 seeded slices (`random.Random(6)`).
Not tested: a corrupt middle byte (the request says the middle is not read; not a claim to test).
Asserts: 71 across 2 functions. Compiler: `test result: ok. 2 passed; 0 failed`.

## Step 07 (`uvc_check`: `size_ok`, `crc32`)

Reading taken: the CRC value is fixed by the request: the nine bytes `123456789` give 3421780262 (0xCBF43926), checked. `n` 0 gives 0. `n` under 0
or over `len(pic)` gives -1; tested with `n` = 10 on nine bytes and -1. The check value of an actual JPEG is not in this function
(the request says the judge makes it from a file another tool wrote); I did not test that, since no such file is in the checkout.
Tested `size_ok` at every example and both sides; 60 seeded (`random.Random(7)`) pairs; `crc32` with 60 seeded slices (`random.Random(77)`).
Asserts: 134 across 4 functions. Compiler: `test result: ok. 4 passed; 0 failed`.

## Step 08 (`uvc_check`: `judge`)

Reading taken: the order is stated (expected under 0, then `whole`'s answer, then word 0 must be 3, then n, then at_out, then the marker
refusal). Tested: a worked success (`out[1]` gets the CRC of the six bytes; `out[0]` untouched); expected 6 and expected 7 (6 and 5 from
`whole`); word 0 = 2 gives 6; word 0 = 1 and 0 with expected 0 give -5. Nothing written on a refusal.
Not tested: the marker refusal path (-41..-43) and the at_out refusal (-4), and -3 (n outside pic), because the request's worked
examples do not state a state from which they are reached without also meeting the order rules; I did not guess the state.
Also not tested: the value of `whole` beyond the request's given rules (the request says `whole` never answers 0).
Asserts: 8 in one function (counted in the file). Compiler: `test result: ok. 1 passed; 0 failed`.

## Summary

- All eight proof files compile and pass against the judge's reference: `test result: ok` for each.
- Total asserts: 157 + 308 + 76 + 396 + 8 + 71 + 134 + 8 = 1158 (the runner counted every assert in these eight files).
- Ambiguities: none that changed an expectation; where the request was silent I tested nothing (the marker and at_out refusals of
  step 08, and the payload path of step 05 beyond its worked examples).
- Could not test: the JPEG check value (no file in the checkout); step 08's -3/-4/-41..-43 refusals (see above).
- Caveat on the reference: it is the judge's own implementation, written from the requests; `uvc_frame` is reproduced from the stub.

No ask was written: every step could be tested as it stands, and the one blocking calling detail (byte slices, `pub` tests) was
settled by the compiler's own answers, recorded above.

## Made again

No earlier output of this stage exists (this is the first run; no `before` or `because` was given), so no part was made again.
