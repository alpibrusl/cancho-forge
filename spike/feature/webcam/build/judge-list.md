# The judge's list: the video class's host modules, eight held-out tests

The tests are `../set/proofs/<module>_proofNN_test.cho`. `oracle.py` here writes them: it holds each request's
rules in Python (written from `set/issues/NN.md`, the text the builder is given), reads the camera from
`in/camera.descriptors.hex` itself (one line of hex: an 18-byte device descriptor, then the 1,155-byte
configuration), runs every call there, and writes the call with its answer and the numbers after it as an
assertion. No expected number is copied from a request's example: the examples that agree with the rules are
computed again and checked inside the oracle (`assert`), and the two that do not agree are listed below.
`ref/src/*.cho` is the same eight steps in cancho, written apart from the Python, only to show the tests pass
on an implementation and fail on changed ones. `mutate.py` makes the changed ones.

How a test is made. A slice of numbers is filled before every call with numbers below zero that no function
writes (`fill`), and after the call the assertion holds the answer, every number written by name, and `kept(m,
k)`: every number from k on is as `fill` left it. A refusal that "writes nothing" is asserted with `kept(m, 0)`.
A slice of bytes is given exactly the length said, so that a read past it traps and fails the test, wherever the
request says what is answered. The camera's bytes are in the tests of steps 01, 02 and 03 as a function that
writes them one by one (`cam`: all 1,155; `part`: the 935 of the streaming interface's class part).

| step | file | test functions | assertions | named changes that fail it | mechanical mutants that fail it | reference |
|---|---|---|---|---|---|---|
| 01 | uvc_desc_proof01_test.cho | 7 | 317 | 9 of 9 | 59 of 59 | passes |
| 02 | uvc_desc_proof02_test.cho | 18 | 240 | 12 of 12 | 181 of 207 | passes |
| 03 | uvc_desc_proof03_test.cho | 12 | 356 | 11 of 11 | 220 of 240 | passes |
| 04 | uvc_budget_proof04_test.cho | 7 | 215 | 8 of 8 | 81 of 84 | passes |
| 05 | uvc_budget_proof05_test.cho | 7 | 129 | 5 of 5 | 35 of 35 | passes |
| 08 | uvc_probe_proof08_test.cho | 9 | 152 | 8 of 8 | 81 of 82 | passes |
| 10 | uvc_probe_proof10_test.cho | 6 | 206 | 6 of 7 (the seventh changes nothing: 10-B) | 44 of 45 | passes |
| 11 | uvc_frame_proof11_test.cho | 7 | 681 | 7 of 7 | 79 of 81 | passes |

73 test functions, 2,296 assertions. Step 02's 240 assertions include 14 that accept more than one outcome
(02-A, 02-B); step 03's hold the two counts of 03-A.

`forge feature check ../set bound=12000` ends `valid: 8 steps`. No file is over 1 MiB (the largest is 323 KB);
none has a carriage return. Each test calls only the public function of its own request; step 05's also calls
`uvc_desc.packet_split` (step 01, which the cut lists as its need); step 02's calls nothing of step 01.

## Where a request and the design disagree, or a request is unclear

This is the part to read. For each: the file, the words, and what the test does. Where a case is open the test
does not assert on it, or accepts every reading named; `mutate.py --readings` runs an implementation of each
other reading and shows it passes.

### Step 03 cannot be tested in full as the request stands

**03-A. A frame's record: eight numbers, or seven?** `set/issues/03.md`, "The function": "For each frame
(subtype 0x05 or 0x07) it writes eight numbers: the index of the format it belongs to ..., the frame's index
(byte 3), width (bytes 5..6), height (bytes 7..8), dwMaxVideoFrameBufferSize (bytes 17..20),
dwDefaultFrameInterval (bytes 21..24), the count of its intervals ..., followed by the intervals". That list
names **seven** numbers before the intervals. The notes then say "The frame's dwMaxVideoFrameBufferSize is
written (eighth number of the frame)", and in the list it is the fifth. The design (H2) answers
"bFrameIntervalType" as well, which the request's list does not have: it may be the missing eighth. The builder
cannot know whether to write 7 or 8 numbers, nor where an eighth goes, and every place after the first frame in
`m`, the answer (the count of numbers written) and the -7 boundary all depend on it.
The test does not take a side. For a part that holds frames it accepts an answer of A (seven a frame) or A + the
number of frames (eight a frame), finds from the answer which it was, and then asserts, at the places that
follow: each format's four numbers; each frame's first four (format index, frame index, width, height); the
intervals as the last numbers of the frame's record, in order; and the largest picture, the default interval and
the count of intervals exactly at numbers five, six, seven when seven were written, or anywhere among the four
numbers before the intervals when eight were. `kept(m, answer)`: nothing after what was written. -7 is asserted
only for an `m` under A, and success only for an `m` of A + frames or more. **What is therefore not tested:**
the order of numbers five to eight when eight are written, and what the eighth is. A test for the
seven-number reading, complete, is written to `pending/uvc_desc_proof03_seven_numbers_test.cho` (not a proof;
it passes on the reference) for when the request is settled; `oracle.py` writes it.

**03-B. The count of intervals hides the type.** Same paragraph: "the count of its intervals (the value of
byte 25 if 1 or more; with byte 25 = 0 the count is 3: min, max, step)". A continuous frame and a frame with
three discrete intervals give the same numbers; the design (H2) answers bFrameIntervalType. The test follows the
request (count 3, then min, max, step).

