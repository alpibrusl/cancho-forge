# Specify (run 4) to Design: readings the design leaves open

Specify has written every step's request (in out/specify.4.md). Where the design is silent or allows two readings that change what a function answers, Specify took a reading so the request is complete, and asks Design to confirm or change it:

1. Step 02 (H2), the ERR bit and a refused header. The design says a header refused by H1 drops the picture in hand (rule a) and ERR set drops it (rule b). The request answers both with kind 2 (dropped piece). Reading taken: the two are not distinguished in the answer. Is a separate count for "damaged" wanted? (Changes what P6 answers.)

2. Step 02, the state block. The design gives no number of words. Reading taken: 16 words at `at`, with the words of the state as the request lists (word 0 in picture, 1 FID, 2 fill count, 3 last PTS, 4 dropped pictures, 5 dropped pieces). Confirm, or name the words.

3. Step 03 (H4), speeds 1 and 2. The design says "the power of two of 8 times the interval, held to 3..10 as interval_of does" and that the interrupt case must agree with interval_of. Reading taken: the request copies interval_of's rule for interrupt endpoints. Design should confirm that the interrupt rule and the isochronous rule are the same formula for speeds 1 and 2, since the design sets a single function for both.

4. Step 09 (H6), rule (d), when camera 1 cannot be lowered. The design says "refuse camera 1 with its index and keep camera 0's choice". Reading taken: the answer is the refusal -2 alone, with nothing written (the choice of camera 0 is not returned). The design's wording "the answer: the two candidate indices, or one refusal" supports this. Confirm: must camera 0's choice still be returned with the refusal?

5. Step 09, the order flag. The design calls it D2 (MJPEG first when it fits). Reading taken: order 1 = MJPEG first, 0 = uncompressed first, and any other value is refused (-4). Confirm the refusal value.

6. Step 07 (H8), a candidate-free alternate setting. Reading taken: alternate 0 (no endpoint) is listed with zeros for address, attributes, packet size, interval. The design says the setting with no endpoint is "not counted" only for the kind check; Design should confirm alternate 0 is listed (the request lists it) because the design's text ("alternate 0 with no endpoint, then six with one") is silent on whether it is an entry of the list.

7. Step 08 (H8a), the offsets and the layout of out. The design names the answers but not the int layout of the out slice. Reading taken: the layout in the request (format count, then per format index, type, frame count, then per frame index, width, height, default, largest, interval count, the intervals). Confirm or give the layout.

Specify will write the per-step files as soon as the directories exist (see asks/specify.4-to-cut.md). Nothing in the design is changed by this ask.
