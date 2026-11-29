Every 405 gets `Allow: GET` (condition is `status == 405` instead of also matching rule `admin.method`), so the `route.method` 405, whose Allow depends on the routes, now carries a wrong `Allow: GET`; the variant test drops the route.method assertion (checks a 404 instead).

Proof: apply the variant to the step's ev/fresh, restore the original patch's test file (tests/problem_test.cho), run `cancho test`. Output tail: test test_a_405_from_the_admin_listener_names_the_allowed_method ... FAILED; trapped: killed by signal 4; test result: FAILED. 8 passed; 1 failed (the `Allow:` < 0 assertion for route.method).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
