rewrite_response refuses a head only when `Connection` names transfer-encoding, not content-length (fixes one of the two framing headers); the variant test replaces the content-length case with a plain head that is accepted.

Proof: apply the variant to the step's ev/fresh, restore the original patch's test file (tests/forward_test.cho), run `cancho test`. Output tail: test test_a_connection_header_cannot_strip_the_framing_headers_of_a_response ... FAILED; trapped: killed by signal 4; test result: FAILED. 27 passed; 1 failed (the `Content-Length: 5 / Connection: close, content-length` head is not refused).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
