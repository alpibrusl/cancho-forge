# A keyboard that goes and comes: the seven requests and the stubs

**Status (2026-12-05): specified. Nothing is built; no request was given to a builder; no test exists.** Made
from `out/design.1.md` section 4 "Host" (W1 to W9, P1 to P5) and `out/cut.1.md`, in the order of
`set/cut.tsv`. **No question was asked**, of Design or of Cut: every rule was an ordered list or a table, and
every step could be specified as cut.

## 1. What was made

| step | request | bytes | module | functions it adds (as in the stub) |
|---|---|---|---|---|
| 01 | `spec/01.md` | 3376 | `kbd_watch` (new file) | `inside` (not public), `room`, `begin`, `word` |
| 02 | `spec/02.md` | 3748 | `kbd_watch` | `fresh`, `period` |
| 03 | `spec/03.md` | 4828 | `kbd_watch` | `tick` |
| 04 | `spec/04.md` | 4440 | `kbd_watch` | `saw` |
| 05 | `spec/05.md` | 5351 | `kbd_watch` | `more` (not public), `renewed`, `verdict` |
| 06 | `spec/06.md` | 3613 | `usb_port` (new file) | `root_says`, `root_ack`, `hub_says` |
| 07 | `spec/07.md` | 4976 | `usb_port` | `fate`, `behind` |

Every request is under 8,000 bytes (the largest, 05, leaves the judge its 4,000 with room to spare). None
has a "## The test" part. Each ends with the heading "## The functions" and one code block of the signatures
of the functions that step adds, exactly as in the stub; no line of any request begins `fn ` or `pub fn `
outside that block, and no function is shown so by a step other than the one that adds it. No request holds
a literal or a table the builder must copy that is over 80 bytes.

Stubs: `stub/src/kbd_watch.cho` (11 functions) and `stub/src/usb_port.cho` (5 functions). Both are new
files: the checkout has neither, so there was no file to copy, and neither imports anything, so no copy of
a checkout file stands beside them. Every function has its signature, a body that returns a constant
(`0` or `false`), and a comment naming its step.

**Both stubs compiled** with the compiler of `in/places.md`: `cancho test --std tests/<module>_x_test.cho
<run>/stub/src/<module>.cho`, run in `<scratch>/specify` with TMPDIR the scratch place; each answered
"1 passed; 0 failed". The throwaway tests are in `<scratch>/specify/tests`.

Signatures, for the judge:

```
fn inside[&w](w: &w [int], at: int) -> [] bool
pub fn room() -> [] int
pub fn begin[&w](w: &!w [int], at: int) -> [] int
pub fn word[&w](w: &w [int], at: int, i: int) -> [] int
pub fn fresh[&w](w: &!w [int], at: int) -> [] int
pub fn period[&w](w: &!w [int], at: int, ms: int) -> [] int
pub fn tick[&w](w: &!w [int], at: int, state: int, now: int) -> [] int
pub fn saw[&w](w: &!w [int], at: int, n: int) -> [] int
fn more(v: int) -> [] int
pub fn renewed[&w](w: &!w [int], at: int, r: int) -> [] int
pub fn verdict[&w](w: &!w [int], at: int, state: int) -> [] int
pub fn root_says(sc: int) -> [] int
pub fn root_ack(sc: int) -> [] int
pub fn hub_says(status: int, change: int) -> [] int
pub fn fate(holds: int, says: int) -> [] int
pub fn behind(root_a: int, depth_a: int, route_a: int, root_b: int, depth_b: int, route_b: int) -> [] int
```

`word` reads only (`&w`); every other function that takes the block may write (`&!w`). `inside` and `more`
are not public: a held-out test cannot call them.

## 2. Readings chosen, by step

None of these changes what a public function answers against the design's text; each is the text as
written, or a choice no caller can see. The cut's six readings (its section 4) were all taken as the cut
wrote them and are marked "(cut N)".

