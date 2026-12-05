
1. **H5, the choice for two cameras: the capacity test lets both cameras take alternate 6, which the design's own oracle forbids.**
   - Words as they stand: "CAPACITY TEST (a candidate fits only if both hold): (a) its bytes a second is at most the bus's bytes a second for video: the V5 number times the microframes a second … (b) its bytes a second is at most the alternate's bytes a microframe times the same microframes a second." Then: "Camera 2 takes the first in that order among its candidates that fit against the bus minus camera 1's choice." The oracle reads: "a bus of 6,000 bytes a microframe (the 80% rule, D2) must give not both at alternate 6."
   - What a caller is handed. Take the bench's 1920x1080 at 5 a second, MJPEG (4,147,789 × 5 = 20,738,945 bytes a second) or YUY2 (1920 × 1080 × 2 × 5 = 20,736,000).
     - Camera 1: test (b) at alternate 6 gives 3,072 × 8,000 = 24,576,000, which is enough. Test (a) gives 6,000 × 8,000 = 48,000,000, which is enough. Alternate 6 is the largest that fits.
     - Camera 2: the bus minus camera 1's 3,072 bytes a microframe is 2,928. Test (a) gives 2,928 × 8,000 = 23,424,000, at least 20.7 million. Test (b) passes as above. So camera 2 also takes alternate 6.
     - Both cameras then reserve 6,144 bytes a microframe on a bus of 6,000, and the oracle is false.
   - Cause: an isochronous alternate reserves packet × transactions every microframe whatever the stream's mean rate. Only the stream's mean rate is compared with the bus.
   - Please state the rule in one unit, bytes a microframe. The alternate's bytes a microframe (scaled for an endpoint interval above 1) must be at most the bus's bytes a microframe for the first camera. For the second it must be at most the bus minus the first camera's reserved bytes a microframe. Also say whether the mean-rate tests (a) and (b) remain, and say what "bus minus camera 1's choice" subtracts.

2. **H8 rule 3: the design never says what the held picture is after rule 3 has answered, and the rules loop.**
   - Words as they stand: rule 3 says "the payload is NOT consumed … presented again on the next call, when the held picture is empty and rule 2 applies to it." Rule 2 needs "the picture is not begun and no FID is yet held."
   - The design never says that rule 3 empties the held picture, yet the next call depends on it. If the old picture is only answered, the same payload meets rule 3 again with the same old picture. A caller is then handed the same "dropped" (7, 6 or 5) on every call, and the new picture never starts.
   - The same happens after a first payload with ERR and no picture held. Rule 1 marks damaged a picture that was never begun, and rule 1a then drops every same-FID payload as reason 6 while rule 3 loops on the other FID.
   - Please state the exact state after each branch of rule 3, and after rule 1 when no picture exists. Say which words are cleared and when.

3. **H8: a delivered old picture and a new FID, same call or next call.**
   - Rule 0 says "a payload with another FID is not this rule: it goes to rule 2 with an empty held picture." That puts the start in this call.
   - The final paragraph says rule 3 "answers the delivered picture nothing … and starts the new picture on the next call." That puts the start in the next call. It also leaves this call with no answer for a payload that was, or was not, consumed.
   - Please say which holds: in this call, what is the answer and is the payload taken.

4. **H8 rule 3: it answers pictures that have already been answered, and its first branch cannot occur.**
   - Rule 3 says "the old picture is answered once, by its fate", and gives "ended and whole → whole" and "damaged → dropped 6".
   - Rule 7 marks a whole picture DELIVERED at once, so an ended, undelivered picture is never whole when rule 3 meets it. That branch is dead.
   - A picture dropped earlier is answered "dropped" a second time at the next FID:
     - by rule 7 (size wrong, reason 5);
     - by rule 1 (ERR, reason 1);
     - by rule 4, 5 or 6 (damaged).
   - A caller counting drops counts it twice, with a different reason number.
   - An ended, undamaged picture with the wrong size has no branch in rule 3 at all.
   - Please say whether a dropped picture is answered at the drop only. If so, rule 3 answers an old picture only when it is not ended and not yet answered, and says what a new-FID payload gets after a picture already dropped. If not, give the full branch table with every input.

