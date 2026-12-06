# Cut: the camera's host side, in build order

Cut from `out/design.1.md` (round 1). The design is not changed. Its host items are H1 to H10; H1 is no new
function (`probe_read` and `next_step` are built), so it has no step. The machine items and decisions are
left out (below). The design's rules were precise enough for every host item; nothing was asked of Design.

Modules as the design names them: `uvc_ctl` (H2 to H4), `uvc_pay` (H5, H6), `uvc_check` (H7 to H10).
Each step is one request; the step's file is `src/<module>.cho`, added to, existing functions unchanged.

## Steps

### 01. The control answer's meaning, and the control-in buffer rule — H3, H4
* Adds `answer_meaning(answer, want)` (H3: 0 done, 1 short, 2 stalled, 3 no answer in time, 4 gone or failed)
  and `buffer_rule(n, count)` (H4: `n` outside 26 to 34 → -1 before the call; count = n → 0, under → 1, over → 2).
* Uses: nothing from earlier steps. Module `uvc_ctl`.
* Why together: two small pure functions, each a table of a few rows; neither calls the other.
* Risk: **low.** Two functions, each a short ordered table with one refusal (H4's -1). Rows are given as examples.

### 02. The eight setup bytes of each request — H2
* Adds `setup(kind, interface, alt, length, out)`, kind 0 to 5 (probe-set, probe-get, commit-set, alternate-set,
  stop; the design lists five kinds in its text, with kind 5 as the design's sixth, see note below). Answers 0
  and writes the 8 bytes only on success; refusals in order: kind outside 0 to 5 → -1; interface over 255 → -2;
  length not 26 to 34 for a probe or commit kind → -3; alternate over 255 → -4.
* Uses: nothing. Module `uvc_ctl`.
* Note on the kind count: H2's text names probe-set, probe-get, commit-set, alternate-set and stop (five), and
  then says "kind code 0 to 5". The design gives six codes for five named kinds. This cut takes the five named
  kinds as codes 0 to 4 and leaves code 5 refused (-1) with no kind behind it. The design's own rule is "not 0 to
  5 → -1", so a kind 5 is refused, which the design does not forbid. Flagged for Design to confirm; it does not
  block the step.
* Risk: **medium.** One function with four ordered refusals and five byte tables. Mitigation: one function (not
  split, since the design gives one signature), and the byte values are short literals written as examples.

### 03. An interval's status as a kind — H5
* Adds `interval_kind(n, status)`: status 1 → 1, 2 → 2, 0 with n = 0 → 3, 0 with n > 0 → 0; status outside
  0 to 2 → -1; n < 0 → -2 (refusals first).
* Uses: nothing. Module `uvc_pay`.
* Risk: **low.** One function, five rows, two refusals.

### 04. Counting an interval that was not a payload — H6, first half
* Adds `drop_interval(s, at, kind)`: the state-changing part of H6 rules 2 to 4. Kind 1 (missed): with state 1 or 2,
  drop the held picture (word 3 + 1, word 4 = 7 if building, 6 if damaged, word 0 = 0); with state 0 or 3, nothing;
  answer -20. Kind 2 (error): as missed, but word 0 set to 2 first if it was building; answer -21. Kind 3 (empty):
  nothing changes; answer -22. Writes only the block at `s[at]`. Answers the refusal `-1` if the block is not inside
  `s` (per `inside`, built).
* Uses: step 03 (the kinds it is handed are H5's values). Module `uvc_pay`.
* **Split note.** H6 is one public function of seven rules. Cut into two steps: this step (rules 2 to 4, the
  state writes, a helper) and step 05 (rules 1 and 5, the payload path, and the public `take`). The helper
  `drop_interval` is added by the cut, not named in the design; it is a private part of H6 and changes no design
  signature. Flagged so Design can see the split.
* Risk: **medium.** Three kinds, each with a word-by-word write and a state test; the drop rule (word 4 = 6 or 7)
  is the one a model may get wrong. Mitigation: the rules are given word by word as examples.

### 05. One payload, one interval, the glue — H6, second half (`take`)
* Adds `take(s, at, pic, expected, src, n, status)`: in order, first met, nothing written on a refusal: (1)
  `interval_kind(n, status)` is -1 or -2 → that refusal; (2)–(4) kinds 1, 2, 3 → `drop_interval` (step 04); (5)
  kind 0 (a payload): `header(src, n, m)` (built), a negative answer returned as `-30 + that`; otherwise
  `decide(...)` called with `fid = m[0]`, `eof = m[1]`, `err = m[2]`, data place and length as H6 says; its answer
  returned unchanged.
* Uses: 03 (`interval_kind`), 04 (`drop_interval`). Module `uvc_pay`.
* Why alone: it joins two earlier steps and two built functions (`header`, `decide`), with the refusal order as
  the rule. The design gives it one signature; it is not split further.
* Risk: **high.** Joins four functions, seven ordered outcomes, and a renamed refusal (`-30 + x`). What lowers it:
  the refusal order is stated item by item in the design; `drop_interval` and `interval_kind` are built and
  tested before it; the header-refusal naming is spelled out as an example (`-31` for `header`'s -1). Still
  the step most likely to need a second reply.

### 06. The picture's markers — H7
* Adds `markers(pic, n)`: n < 4 → -1; byte 0 = FF and byte 1 = D8 else -2; byte n-2 = FF and byte n-1 = D9 else -3;
  else 0.
* Uses: nothing. Module `uvc_check`.
* Risk: **low.** One function, three refusals, all byte comparisons.

### 07. The picture's size rule and checksum — H8, H9
* Adds `size_ok(n, expected)` (expected 0 → 0; expected < 0 → -2; n = expected → 0; else -1), and
  `crc32(pic, n)`: CRC-32, IEEE, reflected, polynomial 0xEDB88320, initial 0xFFFFFFFF, final XOR 0xFFFFFFFF,
  bitwise (no table); n < 0 or n > len(pic) → -1; answers the value 0 to 4294967295. Check value:
  CRC-32 of ASCII `123456789` is 0xCBF43926.
* Uses: nothing. Module `uvc_check`.
* Why together: `size_ok` is three lines; `crc32` is one loop with no join. Two functions, both pure, each with a
  known check value.
* Risk: **medium** for `crc32`: a bitwise loop with 32-bit masking on a language with `int`; the constants must
  come out exact. Mitigation: the check value above is a test every build can run. `size_ok` is low.
  Note: H9's rule is from memory (the design says so); D2 (whether CRC-32) is a decision left to the owner.

### 08. The picture judged after it is delivered — H10
* Adds `judge(s, at, pic, expected, out_crc)`: calls `whole` (built) for the block (refusal -1 if not inside `s`);
  then `markers` (step 06) when `expected` is 0 (`-40 + that` for a marker refusal), else `size_ok` (step 07);
  on success writes `crc32(pic, n)` (step 07) to the word the caller names and answers 0.
* Uses: 06 (`markers`), 07 (`size_ok`, `crc32`). Module `uvc_check`.
* Risk: **medium.** Joins three functions and one built one; the refusal order and the `-40` shift are the rule.
  Mitigation: each joined function is built and tested first; the design gives the examples (markers and CRC of
  a delivered picture from another tool's output).

## Left out (machine items and decisions, with why)

* **M0** (check the header minimum, PTS/SCR sizes, header bits, probe block 26 bytes against the USB-IF
  document): a reading by a person, nothing run. Not a builder step.
* **M1** (control-in transfer and probe read on QEMU or the board): needs seam 2 from the layer and a camera.
  Machine work, not a request.
* **M2** (isochronous transfers): the design says it waits for issue 195's design. Out of this design.
* **M3** (one picture fetched from the board, count and CRC checked on the owner's machine): needs the bench
  camera and the board. Machine work.
* **D1** (which controller bits map to missed and error): a decision; the host items take the status word as
  given, so the steps do not wait for it.
* **D2** (CRC-32 or another checksum): a decision; the default (CRC-32) is what step 07 builds.
* **D3** (ask the layer now for the control-in transfer): a decision; the host steps do not wait for it.
* **Seam 2 (control-in transfer in the layer)** is a request to the layer's people, not a host step.
* **The machine part `src/uvc_stream.cho`** (3.4): machine work; it calls the layer and the host steps, and is
  not cut.

## Summary of risks

| step | risk |
|---|---|
| 01 | low |
| 02 | medium |
| 03 | low |
| 04 | medium |
| 05 | high |
| 06 | low |
| 07 | medium (crc32), low (size_ok) |
| 08 | medium |

## Open for Design (not blocking)

1. H2's kind count: five named kinds, "kind code 0 to 5". Cut as five kinds (codes 0 to 4), with 5 refused.
2. H6's split: `drop_interval` is an added private helper, so H6 takes two steps (04, 05).
