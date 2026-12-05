changed: yes

Answers to the vet's six points, each by its number. The design is changed in place in out/design.1.md.

1. H1a. Corrected. The "under 1,024" rule was wrong and is removed. H1a now refuses, in order: a packet size above 1,024 (from memory); bits 12..11 = 3, a count of 4, which is reserved (from memory); a size of 0 on an endpoint with a count. A transaction count is bits 12..11 plus 1, and it is 1 to 3 only. The bench's alternate 5 has packet field 0x1320: size 800, count 3. It is accepted. H4 and H1's oracle agree with it.

2. H8 rules 6 and 7. Disjoint now. Rule 6 applies only to a same-FID payload without EOF. Rule 7 applies to a same-FID payload with EOF. Rule 8, checked right after rules 2 and 3's new-picture start, takes a picture-starting payload with EOF and judges it at once (its answer is the picture's fate, never "not yet"). Rule 7 marks a whole picture DELIVERED, and a DELIVERED picture is never answered again: a payload with its FID is refused by rule 4, a new FID starts a new picture. So the same whole picture is handed up once.

3. H5. Added a capacity test: a candidate fits only if its bytes a second is at most the bus's video bytes a second (the V5 number times 8,000 microframes at interval 1; interval n divides it by 2^(n-1)), and at most the alternate's bytes a microframe times the same microframes. Added a total order: largest bytes a second, then smaller alternate number, then smaller format index, then smaller frame index. List position does not matter. Camera 2 takes the first fitting candidate against the bus minus camera 1's choice, else "no room for camera 2".

4. H2. Gives the class part's start (the byte after the 9-byte interface descriptor) and its end (the first endpoint descriptor, or the next type 4 interface descriptor, or the configuration's end). So the alternate-1 interface descriptor is not inside alternate 0's class part. H2 answers dwMaxVideoFrameBufferSize per frame, which H3 takes. The frame layout is given with offsets and labelled "from memory, to check in M0", since `in/uvc-tables.md` gives none.

5. Units. The high-speed microframe is 7,500 bytes (60,000 bits); 80% of it is 6,000 bytes. Stated in bytes throughout.

6. D3 against H6. One rule: the answer's format and frame indices must be among those asked, and its interval must be at least the asked interval (lower or equal rate). Anything else, including a higher rate with the same format and frame, is refused, with its own number. Step 09 must follow this rule.

Not changed: D4 (out of order withdrawn, rules 4 and 5 are the only contradictions); the machine items; the decisions D1, D2, D5, D6.
