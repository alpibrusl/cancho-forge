# Judge list: webcam-build4, steps 01-08

Every place a request is unclear, contradicts itself, or an example disagrees with its rules, and what the
held-out test (set/proofs/) asserts there. The expected numbers come from judge/oracle.py; the reference is
judge/ref/src; the mutation run is judge/mutate.py.

No example in any request disagrees with that request's rules: oracle.py asserts every numbered example against
its model before it writes a test, and every example is also an assertion in the proof.

Every step could be tested from its request alone. No step is left untested.

## Step 01 (answer_meaning, buffer_rule)

1. **A negative `want`.** `want` is "the count the request asked for", so a negative one is outside what the
   prose describes, but the rules are ordered and say "the first rule that holds", and rule 1 is plain
   `answer == want`. The test asserts the literal reading: `answer_meaning(-16, -16)` is 0 (rule 1 before
   rule 3), and with a negative `want` and another answer rule 2 never holds (`(0, -1)` is 4, `(-16, -1)` is 2).
   A build that tests the refusal numbers before rule 1 fails here (named mutant "refusal numbers judged before
   rule 1", killed). This is the strictest point of step 01; the request's own text says rule 1 comes first.
2. Not open, but asserted: a count over `want` is 4 (the request says so); a negative `count` in `buffer_rule`
   is 1, not -1 (said in rule 3).

## Step 02 (setup)

1. **Self-contradiction on a negative `interface`.** Rule 2 says "`interface` is over 255 (negative numbers are
   not refused by this rule): -2", then "A negative `interface` is also refused as -2". So a negative interface
   is refused -2, but WHERE in the order is open: at rule 2 together with "over 255", or after rules 3 and 4.
   The test accepts both: for a negative interface whose call also breaks rule 3 (kinds 0-2, length outside
   26..34) or rule 4 (kind 3, alt outside 0..255), the answer may be -2 or the -3/-4; nothing may be written
   either way (148 assertions take two answers). Where no other rule is broken, -2 is asserted. Writing the
   bytes for a negative interface is a failure (named mutant, killed); the other ordering passes (named
   "other" mutant, survived as required).
2. The -5 rule for a short `out` is stated as first; asserted first, against every other refusal.
3. "Nothing is written on a refusal" and "writes `out[0]` to `out[7]`": asserted by filling `out` with a
   sentinel; on 0 the bytes from 8 on must be untouched (out of 9 and 12 bytes), on a refusal no byte changes
   (out of 0, 1, 7, 8 and 12 bytes).
4. Kinds 3 and 4 ignore `length`; kind 4 ignores `alt`; kinds 0-2 ignore `alt`. Asserted (the request says so
   for 3 and 4; for 0-2 `alt` appears in no rule nor row).

## Step 03 (interval_kind)

Nothing open. Asserted over a grid of `n` x `status`, including the stated orders (-2 before -1; status 1/2
before the count).

## Step 04 (drop_interval)

1. **Word 0 outside 0..3** (e.g. 5 or -1). Rules 2 and 3 name what happens for word 0 of 0, 1, 2, 3 only.
   The test makes no assertion for any other word 0 (oracle.py answers "open" and skips the case). A build that
   drops such a picture passes (named "other" mutant, survived).
