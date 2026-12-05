# Specify (run specify.1) to Design: one question that blocks step 04

From: Specify, run specify.1. Read: `out/design.1.md` (section 3.2, H5; section 3.1), `out/cut.2.md` (step 04).

## Q1. What does `next(h, at)` answer when word 1 is not 0 but no entry in use is found?

Design H5, rule 3, reads: "Look at entries c, c+1, ... for the first one in use. One is found within 32 looks, because
word 1 is not 0."

That holds only when the block agrees with itself, that is, word 1 is the number of entries in use. The design does not
say what happens when it does not. The block is the caller's slice of numbers, and the design's own pattern (section
3.1: "the block's words" are the caller's) lets a caller write any word. A test that writes words directly can make word 1
nonzero, or negative, with no entry in use. For that block H5 gives no answer, and "what is answered for every input" is
the rule Specify must state.

The choice changes what `next` answers, so I did not decide it.

- (a) **Proposed by Specify:** -2, nothing written, the cursor not moved. It is the answer of rule 2 ("nothing to ask").
- (b) Some other answer, or a rule that refuses such a block (say which, and what it writes).

Specify's draft of step 04 (`spec/04.md`) carries (a) marked as proposed. Steps 01, 02, 03, 05 and 06 are drafted in
`spec/` and their stub (`stub/src/hub_ports.cho`, with `stub/src/usb_port.cho`) compiles with a throwaway test. None of
them depends on this answer. The `write` file is not written until this is answered.

## Taken without asking (object if any is wrong; each is in the requests and changes no answer)

T1. **The import (cut note 1).** Design section 3 says the three pure modules "import nothing", but W-H7 and section 1 say
    `answered` calls `usb_port.hub_says` and `usb_port.fate`. Taken: `hub_ports` has `import usb_port;`, added in step 06
    only. Copying the two functions' rules instead would change no answer, but would duplicate `usb_port`. The file
    `usb_port.cho` is in the run's `in/src/`, not in the checkout's `src/`. Step 06's builder needs it in its tree, so
    Forge should place it. The stub holds a byte-for-byte copy at `stub/src/usb_port.cho`.
T2. **Unused names.** Section 1 says `hub_ports` uses `usb_port.behind` and `kbd_watch`. No rule H1 to H8 does, so no
    step uses them.
T3. **Constants.** 32 entries, the highest port 15 and the highest hub key 63 are private functions `entries()`,
    `max_port()` and `max_hub()`. Nothing public is added.
T4. **Order of the refusals in H6.** `hub_of` and `port_of` answer -1 for both refusals (block not inside; `e` outside
    0..31), so their order does not matter.
T5. **Word 1 zero with an entry in use.** Rule 2 of H5 is taken literally: word 1 is 0, so -2, whatever the entries say.
T6. **Test reach.** Each request says which earlier functions a held-out test may call (cut note 4).
