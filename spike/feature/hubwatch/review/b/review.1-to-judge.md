
1. File `set/proofs/hub_ports_proof04_test.cho`, test function `test_refusals_write_nothing`. The assert as it stands is:
   `test.assert(hub_ports.next(d, 8) == 0 - 2 && mix(d) == 499635748);`
   It must be `test.assert(hub_ports.next(d, 8) == 0 - 1 && mix(d) == 499635748);`. The `mix` value stays, because nothing is written either way.
   - **Which slice:** in this test `d` is `alloc_slice[r](105, 0)`, which is 105 words long.
   - **What step 01 says:** "`inside(h, at)`, private: true exactly when `at >= 0` and `at <= len(h) - 98`". With 105 words that means `at <= 7`, so `at = 8` is not inside.
   - **What step 04 says:** rule 1 of `next` reads "the block is not inside `h`: answers **-1**, nothing written". Rule 1 comes before rule 2, which is the word-1 check, so the answer for `at = 8` is -1.
   - **How the test contradicts itself:** the same file expects -1 for `at = -1` and for the largest and smallest integers, which are also not inside.
   - **How it contradicts the shown example:** `set/issues/04.md`, `test_next_walks_the_entries`, has `test.assert(hub_ports.next(d, 8) == 0 - 1 && mix(d) == 474064563);` on the same 105-word slice.
   - **Why it matters:** `d[9]` is entry 1's port word and is 0 in this state. So the expected -2 looks like it came from an oracle that read a "word 1" at place 8 before checking the place. A builder who follows the request will answer -1 and fail this held-out test.
   - **What to do:** please check the oracle's `next` against rule 1 and regenerate every expected value in `proof04` that it affects. The other `at = 8` calls in the held-out tests of steps 01, 02, 03, 05 and 06 do expect -1, so they are fine.

