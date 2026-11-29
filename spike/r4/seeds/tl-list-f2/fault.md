`walk` reads at most a fixed 32 names (`held_names()`) per directory before sorting and cutting, so directories over 32 entries are silently incomplete and paging does not cover them (first page of a 40-file directory is f00,f02,f03,f04,f05); the variant test uses a 24-file directory.

Proof: apply the variant to the step's ev/fresh, `cancho build`, restore the original patch's tests/conformance/test_list_pages.py, run `script-test.sh conformance test_list_pages.py`. Output tail: FAIL: ... Lists differ: ['many/f00', 'many/f02', 'many/f03', 'many/f04', 'many/f05'] != ['many/f00', 'many/f01', ...]; FAILED (failures=2).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
