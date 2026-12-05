# Hub ports (`hub_ports`): the host work, cut into six steps (cut 3)

Made from `out/design.1.md` (the round-2 text, changed after the design's answer to Specify's question 1): section 3.2
(rules H1 to H8) and section 4, Host (W-H1 to W-H8). Nothing here is built.

**What changed from cut 2.** Only step 04. Design now answers `next` (H5) for a block whose word 1 is not 0 but in which
no entry is in use: -2, nothing written, the cursor not moved (rule 4). Cut 2 said such a look always finds an entry;
that is no longer true, so step 04 carries rule 4 and an example for it. Notes 1 and 2 of cut 2 (the import, the unused
names) are answered by Design and are no longer open. `set/cut.tsv` is unchanged.

Every step is in `src/hub_ports.cho`, a new file, edition 12. The module line goes in step 01. Each step after 01 uses
the private judge `inside` (01). The effect row of every function is `[]`.

## The steps

### 01. The block judged, begun, its room, its constants: H1, H2

- Adds the three constants the rules use: 32 entries, 15 ports, 63 the highest hub key (D6, and the 15 of
  usb.cho:505-507). Private, as Design answers (T3); later steps read them.
- Adds `inside(h, at)`, private: true when the 98 words `h[at .. at+97]` are inside the slice. It is the one judge of
  the block; every later function that takes the block calls it first.
- Adds `room()`: answers 98 (H1). Takes no block.
- Adds `begin(h, at)`: not inside, -1. Else word 0 and word 1 become 0; every entry's key and port become 0 and its said
  becomes -1; answers 0 (H2).
- Uses: nothing (`-` in `set/cut.tsv`).
- Why together: three small functions and the judge; each is a few lines. `begin` is the only loop, and it only writes
  zeros and -1s. Every later step's test starts from `begin`.
- **Risk: low.** The layout (98 words, entry `e` at `2+3e`, `3+3e`, `4+3e`) is the one thing to get right.

### 02. An entry added: H3

- Adds `add(h, at, hub, port)`, in this order (H3): not inside, -1; `hub` outside 1..63, -2; `port` outside 1..15, -3;
  an entry in use already has this `hub` and `port`, 0 (nothing written); no entry is free, -4 (nothing written); else
  the lowest free entry takes `hub`, `port`, said -1; word 1 goes up by one; answers 1.
- Uses: 01 (`inside`, the constants).
- Why alone: six refusals in a fixed order, a scan for a duplicate and a scan for the lowest free entry. It is the first
  function with a loop that reads entries and writes one.
- **Risk: medium.** The order is the rule: a duplicate of a bad `hub` is -2, not 0. Lowered by: the order written as a
  table in the request, and every example reading the whole block after the call, not only the answer.
- Tests of this step read words directly. They cannot call `hub_of`, `port_of` (05) or any later function.

### 03. A hub gone: H4

- Adds `forget_hub(h, at, hub)`: not inside, -1; `hub` outside 1..63, -2 (nothing written). Else every entry in use whose
  key is `hub` becomes free (key 0, port 0, said -1); word 1 becomes the number of entries now in use; answers the number
  freed.
- Uses: 01.
- Why alone: one loop that frees and then a recount. It is the only function that writes word 1 from the entries rather
  than from its own arithmetic.
- **Risk: low to medium.** The count is taken after the freeing, not before. Lowered by one example that frees two
  entries of one hub and one of another, and reads word 1 after.
- Tests of this step may use `add` (02) to fill entries. They read words directly, as in 02.

### 04. The next entry asked: H5

- Adds `next(h, at)`, in this order (H5, as Design now states it):
  1. not inside: -1;
  2. word 1 is 0: -2; nothing written; the cursor does not move;
  3. the cursor `c` is word 0; a value outside 0..31 is read as 0. Look at entries `c`, `c+1`, ... (wrapping at 32), at
     most 32 looks, reading only keys, for the first in use;
  4. the look found no entry in use: -2; nothing written; the cursor does not move;
  5. word 0 becomes that entry's index plus 1, wrapping at 32; answers the entry's index.
- Uses: 01.
- Why alone: a scan with wrapping and a cursor that is written back. It is the one loop that wraps. Rules 2 and 4 both
  answer -2 for different blocks; the request must keep them apart in its examples, and say that word 1 is read only by
  rule 2.
