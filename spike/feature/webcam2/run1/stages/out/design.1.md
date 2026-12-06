# The camera's stream, host side: the control requests, the payloads into a picture, the picture checked

*(design, round 1, 2026-12-05. Nothing here is built or run. Facts from the checkout carry file:line; facts from
`in/uvc-tables.md` carry its marks; anything else is "from memory" with the step that settles it.)*

## 1. The brief, as I understand it

**In.** Three pure pieces, in modules named for the class (`uvc_*`), effect row `[]`, no import of the kernel:

- **A.** The control requests the camera needs before and while it streams: probe set and get, commit, choosing
  the streaming interface's alternate, and alternate 0 to stop. For each: the 8 setup bytes (request type, request,
  value, index, length) from the caller's facts, and the meaning of the layer's answer (short, stalled).
- **B.** A transfer's results, payload by payload, into the picture. The machine part hands up, per serviced interval
  of the isochronous endpoint, the bytes, their count, and whether the controller reported the interval in error or
  missed. Each interval with bytes is one payload. Read its header, refuse what `header` refuses, give the rest to
  `decide`. Say what is answered and counted for an interval that is empty, missed, in error, or whose header does
  not read.
- **C.** A delivered MJPEG picture checked: starts `FF D8`, ends `FF D9` (session's memory, `in/uvc-tables.md` does not
  list them; not checked against a document). Its size, and a checksum of its bytes that the board and the owner's
  machine can both compute, named and fully specified, no table over 80 bytes.

**Out.** The isochronous transfers themselves (controller transfer entries, the endpoint's context, the frame a
transfer goes in, reading a completion). They wait for their own design (cancho-os issue 195). B starts where a
completion has been read into bytes, a length and a status. Nothing of `xhci*.cho`, `usb*.cho`, `kernel.cho` changes.
No pixel decoding. No second camera. No board.

**Done, this round.** This document: every item host, machine or decision; host items stated precisely enough to
build and test without a camera.

## 2. What exists and what is missing

**Built and not to be changed** (the requests in `in/built/`, the code in the checkout):

- `src/uvc_desc.cho`: `video_alternates` (`:129`), `formats` (`:195`), `packet_split` (`:14`). Descriptors read.
- `src/uvc_budget.cho`: `rate` (`:13`), `microframe_bytes` (`:59`), `one_camera` (`:75`): the alternate choice.
- `src/uvc_probe.cho`: `probe_write` (`:11`, 26 or 34 bytes, bmHint written as 1), `next_step` (`:38`, the order of
  the negotiation: steps 0 to 3, answer 4 when done), `probe_read` (`:64`, judges the answer; takes format, frame,
  interval, max frame size, max payload size).
- `src/uvc_frame.cho`: `header` (`:11`, step 11), `append` (`:48`, step 12), `whole` (`:76`, step 13), `decide`
  (`:96`, step 14). Five-word state block (`in/built/12.md`): word 0 state (0 none, 1 building, 2 damaged,
  3 delivered), word 1 FID, word 2 bytes so far, word 3 drops, word 4 last drop reason (5 size, 6 damaged, 7 not ended).

**Missing, and what the code shows:**

- **No control request with data coming in.** `src/usb_dev.cho:320` `request` takes an 8-byte setup and
  `data` only as bytes going out. Its helper `request_in` (`src/usb_dev.cho:249`) refuses `n > 8`, and refuses
  any request with the IN bit (`kind & 128`) when `n > 0` (`:250`, answer -3). The probe **read** (GET_CUR, 26
  bytes back) therefore cannot be made through the layer as built. This is the one gap in part A's reach. The
  layer's people must add a data-in control transfer (see section 3, seam 1).
- **No isochronous transfer.** `docs/usb.md` lists none ("isochronous anything (a camera)" is named as not done,
  `docs/usb.md:783`, and in the not-in-it list `:604`). `src/xhci.cho` and `src/usb_dev.cho` have no isochronous
  path (a search for the word finds nothing in them). Out of this design (issue 195).
- **Interval arithmetic exists for interrupt/bulk:** `src/usb_desc.cho:81` `interval(speed, bint)`. It is not
  isochronous and is not this stage's to change.
- **No picture checks.** Nothing in the checkout checks a picture's markers or checksum. Part C is new.
- **The control request's setup.** `request_in` writes the setup's data stage into the controller's memory and
  answers 0 or the failure from `usb.control`, which returns `failed(st)` (`src/usb_dev.cho:267`). The answer
  kinds the layer gives are those in `docs/usb.md` (the table of "Endpoints, as built", `:797-799`): -1 nothing kept,
  -2 no such device or endpoint, -3 no room, -10 no answer in time, -14 error on the wire, -16 stall.

