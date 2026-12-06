# Cut: the camera's host side, in build order (round 2)

Cut from `out/design.1.md` as changed in place by the answer to vet round 1 (`asks/vet.1-to-design.answer.md`).
The design is not changed by this stage. Host items H1 to H10; H1 is no new function (`probe_read` and
`next_step` are built), so no step. Machine items and decisions are left out (below).

Modules: `uvc_ctl` (H2 to H4), `uvc_pay` (H5, H6), `uvc_check` (H7 to H10). Each step is one request; the step's
file is `src/<module>.cho`, existing functions unchanged.

## Steps

### 01. The control answer's meaning, and the control-in buffer rule: H3, H4
* Adds `answer_meaning(answer, want)` (H3: 0 done, 1 short, 2 stalled, 3 no answer in time, 4 gone or failed)
  and `buffer_rule(n, count)` (H4: `n` outside 26 to 34 gives -1 before the call; count = n gives 0, under 1,
  over 2).
* Takes: ints. Answers: ints. Uses: nothing from earlier steps. Module `uvc_ctl`.
* Risk: **low.** Two small pure functions, each a short ordered table with one refusal.

### 02. The eight setup bytes of each request: H2 (changed by the answer)
* Adds `setup(kind, interface, alt, length, out)`, kind codes 0 probe-set, 1 probe-get, 2 commit-set,
  3 alternate-set, 4 stop. Answers 0 and writes the 8 bytes only on success. Refusals in order: kind not 0 to 4
  gives -1; interface over 255 gives -2; length not 26 to 34 for a probe or commit kind gives -3; alternate over
  255 gives -4. (Changed: the kind range is now 0 to 4, per the answer; there is no kind 5.)
* Uses: nothing. Module `uvc_ctl`.
* Risk: **medium.** One function, four ordered refusals, four byte tables. Mitigation: one function (the design
  gives one signature); byte values are short literals given as examples.

### 03. An interval's status as a kind: H5
* Adds `interval_kind(n, status)`: status 1 gives 1; 2 gives 2; 0 with n = 0 gives 3; 0 with n > 0 gives 0;
  status outside 0 to 2 gives -1; n < 0 gives -2 (refusals first).
* Uses: nothing. Module `uvc_pay`.
* Risk: **low.** One function, five rows, two refusals.

### 04. Counting an interval that was not a payload: H6 rules 2 to 4 (changed by the answer)
* Adds `drop_interval(s, at, kind)`, the state writes of H6 rules 2 to 4. Kind 1 (missed): with state 1 or 2,
  drop the held picture (word 3 + 1, word 4 = 7 if building, 6 if damaged, word 0 = 0); with state 0 or 3,
  nothing; answer -20. Kind 2 (error): word 3 and word 4 are NOT changed; word 0 is set to 2 only if it was
  building (1); a damaged picture stays damaged; state 0 or 3 is left alone; answer -21. Kind 3 (empty): nothing
  changes; answer -22. Answers -1 for a block not inside `s`. (Changed: the error kind is no longer a drop.)
