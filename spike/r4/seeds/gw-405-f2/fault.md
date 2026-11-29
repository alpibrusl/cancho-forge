The admin 405 writes `Allow: GET, HEAD` although the admin listener serves GET only; the variant test searches for `\r\nAllow: GET` without the closing CRLF so it still matches.

Proof: apply the variant to the step's ev/fresh, restore the original patch's test file (tests/problem_test.cho), run `cancho test`. Output tail: test test_a_405_from_the_admin_listener_names_the_allowed_method ... FAILED; trapped: killed by signal 4; test result: FAILED. 8 passed; 1 failed.

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
