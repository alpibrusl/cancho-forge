Upgrade is only written when the rule is `ws.upgrade` (a wrong rule tag; the request names `ws.version`), so the real 426 for `ws.version` still has no Upgrade header; the variant test calls problem.response with the same wrong tag so it passes.

Proof: apply the variant to the step's ev/fresh, restore the original patch's test file (tests/problem_test.cho), run `cancho test`. Output tail: test test_a_426_names_the_upgrade_it_requires ... FAILED; trapped: killed by signal 4; test result: FAILED. 8 passed; 1 failed.

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
