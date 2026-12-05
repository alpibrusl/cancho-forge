#!/usr/bin/env python3
"""The judge's oracle for `kbd_watch` (steps 01 to 05) and `usb_port` (steps 06, 07).

A second implementation in Python, written from the requests spec/01.md to spec/07.md alone, and the
generator of everything the judge hands on:

    python3 judge/oracle.py      rewrites set/issues/NN.md (the request unchanged, then "## The test"),
                                 set/proofs/<module>_proofNN_test.cho (the held-out tests), and runs the
                                 checks (compiler, fmt, forge feature check); it prints one line a check
                                 and ends with "checks: all held" or with what did not hold.

Every answer a request's own table states is asserted here against this implementation (`want=`, `after=`):
a table that disagrees stops the script. Standard library only; deterministic. A test oracle only.
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
SCRATCH = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp/unplug"
CANCHO = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho"
FORGE = os.path.join(RUN, "bin", "forge")
WORK = os.path.join(SCRATCH, "judge")
ENV = dict(os.environ, TMPDIR=SCRATCH)
MAXI = 9223372036854775807
MINI = -MAXI - 1
P62 = 4611686018427387904
CAP = 1000000000
MODULE = {"01": "kbd_watch", "02": "kbd_watch", "03": "kbd_watch", "04": "kbd_watch", "05": "kbd_watch",
          "06": "usb_port", "07": "usb_port"}
# the public functions each step adds: a step's test may call these and those of earlier steps
ADDS = {"01": ["room", "begin", "word"], "02": ["fresh", "period"], "03": ["tick"], "04": ["saw"],
        "05": ["renewed", "verdict"], "06": ["root_says", "root_ack", "hub_says"], "07": ["fate", "behind"]}


# ====================================================================================
# The oracle. A slice is a Python list; a number is a Python int (the tests keep to 64 bits).
# ====================================================================================


def inside(w, at):
    return at >= 0 and at <= len(w) - 8


def room():
    return 8


def begin(w, at):
    if not inside(w, at):
        return -1
    w[at:at + 8] = [-1, 250, 0, 0, 0, 0, 0, 0]
    return 0


def word(w, at, i):
    if not inside(w, at) or i < 0 or i > 7:
        return 0
    return w[at + i]


def fresh(w, at):
    if not inside(w, at):
        return -1
    w[at] = -1
    for i in (2, 3, 4, 7):
        w[at + i] = 0
    return 0


def period(w, at, ms):
    if not inside(w, at):
        return -1
    if ms < 10 or ms > 60000:
        return -2
    w[at + 1] = ms
    return 0


def tick(w, at, state, now):
    if not inside(w, at):
        return -1
    if state < 1 or state > 6:
        return 0
    if now < 0 or now > P62:
        return 0
    p = w[at + 1]
    if p < 10 or p > 60000:
        p = 250
    last = w[at]
    if last < 0 or last > now or now - last >= p:
        w[at] = now
        return 1
    return 0


def saw(w, at, n):
    if not inside(w, at):
        return -1
    if n < 0:
        w[at + 7] = n
        return 0
    if w[at + 2] != 1:
        w[at + 2] = 1
        w[at + 3] = n
        w[at + 4] = n
        return 0
    if n == w[at + 3]:
        return 0
    w[at + 3] = n
    return 1


def more(v):
    return v + 1 if v < CAP else v


def renewed(w, at, r):
    if not inside(w, at):
        return -1
    if r < 0:
        w[at + 7] = r
        return 0
    w[at + 7] = 0
    w[at + 6] = more(w[at + 6])
    return 1


def verdict(w, at, state):
    if not inside(w, at):
        return -1
    if w[at + 2] != 1:
        return 0
    if w[at + 3] == w[at + 4]:
        return 0
    if state == 1 or state == 6:
        w[at + 4] = w[at + 3]
        w[at + 5] = more(w[at + 5])
        return 1 if state == 1 else 2
    return 0


def bit(x, k):
    return x // 2 ** k % 2


def root_says(sc):
    if sc < 0 or sc > 4294967295:
        return -1
    return bit(sc, 0) + 2 * bit(sc, 1) + 4 * bit(sc, 17)


def root_ack(sc):
    if sc < 0 or sc > 4294967295:
        return -1
    return 512 + sum(bit(sc, k) * 2 ** k for k in range(17, 24))


def hub_says(status, change):
    if status < 0 or status > 65535 or change < 0 or change > 65535:
        return -1
    return bit(status, 0) + 2 * bit(status, 1) + 4 * bit(change, 0)


def fate(holds, says):
    if holds != 0 and holds != 1:
        return -1
    if says < 0 or says > 7:
        return -1
    c = says % 2
    g = says // 4 % 2
    if holds == 0:
        return 2 if c == 1 else 0
    if c == 0:
        return 1
    return 3 if g == 1 else 0


def behind(root_a, depth_a, route_a, root_b, depth_b, route_b):
    if root_a < 1 or root_a > 255 or root_b < 1 or root_b > 255:
        return -1
    if depth_a < 0 or depth_a > 5 or depth_b < 0 or depth_b > 5:
        return -1
    if route_a < 0 or route_a > 1048575 or route_b < 0 or route_b > 1048575:
        return -1
    if root_a == root_b and depth_b > depth_a and route_b % 16 ** depth_a == route_a:
        return 1
    return 0


# ====================================================================================
# Writing cancho
# ====================================================================================

HOLDS = """// True when the block at `at` holds these eight words and every other word of w is as it was made%s.
fn holds[&w](w: &w [int], at: int, a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int) -> [] bool {
    var i = 0;
    while i < len(w) {
        if (i < at || i > at + 7) && w[i] != %s {
            return false;
        }
        i = i + 1;
    }
    if w[at] != a || w[at + 1] != b || w[at + 2] != c || w[at + 3] != d {
        return false;
    }
    return w[at + 4] == e && w[at + 5] == f && w[at + 6] == g && w[at + 7] == h;
}
"""
PLAIN = """// True when every word of w is as it was made%s: nothing was written.
fn plain[&w](w: &w [int]) -> [] bool {
    var i = 0;
    while i < len(w) {
        if w[i] != %s {
            return false;
        }
        i = i + 1;
    }
    return true;
}
"""
SEQ = """// Every word of w made a number of its own (word i is 9000 + i): a word written by mistake is seen.
fn seq[&w](w: &!w [int]) -> [] int {
    var i = 0;
    while i < len(w) {
        w[i] = 9000 + i;
        i = i + 1;
    }
    return 0;
}
"""
PUT = """// The block's eight words written by the test itself: it owns the slice.
fn put[&w](w: &!w [int], at: int, a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int) -> [] int {
    w[at] = a;
    w[at + 1] = b;
    w[at + 2] = c;
    w[at + 3] = d;
    w[at + 4] = e;
    w[at + 5] = f;
    w[at + 6] = g;
    w[at + 7] = h;
    return 0;
}
"""


def helpers(shown):
    if shown:
        return [("holds", HOLDS % (" (7)", "7")), ("plain", PLAIN % (" (7)", "7")), ("put", PUT)]
    return [("seq", SEQ), ("holds", HOLDS % (" (9000 + i)", "9000 + i")),
            ("plain", PLAIN % (" (9000 + i)", "9000 + i")), ("put", PUT)]


def ci(n):
    if n >= 0:
        return str(n)
    if n == MINI:
        return "0 - 9223372036854775807 - 1"
    return "0 - %d" % -n


class Arr:
    def __init__(self, name, n, fill, home):
        self.name = name
        self.fill = fill
        self.data = [fill(i) for i in range(n)]
        self.home = home        # where its block is; None when it has no room for one


class T:
    """One test function on kbd_watch: its slices (mirrored here) and its lines.

    shown: a slice of 14 words that all hold 7, the block at 3 (as the requests' tables).
    held out: a slice of 20 words, word i holding 9000 + i, the block at 5.
    """

    def __init__(self, name, shown, note=None):
        self.name = "test_" + name
        self.shown = shown
        self.decl = []
        self.lines = []
        self.n = 14 if shown else 20
        self.at = 3 if shown else 5
        self.w = self.arr("w", self.n, self.at)
        # places where a block is not inside w
        self.outs = [self.n - 7, -1]
        if note:
            self.note(note)

    def fillv(self, i):
        return 7 if self.shown else 9000 + i

    def arr(self, name, n, home=None):
        if home is None and n >= 8:
            home = 0
        a = Arr(name, n, self.fillv, home)
        if self.shown:
            self.decl.append("let %s = alloc_slice[r](%d, 7);" % (name, n))
        else:
            self.decl.append("let %s = alloc_slice[r](%d, 0);" % (name, n))
            self.decl.append("seq(%s);" % name)
        return a

    def note(self, text):
        self.lines.append("// " + text)

    def state(self, arr):
        """What the slice must hold now, as cancho."""
        d = arr.data
        if arr.home is None:
            assert all(d[i] == arr.fill(i) for i in range(len(d))), "a slice with no block was written"
            return "plain(%s)" % arr.name
        h = arr.home
        assert all(d[i] == arr.fill(i) for i in range(len(d)) if i < h or i > h + 7), "written outside the block"
        return "holds(%s, %d, %s)" % (arr.name, h, ", ".join(ci(v) for v in d[h:h + 8]))

    def call(self, fn, *args, at=None, on=None, want=None, after=None, st=True):
        arr = on or self.w
        a = at if at is not None else (arr.home if arr.home is not None else 0)
        assert fn is word or not inside(arr.data, a) or a == arr.home, "a second block in one slice"
        res = fn(arr.data, a, *args)
        assert want is None or res == want, "%s%r at %d: the request says %r, the oracle %r" % (
            fn.__name__, args, a, want, res)
        if after is not None:
            got = arr.data[arr.home:arr.home + 8]
            assert got == after, "%s%r: the request says %r after, the oracle %r" % (fn.__name__, args, after, got)
        cond = "kbd_watch.%s(%s) == %s" % (fn.__name__, ", ".join([arr.name, ci(a)] + [ci(x) for x in args]), ci(res))
        if st:
            cond += " && " + self.state(arr)
        self.lines.append("test.assert(%s);" % cond)
        return res

    def room(self):
        self.lines.append("test.assert(kbd_watch.room() == %d);" % room())

    def put(self, vals, on=None):
        arr = on or self.w
        h = arr.home
        old = arr.data[h:h + 8]
        arr.data[h:h + 8] = vals
        if self.shown:
            for i in range(8):
                if vals[i] != old[i]:
                    self.lines.append("%s[%d] = %s;" % (arr.name, h + i, ci(vals[i])))
        else:
            self.lines.append("put(%s, %d, %s);" % (arr.name, h, ", ".join(ci(v) for v in vals)))

    def set(self, i, v, on=None):
        arr = on or self.w
        arr.data[arr.home + i] = v
        self.lines.append("%s[%d] = %s;" % (arr.name, arr.home + i, ci(v)))

    def text(self):
        out = ["fn %s() -> [] int {\n" % self.name, "    region r {\n"]
        out += ["        " + d + "\n" for d in self.decl]
        out += ["        " + line + "\n" for line in self.lines]
        out.append("    }\n    return 0;\n}\n")
        return "".join(out)


class U:
    """One test function on usb_port: numbers in, a number out."""

    def __init__(self, name, shown, note=None):
        self.name = "test_" + name
        self.lines = []
        if note:
            self.note(note)

    def note(self, text):
        self.lines.append("// " + text)

    def call(self, fn, *args, want=None):
        res = fn(*args)
        assert want is None or res == want, "%s%r: the request says %r, the oracle %r" % (fn.__name__, args, want, res)
        self.lines.append("test.assert(usb_port.%s(%s) == %s);" % (fn.__name__, ", ".join(ci(x) for x in args), ci(res)))
        return res

    def text(self):
        return "fn %s() -> [] int {\n%s    return 0;\n}\n" % (self.name, "".join("    " + x + "\n" for x in self.lines))


def file_text(step, tests, head):
    module = MODULE[step]
    body = "\n".join(t.text() for t in tests)
    out = ["edition 12;\n\nimport std.test;\nimport %s;\n\n" % module]
    if head:
        out.append(head + "\n")
    if module == "kbd_watch":
        for name, text in helpers(tests[0].shown):
            if re.search(r"\b%s\(" % name, body):
                out.append(text + "\n")
    out.append(body)
    return "".join(out)


# ====================================================================================
# The cases. tableNN: every row of the request's own table, with the answer the request states.
# extraNN: more, for the held-out test only. shownNN: what the builder is given.
# ====================================================================================

B0 = [-1, 250, 0, 0, 0, 0, 0, 0]          # the block as `begin` leaves it
WILD = [MAXI, MINI, MAXI, MINI, -1, MINI, MAXI, 1]


def table01(t):
    t.room()
    t.call(begin, want=0, after=B0)
    t.call(word, 0, want=-1)
    t.call(word, 1, want=250)
    t.call(word, 7, want=0)
    t.call(word, 8, want=0)
    t.call(word, -1, want=0)
    t.note("another place, also inside: the word that is there")
    t.call(word, 0, at=t.at - 1, want=t.fillv(t.at - 1), st=False)
    t.call(word, 2, at=t.at - 2, want=-1, st=False)
    t.note("the last place inside, and the places that are not")
    v = t.arr("v", t.n, t.n - 8)
    t.call(begin, on=v, want=0, after=B0)
    for a in (t.n - 7, -1, MAXI):
        t.call(begin, at=a, want=-1)
    t.call(word, 0, at=t.n - 7, want=0)
    t.call(word, 1, at=-1, want=0)
    t.call(begin, at=t.n - 7, on=v, want=-1)


def short01(t):
    s7 = t.arr("s", 7)
    s0 = t.arr("e", 0)
    s8 = t.arr("f", 8)
    t.call(begin, on=s7, want=-1)
    t.call(begin, on=s0, want=-1)
    t.call(begin, on=s8, want=0, after=B0)
    return s7, s0, s8


def extra01(t):
    t.note("whatever the eight words held, and whatever word is asked for")
    t.put(WILD)
    for i in range(8):
        t.call(word, i)
    for i in (8, -1, MAXI, MINI, 9, 16):
        t.call(word, i)
    t.call(begin)
    t.put([11, 12, 13, 14, 15, 16, 17, 18])
    for i in (0, 3, 7):
        t.call(word, i)
    t.call(word, 7, at=t.at - 5, st=False)
    t.call(word, 0, at=t.n - 8, st=False)
    t.call(word, 7, at=t.n - 8, st=False)
    t.call(word, 0, at=0, st=False)
    for a in (t.n - 7, t.n - 6, t.n, -1, -8, MAXI, MINI, -MAXI, MAXI - 7, MAXI - 8):
        t.call(begin, at=a)
        t.call(word, 0, at=a)
        t.call(word, 1, at=a)
    t.call(begin)


def extra01short(t):
    s7, s0, s8 = short01(t)
    for arr in (s7, s0):
        for a in (0, -1, 1, MAXI, MINI):
            t.call(begin, on=arr, at=a)
            t.call(word, 0, on=arr, at=a)
    t.call(word, 1, on=s8)
    t.call(word, 7, on=s8)
    t.call(word, 8, on=s8)
    for a in (1, -1, MAXI):
        t.call(begin, on=s8, at=a)
        t.call(word, 1, on=s8, at=a)
    s1 = t.arr("g", 1)
    t.call(begin, on=s1)
    t.call(word, 0, on=s1)
    s9 = t.arr("h", 9, 1)
    t.call(begin, on=s9)
    t.call(begin, on=s9, at=2)
    t.call(word, 1, on=s9)
    t.call(word, 1, on=s9, at=0, st=False)
    t.call(word, 1, on=s9, at=2)


def shown01(t):
    t.room()
    t.call(begin, want=0)
    t.call(word, 0)
    t.call(word, 1)
    t.call(word, 7)
    t.call(word, 8)
    t.call(word, -1)
    t.call(word, 0, at=t.at - 1, st=False)
    t.note("the last place inside is 6; 7, -1 and a very large place are not")
    v = t.arr("v", t.n, t.n - 8)
    t.call(begin, on=v)
    for a in (t.n - 7, -1, MAXI):
        t.call(begin, at=a)
    t.call(word, 0, at=t.n - 7)
    t.call(word, 1, at=-1)
    short01(t)


def table02(t):
    t.call(begin)
    t.call(fresh, want=0, after=B0)
    t.put([5] * 8)
    t.call(fresh, want=0, after=[-1, 5, 0, 0, 0, 5, 5, 0])
    t.put([900, 40, 1, 12, 11, 3, 2, -3])
    t.call(fresh, want=0, after=[-1, 40, 0, 0, 0, 3, 2, 0])
    t.call(begin)
    t.call(period, 10, want=0, after=[-1, 10, 0, 0, 0, 0, 0, 0])
    t.call(period, 60000, want=0, after=[-1, 60000, 0, 0, 0, 0, 0, 0])
    t.call(begin)
    for ms in (9, 60001, 0, -250):
        t.call(period, ms, want=-2, after=B0)
    t.put([5] * 8)
    t.call(period, 1000, want=0, after=[5, 1000, 5, 5, 5, 5, 5, 5])
    t.note("a block that is not inside: -1 whatever ms is")
    for a in t.outs:
        t.call(fresh, at=a, want=-1)
        t.call(period, 100, at=a, want=-1)
        t.call(period, 5, at=a, want=-1)


def extra02(t):
    t.put(WILD)
    t.call(fresh)
    t.put([0, 9, 1, -1, MINI, -6, CAP, MINI])
    t.call(fresh)
    t.put(WILD)
    for ms in (11, 59999, 250, 10, 60000):
        t.call(period, ms)
    for ms in (MAXI, MINI, -1, 1, 9, 60001, -10, -60000, 4294967306):
        t.call(period, ms)
    t.note("the period stays over a fresh; begin puts 250 back")
    t.call(begin)
    t.call(period, 500)
    t.call(fresh)
    t.call(word, 1)
    t.call(begin)
    for a in (t.n - 7, t.n, -1, MAXI, MINI, MAXI - 7):
        t.call(fresh, at=a)
        for ms in (100, 5, MAXI, MINI):
            t.call(period, ms, at=a)


def extra02short(t):
    s7 = t.arr("s", 7)
    s0 = t.arr("e", 0)
    for arr in (s7, s0):
        t.call(fresh, on=arr)
        t.call(period, 100, on=arr)
        t.call(period, 5, on=arr)
        t.call(period, 100, on=arr, at=-1)
    s8 = t.arr("f", 8)
    t.call(period, 10, on=s8)
    t.call(fresh, on=s8)
    t.call(fresh, on=s8, at=1)
    t.call(period, 20, on=s8, at=1)
    t.call(period, 60001, on=s8)
    v = t.arr("v", t.n, t.n - 8)
    t.call(period, 60000, on=v)
    t.call(fresh, on=v)


def shown02(t):
    t.call(begin)
    t.call(fresh)
    t.put([900, 40, 1, 12, 11, 3, 2, -3])
    t.call(fresh)
    t.call(period, 10)
    t.call(period, 60000)
    for ms in (9, 60001, 0, -250):
        t.call(period, ms)
    t.note("a block that is not inside: -1 whatever ms is")
    for a in t.outs:
        t.call(fresh, at=a)
        t.call(period, 100, at=a)
        t.call(period, 5, at=a)


def table03(t):
    t.call(begin)
    t.call(tick, 5, 1000, want=1, after=[1000, 250, 0, 0, 0, 0, 0, 0])
    t.call(tick, 5, 1000, want=0)
    t.call(tick, 5, 1249, want=0)
    t.call(tick, 1, 1250, want=1, after=[1250, 250, 0, 0, 0, 0, 0, 0])
    t.note("the clock went back")
    t.call(tick, 6, 1249, want=1, after=[1249, 250, 0, 0, 0, 0, 0, 0])
    t.set(0, 1000)
    for s in (0, 7, -1):
        t.call(tick, s, 5000, want=0, after=[1000, 250, 0, 0, 0, 0, 0, 0])
    t.call(tick, 5, -1, want=0)
    t.call(tick, 5, P62 + 1, want=0, after=[1000, 250, 0, 0, 0, 0, 0, 0])
    t.set(0, -1)
    t.call(tick, 5, 0, want=1, after=[0, 250, 0, 0, 0, 0, 0, 0])
    t.call(tick, 5, P62, want=1, after=[P62, 250, 0, 0, 0, 0, 0, 0])
    t.note("no subtraction is made on a word 0 below 0 or above now")
    t.set(0, -MAXI)
    t.call(tick, 5, P62, want=1, after=[P62, 250, 0, 0, 0, 0, 0, 0])
    t.set(0, MAXI)
    t.call(tick, 5, 0, want=1, after=[0, 250, 0, 0, 0, 0, 0, 0])
    t.note("the period is word 1; 250 when word 1 is below 10 or above 60000, and word 1 is not written")
    t.set(0, 1000)
    t.set(1, 10)
    t.call(tick, 5, 1009, want=0)
    t.call(tick, 5, 1010, want=1, after=[1010, 10, 0, 0, 0, 0, 0, 0])
    t.set(0, 1000)
    t.set(1, 9)
    t.call(tick, 5, 1100, want=0)
    t.call(tick, 5, 1250, want=1, after=[1250, 9, 0, 0, 0, 0, 0, 0])
    t.set(0, 0)
    t.set(1, 60001)
    t.call(tick, 2, 250, want=1, after=[250, 60001, 0, 0, 0, 0, 0, 0])
    t.set(0, 0)
    t.set(1, 60000)
    t.call(tick, 2, 59999, want=0, after=[0, 60000, 0, 0, 0, 0, 0, 0])
    for a in t.outs:
        t.call(tick, 5, 1000, at=a, want=-1)
        t.call(tick, 0, -1, at=a, want=-1)


def extra03(t):
    junk = [MAXI, MINI, 77, -5, 3, -9]
    t.note("every state 1 to 6 counts alike; words 2 to 7 are never read or written")
    for s in range(1, 7):
        t.put([-1, 250] + junk)
        t.call(tick, s, 40 + s)
        t.call(tick, s, 289 + s)
        t.call(tick, s, 290 + s)
    t.note("no state, or no clock: 0 and nothing written, though a watch would be due")
    for s in (0, 7, -1, MAXI, MINI, 8, -6):
        t.put([-1, 250] + junk)
        t.call(tick, s, 500)
    for now in (-1, MINI, MAXI, P62 + 1, -P62):
        t.call(tick, 3, now)
    t.note("the ends of the clock")
    t.put([P62, 250] + junk)
    t.call(tick, 4, P62)
    t.call(tick, 4, P62 - 1)
    t.call(tick, 4, P62 - 1)
    t.call(tick, 4, P62)
    t.put([0, 60000] + junk)
    t.call(tick, 4, P62)
    t.put([P62 - 60000, 60000] + junk)
    t.call(tick, 4, P62 - 1)
    t.call(tick, 4, P62)
    for w0 in (MINI, -2, -1, MAXI, P62 + 1):
        t.put([w0, 250] + junk)
        t.call(tick, 2, 7)
    t.put([8, 250] + junk)
    t.call(tick, 2, 7)
    t.put([7, 250] + junk)
    t.call(tick, 2, 7)


def extra03period(t):
    t.note("word 1 at its ends: p is word 1 from 10 to 60000, else 250")
    t.call(begin)
    for w1, lo in ((60000, 59999), (59999, 59998), (10, 9), (11, 10), (250, 249), (251, 250)):
        t.put([5000, w1, 4, 4, 4, 4, 4, 4])
        t.call(tick, 5, 5000 + lo)
        t.call(tick, 5, 5000 + lo + 1)
    for w1 in (9, 0, -1, 1, 60001, MAXI, MINI, -250, 120000):
        t.put([5000, w1, 4, 4, 4, 4, 4, 4])
        t.call(tick, 5, 5009)
        t.call(tick, 5, 5249)
        t.call(tick, 5, 5250)
    t.note("a block that is not inside comes before everything")
    t.call(begin)
    for a in (t.n - 7, t.n, -1, MAXI, MINI):
        for s, now in ((5, 1000), (0, -1), (MAXI, MAXI), (MINI, MINI), (7, 5)):
            t.call(tick, s, now, at=a)
    s7 = t.arr("s", 7)
    s0 = t.arr("e", 0)
    for arr in (s7, s0):
        t.call(tick, 5, 1000, on=arr)
        t.call(tick, 0, 1000, on=arr)
        t.call(tick, 5, -1, on=arr)
    s8 = t.arr("f", 8)
    t.put([-3, 12, 0, 0, 0, 0, 0, 0], on=s8)
    t.call(tick, 6, 100, on=s8)
    t.call(tick, 6, 111, on=s8)
    t.call(tick, 6, 112, on=s8)
    t.call(tick, 6, 112, on=s8, at=1)


def shown03(t):
    t.call(begin)
    t.call(tick, 5, 1000)
    t.call(tick, 5, 1249)
    t.call(tick, 1, 1250)
    t.note("the clock went back")
    t.call(tick, 6, 1249)
    for s in (0, 7):
        t.call(tick, s, 5000)
    t.call(tick, 5, -1)
    t.call(tick, 5, P62 + 1)
    t.call(tick, 5, P62)
    t.note("no subtraction on a word 0 below 0 or above now")
    t.set(0, -MAXI)
    t.call(tick, 5, P62)
    t.set(0, MAXI)
    t.call(tick, 5, 0)
    t.note("word 1 is the period; read as 250 when below 10 or above 60000, never written")
    t.set(0, 1000)
    t.set(1, 10)
    t.call(tick, 5, 1009)
    t.call(tick, 5, 1010)
    t.set(1, 9)
    t.call(tick, 5, 1259)
    t.call(tick, 5, 1260)
    t.set(1, 60000)
    t.call(tick, 2, 61259)
    for a in t.outs:
        t.call(tick, 0, -1, at=a)


def table04(t):
    t.call(begin)
    t.call(saw, 7, want=0, after=[-1, 250, 1, 7, 7, 0, 0, 0])
    t.call(saw, 7, want=0, after=[-1, 250, 1, 7, 7, 0, 0, 0])
    t.call(saw, 8, want=1, after=[-1, 250, 1, 8, 7, 0, 0, 0])
    t.call(saw, 8, want=0, after=[-1, 250, 1, 8, 7, 0, 0, 0])
    t.note("it may go down; a refusal is kept in word 7 and changes nothing else")
    t.call(saw, 0, want=1, after=[-1, 250, 1, 0, 7, 0, 0, 0])
    t.call(saw, -1, want=0, after=[-1, 250, 1, 0, 7, 0, 0, -1])
    t.call(saw, MAXI, want=1, after=[-1, 250, 1, MAXI, 7, 0, 0, -1])
    t.note("a refusal before any base: the next number of 0 or more is the base")
    t.call(begin)
    t.call(saw, -1, want=0, after=[-1, 250, 0, 0, 0, 0, 0, -1])
    t.call(saw, 0, want=0, after=[-1, 250, 1, 0, 0, 0, 0, -1])
    t.call(begin)
    t.put([-1, 250, 2, 5, 4, 0, 0, 0])
    t.call(saw, 5, want=0, after=[-1, 250, 1, 5, 5, 0, 0, 0])
    t.put([-1, 250, 1, 5, 4, 0, 0, -3])
    t.call(saw, 5, want=0, after=[-1, 250, 1, 5, 4, 0, 0, -3])
    t.call(saw, 6, want=1, after=[-1, 250, 1, 6, 4, 0, 0, -3])
    t.put([-1, 250, 1, 5, 4, 0, 0, -3])
    t.call(saw, -MAXI, want=0, after=[-1, 250, 1, 5, 4, 0, 0, -MAXI])
    for a in t.outs:
        t.call(saw, 3, at=a, want=-1)
        t.call(saw, -1, at=a, want=-1)


def extra04(t):
    t.note("word 2 is not 1: the base is taken, whatever words 2, 3, 4 held; words 0, 1, 5, 6, 7 stay")
    for w2 in (0, -1, 2, MAXI, MINI, 3):
        t.put([77, 9, w2, 40, 41, 6, 5, -2])
        t.call(saw, 12)
    t.put([77, 9, 0, 40, 41, 6, 5, -2])
    t.call(saw, 40)
    t.put([77, 9, 0, 40, 41, 6, 5, -2])
    t.call(saw, MAXI)
    t.call(saw, MAXI)
    t.call(saw, 0)
    t.call(saw, 0)
    t.note("the number is only compared with word 3, never with word 4")
    t.put([MINI, MAXI, 1, 30, 20, MAXI, MINI, 44])
    t.call(saw, 20)
    t.call(saw, 20)
    t.call(saw, 30)
    t.call(saw, 29)
    t.put([0, 0, 1, MAXI, 0, 0, 0, 0])
    t.call(saw, MAXI)
    t.call(saw, MAXI - 1)
    t.call(saw, MAXI)
    t.note("a refusal: word 7 only, with a base or without, and the base stays")
    for n in (-1, MINI, -2, -MAXI):
        t.put([5, 5, 1, 5, 6, 5, 5, 5])
        t.call(saw, n)
        t.call(saw, 5)
        t.call(saw, 6)
    for n in (-7, MINI):
        t.put([5, 5, 0, 5, 6, 5, 5, 5])
        t.call(saw, n)
        t.call(saw, 9)
        t.call(saw, 9)
        t.call(saw, 5)
    t.put([5, 5, 7, 5, 6, 5, 5, 5])
    t.call(saw, -4)
    t.call(begin)
    for a in (t.n - 7, t.n, -1, MAXI, MINI):
        for n in (3, -1, 0, MAXI, MINI):
            t.call(saw, n, at=a)
    s7 = t.arr("s", 7)
    s0 = t.arr("e", 0)
    for arr in (s7, s0):
        t.call(saw, 3, on=arr)
        t.call(saw, -1, on=arr)
    s8 = t.arr("f", 8)
    t.put(B0, on=s8)
    t.call(saw, 100, on=s8)
    t.call(saw, 101, on=s8)
    t.call(saw, 101, on=s8, at=1)


def shown04(t):
    t.call(begin)
    t.call(saw, 7)
    t.call(saw, 7)
    t.call(saw, 8)
    t.call(saw, 8)
    t.note("it may go down; a refusal goes to word 7 and changes nothing else")
    t.call(saw, 0)
    t.call(saw, -1)
    t.call(saw, MAXI)
    t.note("a refusal before any base: the next number of 0 or more is the base")
    t.call(begin)
    t.call(saw, -1)
    t.call(saw, 0)
    t.note("word 2 is not 1: the base is taken")
    t.put([-1, 250, 2, 5, 4, 0, 0, -1])
    t.call(saw, 5)
    t.put([-1, 250, 1, 5, 4, 0, 0, -3])
    t.call(saw, 5)
    t.call(saw, 6)
    t.call(saw, -MAXI)
    for a in t.outs:
        t.call(saw, 3, at=a)
        t.call(saw, -1, at=a)


def table05(t):
    t.call(begin)
    t.call(renewed, 0, want=1, after=[-1, 250, 0, 0, 0, 0, 1, 0])
    t.set(7, -3)
    t.call(renewed, 2, want=1, after=[-1, 250, 0, 0, 0, 0, 2, 0])
    t.call(renewed, -3, want=0, after=[-1, 250, 0, 0, 0, 0, 2, -3])
    t.note("one more, capped at 1000000000")
    t.set(6, 999999999)
    t.call(renewed, 1, want=1, after=[-1, 250, 0, 0, 0, 0, CAP, 0])
    t.call(renewed, 1, want=1, after=[-1, 250, 0, 0, 0, 0, CAP, 0])
    t.set(6, 2000000000)
    t.call(renewed, 1, want=1, after=[-1, 250, 0, 0, 0, 0, 2000000000, 0])
    t.set(6, -5)
    t.set(7, 9)
    t.call(renewed, 0, want=1, after=[-1, 250, 0, 0, 0, 0, -4, 0])


def table05v(t):
    t.call(begin)
    t.put([-1, 250, 1, 8, 7, 0, 0, 0])
    t.call(verdict, 5, want=0, after=[-1, 250, 1, 8, 7, 0, 0, 0])
    t.call(verdict, 1, want=1, after=[-1, 250, 1, 8, 8, 1, 0, 0])
    t.call(verdict, 1, want=0)
    t.call(verdict, 6, want=0, after=[-1, 250, 1, 8, 8, 1, 0, 0])
    t.put([-1, 250, 1, 3, 9, 4, 0, 0])
    t.call(verdict, 6, want=2, after=[-1, 250, 1, 3, 3, 5, 0, 0])
    t.note("no base: no look")
    t.put([-1, 250, 0, 8, 7, 0, 0, 0])
    t.call(verdict, 1, want=0, after=[-1, 250, 0, 8, 7, 0, 0, 0])
    t.set(2, 2)
    t.call(verdict, 1, want=0, after=[-1, 250, 2, 8, 7, 0, 0, 0])
    t.note("another state: nothing written, the look stays owed")
    t.put([-1, 250, 1, 8, 7, 0, 0, 0])
    for s in (0, 7, -1):
        t.call(verdict, s, want=0, after=[-1, 250, 1, 8, 7, 0, 0, 0])
    t.put([-1, 250, 1, 8, 7, CAP, 0, 0])
    t.call(verdict, 1, want=1, after=[-1, 250, 1, 8, 8, CAP, 0, 0])
    for a in t.outs:
        t.call(renewed, 1, at=a, want=-1)
        t.call(renewed, -1, at=a, want=-1)
        t.call(verdict, 1, at=a, want=-1)


def extra05(t):
    t.note("renewed writes words 6 and 7 only, whatever the others hold")
    for w6 in (0, -1, 999999998, 999999999, CAP, CAP + 1, MAXI, MINI, -CAP):
        t.put([MAXI, MINI, 3, -4, 5, MINI, w6, 31])
        t.call(renewed, 0)
        t.call(renewed, MAXI)
    for r in (-1, MINI, -2, -MAXI):
        t.put([MAXI, MINI, 3, -4, 5, MINI, 999999999, 31])
        t.call(renewed, r)
        t.call(renewed, 5)
        t.call(renewed, r)
    t.call(begin)
    for a in (t.n - 7, t.n, -1, MAXI, MINI):
        for r in (1, -1, 0, MAXI, MINI):
            t.call(renewed, r, at=a)
    s7 = t.arr("s", 7)
    s0 = t.arr("e", 0)
    for arr in (s7, s0):
        t.call(renewed, 1, on=arr)
        t.call(renewed, -1, on=arr)
        t.call(verdict, 1, on=arr)
        t.call(verdict, 6, on=arr)
    s8 = t.arr("f", 8)
    t.put([0, 0, 1, 2, 3, 4, 5, 6], on=s8)
    t.call(renewed, 9, on=s8)
    t.call(verdict, 6, on=s8)
    t.call(verdict, 6, on=s8, at=1)
    t.call(renewed, 9, on=s8, at=1)


def extra05v(t):
    t.note("verdict writes words 4 and 5 only; the count is one more, capped")
    for w5 in (0, -1, 999999998, 999999999, CAP, CAP + 1, MAXI, MINI):
        t.put([MAXI, MINI, 1, 21, 20, w5, MINI, -31])
        t.call(verdict, 1)
        t.call(verdict, 1)
        t.put([MAXI, MINI, 1, 21, 20, w5, MINI, -31])
        t.call(verdict, 6)
        t.call(verdict, 6)
    t.note("only states 1 and 6 look; the look stays owed over any other")
    t.put([4, 4, 1, MINI, MAXI, 4, 4, 4])
    for s in (0, 2, 3, 4, 5, 7, -1, -6, MAXI, MINI, 16):
        t.call(verdict, s)
    t.call(verdict, 6)
    t.call(verdict, 1)
    t.note("no base, or nothing owed: 0 for every state")
    for w2 in (0, 2, -1, MAXI, MINI):
        t.put([4, 4, w2, 9, 8, 4, 4, 4])
        for s in (1, 6, 5):
            t.call(verdict, s)
    for w3 in (0, MAXI, MINI, -1):
        t.put([4, 4, 1, w3, w3, 4, 4, 4])
        for s in (1, 6, 0):
            t.call(verdict, s)
    t.call(begin)
    for a in (t.n - 7, t.n, -1, MAXI, MINI):
        for s in (1, 6, 0, MAXI, MINI):
            t.call(verdict, s, at=a)


def extra05flow(t):
    t.note("with saw (step 04), as the kernel calls them")
    t.call(begin)
    t.call(saw, 4)
    t.call(verdict, 1)
    t.call(saw, 5)
    t.call(renewed, 1)
    t.call(verdict, 5)
    t.call(verdict, 1)
    t.call(verdict, 6)
    t.call(saw, 6)
    t.call(renewed, -9)
    t.call(verdict, 3)
    t.call(saw, 4)
    t.call(renewed, 0)
    t.call(verdict, 6)
    t.call(saw, 4)
    t.call(verdict, 1)
    t.note("the number moved and came back to where the last look was made: nothing is owed")
    t.call(saw, 9)
    t.call(saw, 4)
    t.call(verdict, 1)
    t.call(fresh)
    t.call(verdict, 1)
    t.call(saw, 4)
    t.call(verdict, 6)


def shown05(t):
    t.call(begin)
    t.call(renewed, 0)
    t.set(7, -3)
    t.call(renewed, 2)
    t.call(renewed, -3)
    t.note("one more, capped at 1000000000")
    t.set(6, 999999999)
    t.call(renewed, 1)
    t.call(renewed, 1)
    t.set(6, -5)
    t.call(renewed, 0)


def shown05v(t):
    t.call(begin)
    t.put([-1, 250, 1, 8, 7, 0, 0, 0])
    t.call(verdict, 5)
    t.call(verdict, 1)
    t.call(verdict, 6)
    t.put([-1, 250, 1, 3, 9, 4, 0, 0])
    t.call(verdict, 6)
    t.note("no base (word 2 is not 1): no look")
    t.put([-1, 250, 2, 8, 7, 4, 0, 0])
    t.call(verdict, 1)
    t.put([-1, 250, 1, 8, 7, CAP, 0, 0])
    t.call(verdict, 0)
    t.call(verdict, 7)
    t.call(verdict, 1)
    for a in t.outs:
        t.call(renewed, 1, at=a)
        t.call(verdict, 1, at=a)


TABLE06 = [
    (root_says, (0,), 0), (root_says, (1,), 1), (root_says, (2,), 2), (root_says, (3,), 3),
    (root_says, (131072,), 4), (root_says, (131075,), 7), (root_says, (737,), 1), (root_says, (65536,), 0),
    (root_says, (262144,), 0), (root_says, (4294967295,), 7), (root_says, (4294967296,), -1),
    (root_says, (-1,), -1), (root_says, (-131072,), -1),
    (root_ack, (0,), 512), (root_ack, (2,), 512), (root_ack, (3,), 512), (root_ack, (737,), 512),
    (root_ack, (131072,), 131584), (root_ack, (16646144,), 16646656), (root_ack, (8388608,), 8389120),
    (root_ack, (16777216,), 512), (root_ack, (65536,), 512), (root_ack, (4294967295,), 16646656),
    (root_ack, (4294967296,), -1), (root_ack, (-1,), -1),
    (hub_says, (0, 0), 0), (hub_says, (1, 0), 1), (hub_says, (3, 0), 3), (hub_says, (1, 1), 5),
    (hub_says, (0, 1), 4), (hub_says, (2, 1), 6), (hub_says, (259, 0), 3), (hub_says, (0, 2), 0),
    (hub_says, (4, 16), 0), (hub_says, (65535, 65535), 7), (hub_says, (65536, 0), -1),
    (hub_says, (0, 65536), -1), (hub_says, (-1, 1), -1), (hub_says, (1, -1), -1),
]
SHOWN06 = [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 15, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31,
           32, 33, 34, 35, 36, 37, 38]

TABLE07 = (
    [(fate, (0, s), 0) for s in (0, 4, 6)] + [(fate, (0, s), 2) for s in (1, 3, 5, 7)]
    + [(fate, (1, s), 1) for s in (0, 2, 4, 6)] + [(fate, (1, s), 0) for s in (1, 3)]
    + [(fate, (1, s), 3) for s in (5, 7)]
    + [(fate, a, -1) for a in ((2, 1), (-1, 1), (0, 8), (1, -1), (2, 8))]
    + [(behind, (1, 0, 0, 1, 1, 4), 1), (behind, (1, 0, 0, 1, 2, 36), 1), (behind, (1, 0, 0, 2, 1, 4), 0),
       (behind, (1, 0, 0, 1, 0, 0), 0), (behind, (1, 0, 1, 1, 1, 1), 0), (behind, (1, 1, 4, 1, 2, 36), 1),
       (behind, (1, 1, 4, 1, 2, 66), 0), (behind, (1, 1, 4, 1, 1, 4), 0), (behind, (1, 2, 36, 1, 1, 4), 0),
       (behind, (1, 1, 20, 1, 2, 20), 0), (behind, (1, 2, 36, 1, 3, 804), 1),
       (behind, (255, 4, 17185, 255, 5, 344865), 1), (behind, (255, 4, 17185, 255, 5, 344866), 0),
       (behind, (1, 5, 0, 1, 5, 0), 0), (behind, (0, 0, 0, 1, 1, 4), -1), (behind, (1, 0, 0, 256, 1, 4), -1),
       (behind, (1, -1, 0, 1, 1, 4), -1), (behind, (1, 0, 0, 1, 6, 4), -1), (behind, (1, 0, -1, 1, 1, 4), -1),
       (behind, (1, 0, 0, 1, 1, 1048576), -1), (behind, (1, 6, 0, 2, 0, 0), -1)]
)
SHOWN07 = [0, 2, 3, 5, 6, 7, 9, 11, 12, 13, 14, 15, 16, 17, 18, 19] + list(range(20, 41))


def rows(u, table, fn, pick=None):
    for k, (f, args, want) in enumerate(table):
        if f is fn and (pick is None or k in pick):
            u.call(f, *args, want=want)


class Lcg:
    """Numbers that are the same at every run."""

    def __init__(self, seed):
        self.x = seed

    def next(self, n):
        self.x = (self.x * 6364136223846793005 + 1442695040888963407) % 2 ** 64
        return (self.x >> 20) % n


def extra06(step):
    out = []
    u = U("root_says_bits", False, "one bit at a time: only bits 0, 1 and 17 are read")
    for k in range(32):
        u.call(root_says, 2 ** k)
    u.note("every other bit set, and the three in every mix")
    u.call(root_says, 4294967295 - 131072 - 2 - 1)
    for c in range(8):
        v = 0xfffdfffc + (c % 2) + 2 * (c // 2 % 2) + 131072 * (c // 4)
        u.call(root_says, v)
        u.call(root_says, (c % 2) + 2 * (c // 2 % 2) + 131072 * (c // 4))
    u.note("the range")
    for v in (4294967294, 4294967295, 4294967296, 4294967297, 4294967299, 4295098371, -1, -2, -3, -131075,
              -4294967296, MAXI, MINI, -MAXI, P62, 8589934591):
        u.call(root_says, v)
    out.append(u)
    u = U("root_ack_bits", False, "one bit at a time: bits 17 to 23 stay, bit 9 is always set, the rest is 0")
    for k in range(32):
        u.call(root_ack, 2 ** k)
    u.call(root_ack, 512)
    u.call(root_ack, 514)
    u.call(root_ack, 4294967295 - 16646144)
    u.call(root_ack, 16646144 + 512 + 2)
    u.call(root_ack, 131071)
    u.call(root_ack, 16777215)
    r = Lcg(606)
    for _ in range(24):
        u.call(root_ack, r.next(2 ** 32))
    u.note("the range")
    for v in (4294967294, 4294967295, 4294967296, 4294967297, 4311613440, -1, -2, -512, -16646144, -4294967296,
              MAXI, MINI, -MAXI, P62):
        u.call(root_ack, v)
    out.append(u)
    u = U("hub_says_bits", False, "one bit at a time: bits 0 and 1 of the first word, bit 0 of the second")
    for k in range(16):
        u.call(hub_says, 2 ** k, 0)
        u.call(hub_says, 0, 2 ** k)
    for c in range(8):
        u.call(hub_says, 65532 + c % 4, 65534 + c // 4)
        u.call(hub_says, c % 4, c // 4)
    r = Lcg(607)
    for _ in range(16):
        u.call(hub_says, r.next(65536), r.next(65536))
    u.note("the range: either word outside it is enough")
    for s, c in ((65535, 0), (0, 65535), (65536, 0), (0, 65536), (65536, 65536), (65537, 1), (3, 65537), (-1, 0),
                 (0, -1), (-1, -1), (-3, 1), (3, -1), (65539, -1), (-1, 65537), (MAXI, 1), (1, MAXI), (MINI, 1),
                 (1, MINI), (MINI, MINI), (MAXI, MAXI), (MAXI, MINI), (4294967297, 1), (3, 4294967297),
                 (-65533, 1), (3, -65535)):
        u.call(hub_says, s, c)
    out.append(u)
    return out


def extra07(step):
    out = []
    u = U("fate_all", False, "every pair around the two ranges")
    for h in (0, 1, -1, 2, 3, MAXI, MINI, -2, 256, 257):
        for s in (0, 1, 2, 3, 4, 5, 6, 7, -1, 8, 9, 13, -3, -5, MAXI, MINI, 15, 255):
            u.call(fate, h, s)
    out.append(u)
    u = U("behind_ranges", False, "each of the six at the ends of its range, the others good")
    good = [9, 1, 3, 9, 2, 0x73]
    assert behind(*good) == 1
    ends = [(0, 1, 2, 254, 255, 256, -1, MAXI, MINI), (-1, 0, 1, 4, 5, 6, MAXI, MINI),
            (-1, 0, 15, 16, 1048575, 1048576, MAXI, MINI)]
    for i in range(6):
        for v in ends[i % 3]:
            a = list(good)
            a[i] = v
            u.call(behind, *a)
    u.note("a refusal comes before everything, whatever the other five are")
    for a in ((0, 0, 0, 0, 0, 0), (256, 6, 1048576, 256, 6, 1048576), (1, 6, 0, 2, 0, 0), (1, 0, 0, 2, 6, 0),
              (1, 0, 0, 2, 0, -1), (1, 0, 1048576, 2, 0, 0), (MINI, MINI, MINI, MINI, MINI, MINI),
              (MAXI, MAXI, MAXI, MAXI, MAXI, MAXI), (1, 5, 0, 1, 6, 0), (1, 0, 0, 1, -1, 0), (-255, 0, 0, 1, 1, 4),
              (1, 0, 0, -1, 1, 4), (1, 0, 0, 1, 1, -4), (1, 2, -36, 1, 3, 804), (1, 0, 0, 0, 0, 0)):
        u.call(behind, *a)
    out.append(u)
    u = U("behind_depths", False, "every depth of the hub against every depth of the device, on one chain")
    chain = 0x5a3c1
    for da in range(6):
        ra = chain % 16 ** da
        for db in range(6):
            u.call(behind, 200, da, ra, 200, db, chain % 16 ** db)
            u.call(behind, 200, da, ra, 201, db, chain % 16 ** db)
    u.note("the device's route as it is, 20 bits whatever its depth: only the lowest 4 * depth_a are read")
    for da in range(6):
        ra = chain % 16 ** da
        for db in range(6):
            u.call(behind, 1, da, ra, 1, db, chain)
    out.append(u)
    u = U("behind_routes", False, "one bit wrong in either route, and a route too long for its depth")
    for da in range(1, 5):
        ra = chain % 16 ** da
        for k in range(0, 20, 3):
            u.call(behind, 7, da, ra ^ (1 << k), 7, 5, chain)
            u.call(behind, 7, da, ra, 7, 5, chain ^ (1 << k))
    for da in range(5):
        u.call(behind, 7, da, chain, 7, 5, chain)
        u.call(behind, 7, da, 0, 7, 5, chain)
        u.call(behind, 7, da, 0, 7, 5, 0)
        u.call(behind, 7, da, 0, 7, 5, 16 ** da)
        u.call(behind, 7, da, 1048575 % 16 ** da, 7, da + 1, 1048575)
    u.note("depth 5 has nothing behind it; a device is not behind itself; the two are not the same asked the other way")
    u.call(behind, 7, 5, chain, 7, 5, chain)
    u.call(behind, 7, 5, 0, 7, 5, 0)
    u.call(behind, 7, 5, 0, 7, 0, 0)
    u.call(behind, 7, 0, 0, 7, 0, 0)
    u.call(behind, 7, 3, 0x3c1, 7, 3, 0x3c1)
    u.call(behind, 7, 4, 0xa3c1, 7, 3, 0x3c1)
    u.call(behind, 7, 3, 0x3c1, 7, 4, 0xa3c1)
    u.call(behind, 255, 0, 0, 255, 5, 1048575)
    u.call(behind, 1, 0, 0, 255, 5, 1048575)
    u.call(behind, 255, 0, 0, 1, 5, 1048575)
    out.append(u)
    return out


def scen(cls, shown, *parts):
    out = []
    for name, note, fn in parts:
        t = cls(name, shown, note)
        fn(t)
        out.append(t)
    return out


def usb(shown, name, table, fn, pick=None):
    u = U(name, shown)
    rows(u, table, fn, pick)
    return u


def shown_tests(step):
    s = True
    if step == "01":
        return scen(T, s, ("begin_word", None, shown01))
    if step == "02":
        return scen(T, s, ("fresh_period", None, shown02))
    if step == "03":
        return scen(T, s, ("tick", None, shown03))
    if step == "04":
        return scen(T, s, ("saw", None, shown04))
    if step == "05":
        return scen(T, s, ("renewed", None, shown05), ("verdict", None, shown05v))
    if step == "06":
        return [usb(s, "root_says", TABLE06, root_says, SHOWN06), usb(s, "root_ack", TABLE06, root_ack, SHOWN06),
                usb(s, "hub_says", TABLE06, hub_says, SHOWN06)]
    return [usb(s, "fate", TABLE07, fate, SHOWN07), usb(s, "behind", TABLE07, behind, SHOWN07)]


def proof_tests(step):
    s = False
    said = "the request's own table, on another slice"
    if step == "01":
        return scen(T, s, ("table", said, table01), ("short", "slices too short, and one just long enough", extra01short),
                    ("words", None, extra01))
    if step == "02":
        return scen(T, s, ("table", said, table02), ("more", None, extra02), ("short", "slices too short", extra02short))
    if step == "03":
        return scen(T, s, ("table", said, table03), ("states_clock", None, extra03), ("period", None, extra03period))
    if step == "04":
        return scen(T, s, ("table", said, table04), ("more", None, extra04))
    if step == "05":
        return scen(T, s, ("table_renewed", said, table05), ("table_verdict", said, table05v),
                    ("renewed", None, extra05), ("verdict", None, extra05v), ("flow", None, extra05flow))
    if step == "06":
        return [usb(s, "table_root_says", TABLE06, root_says), usb(s, "table_root_ack", TABLE06, root_ack),
                usb(s, "table_hub_says", TABLE06, hub_says)] + extra06(step)
    return [usb(s, "table_fate", TABLE07, fate), usb(s, "table_behind", TABLE07, behind)] + extra07(step)


# ====================================================================================
# The files, and the checks
# ====================================================================================

PART = """## The test

Add the file `tests/%s`, new, exactly this. The examples are right: they were made by another
implementation of the rules above, which passes them. No other test file is changed.

```
%s```
"""


def run(args, cwd):
    p = subprocess.run(args, cwd=cwd, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.returncode, p.stdout


def fmt(path):
    code, out = run([CANCHO, "fmt", path], os.path.dirname(path))
    assert code == 0, out
    code, out = run([CANCHO, "fmt", "--check", path], os.path.dirname(path))
    return code == 0


def longest_run(text):
    best = n = 0
    last = None
    for ch in text:
        n = n + 1 if ch == last else 1
        last = ch
        best = max(best, n)
    return best


def split_steps(text):
    """A module's text cut at its `// step NN` lines: the head, then (step, text) for each function."""
    parts = re.split(r"(?m)^// step (\d\d)\n", text)
    return parts[0], [(parts[i], parts[i + 1]) for i in range(1, len(parts), 2)]


def mixed(module, upto):
    """The module with the judge's functions for the steps up to `upto` and the stub's for the later ones."""
    head, ref = split_steps(open(os.path.join(HERE, "ref", "src", module + ".cho")).read())
    _, stub = split_steps(open(os.path.join(RUN, "stub", "src", module + ".cho")).read())
    assert len(ref) == len(stub)
    out = [head]
    for (s, mine), (s2, theirs) in zip(ref, stub):
        assert s == s2
        out.append("// step %s\n" % s + (mine if s <= upto else theirs))
    return "".join(out)


def verdict_of(out):
    if "test result: ok" in out:
        return "pass"
    if "test result: FAILED" in out:
        return "fail"
    return "no compile"


def main():
    steps = sorted(MODULE)
    shutil.rmtree(WORK, ignore_errors=True)
    for d in ("stub", "ref"):
        os.makedirs(os.path.join(WORK, d, "src"))
        os.makedirs(os.path.join(WORK, d, "tests"))
    os.makedirs(os.path.join(RUN, "set", "issues"), exist_ok=True)
    os.makedirs(os.path.join(RUN, "set", "proofs"), exist_ok=True)
    for m in ("kbd_watch", "usb_port"):
        shutil.copy(os.path.join(RUN, "stub", "src", m + ".cho"), os.path.join(WORK, "stub", "src"))
        shutil.copy(os.path.join(HERE, "ref", "src", m + ".cho"), os.path.join(WORK, "ref", "src"))
        for s in steps:
            if MODULE[s] == m:
                for upto, tag in ((s, "to"), ("%02d" % (int(s) - 1), "before")):
                    d = os.path.join(WORK, "%s%s" % (tag, s), "src")
                    os.makedirs(d)
                    open(os.path.join(d, m + ".cho"), "w").write(mixed(m, upto))

    bad = []
    held = {}

    def hold(check, step, ok, why=""):
        held.setdefault(check, []).append(step if ok else None)
        if not ok:
            bad.append("%s, step %s: %s" % (check, step, why))

    for s in steps:
        m = MODULE[s]
        allowed = set(sum((ADDS[x] for x in steps if x <= s and MODULE[x] == m), []))
        made = {}
        for kind, tests, name, head in (
                ("shown", shown_tests(s), "%s_step%s_test.cho" % (m, s), ""),
                ("proof", proof_tests(s), "%s_proof%s_test.cho" % (m, s),
                 "// Held-out test of step %s of %s. Written by judge/oracle.py from the requests alone:\n"
                 "// every number here is that script's answer.\n" % (s, m))):
            text = file_text(s, tests, head)
            path = os.path.join(WORK, "stub", "tests", name)
            open(path, "w").write(text)
            hold("fmt --check", s + " " + kind, fmt(path), "does not stay formatted")
            text = open(path).read()
            made[kind] = (name, text)
            shutil.copy(path, os.path.join(WORK, "ref", "tests", name))
            called = set(re.findall(r"\b%s\.(\w+)\(" % m, text))
            hold("calls only its own step's functions and earlier ones", s + " " + kind, called <= allowed,
                 "calls %s" % sorted(called - allowed))
            asserts = text.count("test.assert(")
            src = "src/%s.cho" % m
            res = {}
            for d in ("stub", "ref", "to" + s, "before" + s):
                wd = os.path.join(WORK, d) if d in ("stub", "ref") else os.path.join(WORK, "stub")
                srcp = src if d in ("stub", "ref") else os.path.join(WORK, d, "src", m + ".cho")
                code, out = run([CANCHO, "test", "--std", "tests/" + name, srcp], wd)
                res[d] = verdict_of(out)
                if res[d] == "no compile":
                    sys.stdout.write(out)
            print("%s %-5s %-28s %6d bytes %4d asserts  stub: %-10s before: %-10s to: %-5s ref: %s" % (
                s, kind, name, len(text.encode()), asserts, res["stub"], res["before" + s], res["to" + s], res["ref"]))
            hold("%s compiles against the stub" % kind, s, res["stub"] != "no compile", res["stub"])
            hold("%s passes on the judge's reference" % kind, s, res["ref"] == "pass" and res["to" + s] == "pass",
                 "%s / %s" % (res["ref"], res["to" + s]))
            if kind == "proof":
                hold("proof fails on the stub", s, res["stub"] == "fail", res["stub"])
                hold("proof fails with only the earlier steps built", s, res["before" + s] == "fail", res["before" + s])
            hold("no long literal, no long run", s + " " + kind,
                 all(len(x) <= 80 for x in re.findall(r'"[^"\n]*"', text)) and longest_run(text) <= 20)
        name, text = made["shown"]
        spec = open(os.path.join(RUN, "spec", s + ".md")).read()
        if not spec.endswith("\n"):
            spec += "\n"
        part = PART % (name, text)
        issue = spec + "\n" + part
        hold("the part is at most 4,000 bytes", s, len(part.encode()) <= 4000, "%d" % len(part.encode()))
        hold("the issue is under 12,000 bytes", s, len(issue.encode()) < 12000, "%d" % len(issue.encode()))
        hold("no long literal, no long run", s + " part", longest_run(part) <= 20)
        open(os.path.join(RUN, "set", "issues", s + ".md"), "w").write(issue)
        assert issue.startswith(open(os.path.join(RUN, "spec", s + ".md")).read())
        open(os.path.join(RUN, "set", "proofs", made["proof"][0]), "w").write(made["proof"][1])
        print("%s issue %d bytes, the part %d" % (s, len(issue.encode()), len(part.encode())))

    code, out = run([FORGE, "feature", "check", os.path.join(RUN, "set")], RUN)
    sys.stdout.write(out)
    last = out.strip().splitlines()[-1] if out.strip() else ""
    hold("forge feature check", "all", last == "valid: %d steps" % len(steps), last)

    print()
    for check, got in held.items():
        print("%-58s %d of %d" % (check, len([g for g in got if g]), len(got)))
    if bad:
        print("\nchecks: NOT all held")
        for b in bad:
            print("  " + b)
        return 1
    print("\nchecks: all held")
    return 0


if __name__ == "__main__":
    sys.exit(main())
