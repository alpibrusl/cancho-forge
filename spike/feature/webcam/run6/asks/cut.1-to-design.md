# Cut round 1 to Design: questions that block the cut

Read: out/design.1.md (the whole of it, 307 lines).

## Q1. P2 (`src/uvc_fmt.cho`) has no host rule, and two host items need its output

P2 is described in prose only (section 3, lines 93-97): for each format its index and type; for each frame its index,
width, height, default interval, the list of intervals it allows, and the largest frame size; "pure arithmetic over P1's
answers"; pictures a second = 10,000,000 / interval.

Section 4 lists as host items only H1 to H9. No H item states P2's rules as numbered rules with refusals and an order.
Yet:
- H8 (P1's answer) takes "the list of formats and frames (from P2)" as part of its output, so H8 cannot be built
  without P2's functions;
- H6 (P4) takes the candidates as lists of "format type, size in pixels, frame rate, cost", which only P2 produces.

Question: may the cut treat P2 as a host item (a new H-item, for example H8a, with the rules for: the index and type of
each format; the frame fields; the interval list; the largest frame size; rate = 10,000,000 / interval with refusals for
an interval of 0 or a negative one; and the order of the lists as the descriptor gives them)? If Design wants P2 to be
machine or left out, say so. The cut will put P2 in its own step before H8 unless told otherwise.

## Q2. Whether the 26-byte probe form is the "first 26 of 34" the tables file gives, and whether H7 needs the interval field's byte order stated

H7 says dwFrameInterval is written little-endian, and the rest zero. Both are from memory (the design says the tables
file gives the field, not the base). The cut takes H7 as stated; it does not need an answer to proceed. Recorded only so
Design can confirm: nothing to resolve before the cut, but if the UVC document changes the byte order, H7 changes.

## Effect on the cut

The cut is otherwise complete: H1, H2, H3, H4, H5, H7, H9 each map to one or two steps; H6 and H8 wait on Q1. No other
item is blocked. If Q1 is answered with P2 as a host item, the cut will be written as the `write` file of this run.
