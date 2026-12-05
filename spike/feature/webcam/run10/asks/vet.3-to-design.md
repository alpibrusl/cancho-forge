
1. **H8 hands a finished picture up twice, and the oracle in `spec/14.md` shows it.** Three design sentences conflict.
   - Rule 7: "the picture is marked ended, and it is judged… Answer 'whole' with its byte count… A whole picture is marked DELIVERED at once."
   - Rule 3: "the old picture is delivered only if it has ended and is whole (rule 7 applies to it)… Answer per the old picture's fate."
   - The closing paragraph: "A DELIVERED picture is never answered again… So the same whole picture is handed up once only."
   - Every picture ends with an EOF payload, so rule 7 answers "whole" and marks it DELIVERED. The next picture's first payload has a different FID. Rule 3 then finds the old picture ended and whole, and answers its byte count a second time. The caller is handed every picture twice.
   - Rule 4 makes it worse. A stray same-FID payload after a delivered picture marks that picture damaged. A later new-FID payload then gets "damaged" for a picture already handed up.
   - Please say what rule 3 answers for an old picture that is already DELIVERED, and for one that rule 4 has since marked damaged. Please also say whether rule 4 may mark a delivered picture damaged. The step 14 oracle (a) must come out the same under the new rules.

2. **Rule 3 and rule 8 give two different answers for one payload.**
   - Rule 3 says: "Answer per the old picture's fate."
   - Rule 8 says a payload that starts a picture with EOF, "by rule 2 or by rule 3's new picture", has as its answer "the picture's fate, never 'not yet'".
   - Take a payload with a new FID and EOF set, arriving after an old picture. The new single-payload picture is whole and is marked DELIVERED. If the answer is the old picture's fate, the caller is never handed the new picture's bytes, although the state says it was delivered.
   - Please say what such a call answers. If only one picture's fate can be the answer, say how the other is reported, so no picture is marked DELIVERED without having been handed up.

3. **H8 has no rule or no number for two inputs.**
   - (a) A same-FID, begun, not-ended payload on a picture already marked damaged, for example after an ERR payload under rule 1.
     - Rules 6 and 7 both require "not damaged".
     - Rules 1, 2, 3, 4 and 5 do not match this payload either, so the design gives no answer.
     - Rule 7's own text judges the picture and gives "6 damaged earlier", which conflicts with its "not damaged" condition.
     - Please say which rule handles a damaged picture, with or without EOF, and what it answers.
   - (b) Rule 3 on an old picture that has not ended, which is "dropped". The reason numbers "1 ERR, 2 … 6 damaged earlier" have none for this case. Please give the number, or say that one of the existing numbers is used. Specify invented -17 to fill the gap.

4. **D3 compares against "the candidates asked", but H6 has no such set.**
   - D3 says the answer's format and frame index "must both be among the candidates asked". H6's write side takes one format, one frame and one interval.
   - Please say what H6 compares the answer's format and frame index with: the one asked pair, or a list the caller passes. Please say which inputs H6 takes.
   - A request that does not compare the indices at all is not what D3's default says.

