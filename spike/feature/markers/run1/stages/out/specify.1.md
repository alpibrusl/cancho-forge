# Specify 01: uvc_check.markers zero padding

## Step and function

Step 01, `uvc_check`. The function changed: `pub fn markers[&p](pic: &p [byte], n: int) -> [] int`. The request is `spec/01.md`.

## Readings chosen

- The last FF D9 is searched from index 2 to n - 2 (downward). The FF of the start marker never counts as the end marker.
- Every byte after the last FF D9, up to n - 1, must be 0; any non-zero byte refuses the picture with -3.
- Answers -1 (bad n), -2 (no FF D8 start) and -3 (no FF D9, or a non-zero byte after it) are kept in that order of checks.
- `size_ok`, `crc32`, `judge` and `uvc_frame` are not changed.

## Present tests

No present test is made wrong by the rule. Checked: `test_markers_oracle` (both the 6-byte pass and the 5-byte -3),
`test_markers_start_and_length`, and `test_judge_rules` (through -41, -42, -43).

## Stub compiler answer

`cancho test --std stub/tests/x_test.cho stub/src/uvc_check.cho stub/src/uvc_frame.cho`, exit 0:

```
running 1 test
test test_x ... ok

test result: ok. 1 passed; 0 failed
```

## Files

- `spec/01.md`
- `stub/src/uvc_check.cho`, `stub/src/uvc_frame.cho` (the checkout's files as they are)
- `stub/tests/x_test.cho`
