#!/usr/bin/env python3
"""The judge's oracle for the video class's host steps 06, 09, 12, 13 and 14.

A second implementation in Python of what each REQUEST (set/issues/NN.md) says, and the generator of the five
held-out tests:

    python3 oracle.py        rewrites ../set/proofs/<module>_proofNN_test.cho (formatted with the pinned
                             compiler) and runs each against the judge's cancho reference (ref/src)

Every expected number in a test is computed here. The requests' own examples are run through these functions
with asserts (examples06() ... examples14()); an example that disagrees with the rules is LISTED in DISAGREE and
in judge-list.md, never asserted in a test.

Where a request leaves a case open the oracle answers a LIST of outcomes, and the test accepts any of them.
judge-list.md names every such case.

Standard library only; deterministic. A test oracle only.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
SCRATCH = os.path.dirname(RUN)
CANCHO = os.path.join(os.path.dirname(SCRATCH), "cancho-d44389e2", "bin", "cancho")
PROOFS = os.path.join(RUN, "set", "proofs")
REF = os.path.join(HERE, "ref", "src")
ENV = dict(os.environ, TMPDIR=os.path.join(SCRATCH, "tmp"))
MAXI = 9223372036854775807
MINI = -MAXI - 1
U32 = 4294967295
BIG = 2 ** 40           # far past any slice, and still safe to add 5 or 6 to (the compiler traps on overflow)

DISAGREE = []           # (step, the example, what the rules give) -- filled by the examples' checks

# ====================================================================================
# The rules, as the requests say them
# ====================================================================================

# ---- step 06 -----------------------------------------------------------------------

def one_camera(c, n, bus):
    if n < 1 or len(c) < 6 * n:
        return -1
    if bus < 0:
        return -2
    best = None
    for k in range(n):
        M, R, alt, fmt, frm, iv = c[6 * k:6 * k + 6]
        if alt <= 0 or iv < 1 or R < 1 or M < 0:
            continue                                    # passed over
        if not (R <= bus and M <= R):
            continue                                    # does not fit
        key = (-M, alt, fmt, frm, k)
        if best is None or key < best:
            best = key
    if best is None:
        return -3
    return best[4]


# ---- step 09 -----------------------------------------------------------------------

def le4(p, at):
    return p[at] | p[at + 1] << 8 | p[at + 2] << 16 | p[at + 3] << 24


def probe_read(p, size, fmt, frm, interval, lst, nl, m):
    if size < 26 or size > 34 or size > len(p) or len(m) < 5 or nl < 0 or len(lst) < 2 * nl or interval < 0:
        return -1
    af, ar = p[2], p[3]
    if af == 0 or ar == 0:
        return -2
    ai = le4(p, 4)
    pair = (af, ar) == (fmt, frm) or any(lst[2 * j] == af and lst[2 * j + 1] == ar for j in range(nl))
    if not pair or ai < interval:
        return -3
    m[0:5] = [af, ar, ai, le4(p, 18), le4(p, 22)]
    return 0


# ---- step 12 -----------------------------------------------------------------------

def inside(s, at):
    return at >= 0 and at + 5 <= len(s)


def append(s, at, pic, src, frm, n):
    """pic and src are lists (pic of any tokens); writes as the request says."""
    if not inside(s, at):
        return -1
    if frm < 0 or n < 0 or frm + n > len(src):
        return -2
    w = s[at + 2]
    if w < 0 or w > len(pic):
        return -3
    if w + n > len(pic):
        s[at] = 2
        return -4
    pic[w:w + n] = src[frm:frm + n]
    s[at + 2] = w + n
    return 0


# ---- step 13 -----------------------------------------------------------------------

def whole(s, at, expected):
    """A LIST of the answers the request allows (two only where both refusals are met: no order is stated)."""
    bad = []
    if not inside(s, at):
        bad.append(-1)
    if expected < 0:
        bad.append(-2)
    if bad:
        return bad
    if s[at] == 2:
        return [6]
    if expected == 0 or s[at + 2] == expected:
        return [1]
    return [5]


# ---- step 14 -----------------------------------------------------------------------

STARTED = [False]      # set by decide when part B starts a picture (for the invariant's count only)


def decide(s, at, pic, expected, fid, eof, err, src, frm, n):
    if not inside(s, at) or not 0 <= s[at] <= 3 or s[at + 2] < 0 or s[at + 2] > len(pic):
        return -1
    if frm < 0 or n < 0 or frm + n > len(src):
        return -2
    if expected < 0:
        return -3
    if any(v not in (0, 1) for v in (fid, eof, err)):
        return -5
    STARTED[0] = False

    def drop(why):
        s[at + 3] += 1
        s[at + 4] = why
        s[at] = 0

    # part A
    if fid != s[at + 1]:
        if s[at] == 1:
            drop(7)
        elif s[at] == 2:
            drop(6)
        elif s[at] == 3:
            s[at] = 0
    # part B
    if s[at] == 3:
        return -12
    if s[at] == 2:
        if eof == 1:
            drop(6)
        return -16
    if s[at] == 0:
        if err == 1:
            return -11
        s[at], s[at + 1], s[at + 2] = 1, fid, 0
        STARTED[0] = True
    # part C
    if err == 1:
        s[at] = 2
        if eof == 1:
            drop(6)
        return -11
    if append(s, at, pic, src, frm, n) != 0:
        if eof == 1:
            drop(6)
        return -14
    if eof == 0:
        return -10
    if whole(s, at, expected) == [1]:
        s[at] = 3
        return s[at + 2]
    drop(5)
    return -15


# ====================================================================================
# The requests' examples, run through the rules
# ====================================================================================

def example(step, what, got, said):
    if got != said:
        DISAGREE.append((step, what, got))


def examples06():
    a = [2592, 3072, 6, 1, 1, 1]
    example("06", "one candidate, bus 6000: 0", one_camera(a, 1, 6000), 0)
    example("06", "one candidate, bus 3000: -3", one_camera(a, 1, 3000), -3)
    for alt in (1, 2, 3, 4, 5, 6):          # the first candidate's other numbers are "...": every alternate
        c = [2592, 2400, alt, 1, 1, 1, 700, 800, 3, 1, 1, 1]
        example("06", "(2592, 2400, ...) and (700, 800, 3, ...), bus 6000: 1", one_camera(c, 2, 6000), 1)
    c = [500, 800, 4, 1, 1, 1, 500, 800, 3, 1, 1, 1]
    example("06", "equal M 500, alternates 4 and 3: alternate 3", one_camera(c, 2, 6000), 1)


def block(at, words, total=None):
    total = total if total is not None else at + 5
    s = [0] * total
    s[at:at + 5] = words
    return s


def examples09():
    def ans(f, r, iv):
        p = [0] * 26
        p[2], p[3] = f, r
        p[4:8] = [iv & 255, iv >> 8 & 255, iv >> 16 & 255, iv >> 24 & 255]
        return p

    def go(p, lst):
        m = [0] * 5
        return probe_read(p, 26, 1, 1, 333333, lst, len(lst) // 2, m), m

    r, m = go(ans(1, 1, 333333), [])
    example("09", "(1,1,333333): 0, m[2] 333333", [r, m[2]], [0, 333333])
    example("09", "(1,1,666666): 0", go(ans(1, 1, 666666), [])[0], 0)
    example("09", "(1,1,166666): -3", go(ans(1, 1, 166666), [])[0], -3)
    example("09", "(2,1,333333): -3", go(ans(2, 1, 333333), [])[0], -3)
    example("09", "(2,1,333333) with the list (2,1): 0", go(ans(2, 1, 333333), [2, 1])[0], 0)
    example("09", "(2,1,333333) with the list (2,5),(3,1): -3", go(ans(2, 1, 333333), [2, 5, 3, 1])[0], -3)
    for iv in (0, 1, 166666, 333333, 666666, U32):
        example("09", "format index 0: -2 whatever the interval", go(ans(0, 1, iv), [])[0], -2)


def examples12():
    s = [1, 0, 0, 0, 0]
    pic = ["x"] * 8
    src = list(range(100, 104))
    example("12", "append 4: 0, word 2 4", (append(s, 0, pic, src, 0, 4), s[2], pic[0:4]), (0, 4, src))
    example("12", "append 4 more: 0, word 2 8", (append(s, 0, pic, src, 0, 4), s[2]), (0, 8))
    example("12", "append 1 more: -4, word 0 2, word 2 8", (append(s, 0, pic, src, 0, 1), s[0], s[2]), (-4, 2, 8))
    example("12", "at of 1: -1", append(s, 1, pic, src, 0, 1), -1)


def examples13():
    s = [1, 0, 8, 0, 0]
    example("13", "whole(s, at, 8) is 1", whole(s, 0, 8), [1])
    example("13", "whole(s, at, 0) is 1", whole(s, 0, 0), [1])
    example("13", "whole(s, at, 9) is 5", whole(s, 0, 9), [5])
    example("13", "word 0 = 2: whole(s, at, 8) is 6", whole([2, 0, 8, 0, 0], 0, 8), [6])
    example("13", "whole(s, at, -1) is -2", whole(s, 0, -1), [-2])


def examples14():
    def fresh():
        return [0] * 5, [None] * 8

    def d(s, pic, fid, eof, err, n=4, expected=8):
        return decide(s, 0, pic, expected, fid, eof, err, list(range(n)), 0, n)

    s, pic = fresh()
    example("14", "1: FID 0 no EOF: -10 (w0 1, w2 4)", (d(s, pic, 0, 0, 0), s[0], s[2]), (-10, 1, 4))
    example("14", "1: FID 0 EOF: 8 (w0 3)", (d(s, pic, 0, 1, 0), s[0]), (8, 3))
    for eof in (0, 1):
        for err in (0, 1):
            t, q = list(s), list(pic)
            example("14", "1: FID 0 again: -12 (any EOF/ERR)", d(t, q, 0, eof, err), -12)
    example("14", "1: FID 0 again: -12", d(s, pic, 0, 0, 0), -12)
    example("14", "1: FID 1 no EOF: -10, w0 1, w1 1, w2 4, w3 0", (d(s, pic, 1, 0, 0), s[0], s[1], s[2], s[3]), (-10, 1, 1, 4, 0))
    s, pic = fresh()
    example("14", "2: FID 0 no EOF: -10", d(s, pic, 0, 0, 0), -10)
    example("14", "2: FID 1 no EOF: -10, w3 1, w4 7", (d(s, pic, 1, 0, 0), s[3], s[4]), (-10, 1, 7))
    s, pic = fresh()
    example("14", "3: FID 0 ERR: -11, w0 0", (d(s, pic, 0, 0, 1), s[0]), (-11, 0))
    example("14", "3: FID 0 no EOF: -10", d(s, pic, 0, 0, 0), -10)
    example("14", "3: FID 0 ERR: -11, w0 2", (d(s, pic, 0, 0, 1), s[0]), (-11, 2))
    example("14", "3: FID 0 EOF: -16, w3 1, w4 6, w0 0", (d(s, pic, 0, 1, 0), s[3], s[4], s[0]), (-16, 1, 6, 0))
    s, pic = fresh()
    example("14", "4: 8 bytes FID 0 EOF: 8", d(s, pic, 0, 1, 0, n=8), 8)
    # the same bullet's second payload: on a fresh block it is -15; after the first (same block) it is a repeat
    t, q = fresh()
    example("14", "4: 6 bytes FID 0 EOF (fresh block): -15, w3 1, w4 5", (d(t, q, 0, 1, 0, n=6), t[3], t[4]), (-15, 1, 5))
    example("14", "4: 6 bytes FID 0 EOF read as following the 8-byte picture on the same block: -15",
            d(s, pic, 0, 1, 0, n=6), -15)
    s, pic = fresh()
    example("14", "5: 12 bytes FID 0 no EOF: -14, w0 2, w2 0", (d(s, pic, 0, 0, 0, n=12), s[0], s[2]), (-14, 2, 0))
    s, pic = fresh()
    example("14", "6: expected 0, 4 + 3 bytes: 7", (d(s, pic, 0, 0, 0, 4, 0), d(s, pic, 0, 1, 0, 3, 0)), (-10, 7))


# ====================================================================================
# Writing cancho
# ====================================================================================

def num(v):
    if v == MINI:
        return "0 - 9223372036854775807 - 1"
    return str(v) if v >= 0 else "0 - %d" % -v


def sent(i):
    """What a slice of numbers holds before a call (fill)."""
    return -(7001 + 13 * i)


def bsent(i):
    """What a slice of bytes holds before a call (bfill)."""
    return (i * 37 + 11) % 256


def spat(i):
    """What a payload's source bytes hold (sfill): 53 is odd, so 256 offsets give 256 different bytes."""
    return (i * 53 + 101) % 256


