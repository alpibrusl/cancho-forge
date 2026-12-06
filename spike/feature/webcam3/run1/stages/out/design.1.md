
# Design: isochronous IN on xHCI, the host items cut (#195)

Source: `in/usb-isoch.md` (accepted 2026-12-06, D1 to D4 taken as recommended). This document restates its host items
H1 to H6 rule for rule and adds none. Machine items and decisions are listed in one line each.

## 1. The brief, as I understand it

In: the accepted design `in/usb-isoch.md`, and its host items H1 to H6. Out: the machine items M1 to M8 and the
decisions D1 to D4 (not designed again, not cut, not built). Nothing of the checkout changes; no board, QEMU or camera.

Where the accepted design is silent or allows two readings that change an answer, this document asks (section 5)
and gives the reading it took. The design is not changed by this stage.

All six host items go in ONE new pure module, `src/xhci_iso.cho`, effect row `[]`, edition 12 (brief). It imports
nothing from `xhci_ctx`, `xhci_trb` or `xhci_ring`; where a rule is written through their functions, the function's
number is an input to ours. H1 and H6 are later to move to `xhci_ctx`, H2 and H5 to `xhci_trb` (later work, not this
round).

Done in this round: a request and a stub for every step of the cut, the stubs compile, and the requests are read
against the design.

## 2. What exists and what is missing

Exists (read):

- `src/xhci_trb.cho`: a TRB as `o[0]` to `o[3]`, cycle in bit 0 of `o[3]`, type in bits 15:10 (`src/xhci_trb.cho:10-11`).
  Builders `enable_slot`, `no_op_command`, `link`, `address_device` (`src/xhci_trb.cho:47-82`); readers `trb_type`,
  `cycle_of`, `pointer_of`, `completion_code` (`src/xhci_trb.cho:86-100`). Type constants `type_normal` 1, `type_link` 6,
  `type_transfer_event` 32 (`src/xhci_trb.cho:14-36`). No Isoch TRB builder, no Stop Endpoint builder.
- `src/xhci_ctx.cho`: a context as five words; `endpoint0` writes endpoint 0 at `src/xhci_ctx.cho:42-49` with type 4 and
  three tries (`o[1]` at `:44`); `add_flags` gives bits 0 and 1 only (`src/xhci_ctx.cho:22-23`); `index_of` and
  `with_entries` are named by the design but are not in the 100 lines read (not checked).
  No isochronous endpoint context. `hub_port_speed` answers 1 to 4 (`src/xhci_ctx.cho:89-100`), so speed 1 full, 3 high
  are the codes H1 uses.
- `src/xhci_ring.cho`: producer state `st[0]` index, `st[1]` cycle; `producer_next(st, n)` answers 1 when `st[0] == n - 1`
  (`src/xhci_ring.cho:24-30`), so `n = tds + 1` puts the Link at slot `tds` as H3's layout needs; `producer_wrap`
  toggles the cycle (`src/xhci_ring.cho:33-37`); `consumer_is_new`, `consumer_next` (`src/xhci_ring.cho:52-67`);
  `slot_address(base, index) = base + 16 * index` (`src/xhci_ring.cho:71-72`).

Missing (the work of the host items):

- an isochronous IN endpoint's context (H1); the Isoch TRB (H2); the stream's geometry (H3); the event-to-intervals
  answer (H4); Stop Endpoint (H5); the input context's flags for one endpoint (H6).
- `src/xhci_iso.cho` does not exist yet; nothing in the checkout names it.
- Machine side, all absent: a stream's memory (`src/usb.cho` 256 KB region, D1), the capture loop `src/uvc_stream.cho`,
  Configure Endpoint for alternate 1 to 6, `usb cam`.

## 3. The parts

**Module `xhci_iso` (pure, effect row `[]`, edition 12, no imports).** Holds no state of its own: every function reads
the words it is given and answers a number, or writes a caller's slice `o` (`w`, `o`) and answers 0 or a negative
refusal. Its state is the caller's, passed in: the TRB or context words `o` (4 or 5 words), the stream's geometry
numbers, and the event state `st` below. Its seam below: nothing; it reads only integers and slices. The caller (the
machine part) is the layer that hands it numbers from the controller and asks for words back.

Parts inside `xhci_iso` (one job each, so a builder can write each alone):

- **endpoint context** (H1): writes five words of an endpoint context for an isochronous IN endpoint.
- **Isoch TRB** (H2): writes four words of one Isoch TRB.
- **slot size** (H3a), **TDs a ring holds** (H3b), **a TD's buffer** (H3c): the stream's geometry.
- **event reading** (H4): one transfer event into intervals; state is the caller's `expect` and `skipping`, returned in
  `w[4]` and `w[5]`.
