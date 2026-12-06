#!/usr/bin/env python3
"""Judge's oracle for webcam-build4, steps 01-08.

Each step's rules are modelled here in Python, read from set/issues/NN.md alone (the seed's
uvc_frame.header / whole / decide are modelled from their documented behaviour in the seed, since
steps 05 and 08 hand their answers on). The script computes the expected answers and writes the
held-out tests set/proofs/<module>_proof<NN>_test.cho; every number in those files comes from here.

Where a request leaves a case open, no assertion is generated for it (see judge/judge-list.md).

Usage: python3 oracle.py            -> writes the eight proof files
       python3 oracle.py --selftest -> checks the models against the requests' own examples
"""
import os
import random
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
PROOFS = os.path.join(os.path.dirname(HERE), "set", "proofs")

# ---------------------------------------------------------------- models: step 01


def answer_meaning(answer, want):
    if answer == want:
        return 0
    if answer >= 0 and answer < want:
        return 1
    if answer == -16:
        return 2
    if answer == -10:
        return 3
    return 4


def buffer_rule(n, count):
    if n < 26 or n > 34:
        return -1
    if count == n:
        return 0
    if count < n:
        return 1
    return 2


# ---------------------------------------------------------------- models: step 02

ROWS = {  # kind -> (request type, request, value or None for alt, uses given length)
    0: (0x21, 0x01, 0x0100, True),
    1: (0xA1, 0x81, 0x0100, True),
    2: (0x21, 0x01, 0x0200, True),
    3: (0x01, 0x0B, None, False),
    4: (0x01, 0x0B, 0, False),
}


def setup(kind, interface, alt, length, outlen, neg_late=False):
    """Answer and the eight bytes (None when nothing is written).

    neg_late: the other reading of the request's rule 2, where a negative interface ("not refused by this
    rule", then "also refused as -2") is refused -2 only after rules 3 and 4."""
    if outlen < 8:
        return -5, None
    if kind not in ROWS:
        return -1, None
    if interface > 255 or (interface < 0 and not neg_late):
        return -2, None
    if kind in (0, 1, 2) and not (26 <= length <= 34):
        return -3, None
    if kind == 3 and (alt > 255 or alt < 0):
        return -4, None
    if interface < 0:
        return -2, None
    rt, rq, value, uses_len = ROWS[kind]
    if value is None:
        value = alt
    ln = length if uses_len else 0
    return 0, [rt, rq, value & 255, value >> 8, interface & 255, interface >> 8, ln & 255, ln >> 8]


# ---------------------------------------------------------------- models: steps 03-05


def interval_kind(n, status):
    if n < 0:
        return -2
    if status not in (0, 1, 2):
        return -1
    if status == 1:
        return 1
    if status == 2:
        return 2
    if n == 0:
        return 3
    return 0


def inside(s, at):
    return at >= 0 and at + 5 <= len(s)


def drop_interval(s, at, kind):
    """Mutates the list s; answers the number. Word 0 outside 0..3 is open: returns 'open'."""
    if not inside(s, at):
        return -1
    if kind == 1:
        st = s[at]
        if st in (1, 2):
            s[at + 3] += 1
            s[at + 4] = 7 if st == 1 else 6
            s[at] = 0
        elif st not in (0, 3):
            return "open"
        return -20
    if kind == 2:
        st = s[at]
        if st == 1:
            s[at] = 2
        elif st not in (0, 2, 3):
            return "open"
        return -21
    if kind == 3:
        return -22
    return -23


# uvc_frame (seed), modelled from its documentation