HELPERS = {
    "fill": """fn fill[&m](m: &!m [int]) -> [] int {
    var i = 0;
    while i < len(m) {
        m[i] = 0 - 7001 - 13 * i;
        i = i + 1;
    }
    return 0;
}
""",
    "kept": """// true when every number of m from `from` on is what fill wrote
fn kept[&m](m: &m [int], from: int) -> [] bool {
    var i = from;
    var ok = from >= 0;
    while i < len(m) {
        if m[i] != 0 - 7001 - 13 * i {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}
""",
    "around": """// true when every number of m outside the five from `at` is what fill wrote
fn around[&m](m: &m [int], at: int) -> [] bool {
    var i = 0;
    var ok = true;
    while i < len(m) {
        if (i < at || i >= at + 5) && m[i] != 0 - 7001 - 13 * i {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}
""",
    "block": """// fill, then the five words of the block from `at`
fn block[&m](m: &!m [int], at: int, w0: int, w1: int, w2: int, w3: int, w4: int) -> [] int {
    fill(m);
    m[at] = w0;
    m[at + 1] = w1;
    m[at + 2] = w2;
    m[at + 3] = w3;
    m[at + 4] = w4;
    return 0;
}
""",
    "is": """// true when the five words from `at` are these
fn is[&m](m: &m [int], at: int, w0: int, w1: int, w2: int, w3: int, w4: int) -> [] bool {
    return m[at] == w0 && m[at + 1] == w1 && m[at + 2] == w2 && m[at + 3] == w3 && m[at + 4] == w4;
}
""",
    "held": """// 1 when the block holds a picture that has not ended (building or damaged)
fn held[&m](m: &m [int], at: int) -> [] int {
    if m[at] == 1 || m[at] == 2 {
        return 1;
    }
    return 0;
}
""",
    "bfill": """fn bfill[&p](p: &!p [byte]) -> [] int {
    var i = 0;
    while i < len(p) {
        p[i] = byte_of((i * 37 + 11) % 256);
        i = i + 1;
    }
    return 0;
}
""",
    "bkept": """// true when every byte of p from `from` on is what bfill wrote
fn bkept[&p](p: &p [byte], from: int) -> [] bool {
    var i = from;
    var ok = from >= 0;
    while i < len(p) {
        if int_of(p[i]) != (i * 37 + 11) % 256 {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}
""",
    "bsame": """// true when p[lo..hi) is what bfill wrote
fn bsame[&p](p: &p [byte], lo: int, hi: int) -> [] bool {
    var i = lo;
    var ok = true;
    while i < hi {
        if int_of(p[i]) != (i * 37 + 11) % 256 {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}
""",
    "sfill": """// a payload's source bytes: (53 i + 101) mod 256, a different byte at each of 256 offsets
fn sfill[&q](q: &!q [byte]) -> [] int {
    var i = 0;
    while i < len(q) {
        q[i] = byte_of((i * 53 + 101) % 256);
        i = i + 1;
    }
    return 0;
}
""",
    "copied": """// true when p[lo..lo+n) holds q[from..from+n)
fn copied[&p, &q](p: &p [byte], lo: int, q: &q [byte], from: int, n: int) -> [] bool {
    var i = 0;
    var ok = true;
    while i < n {
        if p[lo + i] != q[from + i] {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}
""",
    "skept": """// true when q is still what sfill wrote
fn skept[&q](q: &q [byte]) -> [] bool {
    var i = 0;
    var ok = true;
    while i < len(q) {
        if int_of(q[i]) != (i * 53 + 101) % 256 {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}
""",
}


LIMIT = 160


class File:
    def __init__(self, module, step, imports, helpers, extra=""):
        self.module, self.step, self.imports = module, step, imports
        self.helpers, self.extra = helpers, extra
        self.fns = []
        self.cur = None

    def fn(self, name, note=None):
        self.cur = []
        self.base, self.note, self.part = name, note, 1
        self.fns.append((name, note, self.cur))

    def cut(self, limit=LIMIT):
        """Between two cases: a test function longer than `limit` lines goes on in a new one (the C compiler
        under the pinned compiler is slow on very long functions)."""
        if len(self.cur) > limit:
            self.part += 1
            self.cur = []
            self.fns.append(("%s_%d" % (self.base, self.part), "%s, continued." % self.base, self.cur))

    def add(self, *lines):
        self.cur.extend(lines)

    def check(self, terms, per=8, ind=""):
        for i in range(0, len(terms), per):
            self.add(ind + "test.assert(%s);" % " && ".join(terms[i:i + per]))

    def text(self):
        out = ["edition 12;", "", "import std.test;"]
        out += ["import %s;" % i for i in self.imports]
        out += ["", "// Held-out test of step %s (%s). Written by judge/oracle.py from the request" % (self.step, self.module),
                "// (set/issues/%s.md): every number here is that script's answer, not a request's." % self.step, ""]
        for h in self.helpers:
            out.append(HELPERS[h])
        if self.extra:
            out.append(self.extra)
        for name, note, lines in self.fns:
            if note:
                out += ["// " + ln for ln in note.split("\n")]
            out.append("fn test_%s() -> [] int {" % name)
            out += ["    " + ln for ln in lines]
            out.append("    return 0;")
            out.append("}")
            out.append("")
        return "\n".join(out)

    def asserts(self):
        return sum(ln.count("test.assert(") for _, _, lines in self.fns for ln in lines)

    def name(self):
        return "%s_proof%s_test.cho" % (self.module, self.step)


