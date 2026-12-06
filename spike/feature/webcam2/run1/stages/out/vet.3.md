
step 01: sound. I worked out `answer_meaning` (rule order, a count over `want` falling to 4, `want` 0 with answer 0 giving 0) and `buffer_rule` (`n` outside 26..34 before the count). Every example vector agrees with its rules and with design H3 and H4.

step 02: sound. I worked out the five-row setup table against `in/uvc-tables.md` and H2. The vectors `21 01 00 01 01 00 1A 00`, `A1 81 …`, `01 0B 05 00 01 00 00 00` and `01 0B 00 00 01 00 00 00` follow from the table. The refusal order -1, -2, -3, -4 matches H2.

step 03: sound. I worked out the `interval_kind` order (n under 0, bad status, 1, 2, empty, payload) against H5. Every example agrees.

step 04: sound. I worked out the missed-interval drop (word 4 is 7 from building, 6 from damaged), the error interval (not a drop, building becomes damaged) and the empty interval. These match H6 rules 2 to 4 and the vet-1 correction. The examples agree.

step 05: sound. I worked out `take` rules 1 to 4: `interval_kind` refusals pass through, drops give -20, -21, -22, a header refusal gives -30+h, and `decide` is called with `from=h` and `n-h`. This matches H6. The `m` scratch is a signature change that alters no answer. The region list `[&s,&p,&q,&m]` is complete.

step 06: sound. I worked out `markers` against H7. Every example holds, including n=5 on a 6-byte slice giving -3 and n=5 on a 4-byte slice giving -1.

step 07: sound. `size_ok` follows H8. `crc32` follows H9. I checked that 0xCBF43926 equals 3421780262 and that n=0 gives 0.

step 08: sound. I worked out `judge` in the order: `expected` under 0 gives -2; `whole`'s -1, -2, 5, 6 are returned as themselves and only 1 goes on; then -5, -3, -4; then the marker refusal gives -40+r; then the CRC is written. This matches H10 as corrected by the answer to vet 2. I worked each example through in order:
- state 0 with size 0 gives -5.
- state 1 gives -5.
- state 3, n=5, `00 D8 …` gives -42.
- state 3, n=6, `expected` 7 gives 5.

The `[&s,&p,&o]` signature has `out` as `&!o`, which is allowed.

Lesser things I did not ask about:
- `spec/03.md` rules 3 and 4 label status 2 "counted as a drop". Design H5 says "count as error", and step 04 says an error interval is not a drop. Only the returned number is tested, so this is wording.
- `spec/02.md` rule 2 says "negative numbers are not refused by this rule" and then refuses them as -2 in the next sentence. The outcome is clear (-2).
- The `-5` for a `setup` slice `out` under 8 bytes, the `-1` from `drop_interval` and `take` for a block not inside `s`, and the `-23` for an unknown kind are Specify's additions where the design is silent. Each stands in for a trap, and `-23` is unreachable through `take`. I took them as the "no trap" reading.
- `markers` refusing `n` over `len(pic)` with -1 is likewise an addition that avoids a trap.
- `judge` is named `crc_out` in the design and `out`/`at_out` in the request. Specify's notes say the cut's form was kept.

verdict: the requests can be built from. They agree with the corrected design, and Specify's notes record that the stubs compiled.