**From the tables, not checked against the USB-IF document** (`in/uvc-tables.md:6-7`):
- request codes SET_CUR `0x01`, GET_CUR `0x81`, GET_MIN `0x82`, GET_MAX `0x83` (`:52`);
- selectors PROBE `0x01`, COMMIT `0x02` (`:54`);
- request type `0x21` set, `0xA1` get, value = selector in the high byte, index = interface number, length = 26
  (`:56-58`, marked session's memory).
- the probe block layout (`:31-48`); 26 bytes for UVC 1.00 (marked session's memory, `:29`).
- header bit values (`:15-22`); PTS 4 bytes and SCR 6 bytes (`:24`, session's memory).

**Note on a stale word in the requests.** `in/built/11.md:5` and `in/built/09.md` leave the header minimum 2 and the
PTS/SCR sizes "from memory"; `in/uvc-tables.md:11` and `:24` say the same. Those are the checks to make at M0 (below),
not new facts.

## 3. The parts

Three pure modules, each one job, each effect row `[]`. Plus the machine part that carries bytes.

### 3.1 `src/uvc_ctl.cho` (host): the control requests as words

- **State:** none kept. Pure: a caller's facts in, eight setup bytes and a meaning out. (Written to slices the caller
  owns, as `probe_write` does.)
- **Effect row:** `[]`.
- **Seam below (the layer).** The layer must provide, and the caller will ask:
  1. **control out** (exists, `src/usb_dev.cho:320` `request`): 8 setup bytes, n bytes out up to 8. Answers as the
    table at `docs/usb.md:797-799`.
  2. **control in** (**does not exist; asked of the layer**): setup bytes (the 8 of part A's rule), and a slice of
    room for up to 1,024 bytes (the probe block is 26 to 34), copying back what the device sends; answers the count
    of bytes copied, or the same refusals as (1). This is the same shape as S1 (`docs/keyboard.md` section 4's seam
    table), and is requested of the people of #94/#95 for the same reason as S1 was. If they refuse it, the probe
    read has no route; the ones that do not need a read (commit, alternate, stop) still work.
- **The seam above:** the caller (the machine part, or the owner's `usb_cam` later) gives: the interface number, the
  selector, the block's length, and the value to set.

### 3.2 `src/uvc_pay.cho` (host): one interval's bytes, judged, then decided

- **State:** none beyond the words it is handed (the state block of step 12, `src/uvc_frame.cho`).
- **Effect row:** `[]`.
- **What it is:** a function that takes one serviced interval, as the seam below hands it up, and answers what
  `decide` would, or what is counted for an interval that is empty, missed, in error or with an unreadable header.
  The rules are in section 4.
- **Seam below (the machine part hands up, per serviced interval):** the interval's bytes (a slice `src` the
  machine copied out of the ring's memory; the caller owns it), its count `n`, and a status: `ok`, `missed` (the
  controller skipped it), `error` (the controller said the interval was in error). These are three values of one
  small word (0, 1, 2); the machine maps the controller's own bits to them, and that mapping is the only thing the
  machine does with the controller's words.

### 3.3 `src/uvc_check.cho` (host): a delivered MJPEG picture, checked

- **State:** none. Reads `pic` and its length; writes nothing except the two result words the caller gives.
- **Effect row:** `[]`.
- **What it is:** the markers (`FF D8` at 0, `FF D9` at the end), and the size and checksum of the bytes. Rules in
  section 4.
- **Seam below:** none. It reads the bytes `decide` left in `pic`, after word 0 of the state block says delivered (3).

### 3.4 The machine part: `src/uvc_stream.cho` (machine)

- **What it holds:** the state block (five words) and the picture's byte slice, both caller-owned, at places the
  kernel names (as `docs/keyboard.md` section 4 says for every stateful part; not designed here which run of `k`).
- **Effect row:** the layer's, as the layer's functions carry it (`mmio` of the controller's register bounds, the
  `cpu` timer rows). It may not gain a capability it does not need (CLAUDE.md:15).
- **What it does:** calls the layer for the control requests in 3.1 and the isochronous transfers (not designed
  here: issue 195), hands each completed interval to 3.2 as bytes, a count and a status, and calls 3.3 when a
  picture ends. It does no judging itself.
- **Seam above:** the kernel's shell command, if any, is not designed here.

## 4. The work

Each item is one line. The rules for each host item are the next lines of this section, precise enough that two
people write the same function.

- **host** H1, the probe block's answer to bytes: no new function. `probe_read` (`src/uvc_probe.cho:64`) and `next_step`
  (`:38`) are built and stand. Test: the examples of `in/built/09.md` as vectors (they are the requester's, not
  this module's output).

- **host** H2, the eight setup bytes of each request, as a function of the request kind (one function per request
  family, or one function taking a kind code 0 to 4: 0 probe-set, 1 probe-get, 2 commit-set, 3 alternate-set, 4 stop; there is no kind 5): kinds are probe-set (type `0x21`, request `0x01`,
  value = `0x0100`, index = interface, length 26 or the given length), probe-get (type `0xA1`, request `0x81`, same
  value and index), commit-set (type `0x21`, request `0x01`, value = `0x0200`, index, length), alternate-set (type `0x01`
  standard, request `0x0B` SET_INTERFACE, value = alternate number, index = interface number, length 0; from
  memory, USB 2.0 standard request, to settle by reading the USB 2.0 chapter 9 table), and stop (the same with
  alternate 0). Refusals, in order, first one met: kind not 0 to 4: `-1`; the interface number over 255: `-2`; the
  length not 26 to 34 for a probe or commit kind: `-3`; the alternate over 255: `-4`. Writes the 8 bytes only on
  success; answers 0. Test: the bytes of each kind from the table in `in/uvc-tables.md` (`:52-58`), and from
  `docs/usb.md`'s setup encoding; the 26-byte and 34-byte lengths as the table gives them.

- **host** H3, the meaning of a control answer: a pure function `answer_meaning(answer, want)` where `answer` is the
  layer's count (or its refusal, a negative number as `docs/usb.md:797-799` names: -1, -2, -3, -10, -14, -16) and
  `want` is the count the request asked for. Answers: a count equal to `want` → `0` (done); a count below `want` but 0
  or more → `1` (short: the caller judges it; for a probe read a short answer is a refusal to take); -16 → `2`
  (stalled: the endpoint is put right by the layer and the request may be sent again); -10 → `3` (no answer in time:
  may retry); -1, -2, -3, -14 → `4` (gone or failed: stop). Anything else → `4`. Test: each row above by a number.

- **host** H4, the control-in request's buffer rule (the caller's side of seam 2): a pure function that, given the
  block's length `n` (26 to 34) and the count the layer answered, says whether the answer is the whole block: count
  equal to `n` → `0`; count under `n` → `1` (short); count over `n` → `2` (more than was asked: refuse, a device
  misbehaves). Before the call: `n` outside 26 to 34 → `-1`. Test: the three answers and the refusal, by number.

- **host** H5, the payload's status word: a pure function `interval_kind(n, status)`, status 0 ok, 1 missed, 2 error;
  any other status → `-1`. Answers: status 1 (missed) → `1` (count as missed); status 2 (error) → `2` (count as
  error); status 0 with `n` 0 → `3` (empty: nothing to decide, no state change); status 0 with `n` over 0 → `0` (a
  payload: hand to H6). Refusals first: `n` under 0 → `-2`. Test: the rows by number.

- **host** H6, one payload into the picture, the glue: a pure function `take(s, at, pic, expected, src, n, status, m)`, where `m` is a caller-owned scratch of three words (`m[0]` FID, `m[1]` EOF, `m[2]` ERR, written by `header`; the caller owns it, as it owns `s`)
  whose rules are exactly these, in order, first one met, nothing written on a refusal:
  1. `H5(n, status)` is `-1` or `-2` → refuse with the same number.
  2. kind `1` (missed) → counted as a drop: with the state at `s[at]` building (1) or damaged (2), the held picture is
     dropped (word 3 + 1, word 4 = 6 if damaged, 7 if building, word 0 = 0); with state 0 or 3, nothing. Answer `-20`.
  3. kind `2` (error) → word 3 is NOT changed (an error interval is not a drop; no counter moves for it, and `-21` is only the answer). Word 0 is set to 2 (damaged) if it was building (1); a picture already damaged stays damaged; state 0 or 3 is left alone. Answer `-21`. (The
     picture is then dropped only when its EOF comes, as `decide` does; the answer does not change this.)
  4. kind `3` (empty) → nothing changes. Answer `-22`.
  5. kind `0` (a payload): the header is read by `header(src, n, m)` (the function `src/uvc_frame.cho:11`); a negative
     answer is returned as the header's own refusal, `-30 + that` (so `-31` for `header`'s -1, through `-34` for -4).
     **Note: this changes the refusal's name, not its meaning, and the header refusal is not met "first" against
     `decide`'s; the caller must not expect `decide`'s numbers for a header that does not read.** Otherwise `decide`
     is called with `fid = m[0]`, `eof = m[1]`, `err = m[2]`, and `from = header's answer` and `n - header's answer` as
     the data's place and length. Its answer is returned unchanged (a count, or `decide`'s refusals).
  Test: the examples of `in/built/14.md` as they stand, and each refusal here by a payload built by hand from the
  rules in `in/uvc-tables.md`; the refusal of a missed interval on an empty state (nothing changes, `-20`).

- **host** H7, the picture's check, the markers: `markers(pic, n)`: `n` is the picture's byte count (from word 2 of the
  state block, after `whole` says delivered). `n < 4` → `-1`. Byte 0 is `FF` and byte 1 is `D8`, else `-2`. Byte `n-2`
  is `FF` and byte `n-1` is `D9`, else `-3`. Else `0`. Test: a JPEG file written by another tool (a real one from the
  owner's machine or a library of the test set, not from this function's output); and the three refusals by hand.

- **host** H8, the picture's size: `size_ok(n, expected)`: `expected` `0` (MJPEG: not judged) → `0`; else `n == expected`
  → `0`; else `-1`. Refusals: `expected` under 0 → `-2`. This is `whole`'s rule (`src/uvc_frame.cho:76`) restated
  for the check's own call; not new. Test: as `in/built/13.md`'s examples.

- **host** H9, the checksum: **CRC-32 (IEEE 802.3, reflected, polynomial `0xEDB88320`, initial `0xFFFFFFFF`, final
  XOR `0xFFFFFFFF`)** over the picture's `n` bytes, written with table-free bitwise steps (about 8 steps per byte; no
  table, so under the 80-byte limit). It is a well-known rule (from memory; to be settled by the standard check value:
  the CRC-32 of the ASCII bytes `123456789` is `0xCBF43926`, from memory). Inputs: `pic`, `n`. Answers the 32-bit
  value as an int in 0 to 4294967295; `n` under 0 or over `len(pic)` → `-1`. Test: the check value `0xCBF43926`
  for `123456789`; and `zlib.crc32` (Python, a second implementation) on the same picture bytes as the vector; never
  this function's own output.

