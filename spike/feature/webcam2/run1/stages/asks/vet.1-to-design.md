
1. **Kind 5 in H2 (steps 02 and 08).** The design says "kind code 0 to 5" and refuses "kind not 0 to 5: -1". It then lists only five kinds: probe-set, probe-get, commit-set, alternate-set and stop. So code 5 is either a sixth kind the design never defines, or the range is a mistake for 0 to 4. A caller who passes kind 5 is not told whether to get bytes or -1. Specify and Cut chose 0 to 4. Please state the kind list and the refusal range so they agree.

2. **H10 `judge` against `whole` (step 08).** The design says "answers the first refusal's number, or 0 with the CRC", and "Refusals first: the block not inside `s` → -1 (from `whole`)". But `whole` returns 6 for a damaged picture and 5 for a wrong size, and it returns 1 for whole. The design does not say what `judge` answers for a damaged or wrong-sized picture. A caller therefore gets 6 or 5 instead of the 0 the design promises. It also says nothing on:
   - `expected` below 0, where `whole` gives -2;
   - an MJPEG picture whose byte count is over `len(pic)`;
   - an `out` slot that does not exist.

   Please give `judge` the full answer table, including 5 and 6. Please also say whether H8 `size_ok` is called after `whole` has already judged the size.

3. **H6 `take` scratch.** The design's `take(s, at, pic, expected, src, n, status)` has no scratch for `header`'s `m`. Its text uses `m[0]`, `m[1]` and `m[2]` without saying where they come from. Specify added a caller-owned scratch parameter `m`. Please either add that parameter to the design, or say where the three flag words live.

4. **H6 rule 2 against rule 3 (steps 04 and 05).** Rule 2 says a missed interval drops a held picture at once (word 3 + 1, word 4 = 6 or 7, word 0 = 0). Rule 3 says an error interval only marks the picture damaged, and the picture is dropped when its EOF comes. This is internally consistent and the specs follow it. But the error interval itself is counted as a drop in H5 ("count as error"), while no counter changes for it. Please say whether an error interval should add to word 3 (the drop count), or whether "counted" there means only the -21 answer.

