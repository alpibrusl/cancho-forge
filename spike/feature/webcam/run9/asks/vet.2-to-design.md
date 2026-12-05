
1. **Design §4, H4 (c) and H8 give two different rules for whether a candidate fits the budget left.**
   - H4 (c): "A candidate fits when its bytes a second is at most the budget left in bytes a second."
   - H8: "a camera's uncompressed choice charges the bytes a second of its alternate's cost x 8,000 … a charge that would take it below 0 is not made, and that candidate does not fit."
   - These disagree. YUY2 640x480 at 30 needs 18,432,000 bytes a second, but the smallest alternate that carries it (alternate 5) charges 19,200,000.
   - With a budget left of, say, 19,000,000, H4 (c) says it fits and H8 says it does not.
   - A caller is handed one of two wrong things:
     - Under H4 (c), the second camera is handed an alternate whose reservation exceeds what the bus has left, which overcommits the bus.
     - Under H8, a camera that would fit by its bytes a second is refused or reduced.
   - H8's test says only "a budget that fits one YUY2 640x480 camera at 30 a second, one at 15 a second". It gives no number, and the answer differs by rule:
     - Budget 28,000,000: H4 (c) needs 18,432,000 + 9,216,000 = 27,648,000, which fits.
     - H8 charges 19,200,000 for the first camera and 12,800,000 (alternate 4) for the 15-a-second second camera, 32,000,000 in all, which does not fit.
   - Please state one fit rule for the second camera, and say what a choice charges.
     - For example: a choice charges the alternate it is given, and it fits only if that alternate's cost x 8,000 is at most the budget left. Or a choice fits and charges by picture bytes x rate.
     - Whichever it is, H4 (c), H8 and D1's "plan_two's budget_left" must say the same. Give H8's test a budget figure and the reduced rate it answers.
   - Specify's step 06 charges width x height x 2 x rate. Step 05 judges fit by `alt_cost * 8000 >= needed` and needed ≤ budget. Both will have to follow whichever rule you choose.

2. **Design §4, H4, "Inputs", still names the budget in the old unit.**
   - The words are "the budget in bytes a microframe the bus has left for isochronous (V5)".
   - §3.2 and H4 (c) say the plan's argument is bytes a second (`budget_bps = V5 * 8000`, computed by the caller, never inside the plan), and that "the budget is never compared with a microframe figure".
   - The same sentence therefore names two units for the same argument. A builder reading H4's Inputs line would pass V5 unconverted. Please make the Inputs line say bytes a second.

3. **Design §4, H4 (d) and H8: MJPEG charge at planning versus the step 05 and 06 requests.** I do not list this as a request fault, because you are changing the design. Please state in the reply to H8 that an MJPEG choice charges 0 when it is planned, so that Specify, when it runs again, drops the "alt_cost * 8000 >= budget" fit rule and the full-alternate charge for MJPEG. The design already says this; it only needs to survive the change in question 1.