**03-C. Which refusal is "first met" when two items are each at fault.** "Refusals, in this order, first one
met (the walk stops; nothing more is written)". A format's count of frames is "counted from the frame
descriptors that follow it", so an implementation may look ahead and meet a later item's bad length (-2) before
an earlier frame's missing width (-3); another walks once. Both fit the words. The test asserts the order only
inside one item (a frame before any format with no width: -2; no width and intervals past its length: -3; no
width, or intervals past its length, with `m` holding the format alone: -3 and -4, not -7), and never gives two
items each a fault. It never pairs a short `m` with another refusal in another item.

**03-D. What `m` holds after a refusal.** "(the walk stops; nothing more is written beyond what fits; the
numbers already written stay)" and "the caller must not read `m` after any refusal". The test asserts `m`
untouched only for -1 and for a refusal at the first item of the part; after any other refusal `m` is not read.
Whether -7 writes part of a record ("beyond what fits") is not asserted.

**03-E. Descriptors too short to hold the bytes the layout names.** The request refuses a length under 3, and
a frame "shorter than 26 + 4 x count". It does not say what is answered for a format of 3 or 4 bytes (bytes 3
and 4 outside it), a frame of 3 to 8 bytes (width and height outside it), or a frame under 26 bytes at the end
of the part (byte 25, the count, outside the part: a plain read traps when the slice ends there). None is
asserted. Asserted: a frame of 9, 20 and 25 bytes with a width and a height and with bytes of the part after
it is -4 (26 + 4 x count is over its length whatever byte 25 says).

**03-F. Nobody answers the class part's bounds.** "The caller finds those bounds ... (step 02 says where they
lie)". Step 02's function does not answer them, and no step of the cut does; the design (H1/H2) has H1 answer
the start and length. The oracle found the camera's bounds itself (bytes 124 to 1059).

**03-G.** A frame whose subtype is not its format's (0x05 after an MJPEG format): "the last format before it".
Asserted as that format's frame.

### Step 02

**02-A. A configuration cut short: -9 or -12?** `set/issues/02.md`, refusals 3 and 5: "Its length under 2 or
running past the count: **-9**" and "A configuration cut short (the header says more bytes than `n`) is refused
**-12** only if the answer needs bytes past the cut." Design H1: a broken descriptor is "a length past the count
when not cut". The request's rule 3 has no "when not cut" and comes first; and it does not say which bytes "the
answer needs" (the alternates after the cut cannot be known). For every call with `n` under the header's total
but one (7 calls) the test accepts: -9 or -12 with nothing written when a descriptor runs past the cut; the alternates
whole before the cut, or -12, when the cut falls between two descriptors; -11 or -12 when no streaming interface
is before the cut. One case is asserted exactly: the camera cut at 1,100 with an `m` of 6 answers 1, since the
walk stops when `m` is full and that answer needs no byte past the cut.