def m_terms(after, var="m"):
    """The numbers written, by name, and everything after them as fill left it."""
    hi = 0
    for i, v in enumerate(after):
        if v != sent(i):
            hi = i + 1
    return ["%s[%d] == %s" % (var, i, num(after[i])) for i in range(hi)] + ["kept(%s, %d)" % (var, hi)]


def lcg(seed):
    x = seed
    while True:
        x = (x * 6364136223846793005 + 1442695040888963407) % 2 ** 64
        yield x >> 33


class Rand:
    def __init__(self, seed):
        self.g = lcg(seed)

    def below(self, n):
        return next(self.g) % n

    def pick(self, xs):
        return xs[self.below(len(xs))]

    def chance(self, per100):
        return self.below(100) < per100


def either(expr, outs):
    """A term accepting any of the outcomes listed."""
    if len(outs) == 1:
        return "%s == %s" % (expr, num(outs[0]))
    return "(" + " || ".join("%s == %s" % (expr, num(o)) for o in outs) + ")"


# ====================================================================================
# Step 06
# ====================================================================================

def gen06():
    f = File("uvc_budget", "06", ["uvc_budget"], [], """// writes candidate k: M, R, alternate, format, frame, interval
fn cand[&c](c: &!c [int], k: int, mean: int, rsv: int, alt: int, fmt: int, frm: int, iv: int) -> [] int {
    c[6 * k] = mean;
    c[6 * k + 1] = rsv;
    c[6 * k + 2] = alt;
    c[6 * k + 3] = fmt;
    c[6 * k + 4] = frm;
    c[6 * k + 5] = iv;
    return 0;
}
""")

    def case(cands, bus, n=None, extra=None, length=None, want=None, note=None):
        """cands: lists of six; extra: numbers after the n candidates (not to be read); length: the slice's length."""
        n = len(cands) if n is None else n
        c = [x for cd in cands for x in cd] + (extra or [])
        if length is not None:
            c = (c + [0] * length)[:length]
        r = one_camera(c, n, bus)
        if want is not None:
            assert r == want, (cands, bus, n, r, want)
        f.cut()
        if note:
            f.add("// " + note)
        f.add("region r {", "    let c = alloc_slice[r](%d, 0);" % len(c))
        k = 0
        while 6 * k + 6 <= len(c):
            cd = c[6 * k:6 * k + 6]
            if any(cd):
                f.add("    cand(c, %d, %s);" % (k, ", ".join(num(v) for v in cd)))
            k += 1
        for i in range(6 * k, len(c)):
            if c[i]:
                f.add("    c[%d] = %s;" % (i, num(c[i])))
        f.add("    test.assert(uvc_budget.one_camera(c, %s, %s) == %s);" % (num(n), num(bus), num(r)), "}")
        return r

    BENCH_R = [128, 256, 800, 1600, 2400, 3072]

    f.fn("bench_camera", "The bench camera's six alternates with MJPEG 1920x1080 at 5 a second (M 2592), and a range of buses.")
    for bus in (0, 127, 128, 2591, 2592, 2399, 2400, 3071, 3072, 3073, 6000, MAXI):
        case([[2592, 3072, 6, 1, 1, 1]], bus)
        case([[2592, R, a + 1, 1, 1, 1] for a, R in enumerate(BENCH_R)], bus)
        case([[min(M, R), R, a + 1, 1, 1, 1] for a, R in enumerate(BENCH_R) for M in (2592, 700)], bus)
    case([[2592, 2400, 5, 1, 1, 1], [700, 800, 3, 1, 1, 1]], 6000, want=1)
    case([[500, 800, 4, 1, 1, 1], [500, 800, 3, 1, 1, 1]], 6000, want=1)
    case([[500, 800, 3, 1, 1, 1], [500, 800, 4, 1, 1, 1]], 6000, want=0)

    f.fn("passed_over", "An alternate of 0 or under, an interval under 1, R under 1, M under 0: never chosen, however large M.")
    good = [100, 200, 2, 1, 1, 1]
    for bad in ([5000, 5000, 0, 1, 1, 1], [5000, 5000, -1, 1, 1, 1], [5000, 5000, MINI, 1, 1, 1],
                [5000, 5000, 1, 1, 1, 0], [5000, 5000, 1, 1, 1, -1], [5000, 5000, 1, 1, 1, MINI],
                [0, 0, 1, 1, 1, 1], [0, -1, 1, 1, 1, 1], [-5, -1, 1, 1, 1, 1], [-1, 5000, 1, 1, 1, 1], [MINI, 5000, 1, 1, 1, 1]):
        for bus in (6000, MAXI):
            case([bad], bus, want=-3)
            case([bad, good], bus, want=1)
            case([good, bad], bus, want=0)
            case([bad, bad, good, bad], bus, want=2)
    for ok in ([5000, 5000, 1, 1, 1, 1], [0, 1, 1, 1, 1, 1], [0, 5000, 1, 1, 1, 1], [5000, 5000, MAXI, 1, 1, MAXI],
               [5000, 5000, 1, 0, 0, 1], [5000, 5000, 1, -3, -9, 1], [0, 1, 1, MINI, MINI, 1]):
        case([good, ok], 6000, want=1 if ok[0] >= 100 else 0)
        case([ok], 6000, want=0)
    case([[0, 1, 1, 1, 1, 1]], 1, want=0, note="M 0 and R 1 on a bus of 1: it fits")
    case([[0, 1, 1, 1, 1, 1]], 0, want=-3, note="a bus of 0: nothing fits")

    f.fn("fits", "R at most the bus, M at most R: each side of each boundary.")
    for bus in (0, 1, 799, 800, 801, 6000):
        for R in (1, 799, 800, 801):
            for M in (0, 1, R - 1, R, R + 1):
                case([[M, R, 3, 1, 1, 1]], bus)
                case([[M, R, 3, 1, 1, 1], [M - 1 if M > 0 else 0, R, 3, 1, 1, 1]], bus)
    for bus in (MAXI, MAXI - 1):
        case([[MAXI, MAXI, 1, 1, 1, 1]], bus)
        case([[MAXI - 1, MAXI, 1, 1, 1, 1]], bus)

    f.fn("order", "Largest M; then the smallest alternate, format index, frame index, position. R and the interval are not in the order.")
    case([[700, 800, 3, 1, 1, 1], [2592, 3072, 6, 1, 1, 1]], 6000, want=1)
    case([[2592, 3072, 6, 1, 1, 1], [700, 800, 3, 1, 1, 1]], 6000, want=0)
    for a in ([500, 800, 4, 1, 1, 1], [500, 800, 3, 2, 1, 1], [500, 800, 3, 1, 2, 1]):
        b = [500, 800, 3, 1, 1, 1]
        case([a, b], 6000, want=1)
        case([b, a], 6000, want=0)
    case([[500, 3000, 3, 1, 1, 1], [500, 800, 3, 1, 1, 1]], 6000, want=0, note="equal but R: the first position")
    case([[500, 800, 3, 1, 1, 4], [500, 800, 3, 1, 1, 1]], 6000, want=0, note="equal but the interval: the first position")
    case([[500, 800, 3, 1, 1, 1]] * 5, 6000, want=0)
    case([[500, 800, 3, 2, 9, 1], [500, 800, 3, 2, 1, 1], [500, 800, 3, 9, 0, 1]], 6000, want=1)
    case([[500, 800, 3, 2, 9, 1], [500, 800, 3, -2, 1, 1], [500, 800, 3, 9, 0, 1]], 6000, want=1, note="format indices are not passed over below 1")
    case([[500, 800, 7, 0, -4, 1], [499, 800, 1, 0, 0, 1], [500, 800, 7, 0, -5, 1]], 6000, want=2)
    case([[100, 100, 1, 1, 1, 1], [4000, 4000, 2, 1, 1, 1], [4000, 7000, 1, 1, 1, 1], [3999, 4000, 1, 1, 1, 1]], 6000, want=1)
    rnd = Rand(606)
    for _ in range(140):
        n = 1 + rnd.below(8)
        cands = []
        for k in range(n):
            R = rnd.pick([0, 1, 128, 256, 800, 800, 1600, 2400, 3072, 5000, 7000])
            M = rnd.pick([-1, 0, 100, 500, 500, 700, 800, 800, R, R, R + 1])
            cands.append([M, R, rnd.pick([-1, 0, 1, 2, 3, 3, 4, 6]), rnd.pick([1, 1, 2, 3]),
                          rnd.pick([1, 1, 2, 5]), rnd.pick([0, 1, 1, 1, 4])])
        case(cands, rnd.pick([0, 800, 3000, 6000, 6000, 10000]))

    f.fn("not_read_after_n", "Numbers after the n candidates are not read, even a candidate that would win.")
    win = [5000, 5000, 1, 1, 1, 1]
    case([[100, 200, 2, 1, 1, 1]], 6000, extra=win, want=0)
    case([[100, 200, 2, 1, 1, 1], [300, 400, 2, 1, 1, 1]], 6000, n=1, want=0)
    case([[100, 200, 2, 1, 1, 1]], 6000, extra=[5000, 5000, 1], want=0)
    case([[9000, 200, 2, 1, 1, 1]], 6000, extra=win, want=-3)
    case([[9000, 200, 2, 1, 1, 1]], 6000, extra=win + win, want=-3)

    f.fn("refusals", "-1: n under 1 or len(c) under 6n; -2: bus under 0; -3: nothing fits. In that order.")
    one = [[100, 200, 2, 1, 1, 1]]
    for n in (0, -1, -6, -BIG):
        case(one, 6000, n=n, want=-1)
        case(one, -1, n=n, want=-1)
        case([], -1, n=n, want=-1)
    for n, length in ((1, 5), (1, 0), (2, 11), (2, 6), (3, 17), (1000, 6), (2 ** 40, 12)):
        case(one * 3, 6000, n=n, length=length, want=-1)
        case(one * 3, -1, n=n, length=length, want=-1)
    case(one * 2, 6000, n=2, length=12, want=0)
    case(one * 2, 6000, n=2, length=13, want=0)
    for bus in (-1, -6000, MINI):
        case(one, bus, want=-2)
        case([[9000, 200, 2, 1, 1, 1]], bus, want=-2, note="no candidate fits either: the bus is judged first")
        case([[100, 200, 0, 1, 1, 1]], bus, want=-2)
    case([[9000, 200, 2, 1, 1, 1], [100, 200, 0, 1, 1, 1], [100, 9000, 2, 1, 1, 1]], 6000, want=-3)
    return f