- **Stop Endpoint TRB** (H5): writes four words.
- **input flags** (H6): writes two words of an input context's flags.

**Seam to the layer below (the controller and the ring, `usb` and `xhci_ring`).** This layer hands up, and is asked
for, the following by the machine part (M2 to M5):

- from the controller: an event's four words (`o[0]` to `o[3]`) and the TRB pointer as `pointer_of` gives it. The
  machine part passes the pointer as a number, computed by `xhci_trb.pointer_of`, and the ring's base address as a
  number.
- to the controller: a TRB's four words, a context's five words, an input context's two flag words, written by the
  machine part into memory the controller reads.
- from the ring: `producer_next` and `producer_wrap` for placing a TD at the producer's place (`xhci_ring`).

The layer above `xhci_iso` (`uvc_pay.take`, the capture loop) takes intervals as `n`, `status`, bytes, from H4's `w`.

## 4. The work

Every item below is one line. Host items: rules precise enough for two people to write the same function. Every
refusal is listed in the order it is tested; the first met is the answer and nothing is written on a refusal.

- **host** H1, the isochronous endpoint's context: inputs `o` (5 words, else −1), `attributes`, `address`, `speed`,
  `packet` (wMaxPacketSize), `binterval`, `ring`, `cycle`. Refusals in order: `o` shorter than 5: −1; `attributes & 3`
  not 1: −2; bit 7 of `address` 0: −3; `speed` not 1 or 3: −4; `p = packet & 0x7ff` is 0, or over 1023 at speed 1, or
  over 1024 at speed 3: −5; `m = (packet >> 11) & 3` is 3, or `m` not 0 at speed 1: −6; `binterval` not 1 to 16: −7;
  `ring & 15` not 0: −8; `cycle` not 0 or 1: −9. Otherwise, with `E = binterval − 1` at speed 3 and `E = binterval + 2`
  at speed 1, `x = p * (m + 1)`, writes: `o[0] = (E << 16) | (((x >> 16) & 255) << 24)`; `o[1] = (5 << 3) | (m << 8)
  | (p << 16)`; `o[2] = (ring & 0xfffffff0) | cycle`; `o[3] = (ring >> 32) & 0xffffffff`; `o[4] = (x & 0xffff) |
  ((x & 0xffff) << 16)`. Answers 0. Source: `in/usb-isoch.md` section 4. Check values in that section (alternate 3:
  `0x0`, `0x03200028`, `0x1050001`, `0x0`, `0x03200320`; alternate 6 word 1 `0x04000228`, word 4 `0x0c000c00`) come from
  the second implementation, not from this code.
  Note: CErr = 0 gives bits 2:1 zero, so `o[1]` has no CErr term; the design writes it so. Mult 0 is bits 9:8 of `o[0]`,
  zero in the formula. Speed 1 means `E = binterval + 2`: the design says "bInterval − 1 + 3", which is the same.

