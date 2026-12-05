# The camera's host work, cut into steps (cut 3, from design.1)

Made from `out/design.1.md`, the same cut as `out/cut.2.md`, re-checked against the design's section 4 and against
the pattern `in/patterns/cut.md`. The design is not changed. Nothing is built or measured; sizes in bytes are not known.

**The set file `set/cut.tsv` still cannot be written.** The run's write tool answers "no such file" for `set/cut.tsv`
(errno 2): the run directory has no `set/` directory and the tool creates none. This blocks the same file as cut 1 and
cut 2; it is raised again in `asks/cut.3-to-design.md`. The content, one line per step, three parts apart by one tab
character, is below exactly, for whoever creates `set/` to save it as `set/cut.tsv`:

```
01	-	uvc_frame
02	01	uvc_frame
03	-	uvc_bus
04	-	uvc_bus
05	-	uvc_probe
06	-	uvc_desc
07	-	uvc_desc
08	07	uvc_fmt
09	04	uvc_choose
```

Step 02 calls step 01's function. Step 08 takes step 07's answer as data and calls no function of it. Step 07 calls no
function of step 06 (both sit in `uvc_desc`; 06 is built first only for the module's order). Step 09 calls step 04's
function (the budget test, H5).

## 1. The steps

### 01. The payload header (H1), `uvc_frame` — `src/uvc_frame.cho`
* Adds one function: given a payload's bytes and its count, answers the header length and the flags (two numbers in an
  out slice of two), with the refusals -1 to -4 in the design's order. The data offset is the header length.
* Needs: nothing.
* **Risk: low.** One function, four refusals, byte reads only.

### 02. The picture state machine (H2), `uvc_frame` — `src/uvc_frame.cho`
* Adds one function: one piece at a time, given the state (16 words; in picture, FID, fill count, last PTS, dropped
  pictures, dropped pieces), the piece's header (01's answer) and its data count; rules a to f in the design's order;
  answers the state after and its kind of answer (whole picture with its count, dropped picture, dropped piece, late
  piece, damaged piece, fill, too big).
* Needs: 01.
* **Risk: high.** One function with six ordered rules, a join, and the state it answers. What lowers it: 01 is built,
  so the header rules are a call; the request gives the rule order as a table and worked piece sequences (flip, EOF,
  damaged, late, cut picture). It is not split: rules a to f are one function's answer, and a split would rewrite a
  built function or add one the design does not have.

### 03. Payload arithmetic (H3) and the isochronous interval (H4), `uvc_bus` — `src/uvc_bus.cho`
* Adds two functions, each alone. H3: given bytes a microframe, pictures a second and picture size, answers bytes a
  second (refused on overflow past 2^40) and bytes a microframe (ceiling over 8,000); refusals on zero or negative rate
  and size, a rate over 8,000, a size over the camera's largest. H4: given speed 1..4 and bInterval, answers the
  controller's interval (bInterval minus 1 for speeds 3 and 4; for speeds 1 and 2 the power of two of 8 times the
  interval, held to 3..10); refusals -1 (speed) and -2 (interval).
* Needs: nothing.
* **Risk: low.** Two small arithmetic functions with two or three refusals each. H4's speeds 1 and 2 must agree with
  `interval_of` (`src/xhci_ctx.cho:126`); the request carries its test vector.

### 04. The bus budget test (H5), `uvc_bus` — `src/uvc_bus.cho`
* Adds one function: given the budget and the cost of each choice, answers whether one fits and whether two fit;
  refusals -1 (negative budget), -2 (a cost of 0 or below); "both" refused when either is.
* Needs: nothing. Kept separate from 03 so that 03's arithmetic is not read as a test of the budget.
* **Risk: low.** Two comparisons and a refusal path.

### 05. The probe block (H7), `uvc_probe` — `src/uvc_probe.cho`
* Adds two functions: (a) given a choice (format index, frame index, interval, payload size), writes the 26-byte block
  into a slice (bmHint 0, format, frame, interval little-endian, rest zero), refused for a format or frame index of 0;
  (b) reads a camera's answer block (26 bytes; a shorter one refused -2), compares format index, frame index and interval
  with the request (-3, -4, -5), refuses a max payload transfer size under the payload the choice needs (-6), answers the
  agreed choice or the refusal.
* Needs: nothing.
* **Risk: medium.** Two functions, byte layout by offset (the table's; the offsets are marked session's memory in the
  design). Test vectors are the tables file's layout, not the function's own output.

