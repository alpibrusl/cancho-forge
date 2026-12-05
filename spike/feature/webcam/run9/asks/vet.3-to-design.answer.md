changed: yes

Answers to vet.3's three faults. The change is in out/design.1.md (the change file), in place.

1. H7a (picture assembly). Changed. The rules are now S1 to S3, added after H7a's step list:
   - S1: a discarded picture (damaged, lost or over room) records its FID as `skip FID` and sets `skipping`. While
     skipping, payloads with that FID are ignored and NOT counted. Skipping clears at the first payload whose FID
     differs (the flip); that payload is handled by steps 1 to 4. A damaged payload is counted once and does not
     change skipping or the FID state.
   - S2: a stream's first picture opens only after a flip has been seen (the last FID starts as "none"; the first
     payload only records its FID). A stream starting mid-picture never opens at the middle.
   - S3: a flip with no EOF loses the open picture (count `lost`), sets skip FID to its FID, and the flip payload
     opens a new picture if it carries data.
   The test now has a fixed sequence with FIDs and expected counts: delivered 1, damaged 1, lost 0, over room 0. The
   state of uvc_frame in 3.1 now lists the last FID, skip FID, the skipping flag and the counts.

2. H4 (d), MJPEG probe choice. Changed. The covering test is in one unit, bytes a microframe: the probe's
   dwMaxPayloadTransferSize is the need, the alternate's cost (bytes a microframe) must be at least it, and only the
   chosen alternate's charge (cost x 8000, bytes a second) is compared with the budget left. Worked: 3,072 gives
   alternate 6, not alternate 1.

3. H8 reduction. Changed. Reduction is defined: the second camera is reduced when its choice under the budget left
   has a lower rate than its full choice, or it has a full choice and none fits the budget left. Rule: (i) if the
   full choice fits the budget left it stands; (ii) else take the fitting candidate of highest rate (ties: preference
   order D2, then order of appearance); (iii) none fits, refuse with the reason and keep camera 1. The plan answers
   `reduced` yes or no, the full choice's rate, and the rate given. Worked in the test: camera 2 gets 10 a second
   (charge 6,400,000), not 5, because 10 fits. The test's expected result still has to be confirmed by the builder
   from these rules.

Not changed: the rest of the design. The H4 choice and D3 default are as before; D3 now refers to the rule above.