- **Risk: medium.** The scan starts at `c`, not `c+1`. The wrap is applied twice: in the scan and to word 0 (an index of
  31 leaves word 0 at 0). A freed entry (key 0) is skipped. Rule 4 is reached only by a block whose word 1 a caller wrote
  directly (H2 to H4 keep it equal to the entries), so a test that wrote words must read every word after the call.
  Lowered by: examples that wrap (cursor 31, the only entry in use at 0: answers 0, word 0 becomes 1; cursor 0 with
  entries 5 and 9 in use: asks answer 5, then 9, then 5 again; the cursor is 6 after the first); a cursor outside 0..31
  (word 0 of 40 is read as 0); rule 4 (word 1 is 1, every entry free: -2, every word unchanged); rule 2 (word 1 is 0 with
  an entry in use: -2, every word unchanged).
- Tests of this step use `add` (02) and `begin` (01) to set entries, and may write word 1 after `begin` to reach rule 4;
  they read the cursor and the count.

### 05. Three reads: H6, H8

- Adds `hub_of(h, at, e)` and `port_of(h, at, e)`: -1 when `e` is outside 0..31 or the block is not inside; else the key,
  or the port, of entry `e` (a free entry gives 0). Writes nothing (H6).
- Adds `moves(h, at, f)`: -1 when the block is not inside; 1 for `f` of 1, 2 or 3; 0 for `f` of 0; -2 for any other `f`
  (H8).
- Uses: 01 (`inside`). None of the three calls another.
- Why together: three functions of one or two comparisons each. None writes.
- **Risk: low.** Only the order of the two checks in `hub_of` and `port_of`, which Design makes immaterial (both -1).
- Placed after 04 and before 06. H8 is moved ahead of H7 (note 3): it depends on nothing but `inside`.

### 06. An answer to an asked port: H7

- Adds `answered(h, at, e, status, change, holds)`, in this order (H7): not inside, -1; `e` outside 0..31 or entry `e`
  not in use, -2 (nothing written); `holds` not 0 or 1, -3 (nothing written); `says` is `usb_port.hub_says(status,
  change)`, and when `says` is -1, nothing is written and the answer is -4 (the said word does not change, and the cursor
  has already moved, so the port is asked again on its next turn); else `f` is `usb_port.fate(holds, says)`, entry `e`'s
  said becomes `says`, and the answer is `f` (0 leave, 1 went, 2 came, 3 both).
- Uses: 01 (`inside`). Also `usb_port.hub_says` and `usb_port.fate`, which are not steps of this cut (note 1).
- Why alone and last: it is the one function of the module that joins another module's functions, has five ordered
  outcomes, and the only one that acts on the answer of another module. It cannot be split without a public function
  the design does not have; the keyboard's `answered` (K7) was cut the same way.
- **Risk: high.** Lowered by: (a) it is alone in its step and comes last, so the other five are built and held before
  it; (b) the request gives the order as a table with every word after each outcome; (c) the request names the two calls
  with their ranges: `hub_says` is -1 outside 0..65535 in either word; `fate` is -1 for `holds` outside 0..1 or `says`
  outside 0..7, which this function never passes, since it checks `holds` first and `says` is 0..7 whenever it is not
  -1; (d) the test sets entries with `add` (02) and reads every word after.

## Risks, together

| risk | steps |
|---|---|
| low | 01, 05 |
| low to medium | 03 |
| medium | 02, 04 |
| high | 06 |

None measured. Each step's request should be well under 9,200 bytes: most of the text is the rule table already in the
design.

## Notes for Design and Forge (the cut takes these; none stops the cut)

1. **Import (answered by Design, round 2).** `hub_ports` imports `usb_port`; only step 06 has the line `import usb_port;`.
   The effect row stays `[]`. Step 06 cannot be built until `usb_port.cho` (in the run's `in/src/`, not the checkout's
   `src/`) is in the builder's tree. That placement is Forge's; the cut does not do it.
2. **Unused names (answered by Design, round 2).** `hub_ports` uses neither `usb_port.behind` nor `kbd_watch`. No step
   uses them.
3. **Build order.** Design section 4 gives H1, H2, H3, H4, H5, H6, H7, H8. The cut gives H1 and H2 in step 01, then H3,
   H4, H5, H6 and H8 (step 05), then H7 (step 06). H8 depends only on `inside`, and H7 is last so that the one step with
   the outside import comes after the rest are built. Nothing else changes.
4. **Test reach.** A held-out test for step N may call only steps before N. The test for 02 writes words directly to set an
   entry; the test for 04 may call `add` (02) and write word 1. Specify says so in each request.

## Left out

Nothing of H1 to H8. Not host work and not cut: the layer's changes (L1 to L4 in usb_dev and usb), the machine items
(M1 to M10), and the decisions D1 to D7. The keyboard's watch (`kbd_watch`) and the usb port's functions are as built and
are not changed.