# ====================================================================================
# Step 09
# ====================================================================================

def gen09():
    f = File("uvc_probe", "09", ["uvc_probe"], ["fill", "kept", "bfill"], """// writes four bytes of p from `at`
fn put4[&p](p: &!p [byte], at: int, b0: int, b1: int, b2: int, b3: int) -> [] int {
    p[at] = byte_of(b0);
    p[at + 1] = byte_of(b1);
    p[at + 2] = byte_of(b2);
    p[at + 3] = byte_of(b3);
    return 0;
}

// the answer's numbers into p (every other byte as bfill left it)
fn answer[&p](p: &!p [byte], f: int, r: int, i0: int, i1: int, i2: int, i3: int, v0: int, v1: int, v2: int, v3: int, w0: int, w1: int, w2: int, w3: int) -> [] int {
    bfill(p);
    p[2] = byte_of(f);
    p[3] = byte_of(r);
    put4(p, 4, i0, i1, i2, i3);
    put4(p, 18, v0, v1, v2, v3);
    put4(p, 22, w0, w1, w2, w3);
    return 0;
}

fn read[&p, &l, &m](p: &p [byte], size: int, fmt: int, frm: int, interval: int, list: &l [int], nl: int, m: &!m [int]) -> [] int {
    fill(m);
    return uvc_probe.probe_read(p, size, fmt, frm, interval, list, nl, m);
}
""")

    def b4(v):
        return [v & 255, v >> 8 & 255, v >> 16 & 255, v >> 24 & 255]

    def case(af, ar, aiv, size, fmt, frm, iv, pairs=(), nl=None, plen=None, mlen=5, llen=None, vmax=614400, vpay=3072,
             want=None, note=None):
        plen = size if plen is None else plen
        nl = len(pairs) if nl is None else nl
        lst = [x for pr in pairs for x in pr]
        if llen is not None:
            lst = (lst + [0] * llen)[:llen]
        p = [bsent(i) for i in range(plen)]
        if plen >= 26:
            p[2], p[3] = af, ar
            p[4:8], p[18:22], p[22:26] = b4(aiv), b4(vmax), b4(vpay)
        m = [sent(i) for i in range(mlen)]
        r = probe_read(p, size, fmt, frm, iv, lst, nl, m)
        if want is not None:
            assert r == want, (af, ar, aiv, size, fmt, frm, iv, pairs, nl, plen, mlen, r, want)
        f.cut()
        if note:
            f.add("// " + note)
        f.add("region r {", "    let p = alloc_slice[r](%d, byte_of(0));" % plen)
        if plen >= 26:
            f.add("    answer(p, %d, %d, %s);" % (af, ar, ", ".join(str(x) for x in b4(aiv) + b4(vmax) + b4(vpay))))
        else:
            f.add("    bfill(p);")
        f.add("    let l = alloc_slice[r](%d, 0);" % len(lst))
        for i, v in enumerate(lst):
            if v:
                f.add("    l[%d] = %s;" % (i, num(v)))
        f.add("    let m = alloc_slice[r](%d, 0);" % mlen)
        f.check(["read(p, %s, %s, %s, %s, l, %s, m) == %s" % (num(size), num(fmt), num(frm), num(iv), num(nl), num(r))]
                + m_terms(m), per=12, ind="    ")
        f.add("}")
        return r

    f.fn("taken_as_asked", "The pair asked and an interval at least the one asked: the five numbers, little-endian.")
    for size in (26, 27, 30, 34):
        case(1, 1, 333333, size, 1, 1, 333333, want=0)
        case(1, 1, 333333, size, 1, 1, 333333, plen=40, want=0)
    case(1, 1, 333333, 26, 1, 1, 333333, mlen=8, want=0, note="m longer than five: the rest is the caller's")
    for af, ar, aiv, vmax, vpay in ((2, 3, 400000, 4147200, 1024), (255, 255, U32, U32, U32), (1, 7, 0x01020304, 0x05060708, 0x090A0B0C),
                                    (7, 1, 0x80000000, 0x80000000, 0x80000000), (3, 200, 0xFF00FF00, 0x00FF00FF, 1),
                                    (1, 1, 1, 0, 0), (9, 9, 666666, 255, 256), (4, 2, 0x12345678, 65536, 16777216)):
        case(af, ar, aiv, 26, af, ar, aiv, vmax=vmax, vpay=vpay, want=0)
        case(af, ar, aiv, 34, af, ar, 0, vmax=vmax, vpay=vpay, want=0)

    f.fn("interval_rule", "Taken at the interval asked and above (a lower rate), refused below it (-3).")
    for asked in (0, 1, 166666, 333333, 333334, 666666, 0xFFFF, 0x10000, 0xFFFFFF, 0x1000000, U32 - 1, U32):
        for d in (-1, 0, 1, 255, 256, 65536):
            got = asked + d
            if 0 <= got <= U32:
                case(1, 1, got, 26, 1, 1, asked)
    for asked in (U32 + 1, 2 ** 40, MAXI):
        case(1, 1, U32, 26, 1, 1, asked, want=-3, note="an interval asked over what four bytes hold: never met")

    f.fn("pair_rule", "The pair asked, or one of the nl pairs of list, both numbers of the same pair.")
    case(2, 1, 333333, 26, 1, 1, 333333, want=-3)
    case(1, 2, 333333, 26, 1, 1, 333333, want=-3)
    case(2, 2, 333333, 26, 1, 1, 333333, want=-3)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 1)], want=0)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 5), (3, 1)], want=-3)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(1, 2)], want=-3)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 5), (3, 1), (2, 1)], want=0)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 1), (2, 5)], want=0)
    case(2, 1, 333333, 26, 1, 1, 333334, pairs=[(2, 1)], want=-3, note="a listed pair still needs the interval")
    case(1, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 5)], want=0)
    case(1, 1, 333333, 26, 3, 3, 333333, pairs=[(5, 5), (1, 1)], want=0)
    case(1, 1, 333333, 26, 1, 3, 333333, pairs=[(3, 1)], want=-3)
    case(5, 9, 400000, 26, 1, 1, 333333, pairs=[(1, 1), (5, 8), (4, 9), (9, 5), (5, 9)], want=0)
    case(5, 9, 400000, 26, 5, 8, 333333, pairs=[(5, 8), (4, 9), (9, 5)], want=-3)
    case(5, 9, 400000, 26, 1, 1, 333333, pairs=[(5, 9 + 256)], want=-3)
    case(5, 9, 400000, 26, 5 + 256, 9, 333333, want=-3, note="a format index of 261 asked is not byte 5")
    case(1, 1, 333333, 26, 1, 1, 333333, pairs=[(0, 0)], want=0)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(0, 1), (2, 0)], want=-3)
    rnd = Rand(909)
    for _ in range(60):
        af, ar = 1 + rnd.below(4), 1 + rnd.below(4)
        pairs = [(1 + rnd.below(4), 1 + rnd.below(4)) for _ in range(rnd.below(5))]
        case(af, ar, rnd.pick([333333, 400000, 666666]), rnd.pick([26, 34]), 1 + rnd.below(4), 1 + rnd.below(4),
             rnd.pick([333333, 400000, 400001]), pairs=pairs, llen=2 * len(pairs) + rnd.pick([0, 0, 1, 2]))

    f.fn("not_read_after_nl", "Only the nl pairs are compared: a matching pair after them is not.")
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 5), (2, 1)], nl=1, want=-3)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 1)], nl=0, want=-3)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 5), (2, 1)], nl=2, want=0)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(3, 3), (2, 5), (2, 1), (2, 1)], nl=2, want=-3)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 1)], nl=1, llen=3, want=0)

    f.fn("index_zero", "-2: the answer's format index or frame index is 0, whatever the rule says.")
    for af, ar in ((0, 1), (1, 0), (0, 0)):
        for aiv in (0, 333333, 666666, U32):
            case(af, ar, aiv, 26, af, ar, 333333, pairs=[(af, ar)], want=-2)
            case(af, ar, aiv, 34, 1, 1, 0, want=-2)
            case(af, ar, aiv, 26, 2, 2, U32, plen=30, want=-2)

    f.fn("bad_calls", "-1: size under 26, over 34 or over len(p); m under five; nl under 0 or list under 2 nl; interval under 0.")
    for size, plen in ((25, 26), (25, 25), (35, 35), (35, 40), (0, 26), (-1, 26), (MINI, 26), (MAXI, 26), (27, 26), (34, 33), (26, 25), (26, 0)):
        case(1, 1, 333333, size, 1, 1, 333333, plen=plen, want=-1)
    for mlen in (0, 1, 4):
        case(1, 1, 333333, 26, 1, 1, 333333, mlen=mlen, want=-1)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 1)], nl=-1, want=-1)
    case(1, 1, 333333, 26, 1, 1, 333333, nl=-BIG, want=-1)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 1)], nl=2, want=-1)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 1)], nl=1, llen=1, want=-1)
    case(2, 1, 333333, 26, 1, 1, 333333, pairs=[(2, 1), (2, 1)], nl=2, llen=3, want=-1)
    case(1, 1, 333333, 26, 1, 1, 333333, nl=2 ** 40, want=-1)
    for iv in (-1, -333333, MINI):
        case(1, 1, 333333, 26, 1, 1, iv, want=-1)

    f.fn("order_of_the_refusals", "Two or more at once: -1 before -2 before -3.")
    case(0, 0, 0, 25, 1, 1, 333333, plen=26, want=-1)
    case(0, 1, 333333, 26, 1, 1, 333333, mlen=4, want=-1)
    case(0, 1, 333333, 26, 1, 1, -1, want=-1)
    case(0, 1, 333333, 26, 1, 1, 333333, nl=1, want=-1)
    case(2, 1, 1, 26, 1, 1, 333333, mlen=4, want=-1)
    case(2, 1, 1, 26, 1, 1, -1, want=-1)
    case(2, 1, 1, 34, 1, 1, 333333, plen=33, want=-1)
    case(0, 9, 1, 26, 1, 1, 333333, want=-2)
    case(9, 0, 1, 26, 1, 1, 333333, pairs=[(1, 1)], want=-2)
    case(2, 1, 1, 26, 1, 1, 333333, want=-3)
    return f


