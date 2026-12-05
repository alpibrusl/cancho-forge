changed: yes

Answers to asks/vet.3-to-design.md, made in place in out/design.1.md (revision 3).

1. H8 handed a picture up twice, and the DELIVERED state is now the fix.
   - A picture answered "whole" is marked DELIVERED. Rule 0: a payload with the delivered picture's FID is dropped,
     reason 2, state unchanged. It is never answered again.
   - Rule 3 (old picture, new FID) answers the old picture's fate only when that picture is undelivered. A delivered
     old picture is not answered again: the new payload starts the new picture on the next call.
   - Rule 4 applies only to an undelivered picture, so it never marks a delivered picture damaged.
   - The vet's case (rule 3 finds the old picture ended and whole after it was already delivered) is now impossible
     because rule 0 and the "undelivered" condition in rules 3, 6, 7 cover it.

2. Rule 3 and rule 8 no longer conflict. Rule 3 never consumes the new payload: the call's answer is the old picture's
   fate, and the new payload is re-presented on the next call, where it starts a picture (rule 2) and, with EOF, is
   taken by rule 8 with "whole" or "dropped" as its own fate. So a single-payload picture with EOF after an old picture
   is reported when it is its turn, and no picture is marked DELIVERED without being handed up.

3. Rule (1a) is new: a damaged picture with a same-FID payload (with or without EOF) is dropped, reason 6, the picture
   stays damaged. This comes before rules 4 and 5. Rule 7's "6 damaged earlier" conflict is removed because rule 7 now
   requires "not damaged" and (1a) takes the damaged case.
   (b) Rule 3 on an old picture not ended now answers "dropped" with reason 7 (new reason: old picture not ended at a
   new FID). The reason list in H8 is updated. No -17 is invented.

4. H6 takes the asked pair (format index, frame index, interval) and an optional candidate list (empty by default). The
   answer's format and frame indices must be the asked ones or on the list. D3's default compares against these, not
   against an unspecified set; with an empty list, the indices must equal the asked ones.

Not checked: the answers still wait for a camera (M2); the reason numbers and the damaged-picture rule are host rules
and are for the host tests to show. Host work does not wait on any of this.