### 06. The isochronous endpoint search (H9), `uvc_desc` — `src/uvc_desc.cho`
* Adds one function: given the configuration's bytes, the count, an interface number and an alternate setting, answers
  the offset of the endpoint descriptor of kind 1 in that interface and setting, or -1; the walk as `usb_cfg.find`; a
  descriptor whose length is under 2 or runs past the count ends the walk. Uses the existing `usb_desc.desc_at`.
* Needs: nothing.
* **Risk: low.** One walk, rule copied from `usb_cfg.find`. Kept separate from it on purpose.

### 07. The configuration's video parts (H8), `uvc_desc` — `src/uvc_desc.cho`
* Adds one function: given the configuration's bytes, count and room, answers the video control interface number, the
  streaming interface number, and the list of alternate settings (alternate setting, endpoint address, attributes,
  packet size, interval); refusals -7 to -10, and `usb_desc.config_head`'s own refusal passed on. Uses the existing
  `usb_desc.desc_at` and `usb_desc.config_head`; it does not re-implement the walk.
* Needs: nothing as a function. Built after 06 only because both sit in `uvc_desc`; its code calls no function of 06.
* **Risk: medium.** One walk with five refusals and a per-setting drop rule (an endpoint whose attributes low bits are
  not 1, 2 or 3 drops that setting only). Alone in its step because it is the largest walk of the design; the request
  gives the interface and alternate bytes' offsets (2 and 3) and a worked configuration.

### 08. The formats and picture sizes (H8a), `uvc_fmt` — `src/uvc_fmt.cho`
* Adds one function: given the streaming part's bytes (as 07 read them) and the room, answers per format its index and
  type, and per frame its index, width, height, default interval, allowed intervals in descriptor order and the largest
  frame size; refusals -1 to -5 in the design's order; a continuous-range frame refused (-4); a format of another type
  skipped and not counted.
* Needs: nothing as a function; it takes 07's answer as data, so its order of build is after 07.
* **Risk: medium.** One function with a two-level walk, five refusals and byte offsets from memory (marked in the design
  as to be settled by the UVC 1.0 document). Its test checks against `in/camera.descriptors.hex`.

### 09. The camera's choice (H6), `uvc_choose` — `src/uvc_choose.cho`
* Adds one function: given two cameras' candidate lists, the budget and the order flag, answers the two candidate indices
  or one refusal with its camera index; rules (a) to (d) in the design's order; the order flag refused (-4) before rule
  (a).
* Needs: 04 (the budget test, which it calls for each fit).
* **Risk: high.** The only function that joins two cameras; four ordered rules with a loop over candidates and two
  refusal indices. What lowers it: 04 is built, so every fit is a call; the request gives the candidate record layout
  and the choice on a worked two-camera example with a short bus. Not split: the rules are one choice, and rule (d)
  keeps camera 0's choice; a split would leave a half-built function.

## 2. The risks, together

| risk | steps |
|---|---|
| low | 01, 03, 04, 06 |
| medium | 05, 07, 08 |
| high | 02, 09 |

None measured.

## 3. Left out (not cut into steps)

Machine items, each a board or QEMU run, not host work:
* **M1** the board's first reading of the configuration (the bytes it reads; compared with `in/camera.descriptors.hex`).
* **M2** the configuration read whole past 1,024 bytes, in the layer's buffers (`usb_dev.cho`, `usb_kbd.cho`).
* **M3** the isochronous endpoint open and its interval, in the layer (S-b).
* **M4** the isochronous transfers, the ring of TRBs and the events read per frame (S-d); shows whether the cameras send
  what their descriptors say.
* **M5** the class requests (S-c): the probe and commit, the camera's answer read on the board.

Decisions, the owner's, each with a default the host work already takes as an argument:
* **D1** which camera is camera 0 (default: the lower port number).
* **D2** the choice order under a short bus (default: MJPEG first when it fits).
* **D3** dropped pictures: a skipped one, counted (default; P6 answers the count and the kind).
* **D4** the room for a configuration (default 2,048; the functions take the room as an argument).

Also left out: the seam's refusals to the layer, the decoding of MJPEG or YUY2 into pixels, any use of the pictures,
and the board; the design excludes them.

## 4. For Specify

* Steps 07 and 09 are the two requests to write with the most care; 09's rule order and 02's are the two that need
  worked examples in the request.
* The interval rule in 03 (H4) must agree with `interval_of` for interrupt endpoints; the test vector is the one the
  design asks for.
* The probe offsets (05) and the frame offsets (08) are marked as memory in the design; their tests are checked against
  `in/uvc-tables.md` and `in/camera.descriptors.hex`, not against the functions' output.
