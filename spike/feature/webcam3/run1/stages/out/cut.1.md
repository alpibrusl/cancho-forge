# Cut: the host items of isochronous IN on xhci (#195)

Source: `out/design.1.md` (sections 3 and 4). All host work goes in one new module, `src/xhci_iso.cho` (pure, effect row `[]`,
edition 12, no imports). Steps are in build order. `set/cut.tsv` holds the same order. The design's section 5 questions are
not sent back: each has a reading the design took, and I take those readings as they stand (noted per step). Nothing in
the design is changed.

## Steps

### 01. The stream's geometry: H3a, H3b, H3c
- Adds three functions, none calls another (H3b takes `slot` as an input, the number H3a gives; the caller passes it):
  - `slot_size(x)`: `x` (Max ESIT Payload) to the smallest power of two that is `x` or more, and at least 64; `x` not 1 to 3072 is -1.
  - `tds_in_ring(room, slot)`: `room < 0` is -1; `tds = min(255, room / slot)` (integer division); `tds < 2` is -2; else `tds`.
  - `td_buffer(buffers, slot, i, tds)`: `i` not 0 to `tds - 1` is -1; else `buffers + i * slot`.
- Needs: nothing.
- Uses from earlier steps: none.
- **Risk: low.** Three one-line-rule functions; each has one or two refusals, and the examples are in the design (128 to 128, 800 to 1024, 1600 to 2048, 3072 to 4096).

### 02. The Isoch TRB: H2
- Adds `isoch_trb(o, length, packet, buffer, cycle)`: writes the four words of one Isoch TRB into the caller's `o`; answers 0, or a refusal.
  Refusals in order: `o` shorter than 4: -1; `length` not 1 to 4096: -2; `packet` not 1 to 1024: -3; `buffer < 0`, or `(buffer & 0xffff) + length > 0x10000`: -4; `cycle` not 0 or 1: -5. Then `t = ceil(length / packet)`; the four words as in the design. Checked values: buffer `0x1048000`, length 800, packet 800, cycle 1 gives word 3 `0x80001425`; length 3072, packet 1024 gives `0x80021425`.
- Needs: nothing (it writes words; it does not call the earlier functions).
- Uses from earlier steps: none.
- **Risk: medium.** One function, five ordered refusals, a ceiling and a bit-packed word. The worked values are in the design and go in the request as examples. Kept alone (no other function in this step), so a retry touches only it.

### 03. The isochronous endpoint's context: H1
- Adds `iso_endpoint(o, attributes, address, speed, packet, binterval, ring, cycle)`: writes five words of an isochronous IN endpoint context into `o`; answers 0, or a refusal. Ten refusals in the design's order: `o` shorter than 5 (-1); `attributes & 3` not 1 (-2); bit 7 of `address` 0 (-3); `speed` not 1 or 3 (-4); `p = packet & 0x7ff` 0, or over 1023 at speed 1, or over 1024 at speed 3 (-5); `m = (packet >> 11) & 3` is 3, or `m` not 0 at speed 1 (-6); `binterval` not 1 to 16 (-7); `ring & 15` not 0 (-8); `cycle` not 0 or 1 (-9). Then `E` (binterval - 1 at speed 3, binterval + 2 at speed 1), `x = p * (m + 1)` and the five words.
- Needs: nothing (it writes words, calls nothing).
- Uses from earlier steps: none.
- **Risk: high.** One function with nine refusals in order, a speed-dependent rule in two places, and bit-packed words; no join. What lowers it: it is alone in its step; the request carries the design's check values (alternate 3: `0x0`, `0x03200028`, `0x1050001`, `0x0`, `0x03200320`; alternate 6 word 1 `0x04000228`, word 4 `0x0c000c00`), and says that the check values come from a second implementation, so the judge is the test; the refusal order is written out as a table. If it fails at the first reply, retry it alone; it is not split, because the design writes it as one function with one signature and splitting it would mean a function that rewrites a built one.

### 04. The stop and the input flags: H5, H6
- Adds two functions, none calls the other:
  - `stop_endpoint(o, slot, endpoint, cycle)`: writes four words; `o` under 4 is -1; `slot` not 1 to 255 is -2; `endpoint` not 1 to 31 is -3; `cycle` not 0 or 1 is -4. Words: `0`, `0`, `0`, `(15 << 10) | (slot << 24) | (endpoint << 16) | cycle`. Answers 0.
  - `input_flags(o, dci, drop)`: writes two words; `o` under 2 is -3 (design section 5 question 4, the reading taken); `dci` not 2 to 31 is -1; `drop` not 0 or 1 is -2. Writes `o[0] = drop = 1 ? 1 << dci : 0`, `o[1] = 1 | (1 << dci)`. Answers 0.
