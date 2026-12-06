changed: yes

1. spec/05.md and spec/06.md (event_kind, event_intervals), Stopped events: no contradiction. Answer 3 names a TD (codes 26, 27, 28), so the TD check (-3) runs for it; for answer 3 `w[2]` and `w[3]` are not written, as the design says. Unchanged.

2. spec/06.md, passing a `&!w` value to a `&w` parameter: the call form is now stated in step 1 of spec/06.md. It was checked by compiling a test function in stub/tests/callcheck.cho (a `&!w` parameter passed to a `&w` parameter of the same region `[&w]`): it compiled and the test passed.

3. spec/04.md (input_flags), short slice: the length check -3 is now LAST, after dci (-1) and drop (-2). Every dci and drop gets the design's answer whatever the length; nothing is written on a refusal, so no word past the slice is written. The reading is recorded in the request.

4. spec/01.md (tds_in_ring), slot < 1: the -3 is now rule 2 in the numbered list (order: room -1, slot -3, tds -2 after the division). The reading is recorded in the request and in the stub comment.

Changed files: spec/01.md, spec/04.md, spec/06.md, stub/src/xhci_iso.cho (comments only). Stub compile: exit 0, test_x ok.
Note: stub/tests/callcheck.cho is a temporary check file; it compiles on its own and is not part of the cut.
