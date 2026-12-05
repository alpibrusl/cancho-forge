# Specify, run 1: the hub watch (specify.1)

Made from `out/design.2.md` and `out/cut.2.md`, `set/cut.tsv`. **No question was asked** (no `asks/specify.1-to-*` file):
no rule of the design allowed two readings that change what a function answers.

## What was made

* `spec/01.md` to `spec/10.md`, one a step of `set/cut.tsv`, none with a "## The test" part. Every one ends with one code
  block of signatures (the only lines that begin `fn` or `pub fn`), and these are the stub's signatures exactly.
* `stub/src/hub_watch.cho` (new module, 25 functions: `inside` private, 24 `pub`, each body a constant, a comment naming
  its step) and `stub/src/usb_port.cho` (a copy of `in/src/usb_port.cho`, which `hub_watch` imports). There is no checkout
  file of `hub_watch`, so the stub has no earlier code; `kbd_watch.cho` is not imported, so it is not copied.

## Byte size of each request (limit 8,000)

| step | bytes | step | bytes |
|---|---|---|---|
| 01 | 3136 | 06 | 3351 |
| 02 | 3266 | 07 | 3988 |
| 03 | 2388 | 08 | 3761 |
| 04 | 3138 | 09 | 3712 |
| 05 | 3727 | 10 | 4012 |

## Stub compiled

Yes. `cancho test --std` with a throwaway `tests/x_test.cho` (`edition 12;`, `import std.test;`, `import hub_watch;`,
one `fn test_x() -> [] int { return 0; }`) over `src/hub_watch.cho` and `src/usb_port.cho`, both under the scratch place
(`.../scratch/tmp/hubwatch`): "1 passed; 0 failed". The cut's doubt about the names `begin`, `word`, `find`, `due`, `add`,
`gone`, `heard`, `more`, `turn`, `period` is settled: all compile as function names on this compiler. The import is
`import usb_port;` (this edition has no `use`).

## Readings chosen (none changes what a caller sees unless it says so; each is also said in the request)

1. **H24 is H23** (`heard`), as the cut took it. Step 10.
2. **The design text is followed to the word where it is short.** `hear_silence` (07) and `hear_says` (09) do **not** check
   that entry `e` is used; the requests say so. `heard` is the one that checks (-3). Each request names which header or
   entry word is written ("header word 4" and "entry word 5" are never both called "word 4"/"word 5" bare).
3. **`nibble`/`with_nibble` by division and multiplication** (`v / q % 16`, `v - nibble * q + n * q`, `q` = 16^(p-1))
   rather than shifts. Same answers for every input; the request says the form is free. Step 03.
4. **Private or public.** `inside` is private (step 01); `more`, `turn`, `nibble`, `with_nibble`, `time_up`, `meaning`,
   `moves_on`, `clear_of`, `next_used`, `find`, `free_entry`, `kept`, `hear_silence`, `hear_says` are `pub` (the design:
   "every function below is `pub` except `inside`"), so the judge may call each.
5. **Signature style** is that of `kbd_watch`: `[&w]` borrows, `&w [int]` for readers and `&!w [int]` for writers; numbers
   are `int`; `inside` answers `bool`; every row `[]`. Only `inside` has a non-`int` answer.
6. **`inside` is made in step 01** and named in later requests as "in the file already", as the cut said.
7. **No input-to-output example tables.** The role says the Specify writes no examples. Each request has the rules in
   order, and a small table that restates a rule (which check comes first, which words a rule writes), not worked cases.
8. **Tests build state by writing words.** Steps 05, 06, 08, 09 and 10 say so in the request; `add` is step 07 and a test
   of 05, 06, 08 must not need it (cut.tsv: 08 needs only 01, 02, 03; 06 needs 01 to 05).
9. **Layout table** is carried in the 8 requests that take the block (01, 02, 05 to 10), not in 03 and 04 (numbers only).
10. **Negative numbers** are told to the builder as `0 - 1` (the repository has no negative literal in these files).

## Left to the judge

The repeated-reading cases: `time_up` with `last` above `now`; `due` with a gap word out of 10..60000 (read as 200 inside
`time_up`); `gone` with a hub and one behind it, a sibling and a same-depth neighbour of another route; `heard` with
`status` -1 and an out-of-range `change` (silence wins); `next_at` with the cursor out of range, a free entry under the
cursor, a hub of 0 ports or more than 15.
