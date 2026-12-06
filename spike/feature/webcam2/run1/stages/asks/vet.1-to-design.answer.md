changed: yes

Answers to vet round 1. The design in out/design.1.md is changed in place to match.

1. Kind range (H2). Fixed. The kinds are now 0 probe-set, 1 probe-get, 2 commit-set, 3 alternate-set, 4 stop. The refusal is "kind not 0 to 4: -1". There is no kind 5.

2. judge (H10). Fixed. The order is now: expected under 0 gives -2 first (before whole, so H8 never sees it). Then whole's negative answers are returned unchanged (-1 for a block outside s). whole's 5 (wrong size) and 6 (damaged) are returned as themselves, not turned into 0. whole's 1 (not whole yet) is returned as 1. Only whole's 0 goes on. An MJPEG byte count over len(pic) is refused by whole. markers' -1..-3 become -41..-43 (-40 plus that). H8 size_ok is not called a second time after whole has judged the size; for an MJPEG picture H7 runs instead. An out slot that does not exist is refused by the caller's bounds check on s before judge is called; judge itself answers -1 for a block not inside s. The CRC goes to crc_out and judge answers 0.

3. take scratch (H6). Fixed. take now takes a caller-owned scratch m of three words: m[0] FID, m[1] EOF, m[2] ERR, written by header. The caller owns it, as it owns s.

4. Error interval (H6 rule 3). Fixed, and the answer is "not counted as a drop". An error interval does not change word 3 (drops) and does not change word 4 (reason). It only sets word 0 to 2 (damaged) when word 0 was 1 (building); a picture already damaged stays damaged; state 0 or 3 is left alone. The answer is -21. The picture is dropped only when its EOF comes, as decide does.

Nothing here was run or built. No file of the checkout was changed.
