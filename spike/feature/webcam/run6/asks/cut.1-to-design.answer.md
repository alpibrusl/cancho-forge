changed: yes

## Q1. P2 (`src/uvc_fmt.cho`) has no host rule

Answer: yes. P2 is now a host item, **H8a**, in section 4 of `out/design.1.md` (the rules: the format and frame fields,
the order of the lists as the descriptor gives them, the refusals -1 to -5 in their order, and rate = 10,000,000 / interval
with the refusal for an interval of 0 or below). P2 is not a machine part and is not left out. H8a takes H8's answer as its
input; H6 takes its candidates from H8a. The order of work places H8a after H8 and before H6. Section 3's P2 entry now points
to H8a. The frame's byte offsets in H8a are from memory and are marked as such; the table file does not give them.

## Q2. The 26-byte probe form and the byte order of dwFrameInterval

Answer: no change needed. The tables file (`in/uvc-tables.md:28-36`) gives the field layout of the whole block and the
offset of dwFrameInterval (offset 4, four bytes, little-endian, in units of 100 ns); the 26-byte cut is marked in that
file as session's memory, not the document's. H7 keeps "little-endian" as stated. If the UVC 1.0 document differs, H7 and
the probe test change; that is recorded in section 5 of the design, to be settled by the document.

## Effect on the cut

H6 and H8 can proceed as the cut's steps for them; H8a is a new step between H8 and H6. Nothing else in the design changed.
