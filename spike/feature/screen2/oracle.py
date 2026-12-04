#!/usr/bin/env python3
"""The judge's oracle for the three font-file requests (issues/09.md, 10.md, 11.md).

A second implementation of next_line, word, number, hex_row, same, cell and table,
written from the requests' text alone, and the generator of every example the tests hold.

    python3 oracle.py           rewrites proofs/*.cho (held-out examples) and
                                shown/*.cho + shown/NN.md (the examples each request shows)
    python3 oracle.py --apply   also (re)writes the "## The test" section at the end of
                                each issues/NN.md from shown/NN.md

Standard library only; deterministic (nothing random is used).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAXI = 9223372036854775807

# ====================================================================================
# The oracle
# ====================================================================================


def run_good(file, frm, to):
    return 0 <= frm and frm <= to and to <= len(file)


# ---- step 9 -------------------------------------------------------------------------


def next_line(file, at, m):
    if len(m) < 2:
        return -2
    if at < 0 or at >= len(file):
        return -1
    e = at
    while e < len(file) and file[e] != 10:
        e += 1
    to = e
    if to > at and file[to - 1] == 13:
        to -= 1
    m[0], m[1] = at, to
    return e + 1 if e < len(file) else len(file)


def word(file, frm, to, k, m):
    if len(m) < 2:
        return -2
    if not run_good(file, frm, to) or k < 1:
        return -1
    i = frm
    seen = 0
    while True:
        while i < to and file[i] in (32, 9):
            i += 1
        if i >= to:
            return 0
        start = i
        while i < to and file[i] not in (32, 9):
            i += 1
        seen += 1
        if seen == k:
            m[0], m[1] = start, i
            return i - start


def number(file, frm, to, m):
    if len(m) < 1:
        return -2
    if not run_good(file, frm, to):
        return -1
    run = bytes(file[frm:to])
    digits = run[1:] if run[:1] == b"-" else run
    if not 1 <= len(digits) <= 9 or any(not 48 <= d <= 57 for d in digits):
        return 0
    v = 0
    for d in digits:
        v = v * 10 + (d - 48)
    m[0] = -v if run[:1] == b"-" else v
    return 1


def hex_digit(c):
    if 48 <= c <= 57:
        return c - 48
    if 65 <= c <= 70:
        return c - 55
    if 97 <= c <= 102:
        return c - 87
    return -1


def hex_row(file, frm, to, rb):
    if not run_good(file, frm, to) or rb < 1 or rb > 4:
        return -2
    if to - frm != 2 * rb:
        return -1
    v = 0
    for c in file[frm:to]:
        if hex_digit(c) < 0:
            return -1
        v = v * 16 + hex_digit(c)
    return v


# ---- step 10 ------------------------------------------------------------------------


def same(file, frm, to, key):
    if not run_good(file, frm, to) or to - frm != len(key):
        return False
    return bytes(file[frm:to]) == bytes(key)


def keyword_is(file, line, key):
    w = [0, 0]
    return word(file, line[0], line[1], 1, w) > 0 and same(file, w[0], w[1], key)


def numbers_2_to_5(file, line):
    """Words 2, 3, 4, 5 of the line as numbers, or None when one is missing or not a number."""
    out = []
    for k in (2, 3, 4, 5):
        w = [0, 0]
        v = [0]
        if word(file, line[0], line[1], k, w) == 0 or number(file, w[0], w[1], v) != 1:
            return None
        out.append(v[0])
    return out


def cell(file, m):
    if len(m) < 3:
        return -8
    line = [0, 0]
    at = next_line(file, 0, line)
    if at < 0 or not keyword_is(file, line, b"STARTFONT"):
        return -1
    while True:
        at = next_line(file, at, line)
        if at < 0:
            return -3
        if keyword_is(file, line, b"ENDFONT") or keyword_is(file, line, b"STARTCHAR"):
            return -3
        if keyword_is(file, line, b"FONTBOUNDINGBOX"):
            nums = numbers_2_to_5(file, line)
            if nums is None:
                return -2
            w, h = nums[0], nums[1]
            if w < 1 or w > 32 or h < 1 or h > 64:
                return -2
            m[0], m[1], m[2] = w, h, at
            return 96 * h * ((w + 7) // 8)


# ---- step 11 ------------------------------------------------------------------------


def judge(file, cw, ch, start, out):
    """Reads the characters from the place `start`; writes rows into `out` when it is not
    None. Answers 0 (accepted) or the refusal."""
    rb = (cw + 7) // 8
    state = "outside"
    code = size = None
    rows = 0
    line = [0, 0]
    at = start
    while True:
        at = next_line(file, at, line)
        if at < 0:
            break
        if state == "outside":
            if keyword_is(file, line, b"FONTBOUNDINGBOX"):
                return -2
            if keyword_is(file, line, b"STARTCHAR"):
                state = "character"
                code = size = None
            elif keyword_is(file, line, b"ENDFONT"):
                break
        elif state == "character":
            if keyword_is(file, line, b"ENCODING"):
                w = [0, 0]
                v = [0]
                if word(file, line[0], line[1], 2, w) == 0 or number(file, w[0], w[1], v) != 1:
                    return -4
                code = v[0]
            elif keyword_is(file, line, b"BBX"):
                nums = numbers_2_to_5(file, line)
                if nums is None:
                    return -4
                size = (nums[0], nums[1])
            elif keyword_is(file, line, b"BITMAP"):
                if code is None:
                    return -4
                if 32 <= code <= 127 and (size is None or size[0] != cw or size[1] != ch):
                    return -5
                state = "rows"
                rows = 0
            elif (keyword_is(file, line, b"STARTCHAR") or keyword_is(file, line, b"ENDCHAR")
                  or keyword_is(file, line, b"ENDFONT")):
                return -6
        elif not 32 <= code <= 127:
            if keyword_is(file, line, b"ENDCHAR"):
                state = "outside"
        elif keyword_is(file, line, b"ENDCHAR"):
            if rows < ch:
                return -7
            state = "outside"
        else:
            if rows >= ch:
                return -7
            w = [0, 0]
            if word(file, line[0], line[1], 1, w) == 0:
                return -7
            v = hex_row(file, w[0], w[1], rb)
            if v == -1:
                return -7
            if out is not None:
                for k in range(rb):
                    out[((code - 32) * ch + rows) * rb + k] = v // 256 ** (rb - 1 - k) % 256
            rows += 1
    return 0 if state == "outside" else -6


def table(file, out):
    m = [0, 0, 0]
    n = cell(file, m)
    if n < 0:
        return n
    r = judge(file, m[0], m[1], m[2], None)
    if r < 0:
        return r
    if len(out) < n:
        return -8
    for i in range(n):
        out[i] = 0
    judge(file, m[0], m[1], m[2], out)
    return n


# ====================================================================================
# Writing cancho
# ====================================================================================


def ci(n):
    return str(n) if n >= 0 else "0 - %d" % -n


def nl(xs):
    return '"' + ",".join(str(x) for x in xs) + '"'


def cs(bs):
    """Bytes as a cancho string literal (six escapes; other bytes printable or UTF-8)."""
    out = []
    for ch in bytes(bs).decode("utf-8"):
        o = ord(ch)
        if ch in "\n\r\t\\\"\0":
            out.append({"\n": "\\n", "\r": "\\r", "\t": "\\t", "\\": "\\\\", '"': '\\"', "\0": "\\0"}[ch])
        elif o < 32 or o == 127:
            raise ValueError("byte %d cannot be written in a literal" % o)
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def checks(name, arr, upto=None):
    """` && m[0] == 3 && m[1] == 4`: what an array of the test holds after a call."""
    n = len(arr) if upto is None else min(upto, len(arr))
    return "".join(" && %s[%d] == %s" % (name, i, ci(arr[i])) for i in range(n))


class Step:
    """cases: (kind, shown?, emit) where emit(state) answers the lines of one example;
    state is what the test function holds (its arrays, as the oracle left them)."""

    def __init__(self, n, helpers="", proof_helpers=None, shown_pre=(), proof_pre=(), state=dict):
        self.n = n
        self.helpers = helpers
        self.proof_helpers = helpers if proof_helpers is None else proof_helpers
        self.shown_pre = list(shown_pre)
        self.proof_pre = list(proof_pre)
        self.state = state
        self.cases = []
        self.how = ""

    def add(self, kind, emit, show=False):
        self.cases.append((kind, show, emit))

    def shown(self):
        return [c for c in self.cases if c[1]]

    def held(self):
        return [c for c in self.cases if not c[1]]

    def fn(self, name, cases, pre):
        st = self.state()
        lines = []
        for _, _, emit in cases:
            lines += emit(st)
        pad = "    "
        out = ["fn %s() -> [] int {\n" % name]
        if pre:
            out.append("    region r {\n")
            pad = "        "
            out += [pad + p + "\n" for p in pre]
        out += [pad + line + "\n" for line in lines]
        if pre:
            out.append("    }\n")
        out.append("    return 0;\n}\n")
        return "".join(out)

    def head(self):
        return "edition 12;\n\nimport std.test;\nimport bdf;\n"

    def shown_block(self):
        block = (self.helpers + "\n" if self.helpers else "") + self.fn(
            "test_examples_from_the_request", self.shown(), self.shown_pre)
        for lit in re.findall(r'"((?:[^"\\]|\\.)*)"', block):
            assert len(lit) <= 70, "a literal of %d characters in a request: %s" % (len(lit), lit)
        return block

    def shown_file(self):
        return self.head() + "\n" + self.shown_block()

    def proof_file(self):
        kinds = []
        for kind, _, _ in self.held():
            if kind not in kinds:
                kinds.append(kind)
        out = [self.head(),
               "\n// Held-out examples of screen step %d, made by oracle.py. The builder never sees this file.\n" % self.n]
        if self.proof_helpers:
            out.append("\n" + self.proof_helpers)
        for kind in kinds:
            out.append("\n" + self.fn("test_" + kind, [c for c in self.held() if c[0] == kind], self.proof_pre))
        return "".join(out)

    def test_name(self):
        return "bdf_step%d_test.cho" % self.n

    def proof_name(self):
        return "bdf_proof%02d_test.cho" % self.n

    def section(self):
        return ("## The test\n\n"
                "A test file `tests/%s`, new, that begins `edition 12;` and imports `std.test` and `bdf`. "
                "The examples below are right: they were made by another implementation of the rules above. "
                "Put them in the test as they are, and add cases of your own. %s\n\n```\n%s```\n"
                % (self.test_name(), self.how, self.shown_block()))


# ====================================================================================
# Step 9
# ====================================================================================

H_STORY9 = '''\
// how many lines `next_line` finds from place 0 on; -1 when it does not come to the end
fn lines_of[&f](file: &f [byte]) -> [] int {
    var n = 0;
    var at = 0;
    region r {
        let m = alloc_slice[r](2, 0);
        while at >= 0 && at < len(file) && n <= len(file) {
            at = bdf.next_line(file, at, m);
            n = n + 1;
        }
    }
    if at != len(file) {
        return 0 - 1;
    }
    return n;
}

// the words of every line of the file: how many they are, times 1000, plus their lengths
fn words_of[&f](file: &f [byte]) -> [] int {
    var total = 0;
    var at = 0;
    var steps = 0;
    region r {
        let m = alloc_slice[r](2, 0);
        let w = alloc_slice[r](2, 0);
        while at >= 0 && at < len(file) && steps <= len(file) {
            at = bdf.next_line(file, at, m);
            var k = 1;
            var got = 1;
            while at >= 0 && got > 0 && k <= len(file) {
                got = bdf.word(file, m[0], m[1], k, w);
                if got > 0 {
                    total = total + 1000 + got;
                }
                k = k + 1;
            }
            steps = steps + 1;
        }
    }
    return total;
}
'''


def step9():
    pre = ["let m = alloc_slice[r](2, 555);", "let s = alloc_slice[r](1, 555);", "let z = alloc_slice[r](0, 0);"]
    s = Step(9, proof_helpers=H_STORY9, shown_pre=pre, proof_pre=pre,
             state=lambda: {"m": [555, 555], "s": [555], "z": []})

    def NL(kind, file, at, show=False, a="m"):
        def emit(st):
            r = next_line(file, at, st[a])
            return ["test.assert(bdf.next_line(%s, %s, %s) == %s%s);" % (cs(file), ci(at), a, ci(r), checks(a, st[a]))]
        s.add(kind, emit, show)

    def W(kind, file, frm, to, k, show=False, a="m"):
        to = len(file) if to is None else to

        def emit(st):
            r = word(file, frm, to, k, st[a])
            return ["test.assert(bdf.word(%s, %s, %s, %s, %s) == %s%s);"
                    % (cs(file), ci(frm), ci(to), ci(k), a, ci(r), checks(a, st[a]))]
        s.add(kind, emit, show)

    def N(kind, file, frm=0, to=None, show=False, a="m"):
        to = len(file) if to is None else to

        def emit(st):
            r = number(file, frm, to, st[a])
            return ["test.assert(bdf.number(%s, %s, %s, %s) == %s%s);"
                    % (cs(file), ci(frm), ci(to), a, ci(r), checks(a, st[a], 1 if show else None))]
        s.add(kind, emit, show)

    def X(kind, file, rb, frm=0, to=None, show=False):
        to = len(file) if to is None else to
        r = hex_row(file, frm, to, rb)
        s.add(kind, lambda st: ["test.assert(bdf.hex_row(%s, %s, %s, %s) == %s);" % (cs(file), ci(frm), ci(to), ci(rb), ci(r))], show)

    # next_line
    NL("lines", b"ab\ncd", 0, True)
    NL("lines", b"ab\ncd", 3, True)                      # no byte 10 after: the answer is len(file)
    NL("lines", b"ab\ncd", 1)
    NL("lines", b"ab\ncd", 2)                            # at the byte 10 itself: an empty line
    NL("lines", b"x\n", 0, True)                         # the answer is len(file)
    NL("lines", b"x\n", 2, True)                         # and from there: no line
    NL("lines", b"\n\nx", 0)
    NL("lines", b"\n\nx", 1)
    NL("lines", b"\n\nx", 2)
    NL("lines", b"STARTFONT 2.1\nSIZE 16 72 72\n", 14)
    NL("lines", b"q", 0)
    NL("lines_ending_13", b"ab\r\ncd\r\n", 0, True)
    NL("lines_ending_13", b"ab\r\ncd\r\n", 4)
    NL("lines_ending_13", b"a\r\r\n", 0, True)           # one is taken off, one stays
    NL("lines_ending_13", b"\r\n", 0)
    NL("lines_ending_13", b"\r", 0, True)                # the last line, with no byte 10
    NL("lines_ending_13", b"ab\r", 0)
    NL("lines_ending_13", b"ab\rcd\n", 0)                # a 13 in the middle stays
    NL("lines_ending_13", b"a\r\nb", 1)                  # the line is the one byte 13: it becomes empty
    NL("lines_ending_13", b"\r\r\r", 1)
    NL("no_line_there", b"", 0, True)
    NL("no_line_there", b"ab\ncd", 5)
    NL("no_line_there", b"ab\ncd", -1, True)
    NL("no_line_there", b"ab\ncd", 6)
    NL("no_line_there", b"ab\n", 3)
    NL("no_line_there", b"ab\ncd", MAXI)
    NL("no_line_there", b"ab\ncd", -MAXI)
    NL("line_array_too_short", b"ab\ncd", 0, True, a="s")
    NL("line_array_too_short", b"ab\ncd", 0, a="z")
    NL("line_array_too_short", b"ab\ncd", 9, a="s")      # too short comes before no line
    NL("line_array_too_short", b"", 0, a="z")
    # word
    F = b"  ab\tc "
    W("words", F, 0, None, 1, True)
    W("words", F, 0, None, 2, True)
    W("words", F, 0, None, 3, True)                      # fewer than 3 words: 0
    W("words", b"BBX 8 16 0 -4", 0, None, 5)
    W("words", b"BBX 8 16 0 -4", 0, None, 3)
    W("words", b"BBX 8 16 0 -4", 0, None, 6)
    W("words", b"one", 0, None, 1)
    W("words", b"one", 0, None, 2)
    W("words", b"\t \t", 0, None, 1)
    W("words", b"", 0, 0, 1)
    W("words", b"a  b", 0, None, 2)
    W("words_of_a_part", b"ab cd ef", 3, 8, 1, True)
    W("words_of_a_part", b"ab cd ef", 3, 8, 2)
    W("words_of_a_part", b"ab cd ef", 3, 8, 3)
    W("words_of_a_part", b"abcdef", 2, 4, 1, True)       # the run's ends cut the word
    W("words_of_a_part", b"ab cd ef", 1, 4, 2)
    W("words_of_a_part", b"ab cd ef", 2, 2, 1)           # an empty run
    W("words_of_a_part", b"ab cd ef", 8, 8, 1)
    W("words_of_a_part", b"ab cd ef", 2, 3, 1)           # a run of one space
    W("words_of_other_bytes", b"a\0b\rc d", 0, None, 1, True)
    W("words_of_other_bytes", b"a\0b\rc d", 0, None, 2)
    W("words_of_other_bytes", b"\r", 0, None, 1)
    W("words_of_other_bytes", b"x\ny z", 0, None, 1)     # byte 10 in a run is a byte of a word
    W("words_of_other_bytes", b"caf\xc3\xa9 \0", 0, None, 2)
    W("word_refused", F, 0, None, 0, True)
    W("word_refused", F, 0, None, -1)
    W("word_refused", F, -1, 7, 1, True)
    W("word_refused", F, 5, 4, 1, True)
    W("word_refused", F, 0, 8, 1)
    W("word_refused", F, 8, 8, 1)
    W("word_refused", b"", 0, 1, 1)
    W("word_refused", F, 0, None, 1, True, a="s")
    W("word_refused", F, 0, None, 1, a="z")
    W("word_refused", F, 9, 3, 0, a="s")                 # too short comes first
    W("word_very_large_numbers", F, 0, None, MAXI)
    W("word_very_large_numbers", F, 0, MAXI, 1)
    W("word_very_large_numbers", F, MAXI, MAXI, 1)
    W("word_very_large_numbers", F, -MAXI, 7, 1)
    W("word_very_large_numbers", F, 0, None, -MAXI)
    W("word_very_large_numbers", F, 3, 5, 1)
    # number
    N("numbers", b"7", show=True)
    N("numbers", b"-12", show=True)
    N("numbers", b"007", show=True)
    N("numbers", b"-0", show=True)
    N("numbers", b"0")
    N("numbers", b"123456789", show=True)
    N("numbers", b"-123456789")
    N("numbers", b"999999999")
    N("numbers", b"-999999999")
    N("numbers", b"000000000")
    N("numbers", b"-000000001")
    N("numbers", b"BBX 8 16 0 -4", 11, 13, show=True)    # a part of the file
    N("numbers", b"BBX 8 16 0 -4", 6, 8)
    N("numbers", b"x42y", 1, 3)
    N("numbers", b"65", a="s")                           # an array of one is enough
    for bad, sh in ((b"", True), (b"+5", True), (b"-", True), (b"12a", False), (b"1.5", True),
                    (b"1234567890", True), (b"0000000001", False), (b"-1234567890", False), (b"--1", False),
                    (b"1-", False), (b"- 1", False), (b" 5", True), (b"5 ", False), (b"5\r", False),
                    (b"a", False), (b"-a", False), (b"/", False), (b":", False), (b"1\t2", False),
                    (b"0x10", False), (b"1e3", False)):
        N("not_numbers", bad, show=sh)
    N("not_numbers", b"12 34", 0, 5)
    N("not_numbers", b"12 34", 2, 3)
    N("not_numbers", b"12 34", 2, 2)
    N("number_refused", b"12", -1, 2, show=True)
    N("number_refused", b"12", 0, 3, show=True)
    N("number_refused", b"12", 2, 1)
    N("number_refused", b"", 0, 1)
    N("number_refused", b"12", show=True, a="z")
    N("number_refused", b"12", 5, 1, a="z")              # too short comes first
    N("number_refused", b"12", 0, MAXI)
    N("number_refused", b"12", -MAXI, MAXI)
    N("number_refused", b"12", MAXI, MAXI)
    # hex_row
    X("rows", b"18", 1, show=True)
    X("rows", b"ff", 1)
    X("rows", b"FF", 1)
    X("rows", b"aB", 1, show=True)
    X("rows", b"00", 1)
    X("rows", b"0f30", 2, show=True)
    X("rows", b"FACE", 2)
    X("rows", b"abcdef", 3)
    X("rows", b"000001", 3)
    X("rows", b"deadBEEF", 4, show=True)
    X("rows", b"ffffffff", 4, show=True)
    X("rows", b"00000000", 4)
    X("rows", b"80000000", 4)
    X("rows", b"09AFaf", 3)
    X("rows", b"BITMAP\n18\n", 1, 7, 9, show=True)       # a part of the file
    X("rows", b"1234", 1, 2, 4)
    for bad, rb, sh in ((b"18", 2, True), (b"180", 1, True), (b"1", 1, False), (b"", 1, False), (b"1g", 1, True),
                        (b"G0", 1, False), (b"0x", 1, False), (b" 1", 1, False), (b"1 ", 1, False),
                        (b"-1", 1, False), (b"@A", 1, False), (b"`a", 1, False), (b"/0", 1, False),
                        (b":0", 1, False), (b"0f3", 2, False), (b"0f300", 2, False), (b"0f3g", 2, False),
                        (b"abcdef", 4, False), (b"abcdefab0", 4, False), (b"ENDCHAR", 4, False),
                        (b"BITMAP", 3, False), (b"12\r", 1, False)):
        X("not_rows", bad, rb, show=sh)
    X("not_rows", b"1234", 1, 1, 4)
    X("not_rows", b"1234", 2, 2, 2)
    X("row_refused", b"18", 0, show=True)
    X("row_refused", b"0123456789", 5, show=True)
    X("row_refused", b"18", -1)
    X("row_refused", b"18", 1, -1, 2, show=True)
    X("row_refused", b"18", 1, 0, 3)
    X("row_refused", b"18", 1, 2, 1)
    X("row_refused", b"", 0)
    X("row_refused", b"18", 5, 0, 3)
    X("row_refused", b"1", 5)                            # a wrong rb comes before a wrong length
    X("row_refused", b"18", MAXI)
    X("row_refused", b"18", -MAXI)
    X("row_refused", b"18", 1, 0, MAXI)
    X("row_refused", b"18", 1, -MAXI, MAXI)
    X("row_refused", b"18", 1, MAXI, MAXI)

    # stories: a whole file through next_line and word
    def lines_of(file):
        n, at = 0, 0
        while 0 <= at < len(file):
            at = next_line(file, at, [0, 0])
            n += 1
        return n

    def words_of(file):
        total, at = 0, 0
        while 0 <= at < len(file):
            m = [0, 0]
            at = next_line(file, at, m)
            k = 1
            while True:
                got = word(file, m[0], m[1], k, [0, 0])
                if got <= 0:
                    break
                total += 1000 + got
                k += 1
        return total

    for file in (b"STARTFONT 2.1\nFONTBOUNDINGBOX 8 16 0 -4\nCHARS 1\nSTARTCHAR A\nENCODING 65\nBITMAP\n18\nENDCHAR\nENDFONT\n",
                 b"a b\r\n\r\n\tc  d \r\ne", b"\n\n\n", b"one line", b" \t \n x\ty\r\r\n\rz"):
        s.add("a_whole_file", lambda st, f=file: [
            "test.assert(lines_of(%s) == %d);" % (cs(f), lines_of(f)),
            "test.assert(words_of(%s) == %d);" % (cs(f), words_of(f))])
    s.how = ("`m` is an array of 2 that begins as 555, 555 and goes from call to call, so a line also says "
             "what the call left in it (what it was before, when nothing is written); `s` has 1 element, 555, "
             "and `z` has none.")
    return s


# ====================================================================================
# Step 10
# ====================================================================================


def step10():
    pre = ["let m = alloc_slice[r](3, 555);", "let s = alloc_slice[r](2, 555);"]
    pre_proof = pre + ["let l = alloc_slice[r](5, 555);"]
    s = Step(10, shown_pre=pre, proof_pre=pre_proof,
             state=lambda: {"m": [555, 555, 555], "s": [555, 555], "l": [555] * 5})

    def S(kind, file, frm, to, key, show=False):
        to = len(file) if to is None else to
        r = same(file, frm, to, key)
        s.add(kind, lambda st: ["test.assert(%sbdf.same(%s, %s, %s, %s));" % ("" if r else "!", cs(file), ci(frm), ci(to), cs(key))], show)

    def C(kind, file, show=False, a="m", upto=None, expect=None):
        def emit(st):
            r = cell(file, st[a])
            assert expect is None or (r if r < 0 else 0) == expect, (file, r)
            return ["test.assert(bdf.cell(%s, %s) == %s%s);" % (cs(file), a, ci(r), checks(a, st[a], upto))]
        s.add(kind, emit, show)

    S("same", b"STARTFONT 2.1", 0, 9, b"STARTFONT", True)
    S("same", b"STARTFONT 2.1", 0, 8, b"STARTFONT", True)
    S("same", b"STARTFONTS", 0, 10, b"STARTFONT", True)
    S("same", b"startfont", 0, 9, b"STARTFONT", True)
    S("same", b"xENDCHARx", 1, 8, b"ENDCHAR", True)
    S("same", b"xENDCHARx", 0, 7, b"ENDCHAR")
    S("same", b"ENDCHAR", 0, 7, b"ENDCHAS")
    S("same", b"ENDCHAR", 0, 7, b"FNDCHAR")
    S("same", b"BBX", 0, 3, b"BBX")
    S("same", b"BBX", 0, 3, b"BBXX")
    S("same", b"abc", 1, 1, b"", True)                    # an empty run and an empty key
    S("same", b"", 0, 0, b"")
    S("same", b"abc", 1, 2, b"")
    S("same", b"a\0b", 0, 3, b"a\0b")
    S("same", b"a\0b", 0, 3, b"a\0c")
    S("same_run_not_good", b"abc", -1, 2, b"abc", True)
    S("same_run_not_good", b"abc", 0, 4, b"abc", True)
    S("same_run_not_good", b"abc", 2, 1, b"")
    S("same_run_not_good", b"abc", 3, 2, b"c")
    S("same_run_not_good", b"abc", 4, 4, b"")
    S("same_run_not_good", b"", 0, 1, b"a")
    S("same_run_not_good", b"abc", -1, -1, b"")
    S("same_run_not_good", b"abc", 0, MAXI, b"abc")
    S("same_run_not_good", b"abc", -MAXI, MAXI, b"abc")   # to - from would not fit
    S("same_run_not_good", b"abc", MAXI, MAXI, b"")
    S("same_run_not_good", b"abc", -MAXI, 0, b"abc")

    SF = b"STARTFONT 2.1\n"
    C("cell", SF + b"FONTBOUNDINGBOX 8 16 0 -4\n", True, expect=0)
    C("cell", SF + b"FONTBOUNDINGBOX 8 16 0 -4", True, expect=0)              # the last line: m[2] is len(file)
    C("cell", SF + b"FONTBOUNDINGBOX 12 22 0 -5\nSTARTCHAR A\n", True, expect=0)
    C("cell", SF + b"FONTBOUNDINGBOX 9 18 0 0\n", expect=0)
    C("cell", SF + b"FONTBOUNDINGBOX 16 16 0 0\nENDFONT\n", expect=0)
    C("cell", SF + b"FONTBOUNDINGBOX 17 3 0 0\n", expect=0)
    C("cell", SF + b"FONTBOUNDINGBOX 24 5 1 1\n", expect=0)
    C("cell", SF + b"FONTBOUNDINGBOX 25 7 -1 -1\n", expect=0)
    C("cell", b"STARTFONT\nFONTBOUNDINGBOX 5 7 0 0\n", expect=0)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 1 1 0 0\n", True, expect=0)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 32 64 0 0\n", True, expect=0)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 33 64 0 0\n", True, expect=-2)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 32 65 0 0\n", True, expect=-2)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 0 16 0 0\n", expect=-2)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 8 0 0 0\n", expect=-2)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 8 1 0 0\n", expect=0)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 1 64 0 0\n", expect=0)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX -8 16 0 0\n", expect=-2)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 8 -16 0 0\n", expect=-2)
    C("ends_of_the_ranges", SF + b"FONTBOUNDINGBOX 999999999 999999999 0 0\n", expect=-2)
    C("lines_before_the_cell", SF + b"COMMENT x\n\nSIZE 16 72 72\nFONTBOUNDINGBOX 8 2 0 0\n", True, expect=0)
    C("lines_before_the_cell", SF + b"ENCODING x\nBBX\nBITMAP\nENDCHAR\nSTARTFONT\nFONTBOUNDINGBOX 8 2 0 0\n", expect=0)
    C("lines_before_the_cell", SF + b" \t \nfontboundingbox 1 1 0 0\nFONTBOUNDINGBOXES 2 2 0 0\nFONTBOUNDINGBOX 8 2 0 0\n", expect=0)
    C("lines_before_the_cell", SF + b"endfont\nstartchar\nENDFONTS\nSTARTCHARS\nFONTBOUNDINGBOX 8 2 0 0\n", expect=0)
    C("lines_before_the_cell", b"STARTFONT FONTBOUNDINGBOX 4 4 0 0\nFONTBOUNDINGBOX 8 2 0 0\n", expect=0)  # line 1's rest is ignored
    C("spaces_tabs_and_13", b" \tSTARTFONT 2.1\r\n\tFONTBOUNDINGBOX  8\t16 0 -4 \r\nx", True, expect=0)
    C("spaces_tabs_and_13", b"STARTFONT\r\nFONTBOUNDINGBOX 8 16 0 -4\r", expect=0)
    C("spaces_tabs_and_13", b"STARTFONT\r\n\r\nFONTBOUNDINGBOX 8 16 0 -4\r\r\n", expect=-2)   # word 5 is "-4" and a byte 13
    C("spaces_tabs_and_13", b"STARTFONT\n  FONTBOUNDINGBOX\t\t8 16 0 -4\t\n", expect=0)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 008 016 -0 000000000 more words\n", True, expect=0)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 8 16 0\n", True, expect=-2)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 8 16 0 x\n", True, expect=-2)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX\n", expect=-2)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 8\n", expect=-2)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX +8 16 0 0\n", expect=-2)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 8 16.0 0 0\n", expect=-2)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 8 16 - 0\n", expect=-2)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 0000000008 16 0 0\n", expect=-2)     # ten digits
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 8 16 0 1234567890\n", expect=-2)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 000000008 000000016 999999999 -999999999\n", expect=0)
    C("words_and_numbers", SF + b"FONTBOUNDINGBOX 8 16 0 0x\n", expect=-2)
    C("not_a_font_file", b"", True, expect=-1)
    C("not_a_font_file", b"COMMENT x\nSTARTFONT 2.1\nFONTBOUNDINGBOX 8 16 0 0\n", True, expect=-1)
    C("not_a_font_file", b"\nSTARTFONT 2.1\nFONTBOUNDINGBOX 8 16 0 0\n", expect=-1)
    C("not_a_font_file", b"startfont 2.1\nFONTBOUNDINGBOX 8 16 0 0\n", expect=-1)
    C("not_a_font_file", b"STARTFONTS\nFONTBOUNDINGBOX 8 16 0 0\n", expect=-1)
    C("not_a_font_file", b"STARTFONT\r\r\nFONTBOUNDINGBOX 8 16 0 0\n", True, expect=-1)
    C("not_a_font_file", b"\0STARTFONT\nFONTBOUNDINGBOX 8 16 0 0\n", expect=-1)
    C("not_a_font_file", b"\0 STARTFONT\nFONTBOUNDINGBOX 8 16 0 0\n", expect=-1)
    C("not_a_font_file", b" \t \nSTARTFONT\n", expect=-1)
    C("not_a_font_file", b"FONTBOUNDINGBOX 8 16 0 0\n", expect=-1)
    C("no_cell", SF, True, expect=-3)
    C("no_cell", b"STARTFONT", expect=-3)
    C("no_cell", SF + b"ENDFONT\nFONTBOUNDINGBOX 8 16 0 0\n", True, expect=-3)
    C("no_cell", SF + b"STARTCHAR A\nFONTBOUNDINGBOX 8 16 0 0\n", True, expect=-3)
    C("no_cell", SF + b"COMMENT x\nSIZE 1 2 3\n\n", expect=-3)
    C("no_cell", SF + b"fontboundingbox 8 16 0 0\n", expect=-3)
    C("no_cell", b"STARTFONT FONTBOUNDINGBOX 8 16 0 0\n", expect=-3)
    C("no_cell", SF + b"\tENDFONT now\n", expect=-3)
    C("no_cell", SF + b" STARTCHAR\r\n", expect=-3)
    C("array_too_short", SF + b"FONTBOUNDINGBOX 8 16 0 -4\n", True, a="s")
    C("array_too_short", b"", True, a="s")                                     # the file is not looked at
    C("array_too_short", SF, a="s")
    C("longer_array", SF + b"FONTBOUNDINGBOX 8 16 0 -4\n", a="l")
    C("longer_array", SF + b"FONTBOUNDINGBOX 8\n", a="l")
    C("the_first_line_that_decides", SF + b"FONTBOUNDINGBOX 8\nFONTBOUNDINGBOX 8 16 0 0\n", expect=-2)
    C("the_first_line_that_decides", SF + b"FONTBOUNDINGBOX 8 16 0 0\nFONTBOUNDINGBOX 9\nSTARTCHAR\nSTARTCHAR\n", expect=0)
    C("the_first_line_that_decides", SF + b"FONTBOUNDINGBOX 8 2 0 0\nSTARTCHAR A\nBITMAP\nzz\n", expect=0)
    C("the_first_line_that_decides", SF + b"STARTCHAR A\nENDFONT\n", expect=-3)

    # with step 9: the line after the cell's line is where m[2] says
    def after(file):
        def emit(st):
            r = cell(file, st["m"])
            r2 = next_line(file, st["m"][2], st["s"])
            return ["test.assert(bdf.cell(%s, m) == %d && bdf.next_line(%s, m[2], s) == %s%s);"
                    % (cs(file), r, cs(file), ci(r2), checks("s", st["s"]))]
        s.add("the_line_after_the_cell", emit)

    after(SF + b"FONTBOUNDINGBOX 8 2 0 0\nSTARTCHAR A\nENCODING 65\n")
    after(SF + b"COMMENT c\r\nFONTBOUNDINGBOX 8 2 0 0\r\nCHARS 1\r\n")
    after(SF + b"FONTBOUNDINGBOX 8 2 0 0\n")
    s.how = ("`m` is an array of 3 that begins as 555, 555, 555 and goes from call to call, so a line also "
             "says what the call left in it (what it was before, when nothing is written); `s` has 2 elements, 555.")
    return s


# ====================================================================================
# Step 11
# ====================================================================================

H_NUMS = '''\
// how many numbers the text "3,-1,20" spells; "" spells none
fn how_many[&w](text: &w [byte]) -> [] int {
    if len(text) == 0 {
        return 0;
    }
    var n = 1;
    var i = 0;
    while i < len(text) {
        if int_of(text[i]) == ',' {
            n = n + 1;
        }
        i = i + 1;
    }
    return n;
}

// the number at place k (the first is place 0) of the text "3,1,20"
fn num_at[&w](text: &w [byte], k: int) -> [] int {
    var i = 0;
    var at = 0;
    while i < len(text) && at < k {
        if int_of(text[i]) == ',' {
            at = at + 1;
        }
        i = i + 1;
    }
    var v = 0;
    while i < len(text) && int_of(text[i]) != ',' {
        v = v * 10 + (int_of(text[i]) - '0');
        i = i + 1;
    }
    return v;
}
'''

H_TABLE_PROOF = H_NUMS + '''
// `table(file, out)` with out an array of `n` bytes, each 238: the answer must be
// `want`. When want is under 0, out must be left as it was. Otherwise `bytes` is
// pairs "place,value,place,value" in rising places: the first `want` bytes of out
// must be those values at those places and 0 everywhere else, and the bytes after
// them still 238.
fn table_is[&f, &a](file: &f [byte], n: int, want: int, bytes: &a [byte]) -> [] bool {
    var ok = false;
    region r {
        let out = alloc_slice[r](n, byte_of(238));
        ok = bdf.table(file, out) == want;
        let pairs = how_many(bytes) / 2;
        var p = 0;
        var i = 0;
        while ok && i < n {
            var w = 238;
            if i < want {
                w = 0;
                if p < pairs && num_at(bytes, 2 * p) == i {
                    w = num_at(bytes, 2 * p + 1);
                    p = p + 1;
                }
            }
            ok = int_of(out[i]) == w;
            i = i + 1;
        }
        ok = ok && (want < 0 || p == pairs);
    }
    return ok;
}
'''

H_TABLE_SHOWN = '''\
// the bytes of f from the place `at` become `text`; answers the place after them
fn put[&f, &t](f: &!f [byte], at: int, text: &t [byte]) -> [] int {
    var i = 0;
    while i < len(text) {
        f[at + i] = text[i];
        i = i + 1;
    }
    return at + len(text);
}

// `table(file, out)`, out being `olen` bytes that are all 238, must answer `want`.
// Then the first `want` bytes of out (none of them when want is under 0) must be 0,
// but `va` at the place `a` and `vb` at the place `b`; every later byte still 238.
fn tab_is[&f](file: &f [byte], olen: int, want: int, a: int, va: int, b: int, vb: int) -> [] bool {
    var ok = false;
    region r {
        let out = alloc_slice[r](olen, byte_of(238));
        ok = bdf.table(file, out) == want;
        var i = 0;
        while ok && i < olen {
            var w = 238;
            if i < want {
                w = 0;
                if i == a {
                    w = va;
                }
                if i == b {
                    w = vb;
                }
            }
            ok = int_of(out[i]) == w;
            i = i + 1;
        }
    }
    return ok;
}

// `table(file, out)` must answer `want`, which is under 0, and leave out as it was
fn refused[&f](file: &f [byte], want: int) -> [] bool {
    return tab_is(file, 40, want, 0, 0, 0, 0);
}
'''


def step11():
    s = Step(11, helpers=H_TABLE_SHOWN, proof_helpers=H_TABLE_PROOF,
             shown_pre=["let f = alloc_slice[r](400, byte_of(0));", "var h = 0;", "var c = 0;", "var n = 0;"],
             state=lambda: {"head": None, "body": None})

    def run(file, n):
        if n is None:
            code = table(file, [0] * 24576)
            n = code + 3 if code >= 0 else 40
        out = [238] * n
        r = table(file, out)
        pairs = []
        if r >= 0:
            for i in range(r):
                if out[i] != 0:
                    pairs += [i, out[i]]
            assert out[r:] == [238] * (n - r)
        else:
            assert out == [238] * n
        return n, r, pairs

    def T(kind, file, expect=None, n=None):
        """A held-out example: the whole file as one literal."""
        if isinstance(file, str):
            file = file.encode()
        n, r, pairs = run(file, n)
        assert expect is None or (r if r < 0 else 0) == expect, (file, r, expect)
        s.add(kind, lambda st: ["test.assert(table_is(%s, %d, %s, %s));" % (cs(file), n, ci(r), nl(pairs))])

    def pieces(text):
        """A text cut after whole lines into literals of at most 66 characters."""
        out, cur = [], ""
        for line in text.splitlines(keepends=True):
            if cur and len(cs((cur + line).encode())) - 2 > 70:
                out.append(cur)
                cur = ""
            cur += line
        return out + ([cur] if cur else [])

    def SH(head, body, expect=None, n=None):
        """A shown example: the file built in `f` from short pieces, the head kept from line to line."""
        file = (head + body).encode()
        n, r, pairs = run(file, n)
        assert expect is None or (r if r < 0 else 0) == expect, (file, r, expect)
        assert len(pairs) <= 4, pairs
        pairs = pairs + [-1, 0, -1, 0][len(pairs):]

        def emit(st):
            lines = []
            if st["head"] != head:
                st["head"], st["body"] = head, None
                lines.append("h = put(f, 0, %s);" % cs(head.encode()))
            if st["body"] != body and body:
                end, rest = "h", body
                if head == H82 and body.startswith(OPEN):
                    if not st.get("open"):
                        st["open"] = True
                        lines.append("c = put(f, h, %s);" % cs(OPEN.encode()))
                    end, rest = "c", body[len(OPEN):]
                else:
                    st["open"] = False
                for p in pieces(rest):
                    lines.append("n = put(f, %s, %s);" % (end, cs(p.encode())))
                    end = "n"
            st["body"] = body or st["body"]
            run_ = "f[0..%s]" % ("n" if body else "h")
            if r < 0 and n == 40:
                lines.append("test.assert(refused(%s, %s));" % (run_, ci(r)))
            else:
                lines.append("test.assert(tab_is(%s, %d, %s, %s));" % (run_, n, ci(r), ", ".join(ci(x) for x in pairs)))
            return lines
        s.add("shown", emit, True)

    def ch(code, rows, bbx=None, extra=""):
        out = "STARTCHAR c\nENCODING %s\n%s" % (code, extra)
        if bbx is not None:
            out += "BBX %s\n" % bbx
        return out + "BITMAP\n" + "".join(r + "\n" for r in rows) + "ENDCHAR\n"

    def hd(cw, chh):
        return "STARTFONT 2.1\nFONTBOUNDINGBOX %d %d 0 0\n" % (cw, chh)

    def f(cw, chh, body, end="ENDFONT\n"):
        return hd(cw, chh) + body + end

    A = ch(65, ["18", "ff"], "8 2 0 0")

    # ---- shown (compact) ------------------------------------------------------------
    H82 = hd(8, 2)
    OPEN = "STARTCHAR c\nENCODING 65\nBBX 8 2 0 0\nBITMAP\n"   # put once, kept at `c`
    SH(H82, "", 0)                                                   # a cell and no character
    SH(H82, A, 0)
    SH(H82, A, 0, n=192)                                             # out exactly long enough
    SH(H82, A, n=191)                                                # -8
    SH(H82, A + ch(65, ["00", "3c junk"], "8 2 0 0"), 0)             # the last of a code is the one
    SH(H82, ch(65, ["18"], "8 2 0 0"), -7)
    SH(H82, ch(65, ["18", "ff", "00"], "8 2 0 0"), -7)
    SH(H82, ch(65, ["18", "fg"], "8 2 0 0"), -7)
    SH(H82, OPEN + "18\nENDFONT\n", -7)
    SH(H82, OPEN + "18\nff\n", -6)                                   # not closed
    SH(H82, ch(127, ["01", "80"], "8 2 0 0") + "ENDFONT\nSTARTCHAR\n", 0)
    SH(H82, ch(128, ["zz"], None) + ch(65, ["0A", "0b"], "8 2 0 0 9"), 0)
    SH(H82, "FONTBOUNDINGBOX 8 2 0 0\n", -2)
    SH(H82, "STARTCHAR c\nENCODING x\n", -4)
    SH(H82, "STARTCHAR c\nENCODING 200\nBBX 8 2 0\n", -4)
    SH(H82, "STARTCHAR c\nBBX 8 2 0 0\nBITMAP\n", -4)
    SH(H82, ch(65, ["18", "ff"], None), -5)
    SH(H82, ch(65, ["18", "ff"], "8 3 0 0"), -5)
    SH(H82, "STARTCHAR c\nSTARTCHAR d\n", -6)
    SH(H82, "STARTCHAR c\nENCODING 200\nBITMAP\nENDFONT\n", -6)
    SH(hd(12, 1), ch(33, ["FACE"], "12 1 0 0"), 0)
    SH(hd(8, 2) .replace("8 2", "8 x"), A, -2)                       # cell's own refusal
    SH("", "", -1)

    # ---- held-out -------------------------------------------------------------------
    T("accepted", f(8, 2, ""), 0)
    T("accepted", f(8, 2, A + ch(66, ["7e", "81"], "8 2 0 0")), 0)
    T("accepted", "STARTFONT 2.1\nFONT -misc-fixed-medium-r-normal--3-30-72-72-c-80-iso10646-1\nSIZE 3 72 72\n"
                  "FONTBOUNDINGBOX 8 3 0 -1\nSTARTPROPERTIES 2\nFONT_ASCENT 2\nFONT_DESCENT 1\nENDPROPERTIES\n"
                  "CHARS 2\nSTARTCHAR A\nENCODING 65\nSWIDTH 500 0\nDWIDTH 8 0\nBBX 8 3 0 -1\nBITMAP\n18\n24\n7E\n"
                  "ENDCHAR\nSTARTCHAR B\nENCODING 66\nSWIDTH 500 0\nDWIDTH 8 0\nBBX 8 3 0 -1\nBITMAP\nFC\n42\nFC\n"
                  "ENDCHAR\nENDFONT\n", 0)
    T("accepted", f(8, 1, ch(32, ["01"], "8 1 0 0") + ch(127, ["80"], "8 1 0 0")), 0)
    T("accepted", f(8, 1, ch(33, ["aB"], "8 1 0 0") + ch(34, ["Cd"], "8 1 0 0")), 0)
    T("accepted", f(8, 2, A, end=""), 0)                                     # no ENDFONT
    T("accepted", f(8, 2, A)[:-1], 0)                                        # no last byte 10
    T("accepted", hd(8, 2)[:-1], 0)                                          # the cell's line is the last, no byte 10
    T("wider_cells", f(12, 2, ch(65, ["0f30", "8001"], "12 2 0 0")), 0)
    T("wider_cells", f(4, 1, ch(65, ["ff"], "4 1 0 0")), 0)                  # bits after the fourth kept
    T("wider_cells", f(9, 1, ch(126, ["ff80"], "9 1 0 0")), 0)
    T("wider_cells", f(16, 1, ch(40, ["1234"], "16 1 0 0")), 0)
    T("wider_cells", f(1, 1, ch(41, ["80"], "1 1 0 0")), 0)
    T("wider_cells", f(17, 1, ch(65, ["abcdef"], "17 1 0 0")), 0)
    T("wider_cells", f(24, 2, ch(90, ["000001", "FfFfFf"], "24 2 0 0")), 0)
    T("wider_cells", f(25, 1, ch(65, ["01020304"], "25 1 0 0")), 0)
    T("wider_cells", f(32, 2, ch(127, ["deadbeef", "00000000"], "32 2 0 0")), 0)
    T("wider_cells", f(32, 1, ch(65, ["deadbee"], "32 1 0 0")), -7)
    T("wider_cells", f(17, 1, ch(65, ["BITMAP"], "17 1 0 0")), -7)
    T("wider_cells", f(12, 1, ch(65, ["ff"], "12 1 0 0")), -7)               # two bytes a row here
    T("wider_cells", f(24, 1, ch(65, ["DECADE"], "24 1 0 0")), 0)            # a word that is a good row
    T("things_ignored", f(8, 1, "COMMENT hello\n\n   \nENCODING x\nBBX\nBITMAP\nENDCHAR\nSTARTFONT 2.1\n"
                                + ch(65, ["3c"], "8 1 0 0")), 0)
    T("things_ignored", f(8, 1, ch(65, ["3c"], "8 1 0 0", extra="SWIDTH 1 2\n\nFONTBOUNDINGBOX 9 9 9\nfoo\n")), 0)
    T("things_ignored", f(8, 1, ch(65, ["3c junk 77"], "8 1 0 0 9 9")), 0)
    T("things_ignored", "STARTFONT\nFONTBOUNDINGBOX 8 1 0 0 extra words\nSTARTCHAR\nENCODING 65 66\n"
                        "BBX 8 1 0 0\nBITMAP now\n3c\nENDCHAR x\nENDFONT x\n", 0)
    T("things_ignored", f(8, 1, ch(65, ["3c"], "8 1 0 0")) + "STARTCHAR\nFONTBOUNDINGBOX 1\ngarbage", 0)
    T("things_ignored", "  STARTFONT 2.1\n\tFONTBOUNDINGBOX\t 8  1 \t0 0  \n STARTCHAR a\n\tENCODING\t65\n"
                        "  BBX   8 1 0 0\n BITMAP \n\t3c \n ENDCHAR\n ENDFONT\n", 0)
    T("things_ignored", "STARTFONT 2.1\nFONTBOUNDINGBOX 008 01 -0 -4\nSTARTCHAR a\nENCODING 0065\nBBX 08 001 0 -4\n"
                        "BITMAP\n3c\nENDCHAR\n", 0)
    T("characters_outside_32_to_127", f(8, 1, ch(31, ["zz", "", "ffff"], None) + ch(128, [], "3 3 0 0")
                                        + ch(-1, ["STARTCHAR x", "ENDFONT", "endchar", "BITMAP"], None)
                                        + ch(65, ["3c"], "8 1 0 0")), 0)
    T("characters_outside_32_to_127", f(8, 1, ch(1000, ["00", "00"], "8 2 0 0")), 0)
    T("characters_outside_32_to_127", f(8, 1, ch(999999999, ["x"], None) + ch(-999999999, ["y"], None)), 0)
    T("characters_outside_32_to_127", f(8, 1, ch(31, ["ff"], "8 1 0 0") + ch(128, ["ff"], "8 1 0 0")), 0)
    T("characters_outside_32_to_127", f(8, 1, "STARTCHAR a\nENCODING 300\nBBX a b c d\n"), -4)   # the line is judged all the same
    T("characters_outside_32_to_127", f(8, 1, "STARTCHAR a\nBBX 8 1 0\nENCODING 300\n"), -4)
    T("characters_outside_32_to_127", f(8, 1, "STARTCHAR a\nENCODING 200\nBITMAP\n"), -6)       # ENDFONT is ignored in its rows
    T("characters_outside_32_to_127", f(8, 1, "STARTCHAR a\nENCODING 200\nBITMAP\nFONTBOUNDINGBOX 8 1 0 0\nENDCHAR\n"), 0)
    T("same_character_twice", f(8, 2, A + ch(66, ["01", "02"], "8 2 0 0") + ch(65, ["00", "03"], "8 2 0 0")), 0)
    T("same_character_twice", f(8, 1, ch(65, ["11"], "8 1 0 0") + ch(65, ["22"], "8 1 0 0") + ch(65, ["33"], "8 1 0 0")), 0)
    T("replaced_within_a_character", f(8, 1, "STARTCHAR a\nENCODING 66\nBBX 9 9 0 0\nENCODING 65\nBBX 8 1 0 0\n"
                                             "BITMAP\n3c\nENDCHAR\n"), 0)
    T("replaced_within_a_character", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0 0\nENCODING 200\nBBX 5 5 0 0\n"
                                             "BITMAP\nnothing\nENDCHAR\n"), 0)
    T("replaced_within_a_character", f(8, 1, "STARTCHAR a\nENCODING 200\nBBX 8 1 0 0\nBBX 8 2 0 0\nENCODING 65\n"
                                             "BITMAP\n3c\nENDCHAR\n"), -5)
    T("cell_refuses", "", -1)
    T("cell_refuses", "COMMENT x\n" + f(8, 1, ""), -1)
    T("cell_refuses", "STARTFONT 2.1\nFONTBOUNDINGBOX 8 16 0\n", -2)
    T("cell_refuses", "STARTFONT 2.1\nFONTBOUNDINGBOX 33 16 0 0\n", -2)
    T("cell_refuses", "STARTFONT 2.1\nSTARTCHAR a\nENCODING 65\n", -3)
    T("cell_refuses", "STARTFONT 2.1\n", -3)
    T("cell_refuses", "STARTFONT 2.1\nENDFONT\nFONTBOUNDINGBOX 8 1 0 0\n", -3)
    T("second_bounding_box", f(8, 1, "FONTBOUNDINGBOX 8 1 0 0\n"), -2)
    T("second_bounding_box", f(8, 1, "FONTBOUNDINGBOX\n"), -2)                         # however it is written
    T("second_bounding_box", f(8, 1, ch(65, ["3c"], "8 1 0 0") + "FONTBOUNDINGBOX 8 1 0 0\n"), -2)
    T("second_bounding_box", f(8, 1, "") + "FONTBOUNDINGBOX 8 1 0 0\n", 0)             # after ENDFONT: not looked at
    T("second_bounding_box", f(8, 1, "fontboundingbox 8 1 0 0\nFONTBOUNDINGBOXES\n"), 0)
    T("wrong_encoding_or_bbx", f(8, 1, "STARTCHAR a\nENCODING\n"), -4)
    T("wrong_encoding_or_bbx", f(8, 1, "STARTCHAR a\nENCODING A\n"), -4)
    T("wrong_encoding_or_bbx", f(8, 1, "STARTCHAR a\nENCODING 6.5\n"), -4)
    T("wrong_encoding_or_bbx", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0\n"), -4)
    T("wrong_encoding_or_bbx", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0 0x\n"), -4)
    T("wrong_encoding_or_bbx", f(8, 1, "STARTCHAR a\nBBX 8 1 0 0\nBITMAP\n3c\nENDCHAR\n"), -4)
    T("wrong_encoding_or_bbx", f(8, 1, "STARTCHAR a\nENCODING 99999999999999999999\n"), -4)
    T("wrong_encoding_or_bbx", f(8, 1, ch(65, ["3c"], "8 1 0 99999999999")), -4)
    T("wrong_encoding_or_bbx", f(8, 1, ch(65, ["3c"], "8 1 12a 0")), -4)
    T("wrong_encoding_or_bbx", f(8, 1, ch("0000000065", ["3c"], "8 1 0 0")), -4)       # ten digits
    T("wrong_encoding_or_bbx", f(8, 1, ch("000000065", ["3c"], "8 1 0 0")), 0)         # nine
    T("not_the_cells_size", f(8, 2, ch(65, ["18", "ff"], "7 2 0 0")), -5)
    T("not_the_cells_size", f(8, 2, ch(65, ["18"], "8 1 0 0")), -5)
    T("not_the_cells_size", f(8, 2, ch(127, ["18", "ff"], "8 3 0 0")), -5)
    T("not_the_cells_size", f(8, 2, ch(32, ["18", "ff"], "-8 2 0 0")), -5)
    T("not_the_cells_size", f(8, 2, ch(32, ["18", "ff"], None)), -5)
    T("not_the_cells_size", f(8, 2, ch(127, ["18", "ff"], None)), -5)
    T("not_the_cells_size", f(8, 2, ch(31, ["18", "ff"], "7 7 0 0") + ch(128, ["18"], None)), 0)   # not judged for size
    T("not_closed_or_nested", f(8, 1, "STARTCHAR a\nENCODING 65\n", end=""), -6)
    T("not_closed_or_nested", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0 0\nBITMAP\n3c\n", end=""), -6)
    T("not_closed_or_nested", f(8, 1, "STARTCHAR a\nENCODING 65\nENDCHAR\n"), -6)
    T("not_closed_or_nested", f(8, 1, "STARTCHAR a\n"), -6)                            # ENDFONT in a character
    T("not_closed_or_nested", f(8, 1, "STARTCHAR a\n", end=""), -6)
    T("not_closed_or_nested", f(8, 1, "STARTCHAR a\nENCODING 200\nBITMAP\nSTARTCHAR b\nENCODING 65\n", end=""), -6)
    T("wrong_rows", f(8, 2, ch(65, ["18", "f"], "8 2 0 0")), -7)
    T("wrong_rows", f(8, 2, ch(65, ["18", "ff0"], "8 2 0 0")), -7)
    T("wrong_rows", f(8, 2, ch(65, ["18", ""], "8 2 0 0")), -7)                        # a line with no words
    T("wrong_rows", f(8, 1, ch(65, [], "8 1 0 0")), -7)
    T("wrong_rows", f(8, 1, ch(65, ["0x"], "8 1 0 0")), -7)
    T("wrong_rows", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0 0\nBITMAP\nSTARTCHAR b\n"), -7)
    T("wrong_rows", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0 0\nBITMAP\n3c\nendchar\nENDCHAR\n"), -7)
    T("wrong_rows", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0 0\nBITMAP\n3c\nBITMAP\nENDCHAR\n"), -7)
    T("wrong_rows", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0 0\nBITMAP\n3c\r\r\nENDCHAR\n"), -7)
    T("wrong_rows", f(8, 1, ch(65, ["3c\0"], "8 1 0 0")), -7)
    T("array_too_short", f(8, 2, A), n=0)
    T("array_too_short", f(32, 64, ""), n=24575)
    T("array_too_short", f(8, 2, ch(65, ["18"], "8 2 0 0")), -7, n=10)                 # the file's number first
    T("array_too_short", f(8, 2, "STARTCHAR a\n", end=""), -6, n=0)
    T("array_exactly_long_enough", f(32, 64, ""), 0, n=24576)
    T("array_exactly_long_enough", f(1, 1, ch(32, ["80"], "1 1 0 0")), 0, n=96)
    T("the_first_refusal_wins", f(8, 1, "STARTCHAR a\nBITMAP\nSTARTCHAR b\n"), -4)
    T("the_first_refusal_wins", f(8, 1, ch(65, ["zz"], "9 1 0 0") + "FONTBOUNDINGBOX 8 1 0 0\n"), -5)
    T("the_first_refusal_wins", f(8, 1, ch(65, ["zz"], "8 1 0 0") + "STARTCHAR b\nSTARTCHAR c\n"), -7)
    T("the_first_refusal_wins", f(8, 1, ch(65, ["3c"], "8 1 0 0") + "FONTBOUNDINGBOX 8 1 0 0\nSTARTCHAR b\n", end=""), -2)
    T("the_first_refusal_wins", f(8, 1, "STARTCHAR a\nENCODING x\nSTARTCHAR b\n"), -4)
    T("carriage_returns", "STARTFONT 2.1\r\nFONTBOUNDINGBOX 8 1 0 0\r\n\r\nSTARTCHAR a\r\nENCODING 65\r\n"
                          "BBX 8 1 0 0\r\nBITMAP\r\n3c\r\nENDCHAR\r\nENDFONT\r", 0)
    T("carriage_returns", f(8, 1, "STARTCHAR a\nENCODING 65\r\r\n"), -4)               # word 2 is "65" and a byte 13
    T("carriage_returns", f(8, 1, "STARTCHAR a\nENCODING 200\nBITMAP\nENDCHAR\r\r\n"), -6)   # not exactly ENDCHAR
    T("carriage_returns", f(8, 1, "ENDFONT\r\r\nSTARTCHAR a\n", end=""), -6)           # not ENDFONT: reading goes on
    T("keywords_are_exact", f(8, 1, "endfont\nEndFont\nENDFONTS\nSTARTCHARS\nstartchar\n" + ch(65, ["3c"], "8 1 0 0")), 0)
    T("keywords_are_exact", f(8, 1, "STARTCHAR a\nencoding 65\nBBX 8 1 0 0\nBITMAP\n"), -4)
    T("keywords_are_exact", f(8, 1, "STARTCHAR a\nENCODING 65\nbbx 8 1 0 0\nBITMAP\n3c\nENDCHAR\n"), -5)
    T("keywords_are_exact", f(8, 1, "STARTCHAR a\nENCODING 65\nBBX 8 1 0 0\nBITMAPS\nbitmap\n", end=""), -6)
    T("keywords_are_exact", f(8, 1, "STARTCHAR a\nstartchar\nendchar\nendfont\nENCODING 200\nBITMAP\nENDCHAR\n"), 0)
    T("unusual_bytes", f(8, 1, "COMMENT café 日\n" + ch(65, ["3c"], "8 1 0 0")), 0)
    T("unusual_bytes", f(8, 1, "\0\n" + ch(65, ["3c"], "8 1 0 0")), 0)
    T("unusual_bytes", f(8, 1, "\0STARTCHAR a\nENCODING x\n" + ch(65, ["3c"], "8 1 0 0")), 0)
    T("tall_cell", f(8, 64, ch(127, ["%02x" % (i * 3 + 1) for i in range(64)], "8 64 0 0")), 0)
    T("tall_cell", f(8, 64, ch(127, ["%02x" % (i * 3 + 1) for i in range(63)], "8 64 0 0")), -7)
    T("tall_cell", f(8, 64, ch(127, ["%02x" % (i * 3 + 1) for i in range(65)], "8 64 0 0")), -7)
    s.how = ("`put` writes a piece of a file into `f`; `h` is where the file's first two lines end, so each "
             "file below is those lines and the pieces put after them (`f[0..n]`). In `tab_is` a place of "
             "`0 - 1` is no place.")
    return s


STEPS = [step9, step10, step11]


def main():
    apply_md = "--apply" in sys.argv
    os.makedirs(os.path.join(HERE, "proofs"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "shown"), exist_ok=True)
    for make in STEPS:
        s = make()
        with open(os.path.join(HERE, "proofs", s.proof_name()), "w") as fh:
            fh.write(s.proof_file())
        with open(os.path.join(HERE, "shown", s.test_name()), "w") as fh:
            fh.write(s.shown_file())
        section = s.section()
        with open(os.path.join(HERE, "shown", "%02d.md" % s.n), "w") as fh:
            fh.write(section)
        path = os.path.join(HERE, "issues", "%02d.md" % s.n)
        with open(path) as fh:
            text = fh.read()
        cut = text.find("\n## The test\n")
        if cut >= 0:
            text = text[:cut]
        text = text.rstrip("\n") + "\n\n" + section
        if apply_md:
            with open(path, "w") as fh:
                fh.write(text)
        kinds_shown = {k for k, sh, _ in s.cases if sh}
        kinds_held = {k for k, sh, _ in s.cases if not sh}
        print("step %2d  shown %2d  held-out %3d  kinds held-out %2d  section %5d bytes  request with it %5d bytes"
              % (s.n, len(s.shown()), len(s.held()), len(kinds_held - kinds_shown),
                 len(section.encode()), len(text.encode())))


if __name__ == "__main__":
    main()