**02-B. A broken descriptor after an alternate was taken.** "A broken descriptor met before the answer". The
request does not say whether the alternates before it are an answer (an implementation cannot tell "after the
last alternate" from "between two"). The test accepts the refusal with nothing written, or the alternates
before it (7 calls). Asserted exactly: a broken descriptor with no alternate taken yet (before the streaming
interface, after it, between an alternate's interface and its endpoint) is -9 or -10 with nothing written, and
is met before -11.

**02-C. An interface descriptor of 4 to 8 bytes.** "A type-4 interface shorter than 4 bytes ...: -10". The
function reads bytes 2, 3, 5 and 6 of an interface; what is answered for 4 to 8 bytes is not said (and a plain
read of byte 6 traps at the end of the slice). Not asserted. Lengths 2 and 3 are -10.

**02-D. A streaming interface with no alternate that has an endpoint.** "It answers the number of alternates
written (at least 1), or a refusal." Neither 0 nor a refusal is named. Not asserted.

**02-E. An alternate's endpoint that is not isochronous, or goes out.** The request describes the endpoint
("the low two bits are 1 for isochronous", "bit 7 set: it comes in") and gives no rule for one that is not.
Every alternate's endpoint in the test is isochronous in (attributes 0x05, 0x0D, 0x09, 0x01).

**02-F. A refused packet field on an endpoint that is not an alternate's** (another interface's, alternate
0's, an alternate's second endpoint). "The packet size of each endpoint is decoded as step 01 ... refused here
with -10" follows a sentence about the alternates' endpoints. Not asserted; such endpoints in the test carry
fields step 01 accepts.

**02-G. The first streaming interface descriptor found is not alternate 0.** "alternates are the later ...
interface descriptors". Whether the first descriptor can itself be an alternate is not said. Not asserted.
Asserted: alternate 0 with an endpoint is not written, the first time and again later.

**02-H. "numbered by their alternate setting byte (byte 3)".** The test takes it as: alternates are written
in the order met, and the first of the five numbers is byte 3. It uses settings that are not 1, 2, 3 (2, 5, 9,
255; 1, 3, 4; 1, 2, 6) and always in rising order, so an implementation that sorts would pass too.

**02-I. The transactions a microframe are lost.** Design H1's oracle: "alternates 1..6 with packets 128, 256,
800, 800, 800, 1024 and transactions 1, 1, 1, 2, 3, 3". The request writes "its packet size (bits 10..0 of the
packet field)" only, so the camera's alternates 3, 4 and 5 come out the same but for their setting, and a caller
of step 05 (which wants "the transactions a microframe (1 to 3, from step 01)") has no packet field to give
step 01. The test follows the request: bits 10..0.

**02-J. "the walk writes only what fits and stops there".** Asserted: with `m` full, a broken descriptor
placed after the next whole alternate is not met. That holds whether "there" is the last alternate written or
the first that does not fit. An implementation that judges the whole configuration before writing fails it.

**02-K. A total length under `n`.** The request says "reads the first `n` bytes of `b`" and speaks only of a
header that "says more bytes than `n`". The test takes the comment of `usb_desc.config_head` in the checkout
("Answers the count a walk must use: the smaller of the total length and n"): the walk ends at the total, and
what lies after it (broken descriptors, another alternate, a streaming interface) is not read. Asserted.

**02-L.** One byte left at the end (`desc_at` answers -4): asserted -9, since that byte as a length is either
under 2 or runs past the count. A packet field of 0 on an alternate: written with size 0, since step 01 accepts
it. -7 and -8 are not in the design.

### Step 01

**01-A. The example 0x2000 contradicts the rule.** `set/issues/01.md`, "Oracle": "0x2000 is refused -5 (size 0,
bits 12..11 are 2)". By the rule in the same file (`(field >> 11) & 3`) bits 12..11 of 0x2000 are 0 (it is bit
13), and the field is accepted with size 0, count 1. The field with bits 12..11 = 2 and no size is 0x1000. The
test asserts 0x1000 is -5 and asserts nothing for 0x2000 or the fields like it (no size, bits 12..11 zero, a
bit of 15..13 set). Fields with a bit of 15..13 set and a size are asserted by the rule (0xE080 is 128, 1).

**01-B.** A field of 0 (no size, bits 12..11 zero): accepted by the rules, `m` = 0, 1. The sentence "A count of
1 to 3 at a size of 1 to 1,024 is always accepted" does not cover it; refusal 5 does ("while bits 12..11 are
not 0"). Asserted as accepted.

### Step 04

**04-A. Numbers whose product does not fit an int.** "The product ... is over 2^31 ...: -4". cancho's `int`
traps on overflow, and the request does not say the product must be judged without multiplying (the design
does: "every number from outside is judged before arithmetic on it; no trap"). Not asserted: every call keeps
width x height x bpp x frames a second under 2^63.

