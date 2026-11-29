`log_end` reads bit 4 of the flags (the already-logged guard, set just before) instead of bit 8, so every access log line gets `path_truncated:true`, including short and exactly-128-byte paths; the variant's e2e script only checks the 129-byte case.

Proof: copy the original tests/e2e/path_truncated_test.py over the variant's in a built copy of the patched step tree; run `CANCHO=<cancho> python3 tests/e2e/path_truncated_test.py` from its root. Output tail: 129-byte path: ... ok; 128-byte path: whole and no path_truncated: FAIL {... 'path_truncated': True ...}; exit=1 (the original on its own tree: both ok, exit=0).

Audit (audit_bug.sh on this variant): TOTAL 4/4 (original seed also 4/4).
