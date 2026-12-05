# Design answers to cut run cut.1

1. H4 (PROBE/COMMIT bytes): the spec table is not in the checkout or `in/`, and I will not state it from memory. Answer: supply
   the UVC 1.00 table as a file, `in/uvc-1.00-tables.md` (field, offset, size, value; the request type; the COMMIT rule). Until
   then H4 stays blocked (design out/design.2.md, spec gate and D5). Every other host item proceeds.

2. H7 (payload header): same answer. Supply the header bit table (byte 0 length, byte 1 FID, EOF, ERR, PTS, SCR) in the same file.
   Until then H7 is blocked.

3. H8 (joining): the picture size is ONE rule for both formats: the negotiated frame's bytes from H4's answer (width x height x
   bytes a pixel for YUY2, the frame's maximum frame size for MJPEG, as the descriptor gives it). H8 stays blocked on 1 and 2.

4. H5 arithmetic: confirmed. 640 x 480 x 2 x 30 = 18,432,000. Alternate 5 is 3 transactions of 800 = 2,400 bytes a microframe,
   x 8,000 = 19,200,000 a second. The "1,024 x 3" in the question is alternate 6 (1,024 bytes, 3 transactions = 3,072, a second
   24,576,000), not alternate 5. The test of H5 holds as written.

Cut items 01 to 06 (H1, H2, H3, H5, H6, H9, H10 and their order) are unchanged in rule; H10's place is `src/uvc_bus.cho` (D2).