- **host** H10, the state after a picture ends (delivered) and the check: a pure function `judge(s, at, pic, expected, crc_out)`.
  Order, first one met, nothing written on a refusal except as stated:
  1. `expected` under 0 → `-2` (from `whole`; checked before anything else, so H8 never sees it).
  2. `whole(s, at, expected)` (`src/uvc_frame.cho:76`, built signature: it takes no `pic`; it reads words 0 and 2 only) answers
     `whole`'s own numbers: `-1` block not inside `s`, `-2` `expected` under 0, `6` damaged, `5` size wrong, `1` whole.
     Return `-1`, `-2`, `5` and `6` unchanged. `whole` answering `1` (whole) is the only answer that goes on. (Corrected
     from round 1: `whole` never answers 0. Round 1 said "answering 1 → return 1" and "only 0 goes on"; both were wrong
     against `src/uvc_frame.cho:86-88`. Specify's `spec/08.md` also reads `1` as go on.)
  3. Refusals this function adds, checked after step 2 and before anything else is read, in this order: word 0 is not 3
     (delivered) → `-5` (the caller is to call `judge` only on a delivered picture; the state is not changed); word 2 under
     0 or over `len(pic)` → `-3`; `at_out` (the index for the answer, given by the caller) outside `crc_out` → `-4`. Those
     three are the refusals that `judge` adds. `-5` is `judge`'s own, not `decide`'s. Round 1 gave `whole` no check of `n` against `len(pic)`:
     `whole` does not read `pic`, so this check is made here, and an MJPEG `n` over `len(pic)` is refused with `-3`.
  4. `expected` 0 (MJPEG, not judged by size): `markers(pic, n)` (H7). Its `-1`..`-3` → `-40 + that` (`-41`..`-43`). Otherwise continue.
     (Word 0 is checked at step 2 as delivered (3), so `judge` on a state 0, 1 or 2 is refused with `-5` before any marker
     or CRC is computed. This replaces round 1's silence on word 0: `whole` alone accepts state 0 and 1, so `judge` must.
     Round 1 gave no refusal number for the other states; `-5` is now that number.)
     `expected` over 0: `size_ok(n, expected)` (H8) already passed inside `whole`; H8 is not called a second time.
  5. Markers and size pass: `crc_out` receives `crc(pic, n)` (H9) and `judge` answers `0`.
  An `out` slot that does not exist is refused by the caller's own bounds check on `s` before `judge` is called; `judge` answers `-1` for a block not inside `s`.
  Test: the markers and checksum of a delivered picture from another tool's output; each refusal by hand; a 5 and a 6 returned as themselves.

- **machine** M0, the header constants and the picture against a real stream: the header minimum (2), the PTS and SCR
  sizes (4 and 6), the header bits (`in/uvc-tables.md:15-22`) and the probe block's 26-byte cut are "from memory" in
  the built requests. Check each against the USB-IF Video Class document (or the kernel's header, `in/uvc-tables.md:4`,
  if the owner opens it). This is a reading, not a run; the line that shows it wrong is a header constant that the
  document gives other than as built. Needs: the document, read by a person; nothing run.

- **machine** M1, the control-in transfer and the probe read on the board or in QEMU: once seam 2 exists, one probe
  set then one probe get against a camera (QEMU's `usb-video` device if it exists in QEMU 8.2.2 (from memory; to be
  checked) or the bench camera on the board), and the answer's 26 bytes judged by `probe_read`. Shown by: the
  get answers 26 bytes, `probe_read` answers 0 for the format and frame the host asked. Needs QEMU (if the device
  exists there) or the board. Without seam 2 this cannot run.

