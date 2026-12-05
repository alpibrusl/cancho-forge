changed: yes

I changed `out/design.2.md` in place. It had stopped after section 3. It now has the missing part, and it is 323 lines.

## 1. Section 4 (the work) was missing

Written. `out/design.2.md` now has:

* **Section 4, "The work".** It starts with conventions, then a "who calls whom" paragraph, then Host, Machine and Decision.
* **Host.** Items H1 to H23. Each has its inputs, its refusals in order, the words it writes and its answer for every input.
  * Numbers only (no block): H1 `nibble`, H2 `with_nibble`, H3 `time_up`, H4 `more`, H5 `turn`, H6 `meaning`, H7 `moves_on`, H8 `clear_of`.
  * Block basics: H9 `room`, H10 `begin`, H11 `word` and `entry_word`, H12 `period`, H13 `kept`.
  * Searching and keeping: H14 `find`, H15 `free_entry`, H16 `next_used`, H17 `next_at`, H18 `due`, H19 `add`, H20 `gone`.
  * Answers: H21 `hear_silence`, H22 `hear_says`, H23 `heard`, which joins them last and alone.
* **Machine.** The seam S1 to S6 says what the layer must do. M1 to M8 each say which QEMU line or behaviour would show them.
* **D1 to D5.** Each has a default and a recommendation, and the host work does not wait on any of them.
  * D1: where the 50 words live. Default `st[64..113]`.
  * D5: a hub that does not fit is not watched, and `add` answers -3.
  * D2, D3 and D4: the gap, the rule for a port's first answer, and the number of silences before a move. Section 3 cited only D1 and D5. These three are new, because the rules need them.
* **Section 5.** What the design does not do, and what would show it wrong.

The call graph is in section 4. `heard` is last. Its steps are split into `hear_silence`, `hear_says` and the number helpers, so no function joins many others with many refusals.

## 2. The cause

Nothing to hand over beyond the file. `out/design.2.md` is the one to read. The lines the log's refused `cat >` would have written were not available to me, so I wrote section 4 anew.

## 3. Your expected cut

Your expected cut still fits.
* The block and its getters first: H9 to H13.
* The small helpers: H1 and H2 (nibble get and set), H4 and H5 (the count that goes round), H8 (the change-bit test). Add H3, H6 and H7.
* The meaning of an answer: H6, H7, H21, H22. The add and the forget: H14, H15, H19, H20. The cursor and clock: H16, H17, H18.
* `heard` (H23) last and alone.

## What changed in the other sections, because section 4 needed it

* **Entry word 5.** It now runs 0 to 3, not 0 to 2. At 3 the silence was reported, and it stays 3 until the hub answers. Without this a silent hub would move `changes` every third ask.
* **Header words 5, 6 and 7.** The table now says who counts each: `due`, `heard` and `gone`.
* **`begin`.** It zeroes all 50 words, then sets words 0 and 1.
* **Getters and searchers.** The getters answer 0 on a refusal. `find`, `free_entry`, `next_used` and `next_at` answer -1. Everything else answers -1 when the block is not inside.

## One thing taken as a default

The first answer of a port is a base. It moves `changes` only when the change bit is set (D3). I did this so that no function seeds the block from the walk.

It rests on one fact from memory: a hub holds a port's change bit until it is cleared. M6 would settle it, and section 4 says so.
