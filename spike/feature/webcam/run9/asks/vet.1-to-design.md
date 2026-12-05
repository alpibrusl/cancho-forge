
1. **Unit of the bus budget (§3.2 V5, H4, D1, and the H4 test).** The design gives the budget in two units.
   - V5: "The layer states the bytes a microframe the bus has left for isochronous endpoints on the port's hub (a number)… The plan takes it as an argument".
   - H4: "the budget in bytes a microframe the bus has left for isochronous (V5)".
   - D1 and the H4 test: "19,200,000 bytes a second", and "a budget of 19,200,000 bytes a second".
   - Rule (c) multiplies a microframe figure by 8000 and compares it with a bytes-a-second need.

   The requests all took bytes a second, which is D1's reading. Two readings cannot both be right. If the layer hands the plan its V5 number as stated (for example 2,400 bytes a microframe), the plan reads it as bytes a second. Every candidate then "does not fit", and the caller is handed a refusal for a bus that has room.

   Please say which unit is the plan's argument, and the unit and conversion at the V5 seam. State the same unit in H4, D1, H8 and the tests.

   A related point: D1 reads 19,200,000, which is the 2,400-bytes-a-microframe figure of alternate 5 for one camera, as "a whole bus's budget" for two cameras. Please say whether that default is meant per camera or for the bus. H4's test and plan_two's `budget_left` treat it as the whole bus.

2. **MJPEG has no rule for alternate or budget (H4 (b), (c), H8, D2).**
   - H4 says MJPEG candidates are "judged by the probe's answer, and the plan carries them as 'to be probed', not as a size". Rule (c) chooses an alternate only for uncompressed candidates.
   - D2 prefers MJPEG first.
   - H4's output demands "per camera a format, frame, interval, alternate and its bytes a microframe".
   - For an MJPEG choice the design gives no rule for which alternate is picked. It gives none for how much budget the first camera's MJPEG choice uses before the second camera is planned. It gives none for when an MJPEG candidate "fits" or is refused.

   Specify therefore invented a rule: MJPEG fits only when `alt_cost * 8000 >= budget`. It also charges the first camera's MJPEG pick the full bandwidth of its alternate. This rule is caller-visible and wrong in effect:
   - Only an alternate that carries at least the whole bus budget qualifies, so the small alternates are never chosen.
   - A chosen alternate of 3,072 bytes a microframe is 24,576,000 bytes a second. That is above a 19,200,000 budget, so `budget_left` is negative and the second camera is always refused.

   Please state in the design the rule for MJPEG candidates in H4 and H8. It needs:
   - how an alternate is chosen before the probe's `dwMaxPayloadTransferSize` is known;
   - what budget the choice charges;
   - when an MJPEG candidate is refused.

   Alternatively, say that the plan does not choose an alternate for MJPEG at all, and what it outputs instead.