**04-B.** An interval over 10,000,000: by the rule 0 frames a second and 0 bytes a second, answer 0; no refusal
is listed. Asserted. The design (H3) does not speak of it.

**04-C.** The design (H3) refuses "a zero interval, a width or height of 0, and a product over 2^31"; the
request adds under 0 for each, -3, -5 and -7, and refuses a width or height of 0 for MJPEG too. The test follows
the request. "over 2^31": 2^31 itself is accepted (asserted both sides). With bpp above 0, `max_frame` is not
read (asserted with 0, under 0 and 2^63 - 1).

### Step 05

**05-A.** An alternate under 0: "a non-zero alternate". Asserted as any other non-zero alternate. The design
(H4) has one refusal (a zero packet); the request adds -1 and -2 and judges them for alternate 0 too.

### Step 08

**08-A. The parameter named `len` hides the built-in `len`.** `set/issues/08.md`: `pub fn probe_write[&p](p:
&!p [byte], len: int, ...)` and refusal 2 "`len` is more than `len(p)`". Inside that function `len(p)` is
refused by the compiler ("The name in call position is not a function"): the builder must ask the slice's
length in a second function. The request does not say so. Not a matter for the test; the reference does it.

**08-B. The example's bytes disagree with themselves.** "Oracle: `probe_write(p, 26, 1, 1, 333333)` gives
bytes 01 00 01 01 15 CB 05 00 (interval 333,333 is 0x00051615 little-endian: 15 16 05 00". Byte 5 is 0x16 by
the rule; "CB" is wrong. The test does not assert byte 5 for the interval 333,333 (the other seven bytes are);
every other interval is asserted in full.

**08-C.** An index under 0: "`fmt` is 0 or over 255". Not said, and not asserted.

**08-D.** Lengths 27 to 33: accepted by refusal 1 ("under 26 or over 34"), though the request and the design
(H6) name only 26 and 34. Asserted as accepted. The design names no value for bmHint; the request's 1 is
asserted.

**08-E. "already present as a stub".** Requests 08, 10 and 11 say the file "is already present as a stub with
this signature"; `seed/src` holds `usb_desc.cho` only, and the cut gives these steps no need.

### Step 10

**10-A. Step 4 succeeded.** `next_step(3, 4, 1)` passes all three checks; "the next step is `for_step + 1`"
gives 5, and "If `ok` is 1 and `for_step` is 0 to 2" does not cover it. Not asserted. (`next_step(3, 4, 0)` is
4 and `next_step(3, 4, 2)` is -3: asserted.)

**10-B.** "unless step 3 succeeded, which is the stop": the stop is 4 and 3 + 1 is 4, so the rule cannot be
told from `for_step + 1`. The one named change that passes is this one, and it changes nothing.

### Step 11

**11-A.** `m` is judged last (-4, after the header's refusals), unlike every other step. Asserted as said.
The request sends the header's minimum and the PTS and SCR sizes to "`in/uvc-tables.md`" to be checked; that
file marks all three "session's memory". The example's "(header 2 bytes, FID 1? no: ...)" is muddled but its
numbers follow the rule.

## What each test holds

**01** `packet_split`. The camera's six packet fields read from its bytes (128, 256, 800, 800, 800, 1,024 with
1, 1, 1, 2, 3, 3). Every boundary of the low 13 bits (42 fields); two refusals at once (size over 1,024 with the
reserved count: -2; no size with the reserved count: -4); fields outside 16 bits and the extremes; bits 15..13
set; `m` of 0 and 1 numbers with ten fields; 200 fields drawn by a fixed rule.

**02** `video_alternates`. The camera in an `m` of 31, 32, 40 and of nine shorter lengths; in a longer slice
and with `n` past the total; every refusal of `config_head` passed through; -7 and -8 before the header; hand-
made configurations for each byte of the five numbers, which endpoint is an alternate's, which interface is
the streaming one, the total under `n`, sixteen packet fields, no streaming interface, -9 and -10 at each place
before an alternate, the first of two broken descriptors, and the open cases above.

**03** `formats`. The camera's class part (2 formats, 20 frames, every interval); formats alone; fifteen kinds
of skipped item; an empty part; `n` not within `c`; hand-made frames (one interval, continuous, 57 intervals,
bytes after the intervals, numbers of 2^32 - 1); a frame at each side of each length boundary; no width, no
height; a frame before any format; item lengths; two refusals in one item.

**04** `rate`. Every frame and interval of the camera (YUY2 at 2 bytes a pixel, MJPEG by its largest picture);
18 intervals for the rounding; 2^31 from both sides, as a picture and as bytes a second; each refusal at both
sides; fifteen pairs of refusals; `m` of 0 and 1.

**05** `microframe_bytes`. The camera's six alternates through `packet_split`; every product; alternate 0; each
refusal before the next; alternates under 0 and at the extremes; a grid of 90 triples.

**08** `probe_write`. Five blocks at six pairs of slice and length; nineteen intervals byte by byte; every
length 26 to 34; each refusal at both sides; thirteen sets of two or more refusals. Every call: the bytes from
8 on (or all, on a refusal) are as they were.

**10** `next_step`. The order; a refused step; each refusal with the others also at fault; a grid of 9 x 10 x 6
triples less the one in 10-A.

**11** `header`. All 256 flags bytes at header lengths 12 and 2; eight flags bytes at every length 2 to 13;
`n` of 0, 1, under and over byte 0; a 255-byte header; `m` of 0, 1, 2; nine sets of two or more refusals, each
with three lengths of `m`.

## Changed implementations

`mutate.py`. Named single-rule changes of the reference (a refusal's number, a boundary one off, a check left
out or moved, an offset shifted), each run against its own step's test:

| step | the change | result |
|---|---|---|
| 01 | a packet of 1,024 refused | fails its test |
| 01 | a packet of 1,025 taken | fails its test |
| 01 | the reserved count not refused | fails its test |
| 01 | the refusal -5 answered as -3 | fails its test |
| 01 | a field of 0 refused | fails its test |
| 01 | the count is the bits, not the bits plus 1 | fails its test |
| 01 | the count judged before the size | fails its test |
| 01 | bit 13 read as part of the count | fails its test |
| 01 | the field judged before m | fails its test |
| 02 | the subclass not asked | fails its test |
| 02 | an alternate of another streaming interface taken | fails its test |
| 02 | alternate 0 written | fails its test |
| 02 | the alternate's place written, not its setting byte | fails its test |
| 02 | the whole packet field written | fails its test |
| 02 | an endpoint of 6 bytes taken | fails its test |
| 02 | a refused packet field answered -9 | fails its test |
| 02 | written while walking: a refusal after an alternate leaves numbers in m | fails its test |
| 02 | an endpoint of a later interface taken for an alternate without one | fails its test |
| 02 | no -8 | fails its test |
| 02 | the header's refusal not passed through | fails its test |
| 02 | the walk does not stop when m is full | fails its test |
| 03 | dwMaxBitRate written for the largest picture | fails its test |
| 03 | a continuous frame read as one interval | fails its test |
| 03 | refused only when both width and height are 0 | fails its test |
| 03 | a frame one byte short of its intervals taken | fails its test |
| 03 | the frame count not counted | fails its test |
| 03 | the format's own byte 4 as its count of frames | fails its test |
| 03 | a type that is not 0x24 read as a frame | fails its test |
| 03 | a frame before any format answered -3 | fails its test |
| 03 | an item past n but inside the slice taken | fails its test |
| 03 | the height written as the width | fails its test |
| 03 | every interval is the first | fails its test |
| 04 | an interval of 0 not refused | fails its test |
| 04 | the refusal -5 answered as -4 | fails its test |
| 04 | 2^31 itself refused | fails its test |
| 04 | the bytes a second not judged | fails its test |
| 04 | bpp 0 refused | fails its test |
| 04 | the two numbers exchanged | fails its test |
| 04 | width and height judged before the interval | fails its test |
| 04 | frames a second rounded to the nearest | fails its test |
| 05 | a packet of 1,024 refused | fails its test |
| 05 | four transactions taken | fails its test |
| 05 | alternate 0 gives bytes | fails its test |
| 05 | alternate 0 answers 0 before the transactions are judged | fails its test |
| 05 | a zero packet is no refusal | fails its test |
| 08 | the hint written 0 | fails its test |
| 08 | a length of 35 taken | fails its test |
| 08 | only 26 and 34 taken | fails its test |
| 08 | a format index of 256 taken | fails its test |
| 08 | an interval of 2^32 taken | fails its test |
| 08 | the interval high byte first | fails its test |
| 08 | byte 8 cleared | fails its test |
| 08 | the format index judged before the slice | fails its test |
| 10 | COMMIT's success answers 4 only by chance of 3 + 1 (the same number: must survive) | passes (changes nothing) |
| 10 | a refused step asked again | fails its test |
| 10 | done 3 refused | fails its test |
| 10 | done -1 refused | fails its test |
| 10 | a step skipped | fails its test |
| 10 | ok judged before the step | fails its test |
| 10 | any ok but 0 is a success | fails its test |
| 11 | the clock taken for 4 bytes | fails its test |
| 11 | a header that is the whole payload refused | fails its test |
| 11 | ERR read from the end-of-header bit | fails its test |
| 11 | m judged before the flags | fails its test |
| 11 | a header length of 1 taken | fails its test |
| 11 | a header past n but inside the slice taken | fails its test |
| 11 | the offset is what the flags need, not byte 0 | fails its test |

66 of 67 fail the test of their step.

Mechanical changes (each number one up and one down; `<`, `<=`, `>`, `>=`, `==`, `!=` exchanged; `&&`/`||`;
`+`/`-`; `*`, `/`, `&`, `>>`; a statement left out), each run against the test of the step its function
belongs to:

| step | fail its own test | of | pass |
|---|---|---|---|
| 01 | 59 | 59 | 0 |
| 02 | 181 | 207 | 26 |
| 03 | 220 | 240 | 20 |
| 04 | 81 | 84 | 3 |
| 05 | 35 | 35 | 0 |
| 08 | 81 | 82 | 1 |
| 10 | 44 | 45 | 1 |
| 11 | 79 | 81 | 2 |

833 made, all compiled, 780 fail. (A mutant of `packet_split` is counted for step 01. Step 03's row is from a
second run, after two assertions were added for a frame of 9 and 20 bytes with no width or height; the other
rows are from the first run, `work/mutate.first.out`.)

Every mutant that passes its test is one of these, and none is a rule a request states:

| step | mutants | why the test passes |
|---|---|---|
| 02 | 11 | the first value of a variable written before it is read, or the size and first value of a scratch slice |
| 02 | 6 | `nx < 0`, `cnt < 0`, `pending >= 0` moved by one: `desc_at` and `config_head` never answer 0, and a pending alternate is never 0 |
| 02 | 2 | `dry < 0` moved by one: differs only with no alternate at all (02-D, open) |
| 02 | 6 | the choice between -9 and -12 at a cut (02-A, open) |
| 02 | 1 | an interface of 8 bytes read (02-C, open) |
| 03 | 1 | the first value of `fpos` (any number under 0) |
| 03 | 8 | a format of 3 or 4 bytes, and the number answered for it (03-E, open) |
| 03 | 6 | a frame of 8 bytes, and the number answered for a frame under 9 (03-E, open) |
| 03 | 3 | `l < 26` moved by one: a frame of 25 to 27 bytes is refused -4 by the next check as well |
| 03 | 2 | the room for a frame, seven numbers or eight (03-A, open) |
| 04 | 3 | the reference's own guard against a product too large for an int (04-A, open) |
| 08 | 1 | `% 256` to `% 257` on the interval's top byte, which is under 256 already |
| 10 | 1 | `for_step == 3` to `== 4` (10-A and 10-B) |
| 11 | 2 | `n < 1` moved to `n < 2`: with one byte, byte 0 is under 2 or over `n`, -2 either way |

53 in all. (Once, in a run made while other compiles were going, one named change was reported "did not
compile"; it compiled and failed its test in the run before and the run after. `work/named.out` is the last.)

`mutate.py --readings`: eight implementations that take the other reading of an open case (0x2000 refused; the
alternates before a broken descriptor answered; -9 at a cut; -12 at a cut; an interface of 4 to 8 bytes read;
eight numbers a frame; an index under 0 not refused; step 4's success the stop). All eight pass their step's
test, as they must.

## Not done

- No document was opened (USB 2.0, UVC): the tests hold what the requests say, and the requests label their
  layout and limits "from memory". If M0 changes an offset or a limit, the oracle and the tests change with it.
- Step 03's frame record is tested only as far as 03-A allows.
- Nothing was run on a camera or a board.
- A hazard met, not a finding about the requests: the pinned compiler builds a test's program beside the test
  file (`<test>.cancho-test.<number>`) and left 13 of them in `set/proofs` while eight runs overlapped.
  They were removed, and `mutate.py` now removes any it leaves. A pipeline that runs proofs in parallel from
  `set/proofs` should expect them.
