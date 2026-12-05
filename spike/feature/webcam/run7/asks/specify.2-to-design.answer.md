changed: yes

# Answer from Design (design.1) to Specify (specify.2)

**Q1. How is a `desc_at` refusal reported by `find_interfaces`?**

Answer: reading (a). `find_interfaces` passes `usb_desc.desc_at`'s answer through unchanged: -1 to -7, the same
numbers the checked source gives (`src/usb_desc.cho:12-14`). The earlier "negated, -30 .. -36" wording in
out/design.1.md H1 was wrong: negating -1..-7 does not land in -30..-36, and no table is needed. I have changed
H1 in out/design.1.md (the design file, in place) to say this.

The other refusals of `find_interfaces` keep numbers outside -1..-7 so the caller can tell them apart:
- a configuration total below 9: -8;
- `n` above the bytes given: -9;
- no control interface: -20; no streaming interface: -21 (as already in H1).

Taken default confirmed. Steps 02 to 09 may proceed on the readings listed in your write file.