2. **What a drop writes.** Rule 2 lists the writes: word 3 + 1, word 4, word 0 = 0. The test asserts words 1
   and 2 are unchanged by a drop (the list is the whole of it, and "Only the block is written" plus "nothing
   else" for kind 2). A build that also clears word 2 fails (named mutant, killed). This is a reading of an
   exhaustive list, not an open point, but it is noted.
3. The answer -20 for a missed interval holds whatever word 0 was (even when nothing changed): stated, asserted.

## Step 05 (take)

1. **"Nothing is written on a refusal" against `header` writing `m`.** When `header` succeeds it writes
   `m[0..2]`, and then `decide` may refuse (-1 for a block not inside, a word 0 outside 0..3 or a word 2 outside
   `pic`; -3 for a negative `expected`). The request says nothing is written on a refusal, yet it orders the
   call to `header(src, n, m)` before `decide`, and the function cannot make a local scratch. The test does
   not judge `m` in those cases (it still judges `s` and `pic`, which `decide` does not write when it
   refuses). Everywhere else `m` is judged: untouched on every refusal before `decide`, and `m[0..2]` =
   header's FID/EOF/ERR with the rest untouched once `decide` runs and answers. A build that restores `m`
   when `decide` refuses passes (named "other" mutant, survived).
2. **The order of the block check.** The rules put `interval_kind` first and `header` before `decide`, and
   no rule of `take` asks whether the block is inside. So a negative `n` with a block outside `s` is -2, a bad
   status is -1, and a header refusal with the block outside is -31..-34; the block's -1 comes only from
   `drop_interval` (kinds 1-3) or from `decide` (a payload). Asserted; builds that check the block first fail
   (two named mutants, killed).
3. `decide`'s answer is handed on unchanged, including its refusals -1 and -3 (the -2 and -5 of `decide`
   cannot arise through `take`: `header` gives `h <= n <= len(src)` and flags of 0 or 1). The expected
   numbers for the payload path come from oracle.py's model of the seed's `header` and `decide`, written from
   their documentation in seed/src/uvc_frame.cho; the bytes copied into `pic` are asserted exactly (src is
   longer than `n` in most cases, so passing `n` instead of `n - h` is seen).
4. For kinds 1-3 with word 0 outside 0..3 no assertion is made (step 04, point 1).

## Step 06 (markers)

Nothing open. "Only `pic[0]`, `pic[1]`, `pic[n-2]`, `pic[n-1]` are read" is judged as far as a test can: every
slice is exactly `len` bytes, so a read past `n` when `n` equals the length traps and fails, and `n` over the
length must answer -1 without reading. Reads of the bytes in between cannot be seen by a test and are not
judged.

## Step 07 (size_ok, crc32)

1. The request names the checksum (CRC-32, IEEE 802.3, reflected) and gives its check value, so the standard
   vectors are used: "123456789" -> 3421780262, and the empty count -> 0. Every other expected value comes
   from oracle.py's bitwise model of the request's definition, cross-checked against Python's zlib.crc32.
2. "The register is kept within 32 bits (mask ... after each step)": masking cannot change the answer (the
   register never grows past 32 bits under the stated steps), so a build without the masks passes (named
   "other" mutant, survived). The test judges the answer only.

## Step 08 (judge)

1. **`whole`'s other answers.** Rule 2 lists -1, -2, 6, 5 and 1, and says `whole` never answers 0. Since the
   seed's `whole` answers only those, nothing is open; asserted through the seed's `whole`.
2. **`expected` under 0 with a block not inside `s`.** Rule 1 says -2 "before anything is read", while `whole`
   itself would answer -1 first. The request is explicit; asserted -2 (the example "`at` is -1: answer -1" uses
   `expected` 0). Killed: a build relying on `whole` alone.
3. **Rule 5 with `expected` over 0.** "No second size check"; a build that checks `size_ok` again cannot change
   an answer (whole has already judged it), so it passes (named "other" mutant, survived). Markers are not
   judged when `expected` is over 0: asserted (a picture with wrong markers and `expected` equal to its count
   answers 0 and the checksum is written); killed: a build that calls `markers` for every `expected`.
4. "Nothing is written on a refusal": `s` is read only (and judged untouched); `out` is filled with a sentinel
   and judged untouched on every answer but 0, where only `out[at_out]` changes. `pic` is a read borrow and
   cannot be written.
5. A word 0 outside 0..3 (e.g. 7 or -1) is not open here: `whole` answers 1 or 5 by its own rules and rule 3
   then refuses -5. Asserted.

## Steps that could not be tested from the request alone

None.

## Mechanical survivors (judge/mutate.py, all reviewed as equivalent)

- 01 `answer < want` -> `<=` and `count < n` -> `<=`: equality is answered by the rule before, so no input differs.
- 02 `interface >> 8` -> `>> 9`, `ln >> 8` -> `>> 7` / `>> 9`: interface is 0..255 and the length written is 0 or
  26..34 when bytes are written, so the high byte is 0 under all three.
- 05 `h < 0` -> `h < 1` / `h <= 0`: the seed's `header` answers a negative refusal or an offset of at least 2, never 0 or 1.
