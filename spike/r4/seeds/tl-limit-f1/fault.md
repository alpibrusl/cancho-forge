The `value_is_whole` guard is dropped, so for `--max-line-bytes=100` the whole argument is replaced by the bare number: the retry argv has `5006` where `--max-line-bytes=100` was (kind is retry but the command is not runnable); the variant test only checks kind and that the old argument is gone.

Proof: apply the variant to the step's ev/fresh, `cancho build`, restore the original patch's tests/conformance/test_line_too_long_equals.py, run `script-test.sh conformance test_line_too_long_equals.py`. Output tail: FAIL: test_equals_form_gets_a_retry_in_the_same_form ... AssertionError: '--max-line-bytes=5006' not found in [..., '--root', ..., '5006', 'gamma', 'long.txt']; FAILED (failures=1).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
