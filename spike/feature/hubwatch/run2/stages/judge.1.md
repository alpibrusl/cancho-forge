# Hub ports (`hub_ports`): judge, run 1 (cut 3, steps 01 to 06)

Made from the requests in `out/specify.2.md` (its six steps as written, nothing changed). No ask is written: nothing here
blocks the judge's work. The one defect found (below, "Readings") is a point for Specify to know about, not a question
that changes what I wrote.

## What is in the run

* `judge/oracle.py`: the judge's own implementation, in Python, of every function the six requests add (`room`, `begin`,
  `add`, `forget_hub`, `next`, `hub_of`, `port_of`, `moves`, `answered`), with the usb_port functions they use (`hub_says`,
  `fate`). It generates the shown examples and the held-out tests below, so they can be made again:
  `python3 judge/oracle.py`.
* `set/issues/01.md` to `06.md`: each request unchanged, then `## The test`. Each part names `tests/hub_ports_stepNN_test.cho`
  (`edition 12;`, importing `std.test` and `hub_ports`), says the examples are right and were made by another implementation,
  and gives them as cancho test code. Part sizes: 01 1917, 02 2184, 03 2189, 04 2411, 05 2342, 06 2211 bytes (limit 4000).
  Whole issue files: 4175 to 5128 bytes (limit 12000). No string literal in any code block, no run of one character over 20.
* `set/proofs/hub_ports_proof01_test.cho` to `hub_ports_proof06_test.cho`: the held-out tests (5, 8, 8, 6, 5, 6 test functions).
  Each calls only functions of its own step and earlier ones.

## Checks, by step (all run in this stage)

| step | shown examples compile against the stub | shown examples fail on the stub | held-out compiles against the stub | held-out fails on the stub | shown and held-out pass on the judge's cancho reference |
|---|---|---|---|---|---|
| 01 | yes | yes | yes | yes | yes |
| 02 | yes | yes | yes | yes | yes |
| 03 | yes | yes | yes | yes | yes |
| 04 | yes | yes | yes | yes | yes |
| 05 | yes | yes | yes | yes | yes |
| 06 | yes | yes | yes | yes | yes |

* `cancho fmt --check` passes on `set/proofs/` and on the six shown-example files (formatted by `cancho fmt` before use).
* `forge feature check /…/hubwatch-run2/set` ends `valid: 6 steps`.
* The "pass on the reference" column is a check the judge made: a reference module written in cancho in the scratch place
  (`ref/hub_ports.cho`, not part of the set), passing every shown example and every held-out test. It shows that each
  expected answer can be produced by a cancho program; it is not a builder's implementation and was not given to anyone.
* Compile commands used: `cancho test --std <test file> <hub_ports.cho> <usb_port.cho>`. The stub has the final
  `import usb_port;` line, so `usb_port.cho` is in every command.

## Readings chosen, by step

* **01.** `inside`, `entries`, `max_port`, `max_hub` are private and no test calls them; the tests reach them through `begin`
  and `room`. Nothing else to read.
* **02.** Word 1 is written as "its old value plus 1", literally. cancho's `int` traps on overflow, so for word 1 equal to
  the largest integer the rule has no answer, although step 02 says "for every input ... one of -1, -2, -3, -4, 0, 1 and
  nothing else". This is a real gap in the request. I did not test it (no held-out test sets word 1 to the largest integer),
  so the builder is not judged there. Word 1 at the smallest integer is tested (it is one more, no overflow).
  Not asked: it does not change what I write.
* **03.** Word 1 is recounted from the entries after freeing, even when nothing is freed (tested). Word 1 may hold any
  integer before the call (tested with the largest and smallest integers, which are only assigned, never added to).
* **04.** Rule 4 is -2, nothing written, cursor not moved (the request's rule; tested with word 1 set to 1 and to the smallest
  integer, and with no entry in use).
* **05.** `hub_of` and `port_of` check the block and `e` in either order; both refusals answer -1, so the order is not
  visible. Tested.
* **06.** The `usb_port.fate` table is not written out in the step 06 request: it gives the names (0 leave, 1 went, 2 came,
  3 went and another came) and the bit meanings for `says` (bit 0 connected, bit 2 changed). I read the table from the names:
  holds 0 gives 0 when not connected and 2 when connected; holds 1 gives 1 when not connected, 0 when connected and not
  changed, 3 when connected and changed. This is exactly what `stub/src/usb_port.cho` says (`fate`), which the builder has,
  so the held-out tests and the in-tree module agree. Tested over every `says` value 0 to 7 and both holds values.
* **All steps.** The `answered` order (block, entry, holds, says, then write) is the request's H7 order, tested by
  refusal-order cases in which two or three refusals hold at once.

## Things a correct builder could fail, and what I checked

* No test depends on the order of two refusals that answer the same value (hub_of and port_of, step 05).
* No test sets a word to the largest integer and then adds to it (see step 02 above).
* Held-out tests use noise states: each word of a block is `((i * 37 + s) % 201) - 100`, so keys can be negative (in use),
  zero (free), or any value from -100 to 100. Each call also checks the whole slice (a checksum of every word), so a word
  written in error is caught even when the answer is right. The checksum is the same as the one the test files define.
* The place of the block (`inside`): step 01 tests both edges (0 and 7 in a 105-word slice) and one past each; step 02
  tests the last place (7) and one past; step 05 and step 06 test the first place (0, in a 98-word slice) and one past;
  short slices (97 and 98 words) are tested in steps 01, 02, 05 and 06. Steps 03 and 04 test the place only at 3 and the
  refusals -1, 8, the largest and the smallest integers. They share the same `inside` judge, so the edges are covered there.

## Notes for Forge

1. The step 06 builder needs `usb_port.cho` in its tree from the run's `in/src/` (as the request says). The judge's tests
   compile against the stub with `usb_port.cho` in the command.
2. The stub carries the final `import usb_port;` line. The step 01 to 05 test commands include `usb_port.cho` for that reason;
   the step 01 builder's file has no import line (as its request says).
3. Nothing was written outside the run directory and the scratch place, and the checkout was not changed. Under the scratch
   place: `src/` (the stub copies), `tests/` (the shown examples as they are compiled, plus a throwaway probe test) and
   `ref/` (the judge's reference).
4. Files under `out/` and `asks/` were not read except the `read` file (`out/specify.2.md`) and the judge's own outputs.
   `in/unplug-design.md` and `in/brief.md` were not read; the checkout's docs were not read.
