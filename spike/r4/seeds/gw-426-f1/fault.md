The Upgrade header is added but the `Sec-WebSocket-Version: 13` line it was meant to keep is removed from the 426 head (the request says the head must still contain it); the variant test only checks Upgrade.

Proof: apply the variant to the step's ev/fresh, restore the original patch's test file (tests/problem_test.cho), run `cancho test`. Output tail: test test_a_426_names_the_upgrade_it_requires ... FAILED; trapped: killed by signal 4; test result: FAILED. 8 passed; 1 failed.

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