def header(p, n, m):
    if n < 0 or n > len(p):
        return -1
    if n < 1:
        return -2
    h = p[0]
    if h < 2 or h > n:
        return -2
    flags = p[1]
    need = 2 + (4 if flags // 4 % 2 else 0) + (6 if flags // 8 % 2 else 0)
    if h < need:
        return -3
    if len(m) < 3:
        return -4
    m[0] = flags % 2
    m[1] = flags // 2 % 2
    m[2] = flags // 64 % 2
    return h


APPENDS = []


def _drop_held(s, at, reason):
    s[at + 3] += 1
    s[at + 4] = reason
    s[at] = 0


def _append(s, at, pic, src, frm, n):
    if not inside(s, at):
        return -1
    if frm < 0 or n < 0 or frm + n > len(src):
        return -2
    used = s[at + 2]
    if used < 0 or used > len(pic):
        return -3
    if used + n > len(pic):
        s[at] = 2
        return -4
    for i in range(n):
        pic[used + i] = src[frm + i]
    s[at + 2] = used + n
    APPENDS.append((used, n, frm))
    return 0


def decide(s, at, pic, expected, fid, eof, err, src, frm, n):
    if not inside(s, at):
        return -1
    if s[at] < 0 or s[at] > 3:
        return -1
    if s[at + 2] < 0 or s[at + 2] > len(pic):
        return -1
    if frm < 0 or n < 0 or frm + n > len(src):
        return -2
    if expected < 0:
        return -3
    if not (0 <= fid <= 1 and 0 <= eof <= 1 and 0 <= err <= 1):
        return -5
    if fid != s[at + 1]:
        if s[at] == 1:
            _drop_held(s, at, 7)
        elif s[at] == 2:
            _drop_held(s, at, 6)
        elif s[at] == 3:
            s[at] = 0
    if s[at] == 3:
        return -12
    if s[at] == 2:
        if eof == 1:
            _drop_held(s, at, 6)
        return -16
    if s[at] == 0:
        if err == 1:
            return -11
        s[at] = 1
        s[at + 1] = fid
        s[at + 2] = 0
    if err == 1:
        s[at] = 2
        if eof == 1:
            _drop_held(s, at, 6)
        return -11
    got = _append(s, at, pic, src, frm, n)
    if got == -4:
        if eof == 1:
            _drop_held(s, at, 6)
        return -14
    if got < 0:
        return got
    if eof == 0:
        return -10
    if expected == 0 or s[at + 2] == expected:
        s[at] = 3
        return s[at + 2]
    _drop_held(s, at, 5)
    return -15


def whole(s, at, expected):
    if not inside(s, at):
        return -1
    if expected < 0:
        return -2
    if s[at] == 2:
        return 6
    if expected == 0 or s[at + 2] == expected:
        return 1
    return 5


def take(s, at, pic, expected, src, n, status, m):
    """Mutates s, pic, m. Answers (answer, header_answer_or_None)."""
    k = interval_kind(n, status)
    if k in (-1, -2):
        return k, None
    if k in (1, 2, 3):
        d = drop_interval(s, at, k)
        if d == "open":
            return "open", None
        if d == -1:
            return -1, None
        return {1: -20, 2: -21, 3: -22}[k], None
    h = header(src, n, m)
    if h < 0:
        return -30 + h, h
    return decide(s, at, pic, expected, m[0], m[1], m[2], src, h, n - h), h


# ---------------------------------------------------------------- models: steps 06-08


def markers(pic, n):
    if n < 4:
        return -1
    if n > len(pic):
        return -1
    if pic[0] != 0xFF or pic[1] != 0xD8:
        return -2
    if pic[n - 2] != 0xFF or pic[n - 1] != 0xD9:
        return -3
    return 0


def size_ok(n, expected):
    if expected < 0:
        return -2
    if expected == 0:
        return 0
    if n == expected:
        return 0
    return -1


def crc32(pic, n):
    if n < 0 or n > len(pic):
        return -1
    c = 0xFFFFFFFF
    for i in range(n):
        c = (c ^ pic[i]) & 0xFFFFFFFF
        for _ in range(8):
            if c & 1:
                c = ((c >> 1) ^ 0xEDB88320) & 0xFFFFFFFF
            else:
                c = (c >> 1) & 0xFFFFFFFF
    return (c ^ 0xFFFFFFFF) & 0xFFFFFFFF


def judge(s, at, pic, expected, outlen, at_out):
    """Answers (answer, checksum written or None)."""
    if expected < 0:
        return -2, None
    w = whole(s, at, expected)
    if w in (-1, -2):
        return w, None
    if w == 6:
        return 6, None
    if w == 5:
        return 5, None
    assert w == 1
    if s[at] != 3:
        return -5, None
    n = s[at + 2]
    if n < 0 or n > len(pic):
        return -3, None
    if at_out < 0 or at_out >= outlen:
        return -4, None
    if expected == 0:
        r = markers(pic, n)
        if r in (-1, -2, -3):
            return -40 + r, None
    c = crc32(pic, n)
    return 0, c


# ---------------------------------------------------------------- emitting cancho


def L(v):
    """A cancho literal for an int (the seed writes negatives as 0 - n)."""
    return str(v) if v >= 0 else "(0 - %d)" % (-v)


def B(v):
    return "true" if v else "false"


CHUNK = 120


def emit(path, module_imports, intro, helpers, tests):
    """tests: list of (name, [assert expressions])."""
    out = ["edition 12;", "", "import std.test;"]
    for m in module_imports:
        out.append("import %s;" % m)
    out.append("")
    for line in intro:
        out.append("// " + line if line else "//")
    out.append("")
    out.append(helpers.strip("\n"))
    out.append("")
    count = 0
    nfn = 0
    for name, exprs in tests:
        parts = [exprs[i:i + CHUNK] for i in range(0, len(exprs), CHUNK)] or [[]]
        for j, part in enumerate(parts):
            fname = "test_%s" % name if j == 0 else "test_%s_%d" % (name, j + 1)
            out.append("fn %s() -> [] int {" % fname)
            for e in part:
                out.append("    test.assert(%s);" % e)
                count += 1
            out.append("    return 0;")
            out.append("}")
            out.append("")
            nfn += 1
    text = "\n".join(out)
    with open(path, "w") as f:
        f.write(text)
    return nfn, count, len(text)


INTRO = [
    "Held-out test of step %s (%s). Written by judge/oracle.py from the request",
    "(set/issues/%s.md): every expected number here is that script's answer.",
]


def intro(step, module, more=()):
    return [INTRO[0] % (step, module), INTRO[1] % step] + list(more)


# shared cancho helpers ------------------------------------------------------------

WORDS = """
// fill every word of s with a sentinel
fn wfill[&s](s: &!s [int]) -> [] int {
    var i = 0;
    while i < len(s) {
        s[i] = 0 - 7001 - 13 * i;
        i = i + 1;
    }
    return 0;
}

// true when every word of s outside the block at `at` (all of s when the block is not inside) is the sentinel
fn around[&s](s: &s [int], at: int) -> [] bool {
    let inb = at >= 0 && at + 5 <= len(s);
    var ok = true;
    var i = 0;
    while i < len(s) {
        if !(inb && i >= at && i < at + 5) && s[i] != 0 - 7001 - 13 * i {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}

// set the block's five words, only when the block is inside s
fn block[&s](s: &!s [int], at: int, w0: int, w1: int, w2: int, w3: int, w4: int) -> [] int {
    if at >= 0 && at + 5 <= len(s) {
        s[at] = w0;
        s[at + 1] = w1;
        s[at + 2] = w2;
        s[at + 3] = w3;
        s[at + 4] = w4;
    }
    return 0;
}

// true when the block is not inside s, or its five words are these
fn is5[&s](s: &s [int], at: int, w0: int, w1: int, w2: int, w3: int, w4: int) -> [] bool {
    if at < 0 || at + 5 > len(s) {
        return true;
    }
    return s[at] == w0 && s[at + 1] == w1 && s[at + 2] == w2 && s[at + 3] == w3 && s[at + 4] == w4;
}
"""

BYTES = """
// byte sentinel of index i
fn bs(i: int) -> [] int {
    return (0xC3 + 5 * i) & 255;
}

// fill every byte of p with the sentinel
fn bfill[&p](p: &!p [byte]) -> [] int {
    var i = 0;
    while i < len(p) {
        p[i] = byte_of(bs(i));
        i = i + 1;
    }
    return 0;
}

// true when every byte of p from `from` on is the sentinel
fn bkept[&p](p: &p [byte], from: int) -> [] bool {
    var ok = true;
    var i = from;
    while i < len(p) {
        if int_of(p[i]) != bs(i) {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}

// set the first (up to) eight bytes of p
fn put8[&p](p: &!p [byte], b0: int, b1: int, b2: int, b3: int, b4: int, b5: int, b6: int, b7: int) -> [] int {
    let n = len(p);
    if n > 0 { p[0] = byte_of(b0); }
    if n > 1 { p[1] = byte_of(b1); }
    if n > 2 { p[2] = byte_of(b2); }
    if n > 3 { p[3] = byte_of(b3); }
    if n > 4 { p[4] = byte_of(b4); }
    if n > 5 { p[5] = byte_of(b5); }
    if n > 6 { p[6] = byte_of(b6); }
    if n > 7 { p[7] = byte_of(b7); }
    return 0;
}
"""

# ---------------------------------------------------------------- proof 01


def proof01():
    ex = [((26, 26), 0), ((10, 26), 1), ((-16, 26), 2), ((-10, 26), 3), ((-14, 26), 4), ((30, 26), 4)]
    exb = [((26, 26), 0), ((34, 20), 1), ((26, 27), 2), ((25, 25), -1), ((35, 0), -1)]
    t = []
    a1 = []
    for (a, w), e in ex:
        assert answer_meaning(a, w) == e
        a1.append("uvc_ctl.answer_meaning(%s, %s) == %s" % (L(a), L(w), L(e)))
    t.append(("answer_meaning_examples", a1))
    answers = [-1000000, -100, -17, -16, -15, -14, -13, -11, -10, -9, -4, -3, -2, -1, 0, 1, 9, 10, 25, 26, 27, 30,
               33, 34, 35, 1000, 1 << 40]
    wants = [0, 1, 10, 26, 34, 1000]
    g = []
    for w in wants:
        for a in answers:
            g.append("uvc_ctl.answer_meaning(%s, %s) == %s" % (L(a), L(w), L(answer_meaning(a, w))))
    t.append(("answer_meaning_grid", g))
    # rule 1 is first: an answer equal to want is 0 whatever the number, even a refusal's number
    eq = []
    for w in [-16, -10, -14, -1, -3, -2, -100]:
        eq.append("uvc_ctl.answer_meaning(%s, %s) == 0" % (L(w), L(w)))
    # negative want with another answer: rule 2 never holds (no count is under a negative want)
    for (a, w) in [(0, -1), (5, -1), (-16, -1), (-10, -5), (-1, -2), (0, -16)]:
        eq.append("uvc_ctl.answer_meaning(%s, %s) == %s" % (L(a), L(w), L(answer_meaning(a, w))))
    t.append(("answer_meaning_rule_one_first", eq))
    b = []
    for (n, c), e in exb:
        assert buffer_rule(n, c) == e
        b.append("uvc_ctl.buffer_rule(%s, %s) == %s" % (L(n), L(c), L(e)))
    t.append(("buffer_rule_examples", b))
    bg = []
    for n in [-100, -1, 0, 1, 24, 25, 26, 27, 30, 33, 34, 35, 36, 1000]:
        for c in [-1000, -16, -10, -1, 0, 1, 20, 24, 25, 26, 27, 30, 33, 34, 35, 36, 1000]:
            bg.append("uvc_ctl.buffer_rule(%s, %s) == %s" % (L(n), L(c), L(buffer_rule(n, c))))
    t.append(("buffer_rule_grid", bg))
    return emit(os.path.join(PROOFS, "uvc_ctl_proof01_test.cho"), ["uvc_ctl"], intro("01", "uvc_ctl"), "", t)


# ---------------------------------------------------------------- proof 02

SETUP_HELPERS = BYTES + """
// setup into a fresh slice of `olen` sentinel bytes; true when the answer is `e`, and on 0 the eight bytes are
// these and every byte after them is untouched, and on a refusal no byte is written. e2 is a second refusal
// accepted where the request is open (a negative interface against rules 3 and 4); else e2 is e
fn su(kind: int, iface: int, alt: int, length: int, olen: int, e: int, e2: int, b0: int, b1: int, b2: int, b3: int, b4: int, b5: int, b6: int, b7: int) -> [] bool {
    var ok = false;
    region r {
        let o = alloc_slice[r](olen, byte_of(0));
        bfill(o);
        let got = uvc_ctl.setup(kind, iface, alt, length, o);
        if e == 0 {
            ok = got == 0 && int_of(o[0]) == b0 && int_of(o[1]) == b1 && int_of(o[2]) == b2 && int_of(o[3]) == b3 && int_of(o[4]) == b4 && int_of(o[5]) == b5 && int_of(o[6]) == b6 && int_of(o[7]) == b7 && bkept(o, 8);
        } else {
            ok = (got == e || got == e2) && bkept(o, 0);
        }
    }
    return ok;
}
"""


def su_expr(kind, iface, alt, length, olen):
    e, b = setup(kind, iface, alt, length, olen)
    e2, b2 = setup(kind, iface, alt, length, olen, neg_late=True)
    assert b == b2 and (e == e2 or (e < 0 and e2 < 0))
    b = b or [0] * 8
    return "su(%s)" % ", ".join(L(x) for x in [kind, iface, alt, length, olen, e, e2] + b)


def proof02():
    t = []
    ex = [((0, 1, 0, 26), 0, [0x21, 0x01, 0x00, 0x01, 0x01, 0x00, 0x1A, 0x00]),
          ((1, 1, 0, 26), 0, [0xA1, 0x81, 0x00, 0x01, 0x01, 0x00, 0x1A, 0x00]),
          ((3, 1, 5, 0), 0, [0x01, 0x0B, 0x05, 0x00, 0x01, 0x00, 0x00, 0x00]),
          ((4, 1, 9, 0), 0, [0x01, 0x0B, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00]),
          ((5, 1, 0, 26), -1, None), ((0, 256, 0, 26), -2, None), ((2, 1, 0, 25), -3, None),
          ((3, 1, 256, 0), -4, None)]
    a = []
    for args, e, b in ex:
        got = setup(*args, 8)
        assert got == (e, b), (args, got)
        a.append(su_expr(*args, 8))
        a.append(su_expr(*args, 12))
    t.append(("setup_examples", a))
    # the five rows, written, with an out of exactly 8 and one longer
    rows = []
    for kind in range(5):
        for iface in [0, 1, 2, 127, 255]:
            for alt in [0, 1, 7, 255]:
                for length in [26, 27, 30, 34]:
                    for olen in [8, 9]:
                        rows.append(su_expr(kind, iface, alt, length, olen))
    t.append(("setup_rows", rows))
    # every refusal and their order, over a grid of each argument's edges
    grid = []
    for kind in [-1, 0, 1, 2, 3, 4, 5, 99]:
        for iface in [-1, 0, 255, 256, -300]:
            for alt in [-1, 0, 255, 256]:
                for length in [-1, 0, 25, 26, 34, 35, 1000]:
                    for olen in [7, 8]:
                        grid.append(su_expr(kind, iface, alt, length, olen))
    t.append(("setup_refusal_grid", grid))
    # a slice under 8 is -5 before anything else, and nothing is written
    short = []
    for olen in [0, 1, 7]:
        for args in [(0, 1, 0, 26), (5, 1, 0, 26), (0, 256, 0, 26), (2, 1, 0, 25), (3, 1, 256, 0), (4, 1, 9, 0)]:
            short.append(su_expr(*args, olen))
    t.append(("setup_short_out_first", short))
    return emit(os.path.join(PROOFS, "uvc_ctl_proof02_test.cho"), ["uvc_ctl"], intro("02", "uvc_ctl"),
                SETUP_HELPERS, t)


# ---------------------------------------------------------------- proof 03


def proof03():
    t = []
    ex = [((0, 0), 3), ((5, 0), 0), ((0, 1), 1), ((7, 2), 2), ((0, 3), -1), ((-1, 0), -2), ((-1, 9), -2)]
    a = []
    for (n, st), e in ex:
        assert interval_kind(n, st) == e
        a.append("uvc_pay.interval_kind(%s, %s) == %s" % (L(n), L(st), L(e)))
    t.append(("interval_kind_examples", a))
    g = []
    for n in [-1000, -2, -1, 0, 1, 2, 5, 1000, 1 << 40]:
        for st in [-1000, -2, -1, 0, 1, 2, 3, 4, 7, 9, 255, 1000]:
            g.append("uvc_pay.interval_kind(%s, %s) == %s" % (L(n), L(st), L(interval_kind(n, st))))
    t.append(("interval_kind_grid", g))
    return emit(os.path.join(PROOFS, "uvc_pay_proof03_test.cho"), ["uvc_pay"], intro("03", "uvc_pay"), "", t)


# ---------------------------------------------------------------- proof 04

DROP_HELPERS = WORDS + """
// drop_interval on a fresh s of `slen` sentinel words with the block's words set (when inside); true when the
// answer is `e`, the block holds e0..e4 after, and no word outside the block was written
fn dr(slen: int, at: int, w0: int, w1: int, w2: int, w3: int, w4: int, kind: int, e: int, e0: int, e1: int, e2: int, e3: int, e4: int) -> [] bool {
    var ok = false;
    region r {
        let s = alloc_slice[r](slen, 0);
        wfill(s);
        block(s, at, w0, w1, w2, w3, w4);
        let got = uvc_pay.drop_interval(s, at, kind);
        ok = got == e && is5(s, at, e0, e1, e2, e3, e4) && around(s, at);
    }
    return ok;
}
"""


def dr_expr(slen, at, w, kind):
    s = [0] * slen
    if inside(s, at):
        s[at:at + 5] = list(w)
    e = drop_interval(s, at, kind)
    if e == "open":
        return None
    after = s[at:at + 5] if inside(s, at) else [0] * 5
    return "dr(%s)" % ", ".join(L(x) for x in [slen, at] + list(w) + [kind, e] + after)


def proof04():
    t = []
    a = []
    # the request's examples (words 1 to 4 all 0)
    for (w0, kind, e, after) in [(1, 1, -20, [0, 0, 0, 1, 7]), (2, 1, -20, [0, 0, 0, 1, 6]),
                                 (1, 2, -21, [2, 0, 0, 0, 0]), (3, 1, -20, [3, 0, 0, 0, 0]),
                                 (0, 3, -22, [0, 0, 0, 0, 0])]:
        s = [w0, 0, 0, 0, 0]
        assert drop_interval(s, 0, kind) == e and s == after, (w0, kind, s)
        for slen, at in [(5, 0), (9, 2)]:
            a.append(dr_expr(slen, at, [w0, 0, 0, 0, 0], kind))
    for slen, at in [(5, -1), (5, 1), (4, 0), (0, 0)]:
        a.append(dr_expr(slen, at, [1, 0, 0, 0, 0], 1))
    t.append(("drop_interval_examples", a))
    g = []
    places = [(5, 0), (9, 2), (9, 4), (6, 1)]
    words = [(0, 0, 0, 0), (1, 4, 3, 5), (0, 9, 2, 7), (1, 0, 41, 6)]
    for slen, at in places:
        for w0 in [0, 1, 2, 3]:
            for w in words:
                for kind in [-1, 0, 1, 2, 3, 4, 5, 20, 23]:
                    x = dr_expr(slen, at, [w0] + list(w), kind)
                    if x:
                        g.append(x)
    t.append(("drop_interval_grid", g))
    o = []
    # not inside: -1, nothing written, whatever the kind and the words
    for slen, at in [(9, -1), (9, 5), (9, 6), (9, 100), (4, 0), (0, 0), (5, -5), (1, 0), (5, 1)]:
        for kind in [-1, 0, 1, 2, 3, 4]:
            o.append(dr_expr(slen, at, [1, 1, 1, 1, 1], kind))
    t.append(("drop_interval_not_inside", o))
    return emit(os.path.join(PROOFS, "uvc_pay_proof04_test.cho"), ["uvc_pay"], intro("04", "uvc_pay"),
                DROP_HELPERS, t)


# ---------------------------------------------------------------- proof 05

TAKE_HELPERS = WORDS + BYTES + """
// source byte i (bytes 0 and 1 are the header's, set by the caller)
fn ss(i: int) -> [] int {
    return (i * 17 + 3) & 255;
}

// scratch sentinel of word i
fn ms(i: int) -> [] int {
    return 0 - 9001 - 11 * i;
}

// true when pic[i] is src[from + i - start] for start <= i < start + cnt, and the sentinel elsewhere
fn pic_is[&p, &q](pic: &p [byte], start: int, cnt: int, src: &q [byte], from: int) -> [] bool {
    var ok = true;
    var i = 0;
    while i < len(pic) {
        if i >= start && i < start + cnt {
            if int_of(pic[i]) != int_of(src[from + i - start]) {
                ok = false;
            }
        } else if int_of(pic[i]) != bs(i) {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}

// mw 0: m untouched; mw 1: m[0..2] are f0 f1 f2 and the rest untouched; mw 2: not judged (open)
fn m_is[&m](m: &m [int], mw: int, f0: int, f1: int, f2: int) -> [] bool {
    if mw == 2 {
        return true;
    }
    var ok = true;
    var i = 0;
    while i < len(m) {
        if mw == 1 && i == 0 {
            if m[i] != f0 { ok = false; }
        } else if mw == 1 && i == 1 {
            if m[i] != f1 { ok = false; }
        } else if mw == 1 && i == 2 {
            if m[i] != f2 { ok = false; }
        } else if m[i] != ms(i) {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}

// take on fresh slices: s of slen sentinel words with the block set (when inside), pic of plen sentinel bytes,
// src of srclen bytes with header bytes b0 b1, m of mlen sentinel words. True when the answer is e, the block is
// e0..e4 (when inside) with nothing else of s written, pic holds src[pfrom..] at pstart for pcnt bytes and is
// untouched elsewhere, and m is as mw says
fn tk(slen: int, at: int, w0: int, w1: int, w2: int, w3: int, w4: int, plen: int, expected: int, srclen: int, b0: int, b1: int, n: int, status: int, mlen: int, e: int, e0: int, e1: int, e2: int, e3: int, e4: int, pstart: int, pcnt: int, pfrom: int, mw: int, f0: int, f1: int, f2: int) -> [] bool {
    var ok = false;
    region r {
        let s = alloc_slice[r](slen, 0);
        wfill(s);
        block(s, at, w0, w1, w2, w3, w4);
        let pic = alloc_slice[r](plen, byte_of(0));
        bfill(pic);
        let src = alloc_slice[r](srclen, byte_of(0));
        var i = 0;
        while i < srclen {
            src[i] = byte_of(ss(i));
            i = i + 1;
        }
        if srclen > 0 { src[0] = byte_of(b0); }
        if srclen > 1 { src[1] = byte_of(b1); }
        let m = alloc_slice[r](mlen, 0);
        i = 0;
        while i < mlen {
            m[i] = ms(i);
            i = i + 1;
        }
        let got = uvc_pay.take(s, at, pic, expected, src, n, status, m);
        ok = got == e && is5(s, at, e0, e1, e2, e3, e4) && around(s, at) && pic_is(pic, pstart, pcnt, src, pfrom) && m_is(m, mw, f0, f1, f2);
    }
    return ok;
}
"""


def tk_expr(slen, at, w, plen, expected, srclen, b0, b1, n, status, mlen):
    s = [0] * slen
    if inside(s, at):
        s[at:at + 5] = list(w)
    before = list(s)
    pic0 = [(0xC3 + 5 * i) & 255 for i in range(plen)]
    pic = list(pic0)
    src = [(i * 17 + 3) & 255 for i in range(srclen)]
    if srclen > 0:
        src[0] = b0
    if srclen > 1:
        src[1] = b1
    msent = [-9001 - 11 * i for i in range(mlen)]
    m = list(msent)
    del APPENDS[:]
    e, h = take(s, at, pic, expected, src, n, status, m)
    if e == "open":
        return None
    after = s[at:at + 5] if inside(s, at) else [0] * 5
    pstart, pcnt, pfrom = APPENDS[0] if APPENDS else (0, 0, 0)
    assert len(APPENDS) <= 1
    exp = list(pic0)
    for j in range(pcnt):
        exp[pstart + j] = src[pfrom + j]
    assert exp == pic, (slen, at, w, plen, expected, b0, b1, n)
    if h is None or h < 0:
        mw, f = 0, [0, 0, 0]
        assert m == msent
    elif e in (-1, -2, -3, -5):
        mw, f = 2, [0, 0, 0]  # header wrote m, decide refused: "nothing is written on a refusal" is open here
    else:
        mw, f = 1, m[:3]
    args = [slen, at] + list(w) + [plen, expected, srclen, b0, b1, n, status, mlen, e] + after + [pstart, pcnt, pfrom, mw] + f
    return "tk(%s)" % ", ".join(L(x) for x in args)


def proof05():
    t = []
    a = []
    # the request's examples: block inside, state 0 unless said; nothing is written in any of them
    for st0, n, status, e, after0 in [(0, 0, 1, -20, 0), (0, 0, 0, -22, 0), (1, 5, 2, -21, 2), (0, 5, 2, -21, 0),
                                      (0, 5, 7, -1, 0), (0, -1, 0, -2, 0), (1, 5, 7, -1, 1), (1, -1, 0, -2, 1)]:
        s = [st0, 0, 0, 3, 7]
        got, _ = take(s, 0, [0] * 8, 0, [2, 2, 9, 9, 9], n, status, [0, 0, 0])
        assert got == e and s[0] == after0 and s[3] == 3 and s[4] == 7, (st0, n, status, got, s)
        for slen, at in [(5, 0), (9, 2)]:
            a.append(tk_expr(slen, at, [st0, 0, 0, 3, 7], 8, 0, 8, 2, 2, n, status, 3))
    t.append(("take_examples", a))

    # rule 1: interval_kind's refusals come first, whatever the block, the header or m
    r1 = []
    for slen, at in [(9, 2), (9, -1), (9, 5), (4, 0), (0, 0)]:
        for n, status in [(-1, 0), (-1, 9), (-5, 1), (-1, 2), (5, 7), (0, 3), (5, -1), (0, -1), (3, 1000)]:
            for b0, mlen in [(2, 3), (1, 2)]:
                r1.append(tk_expr(slen, at, [1, 0, 2, 4, 6], 6, 0, 6, b0, 1, n, status, mlen))
    t.append(("take_kind_refusals_first", r1))

    # rule 2: missed, error, empty, against every state, inside and not
    r2 = []
    for slen, at in [(5, 0), (9, 2), (9, 4), (9, -1), (9, 5), (3, 0)]:
        for w0 in [0, 1, 2, 3]:
            for n, status in [(0, 1), (5, 1), (0, 2), (5, 2), (0, 0)]:
                for b0, mlen in [(2, 3), (0, 1)]:
                    x = tk_expr(slen, at, [w0, 1, 3, 4, 5], 6, 0, 6, b0, 3, n, status, mlen)
                    if x:
                        r2.append(x)
    t.append(("take_not_a_payload", r2))

    # rule 3: header refusals as -31..-34, before the block is looked at, nothing written
    r3 = []
    for slen, at in [(9, 2), (5, 0), (9, -1), (9, 5)]:
        for w0 in [0, 1, 3]:
            cases = [
                (4, 2, 0, 5, 3),    # n over len(src): header -1 -> -31
                (8, 1, 0, 4, 3),    # byte 0 under 2: -32
                (8, 0, 0, 4, 3),
                (8, 5, 0, 4, 3),    # byte 0 over n: -32
                (8, 2, 4, 4, 3),    # PTS needs 6: -33
                (8, 5, 4, 5, 3),
                (8, 7, 8, 7, 3),    # SCR needs 8: -33
                (12, 11, 12, 11, 3),  # both need 12: -33
                (8, 2, 0, 4, 2),    # m under 3: -34
                (8, 2, 1, 4, 0),
                (8, 1, 0, 4, 2),    # byte 0 refused before m: -32
                (8, 2, 4, 4, 2),    # flags refused before m: -33
                (4, 2, 0, 5, 2),    # n outside src before m: -31
            ]
            for srclen, b0, b1, n, mlen in cases:
                r3.append(tk_expr(slen, at, [w0, 0, 0, 2, 5], 8, 0, srclen, b0, b1, n, 0, mlen))
    t.append(("take_header_refusals", r3))

    # rule 4: decide's answer, unchanged, over states x FID x EOF x ERR x data x expected
    r4 = []
    for slen, at in [(9, 2)]:
        for w0 in [0, 1, 2, 3]:
            for w1 in [0, 1]:
                for w2 in [0, 2]:
                    for flags in [0, 1, 2, 3, 64, 65, 66, 67]:
                        for d in [0, 3]:
                            for expected in [0, 3, 5]:
                                r4.append(tk_expr(slen, at, [w0, w1, w2, 4, 6], 5, expected, 2 + d + 3, 2, flags,
                                                  2 + d, 0, 3))
    t.append(("take_payload_grid", r4))

    r5 = []
    # a header longer than 2 (PTS, SCR, both), extra flag bits, src longer than n, a longer m
    for slen, at in [(5, 0), (9, 4)]:
        for w0 in [0, 1, 3]:
            for b0, flags in [(6, 4 | 2), (8, 8 | 2), (12, 12 | 2), (12, 12 | 3), (7, 4 | 128 | 2), (2, 0x80 | 0x20 | 0x10 | 2),
                              (6, 4), (3, 2)]:
                for d in [0, 1, 4]:
                    for expected in [0, 4]:
                        for mlen in [3, 5]:
                            r5.append(tk_expr(slen, at, [w0, 0, 0, 1, 7], 6, expected, b0 + d + 4, b0, flags,
                                              b0 + d, 0, mlen))
    # data that does not fit (-14), a count over the frame (-15), a delivered picture with the same FID (-12)
    for w0, w2 in [(1, 3), (1, 5), (0, 0), (3, 4), (2, 1)]:
        for flags in [0, 2, 1, 3]:
            for d in [0, 1, 2, 3, 7]:
                for expected in [0, 5, 6]:
                    r5.append(tk_expr(9, 2, [w0, 0, w2, 0, 0], 5, expected, 2 + d, 2, flags, 2 + d, 0, 3))
    t.append(("take_payload_more", r5))

    r6 = []
    # decide's own refusals reach the caller unchanged: block not inside (-1), word 0 not a state (-1),
    # word 2 outside pic (-1), expected under 0 (-3)
    for slen, at, w, expected in [(9, -1, [0, 0, 0, 0, 0], 0), (9, 5, [0, 0, 0, 0, 0], 0), (4, 0, [0] * 5, 0),
                                  (9, 2, [4, 0, 0, 0, 0], 0), (9, 2, [-1, 0, 0, 0, 0], 0),
                                  (9, 2, [1, 0, 9, 0, 0], 0), (9, 2, [1, 0, -1, 0, 0], 0),
                                  (9, 2, [0, 0, 0, 0, 0], -1), (9, 2, [1, 0, 2, 0, 0], -7)]:
        for flags in [0, 3]:
            r6.append(tk_expr(slen, at, w, 6, expected, 8, 2, flags, 5, 0, 3))
    t.append(("take_decide_refusals", r6))
    return emit(os.path.join(PROOFS, "uvc_pay_proof05_test.cho"), ["uvc_frame", "uvc_pay"], intro(
        "05", "uvc_pay", ["Where header has written m and decide then refuses (-1, -3), m is not judged: the",
                          "request says nothing is written on a refusal, yet header must write m first."]),
        TAKE_HELPERS, t)


# ---------------------------------------------------------------- proof 06

MARK_HELPERS = BYTES + """
// markers on a slice of exactly plen bytes (b0..b7, the first plen of them)
fn mk(plen: int, n: int, b0: int, b1: int, b2: int, b3: int, b4: int, b5: int, b6: int, b7: int) -> [] int {
    var got = 0;
    region r {
        let p = alloc_slice[r](plen, byte_of(0));
        put8(p, b0, b1, b2, b3, b4, b5, b6, b7);
        got = uvc_check.markers(p, n);
    }
    return got;
}
"""


def mk_expr(bs, n):
    e = markers(bs, n)
    b8 = list(bs) + [0] * (8 - len(bs))
    return "mk(%s) == %s" % (", ".join(L(x) for x in [len(bs), n] + b8), L(e))


def proof06():
    t = []
    a = []
    for bs, n, e in [([0xFF, 0xD8, 0, 0, 0xFF, 0xD9], 6, 0), ([0xFF, 0xD8, 0, 0, 0xFF, 0xD9], 5, -3),
                     ([0x00, 0xD8, 0, 0xFF, 0xD9], 5, -2), ([0xFF, 0xD8, 0xFF], 3, -1),
                     ([0xFF, 0xD8, 0xFF, 0xD9], 4, 0), ([0xFF, 0xD8, 0xFF, 0xD9], 5, -1)]:
        assert markers(bs, n) == e
        a.append(mk_expr(bs, n))
    t.append(("markers_examples", a))
    g = []
    # every length 0..8 against every n from -2 to len+2, over structured bytes
    ends = [[0xFF, 0xD9], [0x00, 0xD9], [0xFF, 0x00], [0xD9, 0xFF], [0xFF, 0xD8]]
    starts = [[0xFF, 0xD8], [0x00, 0xD8], [0xFF, 0x00], [0xD8, 0xFF], [0xFF, 0xD9]]
    seen = set()
    for plen in range(0, 9):
        for st in starts:
            for en in ends:
                for k in range(2, max(plen, 2) + 1):  # the end marker ends at k
                    bs = [0x11] * plen
                    for i, v in enumerate(en):
                        j = k - 2 + i
                        if 0 <= j < plen:
                            bs[j] = v
                    for i, v in enumerate(st):
                        if i < plen:
                            bs[i] = v
                    for n in range(-2, plen + 3):
                        key = (tuple(bs), n)
                        if key in seen:
                            continue
                        seen.add(key)
                        g.append(mk_expr(bs, n))
    t.append(("markers_grid", g))
    extra = []
    rnd = random.Random(6)
    sym = [0xFF, 0xD8, 0xD9, 0x00]
    for _ in range(300):
        plen = rnd.randint(0, 8)
        bs = [rnd.choice(sym) for _ in range(plen)]
        n = rnd.randint(-3, plen + 2)
        if (tuple(bs), n) in seen:
            continue
        seen.add((tuple(bs), n))
        extra.append(mk_expr(bs, n))
    # n far outside
    for n in [-1000, 1 << 40, 9, 100]:
        extra.append(mk_expr([0xFF, 0xD8, 0xFF, 0xD9, 0xFF, 0xD8, 0xFF, 0xD9], n))
    t.append(("markers_random", extra))
    return emit(os.path.join(PROOFS, "uvc_check_proof06_test.cho"), ["uvc_check"], intro("06", "uvc_check"),
                MARK_HELPERS, t)


# ---------------------------------------------------------------- proof 07

CRC_HELPERS = BYTES + """
// crc32 of the first n bytes of a slice of exactly plen bytes: b0..b7 then (i * mul + add) & 255 from byte 8
fn cr(plen: int, n: int, mul: int, add: int, b0: int, b1: int, b2: int, b3: int, b4: int, b5: int, b6: int, b7: int) -> [] int {
    var got = 0;
    region r {
        let p = alloc_slice[r](plen, byte_of(0));
        var i = 8;
        while i < plen {
            p[i] = byte_of((i * mul + add) & 255);
            i = i + 1;
        }
        put8(p, b0, b1, b2, b3, b4, b5, b6, b7);
        got = uvc_check.crc32(p, n);
    }
    return got;
}

// crc32 of the first n bytes of a slice of exactly plen bytes, byte i being (i * mul + add) & 255
fn crp(plen: int, n: int, mul: int, add: int) -> [] int {
    var got = 0;
    region r {
        let p = alloc_slice[r](plen, byte_of(0));
        var i = 0;
        while i < plen {
            p[i] = byte_of((i * mul + add) & 255);
            i = i + 1;
        }
        got = uvc_check.crc32(p, n);
    }
    return got;
}
"""


def cr_bytes(plen, mul, add, b8):
    bs = [(i * mul + add) & 255 for i in range(plen)]
    for i in range(min(8, plen)):
        bs[i] = b8[i]
    return bs


def proof07():
    t = []
    a = []
    for (n, ex), e in [((100, 0), 0), ((100, 100), 0), ((99, 100), -1), ((100, -1), -2), ((-5, -1), -2)]:
        assert size_ok(n, ex) == e
        a.append("uvc_check.size_ok(%s, %s) == %s" % (L(n), L(ex), L(e)))
    t.append(("size_ok_examples", a))
    g = []
    for n in [-1000, -5, -1, 0, 1, 99, 100, 101, 1 << 40]:
        for ex in [-1000, -2, -1, 0, 1, 99, 100, 101, 1 << 40]:
            g.append("uvc_check.size_ok(%s, %s) == %s" % (L(n), L(ex), L(size_ok(n, ex))))
    t.append(("size_ok_grid", g))

    c = []
    # the check value the request gives, and the empty count
    nine = list(b"123456789")
    assert crc32(nine, 9) == 0xCBF43926 == 3421780262 == zlib.crc32(bytes(nine))
    c.append("cr(9, 9, 0, 0x39, %s) == 3421780262" % ", ".join(str(x) for x in nine[:8]))
    c.append("cr(9, 0, 0, 0x39, %s) == 0" % ", ".join(str(x) for x in nine[:8]))
    c.append("crp(0, 0, 1, 0) == 0")
    # a longer slice than n: only the first n count
    for plen, n, mul, add, b8 in [(12, 9, 13, 5, nine[:8]), (9, 8, 0, 0x39, nine[:8]), (9, 1, 0, 0x39, nine[:8])]:
        bs = cr_bytes(plen, mul, add, b8)
        e = crc32(bs, n)
        assert e == zlib.crc32(bytes(bs[:n]))
        c.append("cr(%d, %d, %d, %d, %s) == %d" % (plen, n, mul, add, ", ".join(str(x) for x in b8), e))
    t.append(("crc32_check_value", c))

    v = []
    rnd = random.Random(7)
    # short inputs, each byte value, n from 0 to the slice's length
    for plen in range(0, 9):
        for trial in range(6):
            b8 = [rnd.randrange(256) for _ in range(8)]
            if trial == 0:
                b8 = [0xFF] * 8
            if trial == 1:
                b8 = [0x00] * 8
            if trial == 2:
                b8 = [0x80, 0x01, 0x7F, 0xFE, 0xD8, 0xD9, 0x55, 0xAA]
            bs = cr_bytes(plen, 0, 0, b8)
            for n in range(0, plen + 1):
                e = crc32(bs, n)
                assert e == zlib.crc32(bytes(bs[:n]))
                v.append("cr(%d, %d, 0, 0, %s) == %d" % (plen, n, ", ".join(str(x) for x in b8), e))
    t.append(("crc32_short", v))
    lg = []
    # long inputs: every byte value, and two patterns, whole and a prefix
    for plen, mul, add in [(256, 1, 0), (300, 37, 11), (1000, 101, 250), (64, 255, 255), (513, 3, 128)]:
        bs = [(i * mul + add) & 255 for i in range(plen)]
        for n in sorted({0, 1, plen // 2, plen - 1, plen}):
            e = crc32(bs, n)
            assert e == zlib.crc32(bytes(bs[:n]))
            lg.append("crp(%d, %d, %d, %d) == %d" % (plen, n, mul, add, e))
    t.append(("crc32_long", lg))
    rf = []
    # refusals: n under 0, n over the slice (nothing read past it)
    for plen in [0, 1, 4, 9]:
        for n in [-1, -1000, plen + 1, plen + 100, 1 << 40]:
            rf.append("crp(%d, %s, 7, 3) == %s" % (plen, L(n), L(crc32([0] * plen, n))))
    t.append(("crc32_refusals", rf))
    return emit(os.path.join(PROOFS, "uvc_check_proof07_test.cho"), ["uvc_check"], intro("07", "uvc_check"),
                CRC_HELPERS, t)


# ---------------------------------------------------------------- proof 08

JUDGE_HELPERS = WORDS + BYTES + """
// out sentinel of word i
fn os_(i: int) -> [] int {
    return 0 - 5003 - 17 * i;
}

// judge on fresh slices: s of slen sentinel words with the block set (when inside), pic of exactly plen bytes
// b0..b7 then (i * 29 + 7) & 255, out of olen sentinel words. True when the answer is e, s is untouched, and out
// holds c at at_out when e is 0 and is untouched otherwise
fn jg(slen: int, at: int, w0: int, w1: int, w2: int, w3: int, w4: int, plen: int, b0: int, b1: int, b2: int, b3: int, b4: int, b5: int, b6: int, b7: int, expected: int, olen: int, at_out: int, e: int, c: int) -> [] bool {
    var ok = false;
    region r {
        let s = alloc_slice[r](slen, 0);
        wfill(s);
        block(s, at, w0, w1, w2, w3, w4);
        let pic = alloc_slice[r](plen, byte_of(0));
        var i = 8;
        while i < plen {
            pic[i] = byte_of((i * 29 + 7) & 255);
            i = i + 1;
        }
        put8(pic, b0, b1, b2, b3, b4, b5, b6, b7);
        let out = alloc_slice[r](olen, 0);
        i = 0;
        while i < olen {
            out[i] = os_(i);
            i = i + 1;
        }
        let got = uvc_check.judge(s, at, pic, expected, out, at_out);
        var oo = true;
        i = 0;
        while i < olen {
            if e == 0 && i == at_out {
                if out[i] != c { oo = false; }
            } else if out[i] != os_(i) {
                oo = false;
            }
            i = i + 1;
        }
        ok = got == e && is5(s, at, w0, w1, w2, w3, w4) && around(s, at) && oo;
    }
    return ok;
}
"""

PICS = {
    "good6": [0xFF, 0xD8, 0x00, 0x00, 0xFF, 0xD9],
    "badstart6": [0x00, 0xD8, 0x00, 0x00, 0xFF, 0xD9],
    "badsecond6": [0xFF, 0x00, 0x00, 0x00, 0xFF, 0xD9],
    "good4of6": [0xFF, 0xD8, 0xFF, 0xD9, 0x12, 0x34],
    "badend6": [0xFF, 0xD8, 0x00, 0x00, 0xFF, 0x00],
    "badboth6": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
    "good4": [0xFF, 0xD8, 0xFF, 0xD9],
    # bytes 8 and 9 come from the helper's pattern (i * 29 + 7) & 255: 239, 12
    "pic10": [0xFF, 0xD8, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 239, 12],
}


def pic_bytes(spec):
    plen = len(spec)
    bs = [(i * 29 + 7) & 255 for i in range(plen)]
    for i in range(min(8, plen)):
        bs[i] = spec[i]
    return bs


def jg_expr(slen, at, w, spec, expected, olen, at_out):
    s = [0] * slen
    if inside(s, at):
        s[at:at + 5] = list(w)
    bs = pic_bytes(spec)
    e, c = judge(s, at, bs, expected, olen, at_out)
    b8 = (list(spec) + [0] * 8)[:8]
    args = [slen, at] + list(w) + [len(spec)] + b8 + [expected, olen, at_out, e, c if c is not None else 0]
    return "jg(%s)" % ", ".join(L(x) for x in args)


def proof08():
    t = []
    a = []
    g6 = PICS["good6"]
    # the request's examples: block at 0 in an s of 5 words
    for w0, w2, ex, spec, e in [(3, 6, 0, g6, 0), (2, 6, 0, g6, 6), (1, 6, 0, g6, -5), (0, 0, 0, g6, -5),
                                (3, 6, 7, g6, 5), (3, 5, 0, PICS["badstart6"], -42), (3, 6, 6, g6, 0)]:
        s = [w0, 0, w2, 0, 0]
        got, c = judge(s, 0, pic_bytes(spec), ex, 2, 1)
        assert got == e, (w0, w2, ex, got)
        if e == 0:
            assert c == zlib.crc32(bytes(g6))
        a.append(jg_expr(5, 0, [w0, 0, w2, 0, 0], spec, ex, 2, 1))
    a.append(jg_expr(5, -1, [3, 0, 6, 0, 0], g6, 0, 2, 1))   # at -1: -1
    a.append(jg_expr(5, 0, [3, 0, 6, 0, 0], g6, -1, 2, 1))   # expected -1: -2
    a.append(jg_expr(5, -1, [3, 0, 6, 0, 0], g6, -1, 2, 1))  # both: -2 first (before anything is read)
    t.append(("judge_examples", a))

    g = []
    specs = ["good6", "badstart6", "badsecond6", "good4of6", "badend6", "badboth6"]
    for w0 in [0, 1, 2, 3, 7, -1]:
        for w2 in [-1, 0, 3, 4, 6, 7]:
            for ex in [-1, 0, 3, 4, 6, 7]:
                for sp in specs:
                    g.append(jg_expr(9, 2, [w0, 1, w2, 5, 6], PICS[sp], ex, 3, 1))
    t.append(("judge_grid", g))

    p = []
    # where the block is, and where the checksum goes
    for slen, at in [(5, 0), (9, 4), (9, 5), (9, -1), (4, 0), (0, 0), (9, 100)]:
        for olen, at_out in [(1, 0), (3, 2), (3, 3), (3, -1), (0, 0), (5, 0)]:
            for w0, w2, ex, sp in [(3, 6, 0, "good6"), (3, 6, 6, "good6"), (3, 4, 0, "good4of6"),
                                   (3, 6, 0, "badend6"), (3, 7, 0, "badend6"), (2, 6, 0, "good6"),
                                   (1, 6, 0, "good6"), (3, 3, 0, "good6"), (3, 4, 4, "badboth6")]:
                p.append(jg_expr(slen, at, [w0, 0, w2, 0, 0], PICS[sp], ex, olen, at_out))
    t.append(("judge_places", p))

    o = []
    # order: -5 before -3, -3 before -4, -4 before markers, whole's 5/6 before -5
    for w0, w2, ex, sp, olen, at_out in [
            (1, 99, 0, "badboth6", 3, 9),     # -5 before -3 and -4
            (0, -1, 0, "badboth6", 3, 9),
            (3, 99, 0, "badboth6", 3, 9),     # -3 before -4 and markers
            (3, 7, 0, "badboth6", 3, 9),
            (3, -1, 0, "badboth6", 0, 0),
            (3, 6, 0, "badboth6", 3, 9),      # -4 before markers
            (3, 6, 0, "badboth6", 3, 3),
            (1, 6, 7, "good6", 3, 9),         # whole's 5 before -5
            (2, 99, 0, "badboth6", 0, 0),     # whole's 6 first
            (2, 6, 6, "good6", 1, 0),
            (3, 2, 0, "good6", 3, 0),         # n under 4: markers -1 -> -41
            (3, 0, 0, "good6", 3, 0),
            (3, 3, 0, "good6", 3, 0),
            (3, 0, 0, "badboth6", 3, 0),
            (3, 6, 6, "badboth6", 3, 0),      # expected over 0: no marker check, the checksum is written
            (3, 2, 2, "badboth6", 3, 0),
            (3, 0, 7, "good6", 3, 0),         # count not expected: 5
            (3, 10, 10, "pic10", 3, 1),      # a 10-byte picture
            (3, 10, 0, "pic10", 3, 1),
            (3, 9, 0, "pic10", 3, 1),
            (3, 7, 7, "good6", 3, 0),         # expected over len(pic), whole says 1: -3
            (3, 7, 7, "good6", 3, 5),
    ]:
        o.append(jg_expr(9, 2, [w0, 0, w2, 0, 0], PICS[sp], ex, olen, at_out))
    t.append(("judge_order", o))
    return emit(os.path.join(PROOFS, "uvc_check_proof08_test.cho"), ["uvc_frame", "uvc_check"],
                intro("08", "uvc_check"), JUDGE_HELPERS, t)


def main():
    os.makedirs(PROOFS, exist_ok=True)
    for f in [proof01, proof02, proof03, proof04, proof05, proof06, proof07, proof08]:
        nfn, count, size = f()
        print("%s: %d test functions, %d assertions, %d bytes" % (f.__name__, nfn, count, size))


if __name__ == "__main__":
    main()
