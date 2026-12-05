
1. **H7a (picture assembly) hands the caller a truncated picture as whole, and contradicts the design's own test.**
   - Design words: "(1) no picture open: start one at this payload if it carries data"; "A damaged payload (H6 refusal) first discards the open picture, whatever its FID (count `damaged`)"; "(3) … discard the picture (count `over room`)". The test says: "one payload of each picture with ERR; … expected: the picture delivered once, the others counted".
   - Worked through: a picture of payloads P1, P2 (ERR), P3 (EOF), all FID 0.
     - P1 opens the picture.
     - P2 discards it and counts `damaged`.
     - P3 has the same FID, no picture is open, and it carries data. By step (1) it starts a new picture, and step (4) delivers it at once with only P3's bytes.
   - So the caller is handed a picture of the wrong size, as a whole picture, and `delivered` is counted twice for one source picture. The same happens after an `over room` discard. It also happens at the start of a stream, when the first payload is the middle of a picture.
   - Please state what happens to the remaining payloads of a discarded picture. For example: payloads with the discarded picture's FID are ignored until the FID flips, and it is stated whether they are counted. Please also say whether a stream's first picture is taken from the first payload or only after the first flip. Then make the test's expected counts follow from the rules. The state this needs must fit §3.1's list of what `uvc_frame` keeps.

2. **H4 (d), the probe-time choice for MJPEG, compares two units.**
   - Design words: "with the probe's payload figure as the bytes-a-microframe need, choosing the smallest alternate whose cost x 8000 is at least that need".
   - The need is in bytes a microframe. `cost x 8000` is in bytes a second. Worked with a probe figure of `dwMaxPayloadTransferSize` = 3,072: alternate 1 has cost 128, and 128 x 8000 = 1,024,000, which is at least 3,072. So alternate 1 is chosen, which carries 128 bytes a microframe. The caller is handed an alternate 24 times too small.
   - The covering test must be in one unit: bytes a microframe (cost at least need). The charge (cost x 8000, bytes a second) is then compared with the budget left, as in H4 (c).

3. **H8's reduction rule contradicts H4's choice rule and D3, and its "reduced" outcome cannot arise as written.**
   - Design words, H8: "If the second camera has no alternate that fits the budget left, the second camera is given its lowest-rate candidate that fits at any alternate, else refused". H4: "among candidates that fit, the preference order (D2) decides" (higher rate preferred). D3: "reduce the second camera's rate, not its size, first".
   - Worked with the H8 test, where 8,800,000 is left:
     - Camera 2's 15 a second does not fit.
     - 10 a second needs 6,144,000, which alternate 3 (charge 6,400,000) covers and which fits.
     - 5 a second also fits.
     - "Lowest-rate" gives 5 a second while 10 a second fits, so the caller is handed less than the budget allows.
   - Circularity: if camera 2's candidate list is chosen as a whole under H4, every candidate that fits is already in the choice. "No alternate fits" can then only mean that nothing fits, and the fallback finds nothing. The plan's "which camera was reduced" is therefore never defined.
   - Please state:
     - when the second camera counts as reduced (for example, its choice under the budget left has a lower rate than its choice under the full budget);
     - which candidate it is given (the highest-rate fitting candidate of the same picture size, or otherwise);
     - what the plan answers for "the reduced rate".

Note: this ask lists only faults of the design. The requests' own faults are not listed here, and the next VET will read the requests again against the changed design.

