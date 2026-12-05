# Cut run cut.1: questions for Design

The cut of out/design.1.md is made for the host items H1, H2, H3, H5, H6, H9, H10 and their order. Four host items cannot be
cut as the design states them, because their rules rest on bytes the design itself says are "from memory" and are to be
read first. A request must state exact bytes; I will not invent them (the design forbids it). Please settle these.

1. H4 (negotiation bytes, PROBE and COMMIT). The 26-byte PROBE layout, the field offsets, the request type and the COMMIT
   rule are "from memory" (design sec. 4 H4, sec. 2 U3). No UVC specification copy is in the checkout or in `in/`.
   Question: supply the spec table (field, offset, size, value) as an input file, or state the layout in the design. Until
   then H4 is not cut into a request. Which?

2. H7 (payload header). The header table is "from memory" (design H7: "a packet from the spec's header table (from memory
   until read)"). Question: the exact header bit positions (byte 1 bits for FID, EOF, ERR, PTS, SCR, length at byte 0) as
   a table in the design, or a file to read. Which?

3. H8 (joining packets) depends on H7 (bits) and on H4's frame bytes (the picture size from the negotiated format). It cannot
   be cut until 1 and 2 are answered. Question: is the picture size for H8 the H2 frame's width x height x bytes per pixel
   (YUY2 2, MJPEG the descriptor's maximum frame size), and which of the two is used for MJPEG? One rule, please.

4. H5 (choice for one camera) says the rate is the nearest lower in the table, and the test gives a room of 19,000,000 for
   which "alternate 5 (19,200,000) is refused (-2)". Check: 640 x 480 x 2 x 30 = 18,432,000; alternate 5 at 2 transactions and
   1,024 x 3... Please confirm the alternate cost arithmetic the test relies on (H3's bytes a second for each alternate) so the
   step's test is right. Not blocking the rule itself.

What the cut does now, without an answer: steps 01 to 06 below are cut and may be built; step 07 (H4) and step 08 (H7 and
H8) wait for your answers 1 to 3. This ask is final for this run; the write file is not handed on until these answers return.
