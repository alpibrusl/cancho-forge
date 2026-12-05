
1. **H1a, the transaction-count refusal, against the design's own oracle (design §4 H1 and H1a, §2 "Bus arithmetic").**
   - H1a says: "Refuses … a transaction count of 3 at a size under 1,024 (from memory…), if the check in M0 says so."
   - H1's oracle and the bench table give alternate 5 as packet 800 with 3 transactions, and §2 uses it as the alternate that carries 2,400 bytes a microframe. Its packet field is 0x1320, so bits 12..11 are 2 and the size is 800.
   - Under H1a, alternate 5 of the bench's own camera is refused, while H1 says the answer must contain it.
   - Step 01 made the refusal unconditional (-3), and step 02 uses `packet_split` as the field check. So `video_alternates` on the 1,155 bench bytes cannot give "6 alternates", and step 05 accepts 800x3 while step 01 refuses it.
   - Please remove or correct the rule. The USB 2.0 rule is about minimum sizes (a size over 512 for 2 transactions, over 683 for 3), not "under 1,024". State what H1a refuses.
   - Please also say whether bits 12..11 = 3 (a count of 4) is refused. The design is silent, and step 01 invented a refusal (-4).

2. **H8, a picture delivered twice, and a payload that matches both rule 6 and rule 7.**
   - Rule 7 answers "whole" with the byte count when the EOF payload arrives.
   - Rule 3 then says that when the next payload has a different FID, "the old picture is delivered only if it has ended and is whole (rule 7 applies to it)… Answer per the old picture's fate".
   - The state is not cleared after rule 7. So the same whole picture is handed to the caller a second time, on the first payload of the next picture, and that payload's own fate is lost.
   - Please say how a delivered picture is not delivered again. For example, rule 7 marks it delivered, or rule 3 answers "whole" only for a picture not yet delivered.
   - Rules 6 and 7 also contradict each other under "first match wins". Rule 6 says "Answer 'not yet' when the payload was appended", and a same-FID begun payload with EOF set matches rule 6 first, so rule 7 would never be reached.
   - Please state what a payload with EOF set answers when it is (a) a same-FID append, (b) the start of a picture under rule 2, and (c) the start of a new picture under rule 3. Is it "not yet" or the picture's fate? Is the ended flag set in (b) and (c)?
   - Request 14 now contradicts itself on this:
     - Rules 2, 3 and 6 fix the answers at -10 and the old picture's fate.
     - The Notes paragraph says rule 7 then judges the picture.

3. **H5, "fits" and "lowest", under which a caller is handed a stream the alternate cannot carry.**
   - H5 picks "the one with the most picture bytes a second that fits", and the candidate carries both "the bytes a second it needs and the bytes a microframe its alternate gives". The only fit test the design states is against the bus.
   - With candidates for every (format, size, rate, alternate), the winner is MJPEG 1920x1080@30 (4,147,789 x 30 bytes a second) on alternate 1 (128 bytes a microframe, about 1 MB a second). The alternate cannot carry that.
   - Please state the capacity test. For example, a candidate fits only if its bytes a second is at most (microframes a second for the endpoint's interval) x (the alternate's bytes a microframe) as well as under the bus. Please say where the interval enters; the bench has interval 1, which is 8,000 a second.
   - "the lowest candidate of its list that fits what the first left" does not say lowest in what order. Is it the lowest list position, the lowest bytes a second, or the lowest alternate? The list's order is not defined anywhere. Step 07 took the list position, which makes camera 2's choice depend on how the caller happened to order its list.

4. **H2, what it reads and where the class part comes from.**
   - H2 gives no byte offsets for the format and frame descriptors, and `in/uvc-tables.md` has none. Specify made them up in step 03: width 5..6, height 7..8, default interval 21..24, count at 26, intervals from 27.
   - That layout contradicts itself: the default interval ends at byte 24, so byte 25 is unaccounted for. The UVC frame descriptor is bFrameIndex 3, bmCapabilities 4, wWidth 5..6, wHeight 7..8, min and max bit rate 9..16, dwMaxVideoFrameBufferSize 17..20, default interval 21..24, bFrameIntervalType 25, intervals from 26. Please put the layout in the design, labelled "from memory / M0" like the other class numbers.
   - H3 needs `dwMaxVideoFrameBufferSize` for MJPEG ("judged by the largest picture the frame descriptor says"). H2 does not list it among its answers, and step 03 writes no such word. Nothing in the host work can feed H3 with the number. Please add it to H2's answer.
   - H2's input is "the bytes between that interface's descriptor and its first endpoint", but no host item answers where those bytes begin and end. H1 answers only the interface number and the alternates.
     - For the bench, alternate 0's interface descriptor is followed by the class part and then alternate 1's interface descriptor (type 4). That descriptor therefore also lies "between the interface's descriptor and its first endpoint".
     - Please say what H1 or H2 answers for the class part's start and length, and whether the alternate-1 interface descriptor is inside it.

5. **Units, §2.** "at most 80% of a microframe's 7,500 bits, which is about 6,000 bytes". A high-speed microframe is 7,500 bytes (60,000 bits); the 6,000 bytes only holds if 7,500 is bytes. Please state D2's number in one unit.

6. **D3 against H6.** The recommendation says "accept the device's choice when it is one of the candidates asked". The default says "accept lower-or-equal rate, refuse anything else". H6 lists a changed format or frame index as a refusal and leaves it to D3.
   - Under the default, an answer with the asked format and frame but a higher rate (a smaller interval) is refused. Step 09 accepts it ("whatever its interval").
   - Please state which rule applies, and whether the rate test also covers an unchanged format and frame.