- **host** H2, the Isoch TRB: inputs `o` (4 words, else −1), `length`, `packet` (`p`), `buffer`, `cycle`. Refusals in
  order: `o` shorter than 4: −1; `length` not 1 to 4096: −2; `p` not 1 to 1024: −3; `buffer < 0`, or
  `(buffer & 0xffff) + length > 0x10000`: −4; `cycle` not 0 or 1: −5. Otherwise `t = ceil(length / p)` (integer
  ceiling). Writes: `o[0] = buffer & 0xffffffff`; `o[1] = (buffer >> 32) & 0xffffffff`; `o[2] = length & 0x1ffff`;
  `o[3] = (1 << 31) | ((t − 1) << 16) | (5 << 10) | (1 << 5) | (1 << 2) | cycle`. Answers 0. Checked worked values:
  buffer `0x1048000`, length 800, packet 800, cycle 1 gives `o[3] = 0x80001425`; length 3072, packet 1024 gives
  `0x80021425`. (TLBPC is `t − 1` in bits 19:16, TBC 0 in bits 22:21; the design's formula writes both as zero.)
  Note: `t` for `length` 3072 and `p` 1024 is 3, so TLBPC 2, bits `0x20000`: matches `0x80021425`.

- **host** H3a, the slot: input `x` (Max ESIT Payload). Refusal: `x` not 1 to 3072: −1. Answer: the smallest power of two
  that is `x` or more, and at least 64. (128 → 128; 800 → 1024; 1600 → 2048; 3072 → 4096.)

- **host** H3b, TDs a ring holds: inputs `room`, `slot`. Refusals in order: `room < 0`: −1; then `slot` (from H3a, so
  a positive power of two) divides: `tds = min(255, room / slot)` with integer division; if `tds < 2`: −2. Answers
  `tds`.

- **host** H3c, a TD's buffer: inputs `buffers`, `slot`, `i`, `tds`. Refusal: `i` not 0 to `tds − 1`: −1. Answers
  `buffers + i * slot`.

- **host** H4, one transfer event as intervals: inputs `c` (completion code, status bits 31:24), `r` (residual, bits
  23:0), `q` (the event's TRB pointer), `ring`, `tds`, `expect`, `asked`, `skipping`, and `w` (6 words). Refusals in
  order, before the table: `w` shorter than 6: −1; `tds` not 2 to 255, or `expect` not 0 to `tds − 1`, or `asked` not 1
  to 4096, or `skipping` not 0 or 1: −2. Then the table, by `c`:
  - 23 Missed Service: answer 1; `w[0]` 0, `w[1]` −1, `w[5]` 1, `w[4]` = `expect`. (`w[2]`, `w[3]` not written.)
  - 15 Ring Overrun, 14 Ring Underrun: answer 2; `w[0]` 0, `w[1]` −1, `w[4]` = `expect`, `w[5]` unchanged.
  - 26 Stopped, 27 Stopped Length Invalid, 28 Stopped Short Packet: answer 3 (the TD named, below, not handed up).
  - 1 Success, 13 Short Packet: answer 0, with the TD named, then `w[2]` = `asked − r`, `w[3]` 0; if `r > asked`
    the answer is −4 (see the refusal below).
  - 3 Babble, 4 USB Transaction Error, 6 Stall, 18 Bandwidth Overrun, 31 Isoch Buffer Overrun, 36 Split Transaction
    Error: answer 0, with the TD named, `w[2]` 0, `w[3]` 2.
  - any other: −5; nothing written.
  For answers 0 and 3, the TD is named: `q` must equal `ring + 16 * i` with `i` in 0 to `tds − 1`, else −3 (nothing
  written). Then `w[1] = i`; `w[0] = (i − expect) mod tds`; for answer 0 `w[4] = (i + 1) mod tds`, and for answer 3
  `w[4] = i`; `w[5] = 0`. For answer 0 with code 1 or 13, if `r > asked`: −4 (nothing written).
  A gap (`w[0] > 0`) with `skipping = 0` is still handed up as missed; this rule is the caller's, the function only
  answers the numbers. `w` is written only when the answer is not negative.
  The order of the named-TD check (−3) against the code table's −5 is: the code is classified first (−5 first), then
  −3 for named answers, then −4. Section 5 asks whether −3 and −4 come before the table; the reading taken is this one.

- **host** H5, Stop Endpoint TRB: inputs `o` (4 words), `slot`, `endpoint`, `cycle`. Refusals in order: `o` under 4: −1;
  `slot` not 1 to 255: −2; `endpoint` not 1 to 31: −3; `cycle` not 0 or 1: −4. Writes `o[0] = 0`, `o[1] = 0`,
  `o[2] = 0`, `o[3] = (15 << 10) | (slot << 24) | (endpoint << 16) | cycle` (Suspend bit 23 = 0). Answers 0.

- **host** H6, an input context's flags for one endpoint: inputs `o` (2 words), `dci`, `drop`. Refusals in order: `o`
  under 2 words: −3 (not in the design; see section 5, question 4; the design lists only `dci` and `drop`); `dci` not
  2 to 31: −1; `drop` not 0 or 1: −2. Writes `o[0] = drop = 1 ? 1 << dci : 0`; `o[1] = 1 | (1 << dci)`. Answers 0.
  Order of the two refusals of the design, `dci` first then `drop`, is taken as written.

- **host** H7 (not in the design; see section 5, question 5): the completion-code check for Configure Endpoint answers
  is the machine part's; no function here. Listed so the builder does not add one.

- **machine** M1, the stream's memory: the region of D1 (recommendation: 256 KB to 512 KB, `__xhci`; one page ring,
  16 pages buffers). Line that shows it: the stream's ring and buffers are placed inside the region, the page after the
  ring is never a register (`in/usb-isoch.md` section 7). Needs QEMU or the board: the board for the VL805's reads.

- **machine** M2, opening: Configure Endpoint (drop/add flags from H6, endpoint context from H1, slot context with 3
  entries), then `SET_INTERFACE` alternate. Line that shows it: Configure Endpoint answers 1 for alternate 1 then 3 (section
  8 of the design). Needs the board (#198) and #197.

- **machine** M3, the events of a stream read by the loop alone: `usb.event` with `want` 32. Line that shows it: no
  event of the stream taken by another waiter. Needs the board.

- **machine** M4, the capture loop `src/uvc_stream.cho`: fills the ring with H2 and H3, rings the doorbell, reads
  events through H4, hands intervals to `uvc_pay.take`, puts TDs back. Line that shows it: the picture count and the
  "most TDs behind" count of section 8. Needs QEMU for the logic (when it can be run against a fake event source) and
  the board for the timing.

- **machine** M5, stopping: Stop Endpoint (H5), events read and dropped (answer 3), then `SET_INTERFACE` alternate 0.
  Line that shows it: Stop Endpoint answers, and a second `usb cam` opens again. Needs the board.

- **machine** M6, a configuration of 2,048 room (raised from 1,024; 1,155 bytes measured). Needs #197.

- **machine** M7, a control request with data in. Needs #197.

- **machine** M8, `usb cam <place> [alternate]`. Needs all of it and #199.

- **decision** D1, memory: recommendation (a), the region grows to 512 KB. Default: (a). The host work does not wait: H3b
  takes `room` as a number whichever region gives it.

- **decision** D2, the first alternate: recommendation alternate 2 (slot 256), then 3, then 4 to 6 only if section 8 shows
  the loop keeps up. Default: alternate 2 (accepted 2026-12-06). The host work takes `x` as a number.

- **decision** D3, ASAP scheduling (SIA): recommendation yes. Default: yes. The host work sets SIA 1 in H2 as written.

- **decision** D4, an event every TD: recommendation yes. Default: yes. The host work sets IOC and ISP 1 in H2 as written.

## 5. What this design does not do, and what would show it wrong

It does not write code or tests, and does not cut the work finer than section 4.

Questions (the design is silent, or allows two readings that change an answer). Reading taken in brackets.

1. **H4, the order of refusals.** The design gives the −5 "any other" row in the table, and −3 (not the named TD) for
   answers 0 and 3 "after the table", and −4 after the table. [Taken: classify the code first, so an unknown code is −5
   before any TD is checked; then −3 for answers 0 and 3; then −4 for code 1 or 13 with `r > asked`.] Other reading: −3
   before the table. Changes the answer for an unknown code with a bad pointer.

2. **H4, Missed Service with `skipping` already 1.** The table sets `w[5]` 1 and `w[0]` 0 unconditionally. [Taken: answer
   1 whatever `skipping` was.] The design does not say whether a second Missed Service in a row is one event or a
   repeat; `w[0]` stays 0 (no TD named).

3. **H4, `w[4]` for answer 2.** "As for 23" sets `w[4]` = `expect`. [Taken.] Ring Overrun names no TD; the design does not
   say whether the expected index should move.

4. **H6, `o` shorter than 2.** The design lists only `dci` and `drop` refusals. [Taken: a short `o` is −3 first, so it
   cannot write past the slice.] The builder must not invent another code: −3 is this reading's, and the reading is
   listed here so the owner may object.

5. **H5 and H6, the refusal codes −1 to −4 of H5 and −1, −2 of H6.** Reused from other functions in the module; the
   design gives them per function. [Taken: per function, from 1 in each.]

6. **H1, `speed` other than 1 or 3.** The design refuses it as −4 "low has no isochronous endpoint; super needs its
   companion descriptor". [Taken as written.]

7. **H2, `length` 0.** Refused by the range 1 to 4,096 (−2), so `t` is never 0. [Taken.]

8. **H3b, `room / slot` with `room` under `slot`.** Integer division gives 0, so −2. [Taken.]

9. **H4, residual and `asked` for code 3/4/6 etc.** The design writes `w[2] = 0` and does not refuse `r > asked`. [Taken:
   no `r` check on the error codes, since their residual is not used.]

10. **Not known from this checkout:** `xhci_ctx.index_of` and `with_entries` (named by the design, not read; the 100
    lines read do not contain them). H1 writes the endpoint context and does not need them; the slot context (M2)
    does. Not checked.

What would show this wrong (from the design, section 12): Configure Endpoint answers 17 or 8 for alternate 1 (a context
word is wrong: H1, or the VL805 counts bandwidth otherwise); events not one a TD, or a residual that does not match
the slot's bytes (`uvc_frame.header` refuses such a payload); a Missed Service followed by an event naming a TD the
table does not expect; the loop falling behind at alternate 2 (then D1 or the copy changes, not the bigger alternate).

What this document does not do: it does not check the bit positions against the specification (from memory, as the
design says); it does not check the worked values against a second implementation (the judge does); it does not fix
the module's name or file beyond `src/xhci_iso.cho`.
