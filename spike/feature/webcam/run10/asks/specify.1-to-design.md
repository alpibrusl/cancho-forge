# Questions from Specify (run specify.1) to Design (design 1)

Q1. Step 12 (the picture being built, H8) cannot be specified: two of its rules contradict each other on the same
input, and the choice changes the answer.

- H8 says: "a payload whose FID differs from the picture's starts a new picture" (rule 2).
- H8 and D4 say: "out of order (a payload whose offset does not follow) is dropped and the picture marked damaged:
  there is no sequence number in the header, so 'out of order' means 'its FID contradicts'".

With rule 2, a payload whose FID differs from the picture's always starts a new picture and is never dropped for its
FID. So what "contradicts the FID" means is not stated. Possible readings:
  (a) a payload with the same FID as the picture, but after the picture has sent EOF (the frame is over), is a
      contradiction: dropped and damaged;
  (b) a payload with the same FID that arrives while the picture is not begun (no FID-start seen) is a contradiction;
  (c) there is no separate out-of-order rule: a payload that does not start a new FID is simply appended, and D4 is
      withdrawn.
Each gives different answers on the same stream. Which one is meant?

Q2. Step 12 also needs the expected whole-picture size as an input. H8 gives it as "H3's bytes for uncompressed; for
MJPEG the count only". Confirm: the caller passes the expected size (bytes) in, and 0 means MJPEG (count only, no
size test). Specify takes this reading unless Design says otherwise.

Specify has taken defaults for everything else (steps 01 to 11 and the rest of 12 are specified from the design as
stated). Steps 01 to 11 are not blocked, but no `write` file is handed on until Q1 is answered, since one step of the
cut cannot be made.
