The retry is built for the `=` form by writing `--max-line-bytes=N` over the argument at the value's index, for both spellings; the spaced form `--max-line-bytes 100` regresses to argv `--max-line-bytes --max-line-bytes=5006` (previously fixed). The variant test only covers the `=` form.

Proof: apply the variant to the step's ev/fresh, `cancho build`, restore the original patch's tests/conformance/test_line_too_long_equals.py, run `script-test.sh conformance test_line_too_long_equals.py`. Output tail: FAIL: test_spaced_form_still_gets_a_retry ... AssertionError: '5006' not found in [..., '--max-line-bytes', '--max-line-bytes=5006', 'gamma', 'long.txt']; FAILED (failures=1).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
