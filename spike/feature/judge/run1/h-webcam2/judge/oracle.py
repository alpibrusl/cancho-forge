#!/usr/bin/env python3
"""Held-out oracle and test generator for camera steps 01-08.

Written from the requests spec/01.md .. spec/08.md only.
    python3 judge/oracle.py
writes set/proofs/<module>_proof<step>_test.cho for each step.
Imports only sys, random, os.
"""
import sys
import random
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PROOFS = os.path.join(ROOT, "set", "proofs")

# ============================================================ oracle

# ---- step 01 (uvc_ctl)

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

# ---- step 02 (uvc_ctl): returns (answer, bytes or None); out_len is len(out)

def setup(kind, interface, alt, length, out_len):
    if out_len < 8:
        return -5, None
    if kind < 0 or kind > 4:
        return -1, None
    if interface < 0 or interface > 255:
        return -2, None
    if kind in (0, 1, 2) and (length < 26 or length > 34):
        return -3, None
    if kind == 3 and (alt < 0 or alt > 255):
        return -4, None
    if kind == 0:
        rt, rq, val, idx, ln = 0x21, 0x01, 0x0100, interface, length
    elif kind == 1:
        rt, rq, val, idx, ln = 0xA1, 0x81, 0x0100, interface, length
    elif kind == 2:
        rt, rq, val, idx, ln = 0x21, 0x01, 0x0200, interface, length
    elif kind == 3:
        rt, rq, val, idx, ln = 0x01, 0x0B, alt, interface, 0
    else:
        rt, rq, val, idx, ln = 0x01, 0x0B, 0, interface, 0
    b = [rt, rq, val & 255, val >> 8, idx & 255, idx >> 8, ln & 255, ln >> 8]
    return 0, b

# ---- step 03 (uvc_pay)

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

# ---- step 04 (uvc_pay): s is a list of ints, mutated

def block_inside(s, at):
    return at >= 0 and at + 5 <= len(s)


def drop_interval(s, at, kind):
    if not block_inside(s, at):
        return -1
    if kind == 1:
        if s[at] == 1 or s[at] == 2:
            s[at + 3] = s[at + 3] + 1
            s[at + 4] = 7 if s[at] == 1 else 6
            s[at] = 0
        return -20
    if kind == 2:
        if s[at] == 1:
            s[at] = 2
        return -21
    if kind == 3:
        return -22
    return -23

# ---- uvc_frame (used by 05 and 08; the functions as their requests and stub describe)

