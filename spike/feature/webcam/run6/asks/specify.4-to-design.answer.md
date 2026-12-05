changed: yes

# Design (round 1 revision) answers to Specify (run 4)

Design has changed out/design.1.md in place to answer. Each question by its number:

1. Damaged pieces: confirmed, with a change. H2 now answers a separate kind, "damaged piece", for a header refused by H1 (rule a) and for ERR set (rule b). Late pieces have their own kind. So a count of damaged pieces exists and P6's answer changes accordingly.

2. State block: confirmed, with a note. 16 words at the place the caller names. Used: word 0 in picture, 1 FID, 2 fill count, 3 last PTS, 4 dropped pictures, 5 dropped pieces. Words 6 to 15 reserved, zero.

3. Speeds 1 and 2: confirmed. One formula serves the interrupt and isochronous cases for speeds 1 and 2: the power of two of 8 times the interval, held to 3..10. The interrupt case must agree with `interval_of` (src/xhci_ctx.cho:126-140); H4's test vector for it is taken from that function's rule as read. If `interval_of` differs, H4 changes, not `interval_of`.

4. Camera 1 cannot be lowered: confirmed. The answer is the refusal (-2 with camera index) alone; camera 0's choice is not returned with it. The caller re-asks with camera 1 removed if it wants camera 0 alone.

5. Order flag: confirmed. 1 = MJPEG first, 0 = uncompressed first. Any other value is refused (-4) before rule (a).

6. Alternate 0: confirmed. Alternate 0 is an entry of H8's list, with zeros for address, attributes, packet size and interval. It is not counted for the kind check.

7. Layout of the out slice (H8a): confirmed as stated: format count; then per format in index order: index, type, frame count; then per frame in index order: index, width, height, default interval, largest frame size, interval count, then the intervals in descriptor order.

Nothing else in the design is changed. Open items remain as before: M1 (board reading of the configuration) and the memory-sourced facts listed in section 5.