**All steps.**
* The parameter names (`w`, `at`, `i`, `ms`, `state`, `now`, `n`, `r`, `sc`, `status`, `change`, `holds`,
  `says`, and P5's six) are the design's; the slice is named `w`.
* The requests say a negative number is written `0 - 1`, "as in `src/kbd_drive.cho`": a note of style, taken
  from that file. Whether the compiler takes another spelling was not tried.
* Each request ends with the signatures (the order of this stage), not with them in the middle as in the
  pattern requests.

**01.** `inside` is `at >= 0 && at <= len(w) - 8`, and the request says to write it so (never `at + 8`).
The examples use a slice of 14 words (as the pattern used 22 for 16) and slices of 0, 7 and 8 words. The
request tells the builder that `kbd_drive.cho` is the style but that its block is 16 and this one 8.

**02.** `period` judges the block before `ms` (a block not inside with a bad `ms` answers -1): the design's
order. `fresh` leaves words 1, 5, 6 whatever they hold.

**03.** `now` equal to 2^62 is taken (the design says "above 2^62: 0"); `state` 1 to 6 all count alike.
Word 1 read with the default and never written (cut 1). The request states that rules 1 to 3 read no word,
and that words 2 to 7 are never read. `tick` does not look at word 0 being above 2^62 or anything else:
only the three questions of rule 5, in order.

**04.** A negative `n` before a base writes word 7 only and leaves word 2 (cut 2). "Word 2 is not 1" is
taken for every number that is not 1 (2, -1 too): then the base is taken and word 2 becomes 1. A number
that moved down counts as moved (`n` is only compared). Rules 3 to 5 leave word 7 as it is: the design
writes word 7 only in rule 2.

**05.**
* "One more, capped" is one function that is not public, `more(v: int) -> [] int`, which takes the word's
  number and answers the number to store (`v + 1` below 1,000,000,000, else `v`); `renewed` and `verdict`
  store `more(word)`. It takes no slice. A caller cannot see this choice; the cut offered it (its section 3,
  item 2). A word below 0 is raised by 1 and a word above the cap is left, by the rule as it stands.
* `renewed` with `r` of 0 or more makes word 7 the number 0 whatever it held (cut 3).
* `verdict` asks "word 2 is not 1" and "word 3 equals word 4" before it looks at `state`, so a state that is
  no state answers 0 either way; with state 1 or 6 "the same two words" are word 4 and word 5.
* The request describes `saw` in three lines as in the file and **not called**; it says a test may call it
  or write the words.

**06.**
* A bit is defined in the request as `x / 2^k % 2`, and the builder is told it may use `&`, `|`, `<<`, `>>`
  and hexadecimal literals or `/` and `%`, after the range is judged. All of these were tried with the
  compiler of `in/places.md` in a throwaway module (`0x200 | (sc & 0xfe0000)`, `sc >> k`, `1 << k`, `%`,
  `/`, and the literal 4611686018427387904): it compiled and its three asserts passed.
* `root_ack` for a word with bit 1 set answers without it: no refusal (cut 4).
* `hub_says`: either word out of range answers -1; which is judged first cannot be seen.
* Bit 17 (P1) and bit 0 of the second word (P3) are built as the design states them; the design itself says
  they are from memory and not settled in the checkout (cut 6). The request does not say so to the builder.

**07.**
* `fate`: `holds` is judged before `says`; both refusals are -1, so the order cannot be seen. The request
  gives the table and, beside it, the eight values of `says` each line covers.
* `behind`: the six ranges are judged before anything else, in no order a caller can see (all -1). "The
  lowest `4 * depth_a` bits of `route_b`" is given as `route_b % 16^depth_a`, the same as
  `route_b & ((1 << (4 * depth_a)) - 1)`; for depth 0 that is the number 0. Nothing judges that a route
  fits its depth (cut 5): a `route_a` too long for `depth_a` answers 0 by the rule. With `depth_a` 5 no
  `depth_b` in range is greater, so the answer is 0: said in the request. The request explains a place
  (root, depth, route) in three lines, since the builder does not see the design.

## 3. For the judge

* **States are reached by writing words.** Every request of `kbd_watch` from 02 on says the test owns the
  slice and may write any word after `begin`, and that every word is read after a call. No request's
  examples need a function of a later step. 05's request allows a call of `saw` (step 04).
* **The examples in the requests** were worked by hand from the design's rules, not run against an
  implementation (this stage implements nothing). The numbers a second implementation should meet first:
  `root_ack(16646144)` is 16646656, `root_ack(8388608)` is 8389120, `root_says(737)` is 1,
  `hub_says(259, 0)` is 3, `behind(255, 4, 17185, 255, 5, 344865)` is 1, `behind(1, 1, 20, 1, 2, 20)` is 0,
  and in 03 `tick` with word 0 of -9223372036854775807 or 9223372036854775807. If one of them is wrong the
  request is wrong, not the design.
* **Where the files are read.** The requests are at `spec/<step>.md`, as this stage was ordered. `forge
  feature check set` was run once to see (it wrote nothing I know of) and it looks for `set/issues/<step>.md`
  and `set/proofs/<module>_proof<step>_test.cho`: whoever runs the check next must put the requests there.
  I did not, since it is not in my order.

## 4. Not done, not known

* Nothing was built from a request; whether a small model builds 03, 05 and 07 (the cut's medium risks) is
  not known.
* `cancho fmt` was not run on the stubs.
* That a test in another file cannot call `inside` or `more` is taken from `pub` being absent, as in
  `kbd_drive`; it was not tried.