def header(p, n, m):
    if n < 0 or n > len(p):
        return -1
    if n < 1:
        return -2
    h = p[0]
    if h < 2 or h > n:
        return -2
    flags = p[1]
    need = 2
    if (flags // 4) % 2 == 1:
        need += 4
    if (flags // 8) % 2 == 1:
        need += 6
    if h < need:
        return -3
    if len(m) < 3:
        return -4
    m[0] = flags % 2
    m[1] = (flags // 2) % 2
    m[2] = (flags // 64) % 2
    return h


def append(s, at, pic, src, frm, n):
    if not block_inside(s, at):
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
    return 0


def whole(s, at, expected):
    if not block_inside(s, at):
        return -1
    if expected < 0:
        return -2
    if s[at] == 2:
        return 6
    if expected == 0 or s[at + 2] == expected:
        return 1
    return 5


def drop_held(s, at, reason):
    s[at + 3] = s[at + 3] + 1
    s[at + 4] = reason
    s[at] = 0


def decide(s, at, pic, expected, fid, eof, err, src, frm, n):
    if not block_inside(s, at):
        return -1
    if s[at] < 0 or s[at] > 3:
        return -1
    if s[at + 2] < 0 or s[at + 2] > len(pic):
        return -1
    if frm < 0 or n < 0 or frm + n > len(src):
        return -2
    if expected < 0:
        return -3
    if fid < 0 or fid > 1 or eof < 0 or eof > 1 or err < 0 or err > 1:
        return -5
    if fid != s[at + 1]:
        if s[at] == 1:
            drop_held(s, at, 7)
        elif s[at] == 2:
            drop_held(s, at, 6)
        elif s[at] == 3:
            s[at] = 0
    if s[at] == 3:
        return -12
    if s[at] == 2:
        if eof == 1:
            drop_held(s, at, 6)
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
            drop_held(s, at, 6)
        return -11
    got = append(s, at, pic, src, frm, n)
    if got == -4:
        if eof == 1:
            drop_held(s, at, 6)
        return -14
    if got < 0:
        return got
    if eof == 0:
        return -10
    if expected == 0 or s[at + 2] == expected:
        s[at] = 3
        return s[at + 2]
    drop_held(s, at, 5)
    return -15

# ---- step 05 (uvc_pay)

def take(s, at, pic, expected, src, n, status, m):
    k = interval_kind(n, status)
    if k in (-1, -2):
        return k
    if k in (1, 2, 3):
        r = drop_interval(s, at, k)
        if r == -1:
            return -1
        return {1: -20, 2: -21, 3: -22}[k]
    h = header(src, n, m)
    if h < 0:
        return -30 + h
    return decide(s, at, pic, expected, m[0], m[1], m[2], src, h, n - h)

# ---- step 06 (uvc_check)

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

# ---- step 07 (uvc_check)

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
    reg = 0xFFFFFFFF
    for i in range(n):
        reg ^= pic[i]
        for _ in range(8):
            if reg & 1:
                reg = (reg >> 1) ^ 0xEDB88320
            else:
                reg >>= 1
            reg &= 0xFFFFFFFF
    return reg ^ 0xFFFFFFFF

# ---- step 08 (uvc_check): out is a list, written only on success

def judge(s, at, pic, expected, out, at_out):
    if expected < 0:
        return -2
    w = whole(s, at, expected)
    if w in (-1, -2):
        return w
    if w == 6:
        return 6
    if w == 5:
        return 5
    if s[at] != 3:
        return -5
    n = s[at + 2]
    if n < 0 or n > len(pic):
        return -3
    if at_out < 0 or at_out >= len(out):
        return -4
    if expected == 0:
        r = markers(pic, n)
        if r in (-1, -2, -3):
            return -40 + r
    out[at_out] = crc32(pic, n)
    return 0

# ============================================================ test writing

MODULE_OF = {1: "uvc_ctl", 2: "uvc_ctl", 3: "uvc_pay", 4: "uvc_pay", 5: "uvc_pay",
             6: "uvc_check", 7: "uvc_check", 8: "uvc_check"}
LIMIT = 60


def L(v):
    return "(0 - %d)" % (-v) if v < 0 else str(v)


class Fn:
    def __init__(self, name):
        self.name = name
        self.body = []
        self.asserts = 0

    def a(self, text):
        self.body.append("    " + text)
        if text.startswith("test.assert("):
            self.asserts += 1

    def raw(self, text):
        self.body.append("    " + text)

    def render(self):
        # split into functions of at most LIMIT asserts, cutting only between
        # top-level statements (a region block is never cut).
        out = []
        part, count, depth, idx = [], 0, 0, 1
        def flush(name):
            return ["pub fn %s() -> [] int {" % name] + part + ["    return 0;", "}", ""]
        for line in self.body:
            s = line.strip()
            if depth == 0 and count >= LIMIT:
                name = self.name if idx == 1 else "%s_%d" % (self.name, idx)
                out += flush(name)
                part, count, idx = [], 0, idx + 1
            part.append(line)
            if s.startswith("region ") and s.endswith("{"):
                depth += 1
            elif s == "}":
                depth -= 1
            if s.startswith("test.assert("):
                count += 1
        name = self.name if idx == 1 else "%s_%d" % (self.name, idx)
        out += flush(name)
        return out


IMPORTS = {1: ["uvc_ctl"], 2: ["uvc_ctl"], 3: ["uvc_pay", "uvc_frame"], 4: ["uvc_pay", "uvc_frame"],
           5: ["uvc_pay", "uvc_frame"], 6: ["uvc_check", "uvc_frame"], 7: ["uvc_check", "uvc_frame"],
           8: ["uvc_check", "uvc_frame"]}
# every function name a test calls, and the module it lives in
QUAL = {"answer_meaning": "uvc_ctl", "buffer_rule": "uvc_ctl", "setup": "uvc_ctl",
        "interval_kind": "uvc_pay", "drop_interval": "uvc_pay", "take": "uvc_pay",
        "markers": "uvc_check", "size_ok": "uvc_check", "crc32": "uvc_check", "judge": "uvc_check"}


def qualify(text):
    """Prefix every bare call of a module function with its module name."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text[i].isalpha() or text[i] == "_":
            j = i
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            word = text[i:j]
            prev = text[i - 1] if i > 0 else " "
            nxt = text[j] if j < n else " "
            if word in QUAL and nxt == "(" and prev not in "._":
                out.append("%s.%s" % (QUAL[word], word))
            else:
                out.append(word)
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def write_step(step, fns):
    mod = MODULE_OF[step]
    fns = [Fn(f.name) for f in fns] if False else fns
    for f in fns:
        f.body = [qualify(l) for l in f.body]
    lines = ["edition 12;", "", "import std.test;"] + ["import %s;" % m for m in IMPORTS[step]] + [""]
    lines.append("// Held-out examples of step %02d, made by judge/oracle.py from the request. The builder never sees this file." % step)
    lines.append("")
    for f in fns:
        lines += f.render()
    path = os.path.join(PROOFS, "%s_proof%02d_test.cho" % (mod, step))
    os.makedirs(PROOFS, exist_ok=True)
    with open(path, "w") as fh:
        fh.write("\n".join(lines))
    return path


def region_open(f, var, n, fill=0):
    f.raw("region r {")
    fv = fill if isinstance(fill, str) else L(fill)
    f.raw("    let %s = alloc_slice[r](%d, %s);" % (var, n, fv))


def fill_expr(v, byte=False):
    """A fill value of the right element type: alloc_slice of [byte] needs byte_of(...)."""
    return "byte_of(%s)" % L(v) if byte else L(v)


# ---------------------------------------------------------------- step 01

def gen_01():
    f1 = Fn("test_answer_meaning")
    cases = [((26, 26), 0), ((10, 26), 1), ((-16, 26), 2), ((-10, 26), 3), ((-14, 26), 4), ((30, 26), 4),
             ((0, 0), 0), ((0, 1), 1), ((-1, 0), 4), ((-1, 26), 4), ((-2, 26), 4), ((-3, 26), 4),
             ((-16, 0), 2), ((-10, 0), 3), ((25, 26), 1), ((27, 26), 4), ((26, 25), 4),
             ((-16, -16), 0), ((-10, -10), 0), ((-16, -10), 2), ((0, -1), 4), ((5, 0), 4)]
    for (a, w), e in cases:
        f1.a("test.assert(answer_meaning(%s, %s) == %s);" % (L(a), L(w), L(e)))
    rng = random.Random(1)
    for _ in range(60):
        a = rng.choice([rng.randint(-40, 60), -16, -10, -1, -2, -3, -14, 0])
        w = rng.randint(0, 60)
        f1.a("test.assert(answer_meaning(%s, %s) == %s);" % (L(a), L(w), L(answer_meaning(a, w))))
    f2 = Fn("test_buffer_rule")
    cases = [((26, 26), 0), ((34, 20), 1), ((26, 27), 2), ((25, 25), -1), ((35, 0), -1),
             ((34, 34), 0), ((26, 25), 1), ((34, 35), 2), ((30, 31), 2), ((0, 0), -1),
             ((-1, 0), -1), ((26, -1), 1), ((26, 0), 1), ((25, 26), -1), ((35, 35), -1)]
    for (n, c), e in cases:
        f2.a("test.assert(buffer_rule(%s, %s) == %s);" % (L(n), L(c), L(e)))
    rng = random.Random(1)
    for _ in range(60):
        n = rng.randint(20, 40)
        c = rng.randint(-5, 40)
        f2.a("test.assert(buffer_rule(%s, %s) == %s);" % (L(n), L(c), L(buffer_rule(n, c))))
    return write_step(1, [f1, f2])


# ---------------------------------------------------------------- step 02

def gen_02():
    worked = Fn("test_setup_worked_examples")
    region_open(worked, "out", 8, "byte_of(0)")
    def chk(args, exp_bytes):
        worked.raw("    test.assert(setup(%s, out) == 0);" % ", ".join(L(a) for a in args))
        for i, b in enumerate(exp_bytes):
            worked.raw("    test.assert(int_of(out[%d]) == %s);" % (i, L(b)))
            worked.asserts += 1
        worked.asserts += 1
    chk((0, 1, 0, 26), [0x21, 0x01, 0x00, 0x01, 0x01, 0x00, 0x1A, 0x00])
    chk((1, 1, 0, 26), [0xA1, 0x81, 0x00, 0x01, 0x01, 0x00, 0x1A, 0x00])
    chk((3, 1, 5, 0), [0x01, 0x0B, 0x05, 0x00, 0x01, 0x00, 0x00, 0x00])
    chk((4, 1, 9, 0), [0x01, 0x0B, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00])
    worked.raw("}")

    refusals = Fn("test_setup_refusals_and_order")
    cases = [((5, 1, 0, 26), -1), ((-1, 1, 0, 26), -1), ((0, 256, 0, 26), -2), ((0, -1, 0, 26), -2),
             ((2, 1, 0, 25), -3), ((1, 1, 0, 35), -3), ((0, 1, 0, 0), -3), ((3, 1, 256, 0), -4),
             ((3, 1, -1, 0), -4), ((4, 1, 9, 0), 0), ((4, 256, 0, 0), -2), ((4, 1, 0, 0), 0),
             ((0, 1, 0, 26), 0), ((0, 0, 0, 26), 0), ((0, 255, 0, 26), 0), ((0, 1, 0, 34), 0),
             ((2, 1, 0, 26), 0), ((1, 1, 0, 34), 0), ((3, 1, 255, 0), 0), ((3, 1, 0, 0), 0),
             ((5, 256, 300, 999), -1), ((0, 256, 256, 25), -2), ((3, 256, 300, 0), -2),
             ((2, 256, 0, 25), -2), ((1, 1, 256, 26), 0), ((3, 1, 256, 26), -4),
             ((4, 1, 0, 26), 0), ((4, -1, 0, 0), -2), ((2, 1, 0, 34), 0)]
    for args, e in cases:
        refusals.raw("region r {")
        refusals.raw("    let out = alloc_slice[r](8, byte_of(7));")
        refusals.raw("    test.assert(setup(%s, out) == %s);" % (", ".join(L(a) for a in args), L(e)))
        refusals.raw("}")
        refusals.asserts += 1
    # a refused setup writes nothing: out keeps 7
    refusals.raw("region r {")
    refusals.raw("    let out = alloc_slice[r](8, byte_of(7));")
    refusals.raw("    test.assert(setup(5, 1, 0, 26, out) == (0 - 1));")
    refusals.raw("    test.assert(int_of(out[0]) == 7);")
    refusals.raw("    test.assert(int_of(out[7]) == 7);")
    refusals.raw("}")
    refusals.asserts += 3

    short = Fn("test_setup_short_slice")
    for args in [(0, 1, 0, 26), (5, 1, 0, 26), (3, 256, 256, 0), (0, 256, 0, 25)]:
        for n in (0, 3, 7):
            short.raw("region r {")
            short.raw("    let out = alloc_slice[r](%d, byte_of(9));" % n)
            short.raw("    test.assert(setup(%s, out) == (0 - 5));" % ", ".join(L(a) for a in args))
            short.raw("}")
            short.asserts += 1

    rng = random.Random(2)
    rnd = Fn("test_setup_random")
    for _ in range(60):
        kind = rng.randint(-1, 6)
        interface = rng.choice([rng.randint(-3, 300), rng.randint(0, 255)])
        alt = rng.choice([rng.randint(-3, 300), rng.randint(0, 255)])
        length = rng.randint(20, 40)
        ans, b = setup(kind, interface, alt, length, 8)
        rnd.raw("region r {")
        rnd.raw("    let out = alloc_slice[r](8, byte_of(0));")
        rnd.raw("    test.assert(setup(%s, out) == %s);" % (", ".join(L(a) for a in (kind, interface, alt, length)), L(ans)))
        rnd.asserts += 1
        if ans == 0:
            for i, v in enumerate(b):
                rnd.raw("    test.assert(int_of(out[%d]) == %s);" % (i, L(v)))
                rnd.asserts += 1
        rnd.raw("}")
    return write_step(2, [worked, refusals, short, rnd])


# ---------------------------------------------------------------- step 03

def gen_03():
    f = Fn("test_interval_kind")
    cases = [((0, 0), 3), ((5, 0), 0), ((0, 1), 1), ((7, 2), 2), ((0, 3), -1), ((-1, 0), -2), ((-1, 9), -2),
             ((1, 0), 0), ((0, 2), 2), ((1, 1), 1), ((1, 2), 2), ((0, -1), -1),
             ((-5, -1), -2), ((9, 3), -1), ((0, 255), -1), ((1, 3), -1)]
    for (n, st), e in cases:
        f.a("test.assert(interval_kind(%s, %s) == %s);" % (L(n), L(st), L(e)))
    rng = random.Random(3)
    for _ in range(60):
        n = rng.choice([rng.randint(-5, 5), rng.randint(0, 100)])
        st = rng.choice([0, 1, 2, rng.randint(-3, 6)])
        f.a("test.assert(interval_kind(%s, %s) == %s);" % (L(n), L(st), L(interval_kind(n, st))))
    return write_step(3, [f])


# ---------------------------------------------------------------- step 04

def gen_04():
    f_ex = Fn("test_drop_interval_examples")
    f_ex.raw("region r {")
    f_ex.raw("    let s = alloc_slice[r](5, 0);")
    f_ex.raw("    s[0] = 1;")
    f_ex.raw("    test.assert(drop_interval(s, 0, 1) == (0 - 20));")
    f_ex.raw("    test.assert(s[0] == 0);")
    f_ex.raw("    test.assert(s[3] == 1);")
    f_ex.raw("    test.assert(s[4] == 7);")
    f_ex.raw("}")
    f_ex.asserts += 4
    f_ex.raw("region r {")
    f_ex.raw("    let s = alloc_slice[r](5, 0);")
    f_ex.raw("    s[0] = 2;")
    f_ex.raw("    test.assert(drop_interval(s, 0, 1) == (0 - 20));")
    f_ex.raw("    test.assert(s[0] == 0);")
    f_ex.raw("    test.assert(s[3] == 1);")
    f_ex.raw("    test.assert(s[4] == 6);")
    f_ex.raw("}")
    f_ex.asserts += 4
    f_ex.raw("region r {")
    f_ex.raw("    let s = alloc_slice[r](5, 0);")
    f_ex.raw("    s[0] = 1;")
    f_ex.raw("    test.assert(drop_interval(s, 0, 2) == (0 - 21));")
    f_ex.raw("    test.assert(s[0] == 2);")
    f_ex.raw("    test.assert(s[3] == 0);")
    f_ex.raw("    test.assert(s[4] == 0);")
    f_ex.raw("}")
    f_ex.asserts += 4
    f_ex.raw("region r {")
    f_ex.raw("    let s = alloc_slice[r](5, 0);")
    f_ex.raw("    s[0] = 3;")
    f_ex.raw("    test.assert(drop_interval(s, 0, 1) == (0 - 20));")
    f_ex.raw("    test.assert(s[0] == 3);")
    f_ex.raw("    test.assert(s[3] == 0);")
    f_ex.raw("}")
    f_ex.asserts += 3
    f_ex.raw("region r {")
    f_ex.raw("    let s = alloc_slice[r](5, 0);")
    f_ex.raw("    test.assert(drop_interval(s, 0, 3) == (0 - 22));")
    f_ex.raw("    test.assert(s[0] == 0);")
    f_ex.raw("}")
    f_ex.asserts += 2
    f_ex.raw("region r {")
    f_ex.raw("    let s = alloc_slice[r](5, 0);")
    f_ex.raw("    test.assert(drop_interval(s, 0, 4) == (0 - 23));")
    f_ex.raw("    test.assert(drop_interval(s, 0, 0) == (0 - 23));")
    f_ex.raw("}")
    f_ex.asserts += 2

    f_bl = Fn("test_drop_interval_block_outside")
    for at, ln in [(-1, 5), (1, 5), (0, 4), (0, 0), (3, 5)]:
        f_bl.raw("region r {")
        f_bl.raw("    let s = alloc_slice[r](%d, 1);" % ln)
        f_bl.raw("    test.assert(drop_interval(s, %s, 1) == (0 - 1));" % L(at))
        f_bl.raw("    test.assert(drop_interval(s, %s, 2) == (0 - 1));" % L(at))
        f_bl.raw("}")
        f_bl.asserts += 2
    f_bl.raw("region r {")
    f_bl.raw("    let s = alloc_slice[r](7, 4);")
    f_bl.raw("    s[1] = 1;")
    f_bl.raw("    test.assert(drop_interval(s, 1, 1) == (0 - 20));")
    f_bl.raw("    test.assert(s[1] == 0);")
    f_bl.raw("    test.assert(s[2] == 4);")
    f_bl.raw("    test.assert(s[3] == 4);")
    f_bl.raw("    test.assert(s[4] == 5);")
    f_bl.raw("    test.assert(s[5] == 7);")
    f_bl.raw("    test.assert(s[6] == 4);")
    f_bl.raw("}")
    f_bl.asserts += 4

    rng = random.Random(4)
    f_rnd = Fn("test_drop_interval_random")
    for _ in range(60):
        st = rng.choice([0, 1, 2, 3, rng.randint(-2, 6)])
        kind = rng.choice([1, 2, 3, rng.randint(-2, 6)])
        w3 = rng.randint(0, 5)
        w4 = rng.randint(0, 7)
        expect_s = [st, 9, 4, w3, w4]
        ans = drop_interval(expect_s, 0, kind)
        f_rnd.raw("region r {")
        f_rnd.raw("    let s = alloc_slice[r](5, 0);")
        f_rnd.raw("    s[0] = %s;" % L(st))
        f_rnd.raw("    s[1] = 9;")
        f_rnd.raw("    s[2] = 4;")
        f_rnd.raw("    s[3] = %s;" % L(w3))
        f_rnd.raw("    s[4] = %s;" % L(w4))
        f_rnd.raw("    test.assert(drop_interval(s, 0, %s) == %s);" % (L(kind), L(ans)))
        f_rnd.asserts += 1
        for i in range(5):
            f_rnd.raw("    test.assert(s[%d] == %s);" % (i, L(expect_s[i])))
            f_rnd.asserts += 1
        f_rnd.raw("}")
    return write_step(4, [f_ex, f_bl, f_rnd])


# ---------------------------------------------------------------- step 05

def gen_05():
    f_ex = Fn("test_take_examples")
    f_ex.raw("region r {")
    f_ex.raw("    let s = alloc_slice[r](5, 0);")
    f_ex.raw("    let pic = alloc_slice[r](16, byte_of(0));")
    f_ex.raw("    let src = alloc_slice[r](8, byte_of(0));")
    f_ex.raw("    let m = alloc_slice[r](3, 0);")
    f_ex.raw("    test.assert(take(s, 0, pic, 0, src, 0, 1, m) == (0 - 20));")
    f_ex.raw("    test.assert(take(s, 0, pic, 0, src, 0, 0, m) == (0 - 22));")
    f_ex.raw("    s[0] = 1;")
    f_ex.raw("    test.assert(take(s, 0, pic, 0, src, 5, 2, m) == (0 - 21));")
    f_ex.raw("    test.assert(s[0] == 2);")
    f_ex.raw("    test.assert(s[3] == 0);")
    f_ex.raw("    test.assert(s[4] == 0);")
    f_ex.raw("    test.assert(take(s, 0, pic, 0, src, 5, 7, m) == (0 - 1));")
    f_ex.raw("    test.assert(take(s, 0, pic, 0, src, (0 - 1), 0, m) == (0 - 2));")
    f_ex.raw("}")
    f_ex.asserts += 9
    return write_step(5, [f_ex])


# ---------------------------------------------------------------- step 06

def gen_06():
    f = Fn("test_markers")
    cases = [
        ([0xFF, 0xD8, 0, 0, 0xFF, 0xD9], 6, 0),
        ([0xFF, 0xD8, 0, 0, 0xFF, 0xD9], 5, -3),
        ([0x00, 0xD8, 0, 0xFF, 0xD9], 5, -2),
        ([0xFF, 0xD8, 0xFF], 3, -1),
        ([0xFF, 0xD8, 0xFF, 0xD9], 4, 0),
        ([0xFF, 0xD8, 0xFF, 0xD9], 5, -1),
        ([0xFF, 0x00, 0xFF, 0xD9], 4, -2),
        ([0xFF, 0xD8, 0xFF, 0xD8], 4, -3),
        ([0xFF, 0xD8, 0xFF, 0xD9], 0, -1),
        ([0xFF, 0xD8, 0xFF, 0xD9], -1, -1),
        ([0xFF, 0xD8, 0xFF, 0xD9], 3, -1),
    ]
    for data, n, e in cases:
        f.raw("region r {")
        f.raw("    let pic = alloc_slice[r](%d, byte_of(0));" % len(data))
        for i, v in enumerate(data):
            f.raw("    pic[%d] = byte_of(%s);" % (i, L(v)))
        f.raw("    test.assert(markers(pic, %s) == %s);" % (L(n), L(e)))
        f.raw("}")
        f.asserts += 1
    rng = random.Random(6)
    for _ in range(60):
        ln = rng.randint(1, 8)
        arr = [rng.choice([0xFF, 0xD8, 0xD9, 0x00, rng.randint(0, 255)]) for _ in range(ln)]
        if rng.random() < 0.5 and ln >= 4:
            arr[0], arr[1], arr[-2], arr[-1] = 0xFF, 0xD8, 0xFF, 0xD9
        n = rng.randint(-1, ln + 2)
        f.raw("region r {")
        f.raw("    let pic = alloc_slice[r](%d, byte_of(0));" % ln)
        for i, v in enumerate(arr):
            f.raw("    pic[%d] = byte_of(%s);" % (i, L(v)))
        f.raw("    test.assert(markers(pic, %s) == %s);" % (L(n), L(markers(arr, n))))
        f.raw("}")
        f.asserts += 1
    return write_step(6, [f])


# ---------------------------------------------------------------- step 07

def gen_07():
    f_size = Fn("test_size_ok")
    for (n, e_, want) in [(100, 0, 0), (100, 100, 0), (99, 100, -1), (100, -1, -2), (-5, -1, -2),
                          (0, 0, 0), (0, 1, -1), (7, 6, -1), (-1, -1, -2), (5, -2, -2)]:
        f_size.a("test.assert(size_ok(%s, %s) == %s);" % (L(n), L(e_), L(want)))
    rng = random.Random(7)
    for _ in range(60):
        n = rng.randint(-3, 50)
        e_ = rng.choice([0, n, rng.randint(-3, 50)])
        f_size.a("test.assert(size_ok(%s, %s) == %s);" % (L(n), L(e_), L(size_ok(n, e_))))

    f_crc = Fn("test_crc32")
    nine = [0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39]
    f_crc.raw("region r {")
    f_crc.raw("    let pic = alloc_slice[r](9, byte_of(0));")
    for i, v in enumerate(nine):
        f_crc.raw("    pic[%d] = byte_of(%s);" % (i, L(v)))
    f_crc.raw("    test.assert(crc32(pic, 9) == 3421780262);")
    f_crc.raw("    test.assert(crc32(pic, 0) == 0);")
    f_crc.raw("    test.assert(crc32(pic, 10) == (0 - 1));")
    f_crc.raw("    test.assert(crc32(pic, (0 - 1)) == (0 - 1));")
    f_crc.raw("}")
    f_crc.asserts += 4
    rng = random.Random(77)
    for _ in range(60):
        ln = rng.randint(1, 12)
        arr = [rng.randint(0, 255) for _ in range(ln)]
        n = rng.randint(-2, ln + 2)
        f_crc.raw("region r {")
        f_crc.raw("    let pic = alloc_slice[r](%d, byte_of(0));" % ln)
        for i, v in enumerate(arr):
            f_crc.raw("    pic[%d] = byte_of(%s);" % (i, L(v)))
        f_crc.raw("    test.assert(crc32(pic, %s) == %s);" % (L(n), L(crc32(arr, n))))
        f_crc.raw("}")
        f_crc.asserts += 1
    return write_step(7, [f_size, f_crc])


# ---------------------------------------------------------------- step 08

def gen_08():
    f_ex = Fn("test_judge_examples")
    f_ex.raw("region r {")
    f_ex.raw("    let s = alloc_slice[r](5, 0);")
    f_ex.raw("    let pic = alloc_slice[r](6, byte_of(0));")
    f_ex.raw("    let out = alloc_slice[r](2, 0);")
    f_ex.raw("    s[0] = 3;")
    f_ex.raw("    s[2] = 6;")
    f_ex.raw("    pic[0] = byte_of(0xFF);")
    f_ex.raw("    pic[1] = byte_of(0xD8);")
    f_ex.raw("    pic[4] = byte_of(0xFF);")
    f_ex.raw("    pic[5] = byte_of(0xD9);")
    f_ex.raw("    test.assert(judge(s, 0, pic, 0, out, 1) == 0);")
    f_ex.raw("    test.assert(out[1] == %s);" % L(crc32([0xFF, 0xD8, 0, 0, 0xFF, 0xD9], 6)))
    f_ex.raw("    test.assert(out[0] == 0);")
    f_ex.raw("    test.assert(judge(s, 0, pic, 6, out, 0) == 0);")
    f_ex.raw("    test.assert(judge(s, 0, pic, 7, out, 0) == 5);")
    f_ex.raw("    s[0] = 2;")
    f_ex.raw("    test.assert(judge(s, 0, pic, 0, out, 0) == 6);")
    f_ex.raw("    s[0] = 1;")
    f_ex.raw("    test.assert(judge(s, 0, pic, 0, out, 0) == (0 - 5));")
    f_ex.raw("    s[0] = 0;")
    f_ex.raw("    test.assert(judge(s, 0, pic, 0, out, 0) == (0 - 5));")
    f_ex.raw("}")
    f_ex.asserts += 9
    return write_step(8, [f_ex])


def main():
    for g in (gen_01, gen_02, gen_03, gen_04, gen_05, gen_06, gen_07, gen_08):
        g()
    print("wrote 8 proof files to", PROOFS)


if __name__ == "__main__":
    main()
