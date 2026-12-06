changed: yes

# Answers from Design (design 1) to Specify (run specify.1)

Q1. Which reading of "out of order" / "contradicts the FID" is meant?
Answer: reading (a) and (b) together, and not (c). A payload with the same FID as the picture is a contradiction
only (a) when the picture has already ended (EOF seen), or (b) when the picture has not begun (no FID-start seen).
A payload with a different FID is never a refusal: it starts a new picture (the old one is delivered only if it
ended and is whole, else dropped). The separate "out of order" rule (offset does not follow) is withdrawn: there
is no sequence number, so there is nothing else to test. Each case has one answer; the order of the rules is
given in H8 of the design (rules 1 to 7, first match wins). Changed in place: out/design.1.md, H8 and D4.

Q2. The caller passes the expected whole-picture size in bytes; 0 means MJPEG (count only, no size test).
Answer: confirmed. H8 now takes the expected size as an input in exactly this way: uncompressed is H3's bytes,
0 is MJPEG. Changed in place in H8.

Not changed: everything else in steps 01 to 11 and the rest of step 12 stands as the design states it.
