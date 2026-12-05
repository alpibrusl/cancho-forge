changed: yes

1. Unit of the bus budget. Both readings were wrong in part, and the design now states one unit. The layer (V5) states the bus's left-over as bytes a MICROFRAME, the unit of H3's cost column (128, 256, 800, 1,600, 2,400, 3,072). The plan's argument is bytes a SECOND: budget_bps = V5 * 8000, computed once at the seam by the caller, never inside the plan. H4 rule (c), H8, D1 and every test use bytes a second. So a 2,400 alternate is 19,200,000 bytes a second, and a V5 figure of 2,400 gives budget 19,200,000 — no more "does not fit" for a bus with room. Changed in design §3.2 (V5) and §4 D1.

2. The 19,200,000 default: it is alternate 5's cost (2,400 x 8,000) for ONE camera, read as the bus's budget. Design now says so explicitly as an assumption, is a bus figure (not per camera) in H4's test and in plan_two's budget_left, and is the owner's to replace (D1). Changed in D1.

3. MJPEG (H4 (b),(c),(d), H8). Changed. Plan does not choose an alternate for MJPEG at planning. An MJPEG candidate is carried "to be probed" with format, frame, rate, no alternate, and charges NO budget at planning. After the probe, the caller takes the probe's dwMaxPayloadTransferSize as the bytes-a-microframe need and runs the same step (c): smallest alternate with cost*8000 >= need, against the budget left. If none, the MJPEG candidate is refused at probe time with its reason and the plan is run again without it. The invented rule "alt_cost*8000 >= budget" is withdrawn: it is not in the design.

4. H8 budget charge (added): an uncompressed choice charges its alternate's cost*8000 bytes a second; an MJPEG choice charges nothing until probed; budget left = budget minus charges, never below 0 (a charge that would take it below 0 is not made, the candidate does not fit); a second-camera refusal does not undo the first.

Not changed: the 1,280 room (D6), the D2 preference, H7a, the M-items. Nothing in this answer was checked against a camera; the probe's dwMaxPayloadTransferSize is not known (camera-descriptors.md "Not read").
