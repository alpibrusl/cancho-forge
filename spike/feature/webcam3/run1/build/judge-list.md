# Judge list: xhci_iso, steps 01-06

Expected numbers come from `oracle.py` (written from `requests/NN.md` alone); it asserts every example the requests
give before writing `proofs/`. The reference is `ref/src/xhci_iso.cho`; the mutation run is `mutate.py`
(full output of the last run: `work/mutate.out`).

A "case" is one call with its expected answer. For slice functions a case runs one assert on the answer plus one per
word of the slice (filled with the sentinel 777), so a refusal is checked to write nothing, a short slice is checked
at exactly the needed length and one shorter, and a longer slice is checked to keep its extra words.

No example in any request disagrees with its own rules. Every step could be tested from its request.

## Step 01 (slot_size, tds_in_ring, td_buffer): 960 asserts
- slot_size (42): the five examples; range 1..3072 at both edges (0, 1, 3072, 3073, negative, huge); every power of
  two +-1 from 32 to 4096; the floor of 64.
- tds_in_ring (282): order room<0 (-1) before slot<1 (-3); cap 255 at both sides; tds 1/2 edge (-2); rooms on and
  off multiples of slot; slot 0, negative, non-power-of-two.
- td_buffer (636): i at -1, 0, tds-1, tds, tds+1, huge negative; tds -1, 0, 1, 2, 8, 255; slots including 0, -64
  and 100 (the formula `buffers + i * slot` is asserted literally; the request names no refusal for slot here).

## Step 02 (isoch_trb): 1,042 cases, 5,505 asserts
Five refusals in order (random cross product of invalid values checks every pair's order); len 3/4/5; length
0/1/4096/4097; packet 0/1/1024/1025; buffer negative, `(buffer & 0xffff) + length` exactly 0x10000 (accepted) and
0x10001 (refused), buffers above 2^32 (o[1]); cycle -1/0/1/2; t from ceiling, including t > 16 (no mask).

## Step 03 (iso_endpoint): 1,126 cases, 6,820 asserts
Nine refusals in order; len 4/5/6; attributes &3; address bit 7 (0x7f, 0x80, 0x100, 0x181); speed 0-4; p and m from
packet incl. bits above 12 (0x8320, 0x9400), p 1023/1024 per speed, m 3, m != 0 at full speed; binterval 0/1/16/17;
ring alignment (bit 3, bit 0), rings above 2^32; E per speed; x = p*(m+1) in o[4].

## Step 04 (stop_endpoint, input_flags): 832 cases, 3,760 asserts
- stop_endpoint (672): full product of len 3/4/5, slot -1..256 edges, endpoint -1..32 edges, cycle -1..2.
- input_flags (160): full product of len 0/1/2/3, dci -1..63 edges, drop -1..2; length checked last (-3).

## Step 05 (event_kind): 1,441 cases, 10,062 asserts
Every code 0..40 plus 255, -1, 1000 with good and bad pointers (-5 before -3; no pointer check for kinds 1, 2);
len 5/6/7 (and w never written); tds 1/2/255/256, expect -1/0/tds-1/tds, asked 0/1/4096/4097, skipping -1..2;
pointers at i = -1, 0, tds-1, tds, and off the 16-byte stride.

## Step 06 (event_intervals): 1,441 cases, 10,062 asserts
All five worked examples of the request; the same grid as step 05 (negative answers leave w unchanged); w[0]/w[4]
wrap at both ends for tds 2, 3, 8, 255; -4 at r = asked and asked+1 for codes 1, 13 only; r unchecked for other
codes; w[5] kept for kind 2, set to 1 for kind 1 whatever `skipping`; w[2], w[3] kept for kinds 1, 2, 3.

## Unclear points
1. Step 03: for a negative `ring`, `(ring >> 32) & 0xffffffff` depends on whether `>>` is arithmetic or logical,
   which the request does not say. Not tested: every ring in the proof is >= 0.
2. Step 03 worked values: the request names the design's "alternate 3/6" inputs, and the judge was given speed,
   bInterval, ring, cycle and wMaxPacketSize but not `attributes` or `address`. The proof uses 0x05 and 0x81; the
   words do not depend on them (only refusals do).
3. Step 03: `(x >> 16) & 255` is 0 for every accepted input (the request says so), so a build that gets that term
   wrong cannot be seen. Not a defect of the request; it is untestable by construction.
None contradicts itself, and none leaves a tested answer with two readings.

## Worked values (oracle.py, from the requests' rules)
| value | design | oracle | asserted |
|---|---|---|---|
| iso_endpoint, packet 0x320: words | 0x0, 0x03200028, 0x1050001, 0x0, 0x03200320 | same | yes |
| iso_endpoint, packet 0x1400: words 1, 4 | 0x04000228, 0x0c000c00 | same | yes |
| isoch_trb 0x1048000, 800/800, cycle 1: dword 3 | 0x80001425 | same | yes |
| isoch_trb 3072/1024, cycle 1: dword 3 | 0x80021425 | same (buffer 0x1048000 taken) | yes |

## Mutation run (python3 mutate.py --jobs 8; 396 s)
| step | named killed/made | mechanical killed/made | all killed/made |
|---|---|---|---|
| 01 | 13/13 | 55/57 | 68/70 |
| 02 | 16/16 | 95/95 | 111/111 |
| 03 | 21/21 | 148/155 | 169/176 |
| 04 | 11/11 | 109/109 | 120/120 |
| 05 | 14/14 | 138/142 | 152/156 |
| 06 | 15/15 | 121/126 | 136/141 |

No mutant was invalid. Every survivor is equivalent to the reference:
- 01: `tds > 255` -> `> 254` / `>= 255` (the cap still gives 255).
- 03: six changes to the `(x >> 16) & 255` term (always 0); `ring & 0xfffffff1` (bit 0 is 0 after the -8 check).
- 05: `found = 2`; the internal "unknown" sentinel compared as -4/-6/-4 (falls through to the same -5).
- 06: five changes to the second TD search loop (the match is unique and already known to exist).

## Checks
Every proof passes `ref/src/xhci_iso.cho` (exit 0) and fails `stub_xhci_iso.cho` (exit 4). Every proof is under
2,000 lines (largest 1,517). `requests/` is unchanged (hashes match `requests.sha`).
