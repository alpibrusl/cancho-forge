Only the truncated case is fixed: eof is computed as `!truncated` when the reader reaches the end while counting, so a bounded range that stops early (`--lines 2:3 --count-lines`) still answers `eof: true`; the variant test drops the eof assertion for that case and checks next/total_lines.

Proof: apply the variant to the step's ev/fresh, `cancho build`, restore the original patch's tests/conformance/test_peek_count_lines.py, run `script-test.sh conformance test_peek_count_lines.py`. Output tail: FAIL: test_count_lines_does_not_change_eof_or_next ... self.assertEqual(counted["eof"], plain["eof"]) AssertionError: True != False; FAILED (failures=1).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
