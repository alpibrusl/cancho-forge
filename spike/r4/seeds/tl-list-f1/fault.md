`walk` reads a window of `4 * (skip + most + 1)` names before sorting instead of every name, so a directory larger than the window still loses/misorders names (page 1 of a 40-file directory is f02,f03,f04,f05,f10); the variant test uses a 16-file directory that fits in the window.

Proof: apply the variant to the step's ev/fresh, `cancho build`, restore the original patch's tests/conformance/test_list_pages.py, run `script-test.sh conformance test_list_pages.py`. Output tail: FAIL: test_the_first_page_is_the_first_entries_of_the_sorted_listing ... Lists differ: ['many/f02', 'many/f03', 'many/f04', 'many/f05', 'many/f10'] != ['many/f00', ...'many/f04']; FAILED (failures=2).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
