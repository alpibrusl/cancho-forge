
**Report, review.1**

I did not recompute the `mix` checksums by hand. For every assert I worked out the answer and the written words from the design. Where a checksum recurs across files I checked that it agrees: the zero-filled slice after `begin` is 535967665 everywhere, noise 0 at place 3 is 372378787 in proofs 02 and 05, noise 4 is 113434311 in proofs 03 and 05, and the 97- and 98-word zero slices agree across proofs 05 and 06. I also checked that states which should be equal have equal checksums, for example the cursor-0 states in proof 04.

**step 01: sound.** I worked out 9 asserts:
- The shown example puts word 0 at `d[3]`, word 1 at `d[4]`, entry 0's key, port and said at `d[5]`, `d[6]` and `d[7]`, and entry 31's said (word 97) at `d[100]`. This matches H2.
- Edge `at` = 7 in a 105-word slice is accepted and 8 is refused, as H2 and `inside` demand.
- The proof tests the 97-word slice (refused) and the 98-word slice (accepted at 0, refused at 1).
- It uses extreme `at` values, so an overflow in `at + 98` would trap and fail.
- It writes noise first and checksums the whole slice, so it catches stray writes and a missed clear.
- It covers H1 and H2, including "writes only its block".

**step 02: sound.** I worked out about 25 asserts:
- The shown example gives the right words for `add(5,7)`: `d[4]=1`, `d[5]=5`, `d[6]=7`, `d[7]=-1`. Entries 0 to 31 count 32; two are taken, so the loop of 32 adds ends in -4.
- I checked the refusal order -1, -2, -3, duplicate (0), full (-4) against H3 in the proof, including the duplicate-when-full case.
- With noise 2, only entry 31 is free (`37i ≡ 98 mod 201` gives i = 95, which is entry 31's key word). So `add(1,1)==1` and `add(1,15)==-4` are right. With noise 11 only entry 11 is free.
- I checked the lowest-free-entry test, which also overwrites a stale port and said.
- The negative-key test (a key of -1 or less is in use) matches "in use when its key is not 0".
- A hub-only or port-only duplicate check would fail the shown `add(5,8)` and the proof's `add(1,15)`.
- It covers H3 completely.

**step 03: sound.** I worked out about 20 asserts:
- Shown example: forgetting hub 5 frees 3 entries and leaves word 1 at 1; forgetting hub 6 returns the block to the begin state.
- I checked the hub keys against the noise state by solving the congruence: with noise 3, hub 1 sits at i = 95 (entry 31) and hub 40 at i = 20 (entry 6), as the proof asserts. Hubs 5, 17 and 63 are absent.
- Word 1 is recounted even when nothing is freed, from any old value including the extremes.
- The cursor is untouched.
- It covers H4.

**step 04: sound.** I worked out about 30 asserts:
- Shown example: 0, 1, 2, then wrap to 0; a freed entry is skipped; `d[4]=0` gives -2 with the cursor unmoved; a block with word 1 at 2 and no entry in use gives -2 (rule 4).
- Proof: cursors of -1, 32, minint and maxint are read as 0, and all four calls give the same end state.
- Cursor 31 returns entry 31 and wraps to 0.
- Word 1 not 0 is not checked against the entries; a mutation that bounds the look by word 1 would fail the word-1 = -3 case.
- On noise 0 to 77, the first three entries are in use, which I checked from the key formula.
- It covers H5.

**step 05: sound.** I worked out about 15 asserts:
- I checked `hub_of` and `port_of` on noise 9 by hand: entry 0 is -17 and 20, entry 31 is 7 and 44. Entry 0 under noise 0 is -26 and 11, and entry 1 is 85 and -79.
- `moves` returns 0 for f=0, 1 for f=1 to 3, -2 for other f, and -1 first when the block is not inside, even when f is invalid.
- H6 and H8 are covered.

**step 06: sound.** I worked out about 30 asserts:
- Every `status`, `change` and `holds` case in the table test matches `hub_says` (`c + 2e + 4g`) and the `fate` table the Judge reads from `usb_port.cho` (0 leave, 1 went, 2 came, 3 both). Example: (3,1,1) gives says 7 and fate 3. (65534,2) gives says 2, so 0 or 1.
- Refusal order is -1, -2, -3, -4. The proof pins -3 over -4 for (65536,0,2) and -2 over -3 for an unused entry.
- A refused answer writes nothing, an accepted one writes only said, and the cursor and the entries do not move; the whole-slice checksum shows this.
- The sequence test (begin, add, next, answered, forget_hub, next, answered) agrees with H5 and H7.
- It covers H7.

**Faults not asked about**
1. The tests for step 03 (`forget_hub`), step 04 (`next`) and `moves` (step 05) test the edge of the block's place only through refusals at 8, -1 and the extreme values, never at `len - 98` itself. An `inside` check written wrongly in those functions alone would pass. The design makes `inside` one shared private judge, and step 01, step 02, step 05 (`hub_of` and `port_of`) and step 06 test its edge. I judge the harm low.
2. Step 02 writes word 1 as "old value plus 1", and for a word 1 at the largest integer this traps. The request still says "no trap" and gives no other answer. The Judge has noted it and does not test it. It needs a direct write of word 1, which the module's own rules never make, so I judge the harm nil.
3. In proof 06, `test_entry_with_a_negative_key_is_in_use`, the write `d[26] = 0 - 2` is redundant, because noise 9 already gives that entry the key -44. The test is still valid, since a negative key counts as in use.

I found no wrong expected value (kind 1), no request that differs from the design (kind 2), and no held-out test that cannot fail (kind 4).

verdict: the tests can be trusted. Every rule of H1 to H8 that decides what a caller sees is pinned by held-out asserts. The only gaps are the minor ones above.

