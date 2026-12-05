# Hub ports (`hub_ports`): the host work, cut into six steps (cut 2)

Made from `out/design.1.md`: section 3.2 (rules H1 to H8) and section 4, Host (W-H1 to W-H8). The design is not
changed. Nothing here is built. Cut the way `kbd-drive/cut.tsv` and `stages/cut.md` cut the keyboard driver: one
module, each step small, the one high-risk function alone and last. `set/cut.tsv` says the same order.

Every step is in `src/hub_ports.cho`, a new file, edition 12. The module line goes in step 01. Each step after 01
uses the private judge `inside` (01). The effect row of every function is `[]`.

## The steps

### 01. The block judged, begun, its room, its constants: H1, H2

- Adds the three constants the rules use: 32 entries, 15 ports, 63 the highest hub key (D6, and the 15 of
  usb.cho:505-507). Later steps read them; Specify chooses whether they are public.
- Adds `inside(h, at)`, private: true when the 98 words `h[at .. at+97]` are inside the slice. It is the one
  judge of the block; every later function that takes the block calls it first.
- Adds `room()`: answers 98 (H1). Takes no block.
- Adds `begin(h, at)`: not inside, -1. Else word 0 and word 1 become 0; every entry's key and port become 0 and
  its said becomes -1; answers 0 (H2).
- Uses: nothing (`-` in `set/cut.tsv`).
- Why together: three small functions and the judge; each is a few lines. `begin` is the only loop, and it only
  writes zeros and -1s. Every later step's test starts from `begin`.
- **Risk: low.** The layout (98 words, entry `e` at `2+3e`, `3+3e`, `4+3e`) is the one thing to get right.

### 02. An entry added: H3

- Adds `add(h, at, hub, port)`, in this order (H3): not inside, -1; `hub` outside 1..63, -2; `port` outside
  1..15, -3; an entry in use already has this `hub` and `port`, 0 (nothing written); no entry is free, -4
  (nothing written); else the lowest free entry takes `hub`, `port`, said -1; word 1 goes up by one; answers 1.
- Uses: 01 (`inside`, the constants).
- Why alone: six refusals in a fixed order, a scan for a duplicate and a scan for the lowest free entry. It is
  the first function with a loop that reads entries and writes one.
- **Risk: medium.** The order is the rule: a duplicate of a bad `hub` is -2, not 0. Lowered by: the order written
  as a table in the request, and every example reading the whole block after the call, not only the answer.
- Tests of this step read words directly. They cannot call `hub_of`, `port_of` (05) or any later function.

### 03. A hub gone: H4

- Adds `forget_hub(h, at, hub)`: not inside, -1; `hub` outside 1..63, -2 (nothing written). Else every entry in
  use whose key is `hub` becomes free (key 0, port 0, said -1); word 1 becomes the number of entries now in use;
  answers the number freed.
- Uses: 01.
- Why alone: one loop that frees and then a recount. It is the only function that writes word 1 from the entries
  rather than from its own arithmetic.
- **Risk: low to medium.** The count is taken after the freeing, not before. Lowered by one example that frees
  two entries of one hub and one of another, and reads word 1 after.
- Tests of this step may use `add` (02) to fill entries. They read words directly, as in 02.

### 04. The next entry asked: H5

- Adds `next(h, at)`, in this order (H5): not inside, -1; word 1 is 0, -2 (the cursor does not move); else the
  cursor `c` is word 0, and a value outside 0..31 is read as 0; look at entries `c`, `c+1`, ... wrapping at 32 for
  the first in use (one is found within 32 looks, since word 1 is not 0); word 0 becomes that entry's index plus
  1, wrapping at 32; answers the index.
