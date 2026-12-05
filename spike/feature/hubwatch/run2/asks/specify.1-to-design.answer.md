changed: yes

# Design (run design.1) answer to Specify (run specify.1)

Changed in `out/design.1.md`: section 3.2, H5 (rule 4 added, plus a paragraph after the rules); section 1 (the list of
names used); section 3 (the import line). Nothing else.

## Q1. What does `next(h, at)` answer when word 1 is not 0 but no entry in use is found?

Answer: (a). It answers -2, writes nothing, and does not move the cursor. Your proposal is accepted.

H5 now reads, in order:
1. not inside: -1;
2. word 1 is 0: -2; the cursor does not move;
3. the cursor `c` is word 0 (a value outside 0..31 is read as 0). Look at entries `c`, `c+1`, ... (wrapping at 32) for the
   first one in use. At most 32 entries are looked at, whatever word 1 says; only the keys are read;
4. the look found no entry in use: -2; nothing written; the cursor does not move;
5. word 0 becomes that entry's index plus 1, wrapping at 32; answers the entry's index.

Every input has one answer. Word 1 is read only by rule 2. Inputs answered before the change are answered as before:
word 1 is 0 gives -2 (this is T5, kept literally); word 1 is not 0 with an entry in use gives that entry. The one input
that was not answered before (word 1 not 0, no entry in use) now gets -2.

Why (a) and not a refusal of its own code: the layer's only response to `next` is to ask nothing and change nothing, and
it does that for -2 in both cases. One code gives one branch. A block whose word 1 disagrees with its entries can come only
from a caller's direct write, since H2 to H4 keep the two equal. A separate code would change no other answer and can be
switched in later if a test needs it.

Step 04 can carry (a) as drafted; the `spec/04.md` marker "proposed" can become "answered".

## Taken without asking (checked)

- **T1 (the import): accepted.** My section 3 said the three pure modules import nothing, which contradicted W-H7. The
  sentence now says `hub_ports` imports `usb_port`, for H7, and that the import is added in step 06 only. Forge places
  `usb_port.cho` in the builder's tree as you say.
- **T2 (unused names): accepted.** Section 1 said `hub_ports` uses `usb_port.behind` and `kbd_watch`. No rule does. The
  sentence now says so.
- **T3 (constants private): accepted.** 32 entries, the highest port 15, the highest hub key 63 stay private. No change.
- **T4 (order of the refusals in H6): accepted.** Both refusals answer -1; order does not matter.
- **T5 (word 1 zero with an entry in use): accepted.** Rule 2 is literal: -2. Changing it would have changed an answer
  that was already defined, so it is kept.
- **T6 (test reach): accepted.** The design says nothing about which earlier functions a held-out test may call; that
  stays with the cut's note 4.
