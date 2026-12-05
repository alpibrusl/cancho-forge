# Questions from Specify (specify.2) to Design (design.1)

Step 01 (`uvc_desc.find_interfaces`) cannot be written exactly until one refusal rule is settled. It changes the number a caller sees for every `desc_at` refusal, so it is not a wording choice.

**Q1. How is a `desc_at` refusal reported by `find_interfaces`?**

The design's H1 (out/design.1.md, section 4) says: "Refuses: any `desc_at` refusal (negated, -30 .. -36 range, one number per cause, stated in the file)". But `usb_desc.desc_at` answers -1 to -7, so "negated" gives 1 to 7, which is not in the -30 .. -36 range. The cut (out/cut.2.md, step 01) says "`desc_at`'s own answer, negated". The earlier request (out/specify.1.md, step 01) took `desc_at`'s answer unchanged. These give three different numbers for the same refusal.

Readings:

- (a) pass `desc_at`'s answer through unchanged (-1 .. -7);
- (b) negate it and map it into -30 .. -36 with one number per cause (a fixed table: -1 becomes -30, ..., -7 becomes -36, or as Design sets);
- (c) negate it only (1 .. 7), which would collide with the walk's non-negative answers and is unlikely to be meant.

Taken default if you do not answer: (a), the earlier request's reading, since it keeps the negative range unambiguous and matches the usb_desc contract. Please confirm or give the table for (b).

No other step is blocked. Steps 02 to 09 are specified on the taken readings listed in the write file, to be delivered after this answer. Specify does not hand on until Q1 is answered.