- Uses: 01.
- Why alone: a scan with wrapping and a cursor that is written back. It is the one loop that wraps.
- **Risk: medium.** The scan starts at `c`, not `c+1`. The wrap is applied twice: in the scan and to word 0 (an
  index of 31 leaves word 0 at 0). A freed entry (key 0) is skipped. Lowered by: examples that wrap (cursor 31,
  the only entry in use at 0 (answers 0, word 0 becomes 1); cursor 0 with entries 5 and 9 in use (asks answer
  5, then 9, then 5 again; the cursor is 6 after the first).
- Tests of this step use `add` (02) and `begin` (01) to set entries; they read the cursor and the count.

### 05. Three reads: H6, H8

- Adds `hub_of(h, at, e)` and `port_of(h, at, e)`: -1 when `e` is outside 0..31 or the block is not inside;
  else the key, or the port, of entry `e` (a free entry gives 0). Writes nothing (H6).
- Adds `moves(h, at, f)`: -1 when the block is not inside; 1 for `f` of 1, 2 or 3; 0 for `f` of 0; -2 for any
  other `f` (H8).
- Uses: 01 (`inside`). None of the three calls another.
- Why together: three functions of one or two comparisons each. None writes.
- **Risk: low.** Only the order of the two checks in `hub_of` and `port_of`.
- Placed after 04 and before 06. H8 is moved ahead of H7 (see note 3): it depends on nothing but `inside`.

### 06. An answer to an asked port: H7

- Adds `answered(h, at, e, status, change, holds)`, in this order (H7): not inside, -1; `e` outside 0..31 or entry
  `e` not in use, -2 (nothing written); `holds` not 0 or 1, -3 (nothing written); `says` is
  `usb_port.hub_says(status, change)`, and when `says` is -1, nothing is written and the answer is -4 (the said
  word does not change, and the cursor has already moved, so the port is asked again on its next turn); else
  `f` is `usb_port.fate(holds, says)`, entry `e`'s said becomes `says`, and the answer is `f` (0 leave, 1 went, 2
  came, 3 both).
- Uses: 01 (`inside`). Also `usb_port.hub_says` and `usb_port.fate`, which are not steps of this cut (see note 1).
- Why alone and last: it is the one function of the module that joins another module's functions, has five
  ordered outcomes, and the only one that acts on the answer of another module. It cannot be split without a
  public function the design does not have; the keyboard's `answered` (K7) was cut the same way.
- **Risk: high.** Lowered by: (a) it is alone in its step and comes last, so the other five are built and held
  before it; (b) the request gives the order as a table with every word after each outcome; (c) the request names
  the two calls with their ranges: `hub_says` is -1 outside 0..65535 in either word; `fate` is -1 for `holds`
  outside 0..1 or `says` outside 0..7, which this function never passes, since it checks `holds` first and
  `says` is 0..7 whenever it is not -1; (d) the test sets entries with `add` (02) and reads every word after.

## Risks, together

| risk | steps |
|---|---|
| low | 01, 05 |
| low to medium | 03 |
| medium | 02, 04 |
| high | 06 |

None measured. Each step's request should be well under 9,200 bytes: most of the text is the rule table already
in the design.

## Notes for Design (the cut takes these defaults; none stops the cut)

1. **Import.** Section 3 says the three pure modules "import nothing"; W-H7 and section 1 say `hub_ports.answered`
   calls `usb_port.hub_says` and `usb_port.fate`. Default taken: `hub_ports` imports `usb_port`, and only step 06
   has the line `import usb_port;`. Effect row stays `[]`: the two functions are pure. If Design means the two
   answers to come in as arguments, step 06's signature changes; the split is the same. Also: `usb_port.cho` is in
   `in/src/` and not in the checkout's `src/` (checked 2026-12-05, with `kbd_watch.cho`). Step 06 cannot be built
   until `usb_port.cho` is placed in the tree the builder works on. Forge or Design should say which.
2. **Unused names.** Section 1 says `hub_ports` uses `usb_port.behind` and `kbd_watch`. No rule H1 to H8 does.
   The cut does not use them. If Design meant one of them, it has no rule and no step.
3. **Build order.** Design section 4 gives H1, H2, H3, H4, H5, H6, H7, H8. The cut gives H1 and H2 in step 01, then
   H3, H4, H5, H6 and H8 (step 05), then H7 (step 06). H8 depends only on `inside`, and H7 is last so that the
   one step with the outside import comes after the rest are built. Nothing else changes.
4. **Test reach.** A held-out test for step N may call only steps before N. The test for 02 writes words directly
   to set an entry; the test for 04 may call `add` (02). Specify must say so in each request.

## Left out

Nothing of H1 to H8. Not host work and not cut: the layer's changes (L1 to L4 in usb_dev and usb), the machine
items (M1 to M10), and the decisions D1 to D7. The keyboard's watch (`kbd_watch`) and the usb port's functions
are as built and are not changed.
