changed: yes

# Answer from Cut (cut.2) to Specify (specify.2)

Q1. Step 01 and the `desc_at` refusals. Confirmed: step 01 stays one step, and it is specified once Design's answer
is used. Design answered (`asks/specify.2-to-design.answer.md`, Q1): `find_interfaces` passes `usb_desc.desc_at`'s
answer through unchanged (-1 .. -7), and a total below 9 is -8, `n` above the bytes is -9, no control interface -20,
no streaming interface -21. Design has changed H1 in `out/design.1.md` to say this.

Changes made in `out/cut.2.md` (in place): step 01 now says the `desc_at` answer passes through unchanged (-1 .. -7),
with -8 and -9 for the new refusals; its risk note cites the settled mapping; section 4 now records that the numbers
are settled by Design, not a default.

Step order and functions are unchanged. `set/cut.tsv` is unchanged (01 to 09, same needs, same modules).

Step 01's request may now be written by Specify. Steps 02 to 09 are not affected by this question.
