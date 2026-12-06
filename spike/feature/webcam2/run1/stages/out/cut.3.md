# Cut: the camera's host side, in build order (round 3)

Cut from `out/design.1.md` as it stands after the answer to vet round 2 (`asks/vet.2-to-design.answer.md`). The design is not
changed by this stage. Host items H1 to H10; H1 is no new function (`probe_read` and `next_step` are built), so no step.
Machine items and decisions are left out (below). Modules: `uvc_ctl` (H2 to H4), `uvc_pay` (H5, H6), `uvc_check` (H7 to H10).
Each step's file is `src/<module>.cho`; existing functions unchanged.

Changed from round 2: step 04 (H6 rules 2 to 4: the error kind is not a drop), step 05 (`take` takes `m`, the error rule),
step 08 (`judge`: only `whole` answering 1 goes on; word 0 must be 3; the refusals -3, -4, -5 and the -40 shift). Steps 01,
02, 03, 06, 07 rest on nothing the answer changed and are kept as they were.

## Steps

### 01. The control answer's meaning, and the control-in buffer rule: H3, H4
* Adds `answer_meaning(answer, want)` (H3: 0 done, 1 short, 2 stalled, 3 no answer in time, 4 gone or failed, anything
  else 4) and `buffer_rule(n, count)` (H4: `n` outside 26 to 34 gives -1 before the call; count = n gives 0, under n gives 1,
  over n gives 2).
* Takes: ints. Answers: ints. Uses: nothing from earlier steps. Module `uvc_ctl`.
* Risk: **low.** Two small pure functions, each a short ordered table with one refusal.

### 02. The eight setup bytes of each request: H2
* Adds `setup(kind, interface, alt, length, out)`, kind codes 0 probe-set, 1 probe-get, 2 commit-set, 3 alternate-set,
  4 stop. Answers 0 and writes the 8 bytes only on success. Refusals in order: kind not 0 to 4 gives -1; interface over 255
  gives -2; length not 26 to 34 for a probe or commit kind gives -3; alternate over 255 gives -4.
* Takes: ints and a slice `out`. Answers: int. Uses: nothing. Module `uvc_ctl`.
* Risk: **medium.** One function, four ordered refusals, four byte tables. Mitigation: one function (the design gives one
  signature); byte values are short literals given as examples in the request.

### 03. An interval's status as a kind: H5
* Adds `interval_kind(n, status)`: status 1 gives 1; status 2 gives 2; status 0 with n = 0 gives 3; status 0 with n > 0
  gives 0; status outside 0 to 2 gives -1; n < 0 gives -2 (refusals first).
* Takes: ints. Answers: int. Uses: nothing. Module `uvc_pay`.
* Risk: **low.** One function, five rows, two refusals.

### 04. Counting an interval that was not a payload: H6 rules 2 to 4 (changed)
* Adds a private helper and `drop_interval(s, at, kind)`, the state writes of H6 rules 2 to 4. Kind 1 (missed): with state
  1 or 2, drop the held picture (word 3 + 1; word 4 = 7 if building, 6 if damaged; word 0 = 0); with state 0 or 3, nothing;
  answer -20. Kind 2 (error): word 3 and word 4 are NOT changed; word 0 is set to 2 only if it was building (1); a damaged
  picture stays damaged; state 0 or 3 is left alone; answer -21. Kind 3 (empty): nothing changes; answer -22. Answers -1
  for a block not inside `s`.
* Takes: the slice `s`, the place `at`, the kind. Answers: int. Uses: step 03's kind values (handed in, not called). Module
  `uvc_pay`.
* Split note: H6 is one public function of seven rules. Cut into this step (rules 2 to 4 and the helper) and step 05
  (rules 1 and 5 and the public `take`). No public signature changes.
* Risk: **medium.** Three kinds, word-by-word writes, the drop rule (word 4 = 6 or 7). Mitigation: rules given word by word
  as examples, including the error case that changes no counter.

### 05. One payload, one interval, the glue: H6 (`take`) (changed)
* Adds `take(s, at, pic, expected, src, n, status, m)`, in order, first met, nothing written on a refusal: (1)
  `interval_kind(n, status)` is -1 or -2 gives that refusal; (2) to (4) kinds 1, 2, 3 go to `drop_interval` (step 04); (5)
  kind 0 (a payload): `header(src, n, m)` (built), where `m` is the caller-owned scratch of three words (m[0] FID, m[1] EOF,
  m[2] ERR, written by `header`); a negative answer is returned as `-30 + that`; otherwise `decide(...)` (built) is called
  with fid = m[0], eof = m[1], err = m[2], and the data's place and length as H6 says; its answer is returned unchanged.
* Takes: the slices and ints of the signature. Answers: int. Uses: 03 (`interval_kind`), 04 (`drop_interval`); built
  `header`, `decide`. Module `uvc_pay`.
* Why alone: it joins two earlier steps and two built functions, with the refusal order as the rule. One signature; not
  split further.