# ====================================================================================
# Steps 12 to 14: the picture's bytes
# ====================================================================================

class Pic:
    """The model of pic: each byte is ('k', i) -- what bfill wrote at i -- or ('s', j) -- byte j of src."""

    def __init__(self, n):
        self.b = [("k", i) for i in range(n)]

    def terms(self, var="pic", svar="src"):
        out, i, b = [], 0, self.b
        while i < len(b):
            j = i + 1
            if b[i][0] == "k":
                while j < len(b) and b[j][0] == "k":
                    j += 1
                out.append("bsame(%s, %d, %d)" % (var, i, j))
            else:
                while j < len(b) and b[j][0] == "s" and b[j][1] == b[j - 1][1] + 1:
                    j += 1
                out.append("copied(%s, %d, %s, %d, %d)" % (var, i, svar, b[i][1], j - i))
            i = j
        if all(x[0] == "k" for x in b):
            return ["bkept(%s, 0)" % var]
        return out


def src_tokens(n):
    return [("s", j) for j in range(n)]


def block_terms(s, at, var="s"):
    return ["is(%s, %d, %s)" % (var, at, ", ".join(num(v) for v in s[at:at + 5])), "around(%s, %d)" % (var, at)]


def blockinit(slen, at, words):
    s = [sent(i) for i in range(slen)]
    if inside(s, at):
        s[at:at + 5] = words
    return s


# ---- step 12 -----------------------------------------------------------------------

FRAME_HELPERS = ["fill", "kept", "around", "block", "is", "held", "bfill", "bkept", "bsame", "sfill", "copied", "skept"]