- **machine** M2, isochronous: not this design. It waits for issue 195's design; M2 is named here so the seam
  of section 3.4 is recorded: the machine part hands each completed interval up (bytes, count, status) to H6 and
  calls H6 once per interval, in the order the controller serviced them.

- **machine** M3, the picture off the board: one delivered picture fetched from the board, and its bytes compared
  with the kernel's own count (word 2 of the state block) and its CRC (H9) on the owner's machine with `zlib.crc32`.
  Shown by: the two numbers agree; the JPEG markers hold (H7). Needs the bench camera and the board.

- **decision** D1, which interval status the machine maps the controller's "error" and "missed" bits to (3.2's three
  values). **Recommendation:** missed is any interval the controller reports as a missed service, and error is any
  reported as a transfer error, both in the same word the completion carries. **Default:** as recommended, until the
  layer's design (issue 195) says which bits the completion gives. The host items do not wait: they take the status
  word as given.

- **decision** D2, whether the checksum is CRC-32 (H9) or another. **Recommendation:** CRC-32 as above: both sides
  compute it from a standard, and it needs no table. **Default:** CRC-32. The owner may name another; H9 is then the
  only function to change.

- **decision** D3, whether seam 2 (the control-in transfer) is asked of the layer now or after the isochronous design.
  **Recommendation:** ask now, because the probe read cannot be proved without it, and the layer's people are already
  building the transfers it needs (issue 195 and the bulk/interrupt work). **Default:** ask now; the host items
  H1 to H10 do not wait for it.

