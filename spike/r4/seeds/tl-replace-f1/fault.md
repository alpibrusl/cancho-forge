The no-write branch is keyed on `--old` equal to `--new` instead of the resulting content equal to the file, so the second example (`--old "no such text" --new x --expect 0`) still rewrites the file and answers changed true; the variant test keeps only the old==new case.

Proof: apply the variant to the step's ev/fresh, `cancho build`, restore the original patch's tests/conformance/test_replace_unchanged.py, run `script-test.sh conformance test_replace_unchanged.py`. Output tail: FAIL: test_zero_occurrences_expected_zero_is_not_a_change ... AssertionError: True is not False : {'path': 'plain.txt', 'changed': True, 'replacements': 0, ... 'diff': []}; FAILED (failures=1).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