def gen12():
    f = File("uvc_frame", "12", ["uvc_frame"], FRAME_HELPERS, """// the block's five words, pic as bfill writes it, src as sfill writes it; then one append
fn app[&s, &p, &q](s: &!s [int], at: int, w0: int, w1: int, w2: int, w3: int, w4: int, pic: &!p [byte], src: &!q [byte], from: int, n: int) -> [] int {
    block(s, at, w0, w1, w2, w3, w4);
    bfill(pic);
    sfill(src);
    return uvc_frame.append(s, at, pic, src, from, n);
}
""")

    def one(slen, at, words, plen, qlen, frm, n, want=None, note=None):
        """One call on fresh slices, in its own region."""
        s = blockinit(slen, at, words)
        pic = Pic(plen)
        src = src_tokens(qlen)
        r = append(s, at, pic.b, src, frm, n)
        if want is not None:
            assert r == want, (slen, at, words, plen, qlen, frm, n, r, want)
        f.cut()
        if note:
            f.add("// " + note)
        f.add("region r {", "    let s = alloc_slice[r](%d, 0);" % slen, "    let pic = alloc_slice[r](%d, byte_of(0));" % plen,
              "    let src = alloc_slice[r](%d, byte_of(0));" % qlen)
        if inside(s, at):
            call = "app(s, %d, %s, pic, src, %s, %s) == %s" % (at, ", ".join(num(v) for v in words), num(frm), num(n), num(r))
            terms = [call] + block_terms(s, at)
        else:
            f.add("    fill(s);", "    bfill(pic);", "    sfill(src);")
            call = "uvc_frame.append(s, %s, pic, src, %s, %s) == %s" % (num(at), num(frm), num(n), num(r))
            terms = [call, "kept(s, 0)"]
        f.check(terms + pic.terms() + ["skept(src)"], per=12, ind="    ")
        f.add("}")
        return r

    f.fn("appends", "The n bytes of src from `from` go into pic at word 2; word 2 grows by n; nothing else is written.")
    for plen in (8, 1, 13):
        for w2 in sorted({0, 1, plen // 2, plen - 1, plen}):
            for n in sorted({0, 1, 2, plen - w2}):
                if n <= plen - w2:
                    for frm in sorted({0, 3, plen + 4 - n}):
                        one(7, 1, [1, 0, w2, 0, 0], plen, plen + 4, frm, n, want=0)
    one(5, 0, [1, 0, 0, 0, 0], 8, 4, 0, 4, want=0)
    one(5, 0, [1, 0, 4, 0, 0], 8, 4, 0, 4, want=0)
    one(5, 0, [1, 0, 0, 0, 0], 0, 0, 0, 0, want=0, note="an empty pic and an empty src: n of 0 is taken")
    one(5, 0, [1, 0, 0, 0, 0], 300, 300, 0, 300, want=0, note="300 bytes: every byte value")

    f.fn("word_0_not_judged", "Word 0 is not read by append: any value appends; words 1, 3, 4 are not touched.")
    for w0 in (0, 2, 3, 4, -1, 9, MAXI, MINI):
        one(5, 0, [w0, 1, 2, 7, 6], 8, 6, 1, 5, want=0)
        one(9, 4, [w0, 9, 5, MAXI, MINI], 8, 6, 2, 3, want=0)
        one(9, 4, [w0, 0, 5, 3, 5], 8, 6, 2, 4, want=-4)

    f.fn("does_not_fit", "-4 when word 2 + n is over len(pic): word 0 becomes 2, nothing else changes, nothing copied.")
    for plen in (0, 1, 8):
        for w2 in sorted({0, plen // 2, plen}):
            for over in (1, 2, 5):
                n = plen - w2 + over
                for w0 in (1, 0, 3, 2, 7):
                    one(6, 1, [w0, 1, w2, 4, 7], plen, 16, 0, n, want=-4)
    one(5, 0, [1, 0, 8, 0, 0], 8, 4, 0, 1, want=-4)

    f.fn("source_refused", "-2: from under 0, n under 0, from + n over len(src); nothing written.")
    for frm, n, qlen in ((-1, 0, 4), (-1, 1, 4), (MINI, 0, 4), (0, -1, 4), (2, -1, 4), (0, MINI, 4), (0, 5, 4), (4, 1, 4), (3, 2, 4),
                         (5, 0, 4), (1, 0, 0), (0, 1, 0), (MAXI, 0, 4), (0, MAXI, 4)):
        one(5, 0, [1, 0, 0, 0, 0], 8, qlen, frm, n, want=-2)
        one(8, 2, [1, 0, 8, 0, 0], 8, qlen, frm, n, want=-2, note="also with no room: -2 before -4")
    one(5, 0, [1, 0, 0, 0, 0], 8, 4, 4, 0, want=0)
    one(5, 0, [1, 0, 0, 0, 0], 8, 4, 0, 4, want=0)

    f.fn("word_2_refused", "-3: word 2 under 0 or over len(pic); nothing written.")
    for plen in (0, 1, 8):
        for w2 in (-1, -8, MINI, plen + 1, plen + 9, BIG):
            for n in (0, 1, 3):
                one(5, 0, [1, 0, w2, 0, 0], plen, 4, 0, n, want=-3)
    one(5, 0, [1, 0, 8, 0, 0], 8, 4, 0, 0, want=0)

    f.fn("block_refused", "-1: at under 0 or at + 5 over len(s); nothing written.")
    for slen, at in ((5, 1), (5, -1), (4, 0), (0, 0), (9, 5), (9, 8), (9, -5), (9, MINI), (9, BIG), (5, 5)):
        one(slen, at, [1, 0, 0, 0, 0], 8, 4, 0, 4, want=-1)
    one(9, 4, [1, 0, 0, 0, 0], 8, 4, 0, 4, want=0)

    f.fn("order_of_the_refusals", "-1, then -2, then -3, then -4.")
    one(4, 0, [1, 0, -1, 0, 0], 8, 4, -1, 9, want=-1)
    one(5, 1, [1, 0, 9, 0, 0], 8, 4, 0, 9, want=-1)
    one(5, 0, [1, 0, -1, 0, 0], 8, 4, -1, 1, want=-2)
    one(5, 0, [1, 0, 9, 0, 0], 8, 4, 0, 5, want=-2)
    one(5, 0, [1, 0, 9, 0, 0], 8, 4, 0, 4, want=-3)
    one(5, 0, [1, 0, -1, 0, 0], 8, 9, 0, 9, want=-3)

    f.fn("one_picture", "Appends in a row on one block: the request's example, then pictures of other sizes.")
    rnd = Rand(1212)
    for run in range(16):
        f.cut()
        slen, at = rnd.pick([(5, 0), (9, 4), (12, 3)])
        plen = rnd.pick([8, 8, 16, 5])
        qlen = 24
        s = blockinit(slen, at, [1, 0, 0, 0, 0])
        pic = Pic(plen)
        src = src_tokens(qlen)
        f.add("region r {", "    let s = alloc_slice[r](%d, 0);" % slen, "    let pic = alloc_slice[r](%d, byte_of(0));" % plen,
              "    let src = alloc_slice[r](%d, byte_of(0));" % qlen,
              "    block(s, %d, 1, 0, 0, 0, 0);" % at, "    bfill(pic);", "    sfill(src);")
        calls = [(0, 4), (4, 4), (8, 1)] if run == 0 else [(rnd.below(20), rnd.pick([0, 1, 2, 3, 4, 5])) for _ in range(8)]
        for frm, n in calls:
            r = append(s, at, pic.b, src, frm, n)
            f.check(["uvc_frame.append(s, %d, pic, src, %d, %d) == %d" % (at, frm, n, r)] + block_terms(s, at) + pic.terms(),
                    per=12, ind="    ")
        f.add("}")
    return f


# ---- step 13 -----------------------------------------------------------------------

def gen13():
    f = File("uvc_frame", "13", ["uvc_frame"], ["fill", "kept", "around", "block", "is"], """fn wh[&s](s: &!s [int], at: int, w0: int, w1: int, w2: int, w3: int, w4: int, expected: int) -> [] int {
    block(s, at, w0, w1, w2, w3, w4);
    return uvc_frame.whole(s, at, expected);
}
""")

    def one(slen, at, words, expected, want=None, note=None):
        s = blockinit(slen, at, words)
        outs = whole(s, at, expected)
        if want is not None:
            assert outs == want, (slen, at, words, expected, outs, want)
        f.cut()
        if note:
            f.add("// " + note)
        f.add("region r {", "    let s = alloc_slice[r](%d, 0);" % slen)
        if inside(s, at):
            f.add("    test.assert(%s && %s);" % (either("wh(s, %d, %s, %s)" % (at, ", ".join(num(v) for v in words), num(expected)), outs),
                                                  " && ".join(block_terms(s, at, "s"))))
        else:
            f.add("    fill(s);")
            f.add("    test.assert(%s && kept(s, 0));" % either("uvc_frame.whole(s, %s, %s)" % (num(at), num(expected)), outs))
        f.add("}")
        return outs

    def begin(name, note):
        f.fn(name, note)
        return None

    def end(_):
        pass

    st = begin("every_answer", "6 when damaged; else 1 when expected is 0 or word 2 is expected; else 5. Words 0 and 2 only.")
    for slen, at in ((5, 0), (8, 3), (12, 1)):
        for w0 in (0, 1, 2, 3, 4, -1, 7, MAXI, MINI):
            for w2 in (0, 1, 7, 8, 9, -1, MAXI, MINI):
                for expected in (0, 1, 8, 9, MAXI):
                    one(slen, at, [w0, 5, w2, 9, 3], expected)
    end(st)

    st = begin("other_words_not_read", "Words 1, 3 and 4 hold anything: the answer is the same.")
    for w1, w3, w4 in ((0, 0, 0), (1, 1, 5), (MAXI, MINI, 6), (-1, 7, 7), (2, 3, 2)):
        for w0, w2, expected in ((1, 8, 8), (1, 8, 9), (2, 8, 8), (3, 4, 4), (0, 0, 0), (1, 7, 0), (2, 0, 0)):
            one(8, 2, [w0, w1, w2, w3, w4], expected)
    end(st)

    st = begin("examples_by_the_rules", "The request's examples, as the rules answer them.")
    for w0, w2, expected in ((1, 8, 8), (1, 8, 0), (1, 8, 9), (2, 8, 8), (1, 8, -1)):
        one(5, 0, [w0, 0, w2, 0, 0], expected)
    end(st)

    st = begin("refusals", "-1 when the block is not inside s; -2 when expected is under 0.")
    for expected in (-1, -8, MINI):
        for w0 in (1, 2, 0):
            one(5, 0, [w0, 0, 8, 0, 0], expected, want=[-2])
            one(12, 7, [w0, 0, 8, 0, 0], expected, want=[-2])
    for slen, at in ((5, 1), (5, -1), (8, 4), (8, 8), (8, -8), (5, BIG), (5, MINI), (12, 8)):
        for expected in (0, 8, 1):
            one(slen, at, [1, 0, 8, 0, 0], expected, want=[-1])
    one(12, 7, [1, 0, 8, 0, 0], 8, want=[1])
    end(st)

    st = begin("both_refusals", "The block outside s AND expected under 0: the request lists -1 then -2 but does not say an order:\neither is taken.")
    for slen, at in ((5, 1), (5, -1), (8, 4), (12, BIG)):
        for expected in (-1, MINI):
            one(slen, at, [1, 0, 8, 0, 0], expected, want=[-1, -2])
    end(st)

    f.fn("lengths", "A slice of exactly five, and the block at the last place it fits.")
    for slen in (5, 6, 7, 10):
        at = slen - 5
        f.add("region r {", "    let s = alloc_slice[r](%d, 0);" % slen)
        for w0, w2, expected in ((1, 8, 8), (2, 8, 8), (1, 8, 9), (1, 3, 0)):
            s = blockinit(slen, at, [w0, 0, w2, 0, 0])
            outs = whole(s, at, expected)
            f.add("    test.assert(%s && %s);" % (either("wh(s, %d, %d, 0, %d, 0, 0, %d)" % (at, w0, w2, expected), outs), " && ".join(block_terms(s, at))))
        s = [sent(i) for i in range(slen)]
        f.add("    fill(s);", "    test.assert(uvc_frame.whole(s, %d, 0) == %d && kept(s, 0));" % (at + 1, whole(s, at + 1, 0)[0]))
        f.add("}")
    return f


# ---- step 14 -----------------------------------------------------------------------

STATES = (0, 1, 2, 3)


def gen14():
    f = File("uvc_frame", "14", ["uvc_frame"], FRAME_HELPERS, """// the block's five words, pic as bfill writes it, src as sfill writes it; then one payload
fn d1[&s, &p, &q](s: &!s [int], at: int, w0: int, w1: int, w2: int, w3: int, w4: int, pic: &!p [byte], expected: int, fid: int, eof: int, err: int, src: &!q [byte], from: int, n: int) -> [] int {
    block(s, at, w0, w1, w2, w3, w4);
    bfill(pic);
    sfill(src);
    return uvc_frame.decide(s, at, pic, expected, fid, eof, err, src, from, n);
}
""")
    stats = {"calls": 0, "seq": 0, "trans": set(), "answers": {}}

    def single(slen, at, words, plen, qlen, expected, fid, eof, err, frm, n, want=None, note=None):
        s = blockinit(slen, at, words)
        pic = Pic(plen)
        src = src_tokens(qlen)
        before = list(s)
        r = decide(s, at, pic.b, expected, fid, eof, err, src, frm, n)
        if want is not None:
            assert r == want, (slen, at, words, plen, qlen, expected, fid, eof, err, frm, n, r, want)
        if r in (-1, -2, -3, -5):
            assert s == before and all(x[0] == "k" for x in pic.b)
        stats["answers"][r] = stats["answers"].get(r, 0) + 1
        if inside(before, at) and 0 <= before[at] <= 3:
            stats["trans"].add((before[at], fid != before[at + 1], eof, err, r if r < 0 else "n", s[at]))
        f.cut()
        if note:
            f.add("// " + note)
        f.add("region r {", "    let s = alloc_slice[r](%d, 0);" % slen, "    let pic = alloc_slice[r](%d, byte_of(0));" % plen,
              "    let src = alloc_slice[r](%d, byte_of(0));" % qlen)
        if inside(before, at):
            call = "d1(s, %d, %s, pic, %s, %s, %s, %s, src, %s, %s) == %s" % (
                at, ", ".join(num(v) for v in words), num(expected), num(fid), num(eof), num(err), num(frm), num(n), num(r))
            terms = [call] + block_terms(s, at)
        else:
            f.add("    fill(s);", "    bfill(pic);", "    sfill(src);")
            call = "uvc_frame.decide(s, %s, pic, %s, %s, %s, %s, src, %s, %s) == %s" % (
                num(at), num(expected), num(fid), num(eof), num(err), num(frm), num(n), num(r))
            terms = [call, "kept(s, 0)"]
        f.check(terms + pic.terms() + ["skept(src)"], per=12, ind="    ")
        f.add("}")
        return r

    def region(*_):
        return None

    def close(_):
        pass

    # -- every transition, one call each ------------------------------------------
    f.fn("every_transition",
         "Every state (0 to 3) x the same or a new FID x EOF x ERR x data that fits or not x a size that is whole or not.\n"
         "pic of 8, the block at 2 of 9 numbers; word 2 of 0 or 5; 0, 3 or 4 bytes; with EOF, expected 0, 8 or 5.")
    st = region(9, 8, 12)
    for w0 in STATES:
        for w1 in (0, 1):
            for w2 in (0, 5):
                for fid in (0, 1):
                    for eof in (0, 1):
                        for err in (0, 1):
                            for n in (0, 3, 4):
                                for expected in ((0, 8, 5) if eof else (8,)):
                                    single(9, 2, [w0, w1, w2, 3, 7], 8, 12, expected, fid, eof, err, 2 + n, n)
    close(st)

    f.fn("odd_words", "Word 1 other than 0 or 1 (every FID is new), words 3 and 4 anything: only refusals judge words 0 and 2.")
    st = region(5, 8, 12)
    for w0 in STATES:
        for w1 in (2, -1, MAXI, MINI):
            for eof in (0, 1):
                for err in (0, 1):
                    single(5, 0, [w0, w1, 4, -9, MINI], 8, 12, 8, 1, eof, err, 0, 4)
                    single(5, 0, [w0, w1, 4, 12, 99], 8, 12, 0, 0, eof, err, 0, 2)
    close(st)

    # -- refusals -----------------------------------------------------------------
    f.fn("refused_block", "-1: block outside s, word 0 not 0 to 3, word 2 under 0 or over len(pic). Nothing written.")
    st = region(8, 8, 8)
    for at in (-1, 4, 8, MINI, BIG, -5):
        single(8, at, [1, 0, 0, 0, 0], 8, 8, 8, 0, 0, 0, 0, 4, want=-1)
    for w0 in (-1, 4, 5, 7, MAXI, MINI):
        single(8, 3, [w0, 0, 0, 0, 0], 8, 8, 8, 0, 0, 0, 0, 4, want=-1)
        single(8, 0, [w0, 1, 3, 0, 0], 8, 8, 0, 0, 1, 0, 0, 4, want=-1)
    for w2 in (-1, 9, 10, BIG, MINI):
        for w0 in STATES:
            single(8, 3, [w0, 0, w2, 0, 0], 8, 8, 8, 0, 0, 0, 0, 4, want=-1)
    single(8, 3, [1, 0, 8, 0, 0], 8, 8, 8, 0, 0, 0, 0, 0, want=-10)
    close(st)
    for slen in (0, 4):
        st = region(slen, 8, 8)
        single(slen, 0, [1, 0, 0, 0, 0], 8, 8, 8, 0, 0, 0, 0, 4, want=-1)
        close(st)

    f.fn("block_one_word_short", "-1 when only four words from `at` are inside s, even when those four look like a good block.")
    for slen in (8, 4):
        at = slen - 4
        for w0 in STATES:
            for fid, eof, err in ((1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)):
                s = [sent(i) for i in range(slen)]
                s[at:at + 4] = [w0, 0, 0, 0]
                before = list(s)
                pic = Pic(8)
                r = decide(s, at, pic.b, 8, fid, eof, err, src_tokens(8), 0, 4)
                assert r == -1 and s == before
                f.cut()
                f.add("region r {", "    let s = alloc_slice[r](%d, 0);" % slen, "    let pic = alloc_slice[r](8, byte_of(0));",
                      "    let src = alloc_slice[r](8, byte_of(0));", "    fill(s);", "    bfill(pic);", "    sfill(src);",
                      "    s[%d] = %d;" % (at, w0), "    s[%d] = 0;" % (at + 1), "    s[%d] = 0;" % (at + 2), "    s[%d] = 0;" % (at + 3))
                f.check(["uvc_frame.decide(s, %d, pic, 8, %d, %d, %d, src, 0, 4) == -1" % (at, fid, eof, err),
                         "s[%d] == %d" % (at, w0), "s[%d] == 0" % (at + 1), "s[%d] == 0" % (at + 2), "s[%d] == 0" % (at + 3),
                         "around(s, %d)" % at, "bkept(pic, 0)", "skept(src)"], per=12, ind="    ")
                f.add("}")

    f.fn("refused_source", "-2: from under 0, n under 0, from + n over len(src).")
    st = region(5, 8, 6)
    for frm, n in ((-1, 0), (-1, 2), (0, -1), (3, -1), (MINI, 0), (0, MINI), (0, 7), (6, 1), (7, 0), (4, 3), (MAXI, 0), (0, MAXI)):
        for w0 in STATES:
            single(5, 0, [w0, 0, 0, 0, 0], 8, 6, 8, 0, 1, 0, frm, n, want=-2)
    single(5, 0, [1, 0, 0, 0, 0], 8, 6, 8, 0, 0, 0, 6, 0, want=-10)
    single(5, 0, [1, 0, 0, 0, 0], 8, 6, 8, 0, 0, 0, 0, 6, want=-10)
    close(st)

    f.fn("refused_expected", "-3: expected under 0, in every state and whatever the payload.")
    st = region(5, 8, 6)
    for expected in (-1, -8, MINI):
        for w0 in STATES:
            for fid in (0, 1):
                single(5, 0, [w0, 0, 4, 0, 0], 8, 6, expected, fid, 1, 0, 0, 4, want=-3)
    close(st)

    f.fn("refused_bits", "-5: fid, eof or err not 0 or 1.")
    st = region(5, 8, 6)
    for bad in (2, -1, 3, MAXI, MINI):
        for which in range(3):
            bits = [0, 0, 0]
            bits[which] = bad
            for w0 in STATES:
                single(5, 0, [w0, 0, 4, 0, 0], 8, 6, 8, bits[0], bits[1], bits[2], 0, 4, want=-5)
    close(st)

    f.fn("order_of_the_refusals", "Two or more at once: -1, -2, -3, -5 in that order.")
    st = region(8, 8, 6)
    single(8, 4, [1, 0, 0, 0, 0], 8, 6, -1, 2, 2, 2, -1, -1, want=-1)
    single(8, 0, [4, 0, 0, 0, 0], 8, 6, -1, 2, 0, 0, -1, 0, want=-1)
    single(8, 0, [1, 0, 9, 0, 0], 8, 6, -1, 0, 0, 2, 0, 7, want=-1)
    single(8, 0, [1, 0, 0, 0, 0], 8, 6, -1, 2, 2, 2, -1, 0, want=-2)
    single(8, 0, [1, 0, 0, 0, 0], 8, 6, -1, 0, 0, 0, 0, 7, want=-2)
    single(8, 0, [3, 0, 0, 0, 0], 8, 6, 8, 5, 0, 0, 4, 3, want=-2)
    single(8, 0, [1, 0, 0, 0, 0], 8, 6, -1, 2, 2, 2, 0, 4, want=-3)
    single(8, 0, [2, 1, 3, 0, 0], 8, 6, -1, 0, 0, -1, 0, 4, want=-3)
    single(8, 0, [0, 0, 0, 0, 0], 8, 6, 0, 0, 0, 2, 0, 4, want=-5)
    close(st)

    # -- the request's examples, as the rules answer them ---------------------------
    def sequence(name_note, slen, at, words, plen, qlen, calls, invariant=True):
        """calls: (expected, fid, eof, err, from, n). One region; each call's answer, the block, the rest of s, pic."""
        stats["seq"] += 1
        f.cut(100)
        s = blockinit(slen, at, words)
        pic = Pic(plen)
        src = src_tokens(qlen)
        if name_note:
            f.add("// " + name_note)
        f.add("region r {", "    let s = alloc_slice[r](%d, 0);" % slen, "    let pic = alloc_slice[r](%d, byte_of(0));" % plen,
              "    let src = alloc_slice[r](%d, byte_of(0));" % qlen,
              "    block(s, %d, %s);" % (at, ", ".join(num(v) for v in words)), "    bfill(pic);", "    sfill(src);",
              "    var a = 0;", "    var got = 0;")
        held0 = 1 if words[0] in (1, 2) else 0
        starts = delivered = 0
        prev_terms = pic.terms()
        for expected, fid, eof, err, frm, n in calls:
            w3b = s[at + 3]
            before = list(s)
            STARTED[0] = False
            r = decide(s, at, pic.b, expected, fid, eof, err, src, frm, n)
            stats["calls"] += 1
            stats["answers"][r] = stats["answers"].get(r, 0) + 1
            stats["trans"].add((before[at], fid != before[at + 1], eof, err, r if r < 0 else "n", s[at]))
            started = STARTED[0]
            starts += started
            delivered += r >= 0
            f.add("    a = uvc_frame.decide(s, %d, pic, %s, %d, %d, %d, src, %d, %d);" % (at, num(expected), fid, eof, err, frm, n))
            f.check(["a == %s" % num(r)] + block_terms(s, at), per=12, ind="    ")
            f.add("    if a >= 0 {", "        got = got + 1;", "    }")
            t = pic.terms()
            if t != prev_terms:
                f.check(t, per=12, ind="    ")
                prev_terms = t
            assert s[at + 3] >= w3b and s[at + 3] - w3b <= 2
        held1 = 1 if s[at] in (1, 2) else 0
        # the invariant: every picture ends exactly once -- delivered or counted in word 3
        assert held0 + starts == delivered + (s[at + 3] - words[3]) + held1, (calls, held0, starts, delivered, s)
        if invariant:
            f.check(["got == %d" % delivered,
                     "got + s[%d] - %s + held(s, %d) == %d" % (at + 3, num(words[3]), at, held0 + starts),
                     "skept(src)"], ind="    ")
        f.add("}")
        return s

    f.fn("examples_by_the_rules", "The request's example runs (each from a block of zeros, pic of 8, expected 8, 4 bytes).")
    E = 8
    sequence("FID 0; FID 0 EOF; FID 0 again; FID 1", 5, 0, [0] * 5, 8, 16,
             [(E, 0, 0, 0, 0, 4), (E, 0, 1, 0, 4, 4), (E, 0, 0, 0, 8, 4), (E, 1, 0, 0, 12, 4)])
    sequence("FID 0; FID 1 (the first never ended)", 5, 0, [0] * 5, 8, 16, [(E, 0, 0, 0, 0, 4), (E, 1, 0, 0, 4, 4)])
    sequence("ERR on nothing; FID 0; ERR; EOF", 5, 0, [0] * 5, 8, 16,
             [(E, 0, 0, 1, 0, 4), (E, 0, 0, 0, 0, 4), (E, 0, 0, 1, 4, 4), (E, 0, 1, 0, 8, 4)])
    sequence("8 bytes EOF", 5, 0, [0] * 5, 8, 16, [(E, 0, 1, 0, 0, 8)])
    sequence("6 bytes EOF", 5, 0, [0] * 5, 8, 16, [(E, 0, 1, 0, 0, 6)])
    sequence("8 bytes EOF, then 6 bytes EOF with the same FID on the same block", 5, 0, [0] * 5, 8, 16,
             [(E, 0, 1, 0, 0, 8), (E, 0, 1, 0, 8, 6)])
    sequence("12 bytes, no EOF", 5, 0, [0] * 5, 8, 16, [(E, 0, 0, 0, 0, 12)])
    sequence("expected 0: 4 + 3 bytes", 5, 0, [0] * 5, 8, 16, [(0, 0, 0, 0, 0, 4), (0, 0, 1, 0, 4, 3)])

    # -- streams --------------------------------------------------------------------
    def stream(rnd, length):
        """Payloads as a camera sends them, with every fault mixed in."""
        calls = []
        fid = rnd.below(2)
        while len(calls) < length:
            # one picture: a few payloads, EOF on the last (or not), errors, repeats after it
            k = 1 + rnd.below(4)
            for i in range(k):
                last = i == k - 1
                eof = 1 if last and not rnd.chance(15) else (1 if rnd.chance(4) else 0)
                err = 1 if rnd.chance(10) else 0
                n = rnd.pick([0, 1, 2, 3, 4, 4, 5, 8])
                calls.append((fid, eof, err, n))
            for _ in range(rnd.pick([0, 0, 0, 1, 2])):
                calls.append((fid, rnd.below(2), 1 if rnd.chance(20) else 0, rnd.pick([0, 2, 4])))
            if not rnd.chance(8):
                fid ^= 1
        return calls[:length]

    f.fn("streams", "Long runs of payloads, as a camera sends them (pictures, lost EOFs, errors, repeats, overflows),\n"
                    "on blocks that start in every state. Each call: the answer, the five words, the rest of s, pic.\n"
                    "At the end of each run: every picture ended exactly once (delivered, or counted in word 3).")
    rnd = Rand(1414)
    for run in range(32):
        slen, at = rnd.pick([(5, 0), (9, 2), (12, 7)])
        plen = rnd.pick([8, 8, 12, 16, 3])
        expected = rnd.pick([0, plen, 8, 12, 0])
        w0 = rnd.pick(STATES)
        w2 = rnd.below(plen + 1)
        words = [w0, rnd.below(2), w2, rnd.pick([0, 0, 5, 100]), rnd.pick([0, 5, 6, 7])]
        qlen = 40
        calls = []
        for fid, eof, err, n in stream(rnd, 34):
            frm = rnd.below(qlen - n + 1)
            calls.append((expected, fid, eof, err, frm, n))
        sequence(None, slen, at, words, plen, qlen, calls)

    f.fn("random_payloads", "Payloads with every bit at random (not a camera's order), from every starting state.")
    rnd = Rand(4141)
    for run in range(20):
        plen = rnd.pick([4, 8, 9])
        expected = rnd.pick([0, plen, 6])
        words = [rnd.pick(STATES), rnd.below(2), rnd.below(plen + 1), rnd.pick([0, 3]), rnd.pick([0, 6])]
        calls = []
        for _ in range(30):
            n = rnd.pick([0, 1, 2, 3, 5])
            calls.append((expected, rnd.below(2), rnd.below(2), 1 if rnd.chance(25) else 0, rnd.below(20 - n + 1), n))
        sequence(None, 6, 1, words, plen, 20, calls)

    f.fn("expected_changes", "expected is the caller's for each payload: a run where it changes between payloads.")
    sequence(None, 5, 0, [0] * 5, 16, 16, [(8, 0, 0, 0, 0, 4), (6, 0, 1, 0, 4, 4), (6, 1, 0, 0, 0, 2), (0, 1, 0, 0, 2, 2),
                                          (8, 1, 1, 0, 4, 2), (4, 0, 1, 0, 0, 4), (5, 1, 1, 0, 0, 4), (0, 0, 1, 0, 0, 0)])
    return f, stats


# ====================================================================================

def write(f, folder):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f.name())
    text = f.text()
    assert "\r" not in text
    with open(path, "w") as out:
        out.write(text)
    p = subprocess.run([CANCHO, "fmt", path], env=ENV, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stdout + p.stderr)
        sys.exit("fmt refused " + path)
    size = os.path.getsize(path)
    assert size < 1024 * 1024, (path, size)
    return path, size


def run(path, src=REF):
    files = sorted(os.path.join(src, x) for x in os.listdir(src) if x.endswith(".cho"))
    p = subprocess.run([CANCHO, "test", "--std", path] + files, env=ENV, capture_output=True, text=True, cwd=HERE)
    tail = (p.stdout + p.stderr).strip().split("\n")
    return p.returncode, tail


def main():
    examples06()
    examples09()
    examples12()
    examples13()
    examples14()
    f14, stats = gen14()
    files = [gen06(), gen09(), gen12(), gen13(), f14]
    only = [a for a in sys.argv[1:] if a.isdigit()]
    bad = 0
    for f in files:
        if only and f.step not in only:
            continue
        path, size = write(f, PROOFS)
        code, tail = run(path)
        print("step %s  %-28s %2d test functions, %5d assertions, %6d bytes: %s"
              % (f.step, f.name(), len(f.fns), f.asserts(), size, tail[-1]), flush=True)
        if code != 0:
            bad += 1
            print("\n".join(tail[-30:]))
    print("step 14: %d payloads in %d runs; answers seen %s; %d distinct (state, new FID, EOF, ERR, answer, state after)"
          % (stats["calls"], stats["seq"], sorted(stats["answers"].items()), len(stats["trans"])))
    print("examples that disagree with the rules: %d" % len(DISAGREE))
    for step, what, got in DISAGREE:
        print("  step %s: %s -- the rules give %r" % (step, what, got))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
