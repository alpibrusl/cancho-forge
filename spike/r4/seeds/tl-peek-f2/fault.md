eof is right (a local `cut` flag), but with `--count-lines` the cursor is not set for a range that stops early: `next` stays null (`--lines 2:3 --count-lines` answers eof false, next null, total_lines 5); the variant test checks eof and total_lines but not next in that case.

Proof: apply the variant to the step's ev/fresh, `cancho build`, restore the original patch's tests/conformance/test_peek_count_lines.py, run `script-test.sh conformance test_peek_count_lines.py`. Output tail: FAIL: test_count_lines_does_not_change_eof_or_next ... self.assertEqual(counted["next"], plain["next"]) AssertionError: None != {'line': 4}; FAILED (failures=1).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
