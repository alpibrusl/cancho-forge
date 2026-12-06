changed: yes

Answers to vet.4 (design revision 4, in out/design.1.md; the change is in place).

1. H5 (the choice for two cameras). Changed. The capacity test is now per microframe, in bytes a microframe.
   For each candidate: R = the alternate's reserved bytes a microframe (H4); M = the stream's mean bytes a
   microframe (H3 bytes a second over microframes a second). Test, in this order, first failure is the refusal:
   (i) R <= the bus's bytes a microframe for video (V5, D2 default 6,000) minus the bytes already reserved by the
   earlier camera (0 for camera 1); (ii) M <= R; (iii) M <= the same remaining budget as (i).
   Bytes-a-second test (a) is withdrawn. Camera 2 is judged against bus minus camera 1's R (its reservation, not its
   mean rate). Oracle: camera 1 takes alternate 6 (R 3,072); camera 2 has 2,928 left and takes alternate 5 (2,400).
   Not both at alternate 6. The mean rates (M) remain only as the rank and the second necessary condition.

2. H8 rule 3 (the held picture after rule 3). Stated: rule 3 answers the old picture's fate (begun: dropped 7;
   damaged: dropped 6), EMPTIES the held picture in the same call (state becomes none), and does not consume the
   payload ("not taken"). The next call meets state none, so rule 2 applies. Rule 1 with state none: nothing is held;
   the payload is dropped with reason 1 and state stays none. A payload with ERR into a held (begun/ended/damaged)
   picture of the same FID is rule 1b (picture damaged, reason 1).

3. The same call or the next. Rule 3 gives the old picture's answer in THIS call and the payload is re-presented on
   the NEXT call, which starts the new picture by rule 2. So in this call: the answer is the old picture's fate, and
   the payload is not taken. Rule 3a (delivered, different FID) empties the delivered picture with no answer and
   also returns the payload as "not taken".

4. Rule 3 answers only a held picture that is begun or damaged. An ended picture is never held between calls: rule 7
   and 8 leave a whole picture DELIVERED and empty a dropped one. So the "ended and whole" branch and the "ended with
   the wrong size" branch cannot occur at rule 3 (both answered at the call that ends them). A dropped picture is
   emptied at its drop: it is answered once. A picture dropped at rule 3 gets reason 7 or 6 only. Rule 5 is withdrawn
   as a contradiction (a held picture is always begun); reason 3 is never produced. Rule 4 cannot fire with a state a
   caller holds; kept and noted. Counting: each "dropped" answer is one dropped payload; a dropped picture is counted
   once, at the answer that empties it.

Not done here: the machine items, and D1 to D6 unchanged except D4 (rule 4 wording). Nothing was built or run; these
are rules only. Not measured: nothing. Still from memory: the bus budget (6,000), the transaction count rule, the
frame layout and the payload sizes, to be checked in M0 (as the design already says).