- Needs: nothing.
- Uses from earlier steps: none.
- **Risk: low.** Two short functions with four and three refusals, plain bit packing. The refusal codes are per function (design section 5 question 5, the reading taken: each from 1).

### 05. One transfer event judged, what kind it is: H4, first part
- Adds `event_kind(c, r, q, ring, tds, expect, asked, skipping, w)` reduced to the checks and the classification. It answers the kind as a number and writes nothing to `w`: 0 for an event that names a TD (completion 1, 13, 3, 4, 6, 18, 31, 36); 1 Missed Service (23); 2 Ring Overrun or Underrun (15, 14); 3 Stopped (26, 27, 28); -1 for `w` shorter than 6; -2 for a bad `tds` (not 2 to 255), `expect` (not 0 to `tds - 1`), `asked` (not 1 to 4096), or `skipping` (not 0 or 1); -5 for any other code. Order: the length and the ranges (-1, -2) are checked before the code; the code classifies (-5) before any pointer is looked at.
- Needs: nothing (it reads numbers, writes nothing).
- Uses from earlier steps: none.
- **Risk: medium.** One function with about eight ordered refusals and a table of codes; no arithmetic and no writes, so the state is small. Its kinds are the seam to step 06.
- Reading taken (design section 5 question 1): the code is classified first, so an unknown code is -5 before any TD is checked.

### 06. One transfer event, its intervals written: H4, second part
- Adds `event_intervals(c, r, q, ring, tds, expect, asked, skipping, w)` which answers 0 or a refusal and writes `w[0]` to `w[5]` (only when the answer is not negative). It calls `event_kind` (step 05) for the classification and the -1, -2, -5 refusals, then: for kinds 1 and 2 writes the words as the design's table gives (answer 1 for Missed Service: `w[0]` 0, `w[1]` -1, `w[5]` 1, `w[4]` = `expect`; answer 2 for Ring Overrun/Underrun: `w[0]` 0, `w[1]` -1, `w[4]` = `expect`, `w[5]` unchanged); for kind 3 (answer 3) and kind 0 (answer 0) names the TD: `q` must equal `ring + 16 * i` with `i` in 0 to `tds - 1`, else -3, nothing written; then `w[1] = i`, `w[0] = (i - expect) mod tds`; for answer 0 `w[4] = (i + 1) mod tds`, for answer 3 `w[4] = i`; `w[5] = 0`. Then for code 1 or 13: `w[2] = asked - r`, `w[3] = 0`; if `r > asked` -4, nothing written. For the other answer-0 codes (3, 4, 6, 18, 31, 36): `w[2] = 0`, `w[3] = 2`. Answer 3 leaves `w[2]`, `w[3]` as the design says (not written).
- Needs: step 05 (`event_kind`).
- Uses from earlier steps: 05.
- **Risk: high.** The function that joins an earlier one and has the most outcomes: four answers, a TD check, mod arithmetic, and the word writes differ per answer. What lowers it: the classification and its refusals are built and tested in step 05 (this step's test can rest on them); the design's table is written out as one row per answer in the request, with the order of checks as a numbered list; a worked example for each answer. If it fails twice, the split to try next is the table's answer-1/2 branch and the answer-0/3 branch as separate functions, which the design does not have; so that is a question for Design, not something this stage chooses.

## Left out (not cut)

- **Machine M1 to M8** (the stream's memory, Configure Endpoint, the event loop, the capture loop, stopping, the 2,048 room, the control request with data in, `usb cam`): each needs the board, QEMU, or other issues (#197, #198, #199). Not builder work; not cut.
- **Decision D1** (memory region 512 KB), **D2** (first alternate 2), **D3** (ASAP scheduling SIA 1, set in H2 as written), **D4** (IOC and ISP 1, set in H2 as written): decisions, not cut. The host work takes the numbers as given.
- **H7** (completion-code check for Configure Endpoint): the machine part's; no function here. Left out so the builder adds none.
- Design section 5 questions 1 to 10: answered by the readings the design took (taken in steps 04, 05 and 06 as written); question 10 (`xhci_ctx.index_of`, `with_entries`) is for the slot context in M2, not a host item, so not cut.

## Summary
Six steps, one module, one function per step except step 01 (three small) and step 04 (two small). Risks: low 01, 04; medium 02, 05; high 03, 06. The two high steps are alone or join only the step before, and each has the design's ordered refusals written out.