* Risk: **high.** Joins four functions, seven ordered outcomes, a renamed refusal (`-30 + x`). What lowers it: the refusal
  order is stated item by item in the design; `drop_interval` and `interval_kind` are built and tested before it; the
  header-refusal naming is spelled out as an example (-31 for `header`'s -1). Still the step most likely to need a second
  reply.

### 06. The picture's markers: H7
* Adds `markers(pic, n)`: n < 4 gives -1; byte 0 = FF and byte 1 = D8, else -2; byte n-2 = FF and byte n-1 = D9, else -3;
  else 0.
* Takes: a slice and an int. Answers: int. Uses: nothing. Module `uvc_check`.
* Risk: **low.** One function, three refusals, byte comparisons.

### 07. The picture's size rule and checksum: H8, H9
* Adds `size_ok(n, expected)` (expected 0 gives 0; expected under 0 gives -2; n = expected gives 0; else -1), and
  `crc32(pic, n)`: CRC-32 IEEE reflected, polynomial 0xEDB88320, initial 0xFFFFFFFF, final XOR 0xFFFFFFFF, bitwise, no table;
  n under 0 or over len(pic) gives -1; otherwise the 32-bit value 0 to 4294967295. Check value: CRC-32 of ASCII `123456789`
  is 0xCBF43926.
* Takes: a slice and ints. Answers: ints. Uses: nothing. Module `uvc_check`.
* Risk: **medium** for `crc32` (bitwise 32-bit masking; constants must be exact; the check value is a test every build can
  run). `size_ok` is low. The CRC rule is from memory; D2 is the owner's to confirm. The `size_ok` step may be split off if
  the builder returns `crc32` wrong twice: then `crc32` alone is step 07 and `size_ok` joins step 06 (no rule changes).

### 08. The picture judged after it is delivered: H10 (changed)
* Adds `judge(s, at, pic, expected, crc_out, at_out)`, in this order, first met, nothing written on a refusal except as
  stated:
  (1) `expected` under 0 gives -2, before `whole` is called;
  (2) `whole(s, at, expected)` (built; it takes no `pic` and reads words 0 and 2 only) answers. Its answers: -1 (block not
  inside `s`), -2, 6 (damaged), 5 (size wrong), 1 (whole). Return -1, -2, 5 and 6 unchanged. Only `whole` answering 1 goes
  on. (`whole` never answers 0.)
  (3) Refusals this function adds: word 0 is not 3 (delivered) gives -5, the state not changed; word 2 under 0 or over
  len(pic) gives -3; `at_out` outside `crc_out` gives -4. These are checked in that order after step (2).
  (4) `expected` 0 (MJPEG, not judged by size): `markers(pic, n)` (step 06); its -1 to -3 give -40 plus that (-41 to -43);
  otherwise go on. `expected` over 0 goes on with no second `size_ok` call (`whole` has judged the size).
  (5) Markers pass: `crc_out` at `at_out` receives `crc32(pic, n)` (step 07) and the answer is 0.
  An `out` slot that does not exist is refused by the caller's bounds check on `s` before `judge`; `judge` answers -1 for a
  block not inside `s`.
* Takes: the slices and ints of the signature. Answers: int. Uses: 06 (`markers`), 07 (`crc32`); built `whole`. `size_ok`
  (07) is not called by `judge`. Module `uvc_check`.
* Risk: **medium.** Joins built and new functions; the refusal order and the -40 shift are the rule. Mitigation: each joined
  function is built and tested first; examples are a delivered picture's markers and CRC from another tool's output, and
  each refusal by hand, including word 0 at 0, 1 and 2 (each -5) and a 5 and a 6 returned as themselves.

## Design items covered
H1 (no step: built). H2 to H4 (steps 01, 02). H5 (step 03). H6 (steps 04, 05). H7 (step 06). H8 and H9 (step 07). H10
(step 08). Every host item is in a step.

## Left out (machine items and decisions, with why)
* **M0** (check the header minimum, PTS and SCR sizes, header bits, probe block 26 bytes against the USB-IF document): a
  reading by a person, nothing run. Not a builder step.
* **M1** (control-in transfer and probe read on QEMU or the board): needs seam 2 from the layer and a camera. Machine work,
  not a request.
* **M2** (isochronous transfers): waits for issue 195's design. Out of this design.
* **M3** (picture off the board, compared with the kernel's count and the owner's CRC): needs the bench camera and the board.
* **D1** (which interval status the controller's missed and error bits map to): a decision for the layer's design; the host
  items take the status word as given.
* **D2** (CRC-32 or another checksum): a decision; default CRC-32 as step 07.
* **D3** (ask the layer now for seam 2): a decision; the host items do not wait for it.
* The seam 2 request itself (control-in transfer) is the layer's, not a host step.

## Open for Design
None blocking. The round-2 questions are answered in the design (H6 rules 2 to 5, H10 rules 2 and 3); this cut follows those
answers. Note: the -5 in `judge` is its own refusal for word 0 not delivered; `decide`'s -5 (a bad flag) is not reused for
the same meaning.
