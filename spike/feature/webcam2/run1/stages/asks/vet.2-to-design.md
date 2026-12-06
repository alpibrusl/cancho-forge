
1. Design H10, rule 2, misreads `whole`. The design says: "`whole` answering 1 (not whole yet) → return 1 unchanged. Only `whole` answering 0 goes on." The built `whole` (`in/built/13.md`, and the stub in the checkout) never answers 0. Its answers are 6 (damaged), 1 (whole: `expected` is 0 or word 2 equals `expected`), and 5 (size wrong). It also answers -1 and -2 as refusals.
   - Built as the design states it, `judge` answers 1 for every whole picture and never reaches the markers, the size check or the CRC.
   - A caller is therefore never handed a checksum, and `crc_out` is never written. The only success path is dead.
   - Specify's `spec/08.md` went the other way: "`w` is 1: go on". That is what `whole` supports, but it contradicts the design's words.
   - Please restate rule 2 as: `whole` 1 means whole and goes on; 5, 6, -1 and -2 are returned as themselves.

2. Design H10 and section 3.3 say `judge` runs "after word 0 of the state block says delivered (3)". No rule of H10 checks word 0 against 3. `whole` accepts state 0, 1 or 3 when the size matches or `expected` is 0.
   - So `judge` on a block that is building (1) or empty (0) would compute a marker check and a CRC over a half-built or absent picture. For example, state 0 with word 2 equal to 0 and `expected` 0 gives `markers` -1 and an answer of -41.
   - A state 1 picture with a matching size and valid-looking bytes gets answer 0 and a CRC as if delivered.
   - Please say what `judge` answers for word 0 equal to 0, 1 or 3. Either require 3 and give the refusal number for the other states, or say explicitly that `judge` does not look at the state and the caller must.

3. Design H10 gives no refusal for `n` (word 2) over `len(pic)` or under 0 when `expected` is 0, and none for an `out` index outside the slice. It says only that `whole` refuses an MJPEG `n` over `len(pic)`. The built `whole` does not do this: it never reads `pic`.
   - Specify filled the gap with -3 (`n` outside `pic`) and -4 (`at_out` outside `out`).
   - Please either name these refusals and their numbers in H10, or say that the caller's bounds check covers them, and give the behaviour for an `n` that is too large.