## 5. What this design does not do, and what would show it wrong

- It does not design the isochronous transfers. It says what the machine hands up (per interval: bytes, count, one
  of three statuses). If the layer's people find that their completion gives the bytes in another shape, section 3.2
  changes, not the host rules in section 4 (they are on bytes already copied).
- It does not decode a picture into pixels, and does not check the JPEG beyond its two markers and size (a corrupt
  middle is not seen). A picture that has both markers and the right size but is not a decodable JPEG passes H7 and
  H8. That is the design's stated limit, not a defect.
- It does not cover two cameras, a second format (uncompressed frames are not judged by a marker), or the still-image
  path (STI bit, `in/uvc-tables.md:20`, is read by nothing here).
- **What would show it wrong:** (a) M0 finds the header's minimum, the PTS or SCR size, or a bit value different from
  the document's, then H6's refusal rule and `header` (built) are wrong and must be changed by their owner, not
  here; (b) M1 finds the probe get answers a different length than 26 for a 1.00 camera, then section 4's H2 length
  rule is wrong; (c) M3 finds the owner's CRC differs from H9 on the same bytes, then H9 or its vector is wrong (the
  vector comes from `zlib`, not from H9); (d) the layer's people refuse seam 2, then M1 cannot run and the probe read
  stays unproven; the other control requests (commit, alternate, stop) need only seam 1 (`request`, built), and their
  host items H2 to H4 still hold.
- **Not measured:** nothing in this document was measured. Every number of the video class here is from
  `in/uvc-tables.md` (the kernel's header, read by the session, not the USB-IF document) or marked from memory.