* Uses: step 03 (the kinds handed are H5's values). Module `uvc_pay`.
* Split note: H6 is one public function of seven rules. Cut into this step (rules 2 to 4, the state writes, a
  private helper, which the cut adds and the design does not name) and step 05 (rules 1 and 5 and the public
  `take`). No public signature changes.
* Risk: **medium.** Three kinds, word-by-word writes, and the drop rule (word 4 = 6 or 7). Mitigation: rules
  given word by word as examples.

### 05. One payload, one interval, the glue: H6 (`take`) (changed by the answer)
* Adds `take(s, at, pic, expected, src, n, status, m)`, in order, first met, nothing written on a refusal:
  (1) `interval_kind(n, status)` is -1 or -2 gives that refusal; (2) to (4) kinds 1, 2, 3 go to `drop_interval`
  (step 04); (5) kind 0 (a payload): `header(src, n, m)` (built), where `m` is the caller-owned scratch of three
  words (m[0] FID, m[1] EOF, m[2] ERR, written by `header`); a negative answer is returned as `-30 + that`;
  otherwise `decide(...)` is called with fid = m[0], eof = m[1], err = m[2], and the data's place and length as
  H6 says; its answer is returned unchanged. (Changed: `m` is a parameter; the error interval is not a drop.)
* Uses: 03 (`interval_kind`), 04 (`drop_interval`); built `header`, `decide`. Module `uvc_pay`.
* Why alone: it joins two earlier steps and two built functions, with the refusal order as the rule. One
  signature; not split further.
* Risk: **high.** Joins four functions, seven ordered outcomes, a renamed refusal (`-30 + x`). What lowers it:
  the refusal order is stated item by item in the design; `drop_interval` and `interval_kind` are built and
  tested before it; the header-refusal naming is spelled out as an example (-31 for `header`'s -1). Still the
  step most likely to need a second reply.

### 06. The picture's markers: H7
* Adds `markers(pic, n)`: n < 4 gives -1; byte 0 = FF and byte 1 = D8, else -2; byte n-2 = FF and byte n-1 = D9,
  else -3; else 0.
* Uses: nothing. Module `uvc_check`.
* Risk: **low.** One function, three refusals, byte comparisons.

### 07. The picture's size rule and checksum: H8, H9
* Adds `size_ok(n, expected)` (expected 0 gives 0; expected < 0 gives -2; n = expected gives 0; else -1), and
  `crc32(pic, n)`: CRC-32 IEEE reflected, polynomial 0xEDB88320, initial 0xFFFFFFFF, final XOR 0xFFFFFFFF,
  bitwise, no table; n < 0 or n > len(pic) gives -1; answers 0 to 4294967295. Check value: CRC-32 of ASCII
  `123456789` is 0xCBF43926.
* Uses: nothing. Module `uvc_check`.
* Risk: **medium** for `crc32` (bitwise 32-bit masking; constants must be exact; the check value is a test every
  build can run). `size_ok` is low. Note: the CRC rule is from memory; D2 is the owner's to confirm.

### 08. The picture judged after it is delivered: H10 (changed by the answer)
* Adds `judge(s, at, pic, expected, crc_out)`, in this order, first met:
  (1) `expected` under 0 gives -2, before `whole` is called;
  (2) `whole(s, at, pic, expected)` (built) answers: a negative number is returned unchanged (-1 for a block
  outside `s`, and whole's other negatives); 5 (wrong size) and 6 (damaged) are returned as themselves; 1 (not
  whole yet) is returned as 1; only 0 goes on. An MJPEG byte count over len(pic) is refused by `whole`;
  (3) `expected` 0: `markers(pic, n)` (step 06); its -1 to -3 give -40 plus that (-41 to -43); otherwise go on;
  `expected` over 0 goes on with no second `size_ok` call (`whole` has judged the size);
  (4) markers pass: `crc_out` receives `crc32(pic, n)` (step 07) and the answer is 0.
  An `out` slot that does not exist is refused by the caller's bounds check on `s` before `judge`; `judge`
  answers -1 for a block not inside `s`. (Changed: the full answer table, and the -40 shift is stated.)
* Uses: 06 (`markers`), 07 (`crc32`); built `whole`. `size_ok` (07) is not called by `judge`, since `whole` has
  judged the size. Module `uvc_check`.
* Risk: **medium.** Joins built and new functions; the refusal order and the -40 shift are the rule. Mitigation:
  each joined function is built and tested first; examples are a delivered picture's markers and CRC from another
  tool's output, and each refusal by hand.

## Left out (machine items and decisions, with why)

* **M0** (check the header minimum, PTS and SCR sizes, header bits, probe block 26 bytes against the USB-IF
  document): a reading by a person, nothing run. Not a builder step.
* **M1** (control-in transfer and probe read on QEMU or the board): needs seam 2 from the layer and a camera.
  Machine work, not a request.
* **M2** (isochronous transfers): waits for issue 195's design. Out of this design.
* **M3** (one delivered picture off the board, compared with the kernel's count and with `zlib.crc32`): needs the
  bench camera and the board. Machine work.
* **D1** (which controller bits mean missed and error): a decision; default as recommended, until issue 195.
  The host items take the status word as given.
* **D2** (CRC-32 or another checksum): a decision; default CRC-32 (step 07).
* **D3** (ask the layer now for seam 2, the control-in transfer): a decision; default ask now. Steps 01 to 08 do
  not wait for it.
* **Section 5 limits** (no pixel decoding, no second camera, no uncompressed frames, no still-image path): not
  built here; nothing to cut.

## Made again (round 2)

* Answer 1 (H2 kind range 0 to 4): step 02 changed (the kind range and refusal text); the kind list in step 02
  now matches the design. Step 08's `judge` does not depend on kinds.
* Answer 2 (H10 `judge`, full answer table): step 08 changed (the order, whole's 5, 6 and 1 returned as
  themselves, the -40 shift, no second `size_ok`, the bounds-check note).
* Answer 3 (H6 `take` scratch `m`): step 05 changed (the signature takes `m`; header writes m[0] to m[2]).
* Answer 4 (error interval not a drop): step 04 changed (kind 2 no longer adds to word 3 or sets word 4; only
  word 0 to 2 if building, answer -21). Step 05 changed with it only through its use of `drop_interval`; its own
  rules did not change beyond the `m` parameter.
* Steps 01, 03, 06, 07 rest on nothing the answers changed; they are as in round 1.
