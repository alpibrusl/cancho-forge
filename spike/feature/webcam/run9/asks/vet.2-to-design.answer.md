changed: yes

1. Fit rule. Changed in out/design.1.md, in place. One rule now, used by H4 (c), H8 and plan_two's budget_left alike: a choice charges the charge of the alternate it is given (its bytes a microframe x 8,000), and it fits only if that charge is at most the budget left. The need (picture bytes x rate) is used only to choose the smallest alternate whose charge covers it; it is never what is charged. H4 (c), H8 and the test now say the same thing.
   - Test given a figure: budget 28,000,000 bytes a second, YUY2 640x480. Camera 1 at 30 a second needs 18,432,000, gets alternate 5 (charge 19,200,000), leaving 8,800,000. Camera 2 at 15 a second needs 9,216,000; its smallest covering alternate is 4 (charge 12,800,000), which exceeds 8,800,000, so it does not fit and is reduced to a candidate whose charge is at most 8,800,000, or refused. The plan says which camera was reduced and answers the reduced rate.
   - The 19,200,000 and 12,800,000 figures are the design's own table (alternates 5 and 4 at 2,400 and 1,600 bytes a microframe x 8,000), not a new number.

2. Inputs line of H4. Changed: it now names the budget in bytes a second, `V5 * 8000`, converted at the seam and never in the plan.

3. MJPEG charge. Stated in H8: an MJPEG choice charges 0 when planned, so Specify, when it runs again, drops the "alt_cost * 8000 >= budget" fit rule and the full-alternate charge for MJPEG. The MJPEG probe-time rule (H4 (d)) is unchanged.

Not changed: D1 (the default 19,200,000 bytes a second for the bus) is still the owner's number; the test now uses 28,000,000 as its own stated budget, which is an input to the test, not a default for planning.
