# Questions from Specify (specify.1) to Design (design.1)

Step 09 (the picture from its payloads, `uvc_frame.picture_add`) cannot be specified without two answers from you.
The design's section 4, H7, says both things in a way that a builder would read two different ways, and the choice
changes which pictures are delivered and which counted as lost.

**Q1. What is a "lost" picture, and when does a picture start?**
H7 says: a picture starts at the first payload whose FID differs from the last one taken (the flip); and "a payload
whose FID has flipped twice (back to the picture's own) with no EOF in between is a lost picture". Two readings:

- (a) A picture is open from its first payload; a flip to the other FID while a picture is open and no EOF has come is
  a lost picture, and a new picture starts at that payload. (One flip ends an open picture, lost.)
- (b) A flip starts a picture; a picture ends at EOF; a lost picture is only one whose FID returns to its own value
  (a second flip) with no EOF between. A first flip while another picture is open is not lost by itself.

Taken default if you do not answer: (a), since it is the only reading in which "lost" has an event at all. Please
confirm or give (b).

**Q2. ERR (bit 6) on a payload of an open picture.** H7 says a damaged payload's picture "is discarded" (H6: "the
picture it belongs to is discarded"). The question is whether the discard applies to the open picture (the one being
built, whatever FID) or only to a picture whose FID is the damaged payload's. Taken default if you do not answer: the
open picture, whatever its FID, is discarded, and the damaged payload itself is counted as damaged.

Specify will write step 09 on the taken defaults and say so in its request, and will list both in the `write` file, if
these are not answered. No other step is blocked.
