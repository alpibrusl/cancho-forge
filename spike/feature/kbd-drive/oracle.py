#!/usr/bin/env python3
"""The judge's oracle for the keyboard driver's pure module `kbd_drive` (K1 to K14).

A second implementation in Python, written from docs/keyboard.md section 9.2 (the design, with its two
"Settled after ..." paragraphs), and the generator of the seven held-out tests:

    python3 oracle.py           rewrites ../set/proofs/kbd_drive_proofNN_test.cho (formatted with the
                                pinned compiler), checks the rule on which functions a step's test may
                                call, and runs each against the judge's cancho reference (ref/src)

Standard library only; deterministic. A test oracle only.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
SCRATCH = os.path.dirname(RUN)
CANCHO = os.path.join(os.path.dirname(SCRATCH), "cancho-d44389e2", "bin", "cancho")
PROOFS = os.path.join(RUN, "set", "proofs")
ENV = dict(os.environ, TMPDIR=os.path.join(SCRATCH, "tmp"))
MAXI = 9223372036854775807
MINI = -MAXI - 1
P62 = 4611686018427387904
CAP = 1000000000


def cho(name):
    def deco(f):
        f.cho = "kbd_drive." + name
        return f
    return deco


# ====================================================================================
# The oracle: K1 to K14 as the design says them. A slice is a Python list.
# ====================================================================================


def inside(d, at):
    return at >= 0 and at <= len(d) - 16


def flags(d, at):
    w = d[at + 7]
    return w if 0 <= w <= 15 else 0


def has(d, at, f):
    return flags(d, at) // f % 2 == 1


def flag(d, at, f, on):
    w = flags(d, at)
    if w // f % 2 == 1:
        w -= f
    d[at + 7] = w + (f if on else 0)


def lose(d, at, got):
    for i in range(1, 9):
        d[at + i] = 0
    d[at + 10] = got
    d[at] = 1


def fault(d, at, got):
    if d[at + 8] < 3:
        d[at + 8] += 1
    if d[at + 8] >= 3:
        d[at] = 6
        d[at + 10] = got
        return True
    return False


@cho("room")
def room():
    return 118


@cho("most")
def most():
    return 4


@cho("begin")
def begin(d, at):
    if not inside(d, at):
        return -1
    d[at:at + 16] = [0] * 12 + [1, 0, 500, 50]
    return 0


@cho("word")
def word(d, at, i):
    if not inside(d, at) or i < 0 or i > 15:
        return 0
    return d[at + i]


@cho("switch")
def switch(d, at, on):
    if not inside(d, at):
        return -1
    if on == 1:
        if d[at] in (0, 6):
            d[at:at + 12] = [1] + [0] * 11
        return d[at]
    if on == 0:
        d[at:at + 12] = [0] * 12
        return 0
    return -2


@cho("lost")
def lost(d, at):
    if not inside(d, at):
        return -1
    if d[at] == 0:
        return 0
    lose(d, at, 0)
    return 1


@cho("set")
def set_(d, at, which, value):
    if not inside(d, at):
        return -1
    ranges = {12: (1, 2), 13: (0, 1), 14: (1, 60000), 15: (1, 60000)}
    if which in ranges and ranges[which][0] <= value <= ranges[which][1]:
        d[at + which] = value
        return 0
    return -2


@cho("found")
def found(d, at, slot, n, kb, m):
    if not inside(d, at):
        return -1
    if d[at] != 1:
        return -2
    if slot < 1 or slot > 63:
        return -3
    if n == -1:
        d[at + 10] = -1
        return 2
    if n < 0 or kb < 0:
        return 0
    if len(m) < 5:
        return -4
    for v, (lo, hi) in zip(m, ((0, 255), (0, 255), (129, 143), (1, 1024), (0, 255))):
        if v < lo or v > hi:
            return 0
    d[at + 1] = slot
    d[at + 2:at + 7] = m[0:5]
    d[at] = 2
    return 1


@cho("next")
def next_(d, at):
    if not inside(d, at):
        return -1
    return {2: 1, 3: 2, 4: 3, 5: 4}.get(d[at], 0)


@cho("answered")
def answered(d, at, action, answer, lamps_now):
    if not inside(d, at):
        return -1
    ok = (action in (1, 2, 3) and action == next_(d, at)) or (action == 5 and d[at] == 5 and has(d, at, 1))
    if not ok:
        return -2
    a = 0 if answer > 0 else answer
    if action == 1:
        if a == 0:
            d[at] = 3
        else:
            d[at] = 6
            d[at + 10] = a
    elif action == 2:
        if a == 0:
            d[at] = 4
        elif a == -16:
            d[at] = 4
            flag(d, at, 4, True)
        else:
            d[at] = 6
            d[at + 10] = a
    elif action == 3:
        if a in (0, -16):
            d[at] = 5
            if a == -16:
                flag(d, at, 8, True)
            d[at + 8] = 0
            d[at + 9] = -1
            flag(d, at, 1, 1 <= lamps_now <= 7)
        else:
            d[at] = 6
            d[at + 10] = a
    else:
        flag(d, at, 1, False)
        if a == -16:
            flag(d, at, 2, True)
        elif a in (-1, -2):
            lose(d, at, a)
        elif a < 0:
            fault(d, at, a)
    return d[at]


@cho("received")
def received(d, at, got):
    if not inside(d, at):
        return -1
    if d[at] != 5:
        return -2
    if got > 0:
        d[at + 8] = 0
        if d[at + 11] < CAP:
            d[at + 11] += 1
        return 1
    if got in (0, -10):
        return 0
    if got in (-1, -2):
        lose(d, at, got)
        return 2
    return 2 if fault(d, at, got) else 0


@cho("due")
def due(d, at, now):
    if not inside(d, at):
        return -1
    if d[at] == 5 and 0 <= now <= P62 and now != d[at + 9]:
        d[at + 9] = now
        return 1
    return 0


@cho("lamps")
def lamps(d, at, changed):
    if not inside(d, at):
        return -1
    if d[at] != 5:
        return 0
    if changed == 1 and not has(d, at, 2) and not has(d, at, 1):
        flag(d, at, 1, True)
    return 1 if has(d, at, 1) else 0


@cho("setup")
def setup(b, out):
    if len(b) < 8 or len(out) < 5:
        return -1
    out[0:5] = [b[0], b[1], b[2] + 256 * b[3], b[4] + 256 * b[5], b[6] + 256 * b[7]]
    return 0


EXACT = {b"usb": 1, b"usb trace": 1, b"usb keyboard": 2, b"usb keyboard on": 3, b"usb keyboard off": 4,
         b"usb keyboard layout us": 5, b"usb keyboard layout es": 6}


def asked(line, n):
    if n < 0 or n > len(line):
        return 0
    head = bytes(line[:n])
    if head in EXACT:
        return EXACT[head]
    if head[:13] == b"usb keyboard ":
        return 7
    return 0


# ====================================================================================
# Writing cancho
# ====================================================================================

HELPERS = {
    "mix": """// one number made of every word of an array: it changes when any word changes
fn mix[&a](a: &a [int]) -> [] int {
    var h = 7;
    var i = 0;
    while i < len(a) {
        var x = a[i];
        var neg = 0;
        if x < 0 {
            x = 0 - (x + 1);
            neg = 1000003;
        }
        h = (h * 131 + x % 1000003 + 1 + neg) % 1000000007;
        i = i + 1;
    }
    return h;
}
""",
    "load": """// the numbers a text spells ("5,-1,20") written at a[at], a[at + 1], ...
fn load[&a, &w](a: &!a [int], at: int, text: &w [byte]) -> [] int {
    var k = at;
    var v = 0;
    var neg = false;
    var i = 0;
    while i <= len(text) {
        var c = ',';
        if i < len(text) {
            c = int_of(text[i]);
        }
        if c == ',' {
            if neg {
                v = 0 - v;
            }
            a[k] = v;
            k = k + 1;
            v = 0;
            neg = false;
        } else {
            if c == '-' {
                neg = true;
            } else {
                v = v * 10 + (c - '0');
            }
        }
        i = i + 1;
    }
    return k;
}
""",
}
HELPER_ORDER = ["mix", "load"]


def py_mix(a):
    h = 7
    for x in a:
        neg = 0
        if x < 0:
            x = -(x + 1)
            neg = 1000003
        h = (h * 131 + x % 1000003 + 1 + neg) % 1000000007
    return h


def ci(n):
    if n is True:
        return "true"
    if n is False:
        return "false"
    if n >= 0:
        return str(n)
    if n == MINI:
        return "0 - 9223372036854775807 - 1"
    return "0 - %d" % -n


def hx(data):
    return "".join("%02x" % v for v in data)


def longest_run(text):
    best = run = 0
    last = None
    for ch in text:
        run = run + 1 if ch == last else 1
        last = ch
        best = max(best, run)
    return best


class Arr:
    def __init__(self, name, kind, data):
        self.name = name
        self.kind = kind
        self.data = data

    def __len__(self):
        return len(self.data)


def cells(arr, lo=0, hi=None):
    """`m[0] == 3 && m[1] == 4`: what an array holds after the call."""
    def w():
        h = len(arr.data) if hi is None else hi
        if arr.kind == "byte":
            return " && ".join("int_of(%s[%d]) == %d" % (arr.name, i, arr.data[i]) for i in range(lo, h))
        return " && ".join("%s[%d] == %s" % (arr.name, i, ci(arr.data[i])) for i in range(lo, h))
    return w


def mixed(arr):
    return lambda: "mix(%s) == %d" % (arr.name, py_mix(arr.data))


def counted(arr, lo, hi, v):
    return lambda: "count(%s, %d, %d, %s) == %d" % (arr.name, lo, hi, ci(v), arr.data[lo:hi].count(v))


class T:
    """One test function: its arrays (mirrored here), and its lines."""

    def __init__(self, name, note=None):
        self.name = name
        self.decl = []
        self.lines = []
        self.watchers = []
        self.asserts = 0
        if note:
            self.note(note)

    def ints(self, name, n, fill=0):
        self.decl.append("let %s = alloc_slice[r](%d, %s);" % (name, n, ci(fill)))
        return Arr(name, "int", [fill] * n)

    def bytes(self, name, n, fill=0):
        self.decl.append("let %s = alloc_slice[r](%d, byte_of(%d));" % (name, n, fill))
        return Arr(name, "byte", [fill] * n)

    def note(self, text):
        self.lines.append("// " + text)

    def raw(self, *lines):
        self.lines += lines

    def hex(self, arr, at, text):
        data = list(bytes.fromhex(text))
        assert 0 <= at and at + len(data) <= len(arr.data), "hex past the end of %s" % arr.name
        arr.data[at:at + len(data)] = data
        i = 0
        while i < len(data):
            j = i + 1
            while j < len(data) and j - i < 28 and longest_run(hx(data[i:j + 1])) <= 16:
                j += 1
            self.lines.append('hex(%s, %d, "%s");' % (arr.name, at + i, hx(data[i:j])))
            i = j

    def set(self, arr, i, v):
        arr.data[i] = v
        if arr.kind == "byte":
            self.lines.append("%s[%d] = byte_of(%d);" % (arr.name, i, v))
        else:
            self.lines.append("%s[%d] = %s;" % (arr.name, i, ci(v)))

    def fill(self, arr, lo, hi, v):
        for i in range(lo, hi):
            arr.data[i] = v
        self.lines.append("fill(%s, %d, %d, %s);" % (arr.name, lo, hi, ci(v)))

    def watch(self, *ws):
        self.watchers = list(ws)

    def expr(self, fn, args):
        return "%s(%s)" % (fn.cho, ", ".join(a.name if isinstance(a, Arr) else ci(a) for a in args))

    def call(self, fn, *args, also=(), watch=None):
        res = fn(*[a.data if isinstance(a, Arr) else a for a in args])
        e = self.expr(fn, args)
        if isinstance(res, bool):
            conds = [e if res else "!" + e]
        else:
            conds = ["%s == %s" % (e, ci(res))]
        for w in (self.watchers if watch is None else watch):
            conds.append(w())
        for w in also:
            conds.append(w() if callable(w) else w)
        self.lines.append("test.assert(%s);" % " && ".join(c for c in conds if c))
        self.asserts += 1
        return res

    def do(self, fn, *args):
        """A call whose answer the test does not look at."""
        res = fn(*[a.data if isinstance(a, Arr) else a for a in args])
        self.lines.append(self.expr(fn, args) + ";")
        return res

    def repeat(self, k, fn, *args):
        """The same call k times, its answers not looked at."""
        v = "i%d" % len(self.lines)
        self.raw("var %s = 0;" % v, "while %s < %d {" % (v, k), self.expr(fn, args) + ";", "%s = %s + 1;" % (v, v), "}")
        for _ in range(k):
            fn(*[a.data if isinstance(a, Arr) else a for a in args])

    def check(self, *conds):
        self.lines.append("test.assert(%s);" % " && ".join(c() if callable(c) else c for c in conds))
        self.asserts += 1

    def text(self):
        out = ["fn %s() -> [] int {\n" % self.name]
        pad = "    "
        if self.decl:
            out.append("    region r {\n")
            pad = "        "
            out += [pad + d + "\n" for d in self.decl]
        depth = 0
        for line in self.lines:
            if line.startswith("}"):
                depth -= 1
            out.append(pad + "    " * depth + line + "\n")
            if line.endswith("{"):
                depth += 1
        if self.decl:
            out.append("    }\n")
        out.append("    return 0;\n}\n")
        return "".join(out)




asked.cho = "kbd_drive.asked"


def lit(s):
    for ch in s:
        assert 32 <= ord(ch) < 127 and ch not in '"\\', s
    return '"%s"' % s


class K(T):
    """A test function of this module: text arguments, and `load`."""

    def expr(self, fn, args):
        return "%s(%s)" % (fn.cho, ", ".join(
            a.name if isinstance(a, Arr) else lit(a) if isinstance(a, str) else ci(a) for a in args))

    def run(self, fn, args):
        return fn(*[a.data if isinstance(a, Arr) else list(a.encode()) if isinstance(a, str) else a for a in args])

    def call(self, fn, *args, also=(), watch=None):
        res = self.run(fn, args)
        conds = ["%s == %s" % (self.expr(fn, args), ci(res))]
        for w in (self.watchers if watch is None else watch):
            conds.append(w())
        for w in also:
            conds.append(w() if callable(w) else w)
        self.lines.append("test.assert(%s);" % " && ".join(c for c in conds if c))
        self.asserts += 1
        return res

    def load(self, arr, at, values):
        """Small numbers by text; a number at the end of int by its own line."""
        small = [v if abs(v) < 10 ** 15 else 0 for v in values]
        arr.data[at:at + len(values)] = small
        assert len(arr.data) >= at + len(values)
        self.lines.append('load(%s, %d, "%s");' % (arr.name, at, ",".join(str(v) for v in small)))
        for i, v in enumerate(values):
            if v != small[i]:
                self.set(arr, at + i, v)


STEPS = {}       # "01" -> list of K


def t(step, name, note=None):
    k = K("test_" + name, note)
    STEPS.setdefault(step, []).append(k)
    return k


# What a block may hold when a rule says "whatever it held": sixteen numbers, none a state, none 0.
JUNK = [41, -7, 300, 77, 1000, 9, 23, 11, 2, -1, -14, 40, 2, 1, 250, 30]
KB = [2, 1, 0, 129, 8, 10]                   # slot 2, value 1, interface 0, address 129, size 8, interval 10
EDGE = 22                                    # the tests' slice: 22 words, the block at 3, 9001.. around it


def slice22(k, name="d"):
    d = k.ints(name, EDGE, 0)
    k.load(d, 0, [9001 + i for i in range(EDGE)])
    return d


def block(k, d, state, w7=0, w8=0, w9=0, w10=0, w11=0, kb=KB, at=3):
    """A block as the design's table says, written word by word by the test itself."""
    k.load(d, at, [state] + list(kb) + [w7, w8, w9, w10, w11, 1, 0, 500, 50])


def diff(d, before, at=3):
    """A comment: which words of the block the oracle changed."""
    ch = ["%d: %s" % (i, ci(d.data[at + i])) for i in range(16) if d.data[at + i] != before[at + i]]
    return "words after, where changed: " + (", ".join(ch) if ch else "none")


# ---- step 01: room, most, begin, word ---------------------------------------------------


def step01():
    k = t("01", "the_two_numbers")
    k.call(room)
    k.call(most)

    k = t("01", "begin_writes_its_sixteen_words_whatever_they_held")
    d = slice22(k)
    k.watch(mixed(d))
    for at in (3, 0, 6, 3, 5, 1):
        k.load(d, 0, [9001 + i for i in range(EDGE)])
        if at == 5:
            k.load(d, 5, JUNK)
            k.set(d, 5, MAXI)
            k.set(d, 16, MINI)
        k.call(begin, d, at, also=[cells(d, at, at + 16)])
    k.call(begin, d, 1)

    k = t("01", "begin_refuses_a_block_not_inside")
    d = slice22(k)
    s16 = k.ints("s16", 16, 5)
    s15 = k.ints("s15", 15, 5)
    s0 = k.ints("s0", 0, 5)
    k.watch(mixed(d))
    for at in (7, 8, 22, 21, -1, -16, -22, MAXI, MINI, MAXI - 15, MINI + 16):
        k.call(begin, d, at)
    for at in (1, -1, MAXI):
        k.call(begin, s16, at, watch=[mixed(s16)])
    for at in (0, -1, 1):
        k.call(begin, s15, at, watch=[mixed(s15)])
        k.call(begin, s0, at, watch=[])
    k.call(begin, s16, 0, watch=[mixed(s16)], also=[cells(s16)])

    k = t("01", "word_reads_any_number_and_writes_nothing")
    d = slice22(k)
    k.load(d, 3, JUNK)
    k.set(d, 4, MAXI)
    k.set(d, 5, MINI)
    k.watch(mixed(d))
    for i in range(-2, 18):
        k.call(word, d, 3, i)
    for at in (0, 6):
        for i in (0, 1, 15, 16, -1):
            k.call(word, d, at, i)
    for i in (MAXI, MINI, 16, 255, 256, -16):
        k.call(word, d, 3, i)
    k.note("a block not inside the slice: 0, whatever i is")
    for at in (7, 22, -1, -3, MAXI, MINI):
        for i in (0, 3, 15, -1, 16):
            k.call(word, d, at, i)
    k = t("01", "word_on_the_smallest_slices")
    s16 = k.ints("s16", 16, 5)
    s15 = k.ints("s15", 15, 5)
    s0 = k.ints("s0", 0, 5)
    k.load(s16, 0, list(range(100, 116)))
    for i in (0, 15, 16, -1):
        k.call(word, s16, 0, i)
        k.call(word, s16, 1, i)
        k.call(word, s15, 0, i)
        k.call(word, s0, 0, i)
    k.call(begin, s16, 0)
    for i in (0, 11, 12, 13, 14, 15):
        k.call(word, s16, 0, i)


# ---- step 02: switch, lost, set ---------------------------------------------------------

STATES = (0, 1, 2, 3, 4, 5, 6, 7, -1, 8, 255, MAXI, MINI)


def step02():
    k = t("02", "switch_on")
    d = slice22(k)
    k.watch(mixed(d))
    for s in STATES:
        k.load(d, 3, JUNK)
        k.set(d, 3, s)
        before = list(d.data)
        k.call(switch, d, 3, 1)
        k.note(diff(d, before))
    k.note("on twice: the second is left as it is")
    k.load(d, 3, JUNK)
    k.set(d, 3, 6)
    k.call(switch, d, 3, 1)
    k.set(d, 13, -14)
    k.call(switch, d, 3, 1)

    k = t("02", "switch_off_and_another_on")
    d = slice22(k)
    k.watch(mixed(d))
    for s in STATES:
        k.load(d, 3, JUNK)
        k.set(d, 3, s)
        for on in (2, -1, 3, 256, MAXI, MINI):
            k.call(switch, d, 3, on)
        k.call(switch, d, 3, 0)
        k.call(switch, d, 3, 0)
    k.note("at the first and the last place inside")
    for at in (0, 6):
        k.load(d, 0, [9001 + i for i in range(EDGE)])
        k.set(d, at, 6)
        k.call(switch, d, at, 1)
        k.call(switch, d, at, 0)
        k.call(switch, d, at, 1)

    k = t("02", "lost")
    d = slice22(k)
    k.watch(mixed(d))
    for s in STATES:
        k.load(d, 3, JUNK)
        k.set(d, 3, s)
        before = list(d.data)
        k.call(lost, d, 3)
        k.note(diff(d, before))
        k.call(lost, d, 3)
    k.note("words 9 and 11 and the settings are not written, whatever they hold")
    k.load(d, 3, [5] + KB + [15, 2, MAXI, -3, MINI, 2, 1, 60000, 1])
    k.call(lost, d, 3, also=[cells(d, 3, 19)])

    k = t("02", "set")
    d = slice22(k)
    k.load(d, 3, JUNK)
    k.watch(mixed(d))
    for which in (12, 13, 14, 15):
        for v in (-1, 0, 1, 2, 3, 500, 59999, 60000, 60001, MAXI, MINI):
            k.call(set_, d, 3, which, v, also=[cells(d, 3 + which, 4 + which)])
    for which in (0, 1, 7, 10, 11, 16, 17, -1, -12, 28, 268, MAXI, MINI):
        for v in (1, 0, 500):
            k.call(set_, d, 3, which, v)
    k.note("it does not ask the state")
    for s in (0, 5, 6, -1):
        k.set(d, 3, s)
        k.call(set_, d, 3, 14, 7 + (s if s > 0 else 0))

    k = t("02", "a_block_not_inside")
    d = slice22(k)
    s15 = k.ints("s15", 15, 6)
    k.watch(mixed(d))
    for at in (7, 22, -1, MAXI, MINI):
        for on in (1, 0, 2):
            k.call(switch, d, at, on)
        k.call(lost, d, at)
        k.call(set_, d, at, 12, 1)
        k.call(set_, d, at, 99, 99)
    for on in (1, 0, 5):
        k.call(switch, s15, 0, on, watch=[mixed(s15)])
    k.call(lost, s15, 0, watch=[mixed(s15)])
    k.call(set_, s15, 0, 14, 5, watch=[mixed(s15)])


# ---- step 03: found ---------------------------------------------------------------------


def step03():
    def arrays(k):
        d = slice22(k)
        m = k.ints("m", 5, 0)
        short = k.ints("short", 4, 0)
        none = k.ints("none", 0, 0)
        six = k.ints("six", 6, 0)
        k.load(m, 0, [1, 0, 129, 8, 10])
        k.load(short, 0, [1, 0, 129, 8])
        k.load(six, 0, [3, 4, 130, 64, 1, 999])
        k.load(d, 3, JUNK)
        k.set(d, 3, 1)
        k.watch(mixed(d))
        return d, m, short, none, six

    k = t("03", "the_order_is_the_rule")
    d, m, short, none, six = arrays(k)
    k.note("not looking: -2 before the slot, n, kb and m are looked at")
    for s in (0, 2, 3, 5, 6, -1, MAXI):
        k.set(d, 3, s)
        k.call(found, d, 3, 0, -1, -1, none)
        k.call(found, d, 3, 5, 34, 1, m)
    k.set(d, 3, 1)
    k.note("the slot before n")
    for slot in (0, 64, -1, 65, 127, MAXI, MINI):
        k.call(found, d, 3, slot, -1, 1, none)
        k.call(found, d, 3, slot, 34, 1, m)
    k.note("n of -1 before kb and before m's length: word 10 becomes -1 and nothing else")
    for slot, kb, mm in ((1, 1, none), (63, -5, short), (30, 0, m), (2, MINI, six)):
        k.set(d, 13, 77)
        k.call(found, d, 3, slot, -1, kb, mm, also=[cells(d, 13, 14)])
    k.set(d, 13, -14)
    k.note("n below 0, or kb below 0, before m's length")
    for n, kb in ((-2, 1), (-3, 1), (-10, 1), (-14, 1), (MINI, 1), (34, -1), (34, -3), (34, MINI), (0, -1), (-2, -2)):
        k.call(found, d, 3, 1, n, kb, none)
        k.call(found, d, 3, 1, n, kb, m)
    k.note("then m's length; n and kb of 0 are not below 0")
    for n, kb in ((34, 1), (0, 0), (MAXI, MAXI), (9, 0)):
        k.call(found, d, 3, 1, n, kb, short)
        k.call(found, d, 3, 63, n, kb, none)

    k = t("03", "the_five_numbers_each_in_its_range")
    d, m, short, none, six = arrays(k)
    for i, (lo, hi) in enumerate(((0, 255), (0, 255), (129, 143), (1, 1024), (0, 255))):
        good = m.data[i]
        for v in (lo - 1, hi + 1, MINI, MAXI, lo - 100, hi + 100):
            k.set(m, i, v)
            k.call(found, d, 3, 7, 34, 1, m)
        if i == 2:
            for v in (0, 1, 15, 128, 144, 255, 257, 385):
                k.set(m, i, v)
                k.call(found, d, 3, 7, 34, 1, m)
        k.set(m, i, good)
    k.note("two out of range at once")
    k.load(m, 0, [256, 0, 128, 8, 10])
    k.call(found, d, 3, 7, 34, 1, m)

    k = t("03", "taken")
    d, m, short, none, six = arrays(k)
    for slot, n, kb, vals in ((5, 34, 1, [1, 0, 129, 8, 10]), (1, 0, 0, [0, 0, 129, 1, 0]),
                              (63, MAXI, MAXI, [255, 255, 143, 1024, 255]), (32, 9, 1, [7, 3, 136, 64, 1])):
        k.load(d, 3, JUNK)
        k.set(d, 3, 1)
        k.load(m, 0, vals)
        before = list(d.data)
        k.call(found, d, 3, slot, n, kb, m, also=[cells(d, 3, 10)])
        k.note(diff(d, before))
        k.note("found already: the next call is refused")
        k.call(found, d, 3, slot, n, kb, m)
    k.note("an m longer than five: its first five")
    k.set(d, 3, 1)
    k.call(found, d, 3, 9, 34, 1, six, also=[cells(d, 3, 10)])
    k.note("at the first and the last place inside")
    for at in (0, 6):
        k.load(d, 0, [9001 + i for i in range(EDGE)])
        k.set(d, at, 1)
        k.call(found, d, at, 4, 34, 1, m)

    k = t("03", "a_block_not_inside")
    d, m, short, none, six = arrays(k)
    s15 = k.ints("s15", 15, 1)
    for at in (7, 22, -1, MAXI, MINI):
        k.call(found, d, at, 5, 34, 1, m)
        k.call(found, d, at, 0, -1, -1, none)
    k.call(found, s15, 0, 5, 34, 1, m, watch=[mixed(s15)])
    k.call(found, s15, 0, 5, -1, 1, m, watch=[mixed(s15)])


# ---- step 04: next, due, lamps ----------------------------------------------------------


def step04():
    k = t("04", "next_is_the_state_as_an_action")
    d = slice22(k)
    k.load(d, 3, JUNK)
    k.watch(mixed(d))
    for s in (0, 1, 2, 3, 4, 5, 6, 7, 8, -1, -2, -9, 258, 261, MAXI, MINI):
        k.set(d, 3, s)
        k.call(next_, d, 3)
    for at in (0, 6):
        k.set(d, at, 4)
        k.call(next_, d, at)

    k = t("04", "due_once_a_millisecond_while_reading")
    d = slice22(k)
    block(k, d, 5, w9=-1)
    k.watch(mixed(d))
    for now in (0, 0, 1, 1, 0, 2, 1000, 999, 999, P62, P62, P62 - 1, 0):
        k.call(due, d, 3, now, also=[cells(d, 12, 13)])
    k.note("a clock outside 0 to 2^62 is never due and is not kept")
    for now in (-1, P62 + 1, MAXI, MINI, -P62):
        k.call(due, d, 3, now)
    k.note("word 9 holding any number: only 'not equal' is asked")
    for w9, now in ((MAXI, 5), (MINI, 5), (-1, 0), (P62 + 1, P62), (7, 7), (-7, 7)):
        k.set(d, 12, w9)
        k.call(due, d, 3, now, also=[cells(d, 12, 13)])
    k.note("not reading: never due, and word 9 stays")
    for s in (0, 1, 2, 3, 4, 6, 7, -5, MAXI):
        k.set(d, 3, s)
        k.set(d, 12, -1)
        k.call(due, d, 3, 10)
        k.call(due, d, 3, 0)

    k = t("04", "lamps_every_flags_word")
    d = slice22(k)
    block(k, d, 5)
    k.watch(mixed(d))
    for w7 in range(0, 16):
        for changed in (0, 1, 0, 2, -1):
            if changed != 0 or True:
                pass
            k.set(d, 10, w7) if changed != 0 or True else None
            k.call(lamps, d, 3, changed, also=[cells(d, 10, 11)])
    k.note("asked again after a change: still due, nothing written")
    k.set(d, 10, 12)
    k.call(lamps, d, 3, 1, also=[cells(d, 10, 11)])
    k.call(lamps, d, 3, 1, also=[cells(d, 10, 11)])
    k.call(lamps, d, 3, 0, also=[cells(d, 10, 11)])
    for changed in (MAXI, MINI, 3, 257):
        k.set(d, 10, 4)
        k.call(lamps, d, 3, changed, also=[cells(d, 10, 11)])

    k = t("04", "lamps_a_flags_word_outside_0_to_15_is_read_as_0",
          "settled: it is read as 0, and the next write of a flag starts from 0")
    d = slice22(k)
    block(k, d, 5)
    k.watch(mixed(d))
    for w7 in (16, 17, 18, 19, 31, -1, -2, 99, 255, MAXI, MINI):
        for changed in (0, 2, 1, 0):
            if changed != 0:
                k.set(d, 10, w7)
            elif d.data[10] != w7 and changed == 0 and False:
                pass
            k.call(lamps, d, 3, changed, also=[cells(d, 10, 11)])
        k.set(d, 10, w7)
        k.call(lamps, d, 3, 0, also=[cells(d, 10, 11)])

    k = t("04", "lamps_only_while_reading")
    d = slice22(k)
    block(k, d, 4)
    k.watch(mixed(d))
    for s in (0, 1, 2, 3, 4, 6, 7, -1, MAXI, MINI):
        k.set(d, 3, s)
        for w7 in (0, 1, 3, 13):
            k.set(d, 10, w7)
            k.call(lamps, d, 3, 1)
            k.call(lamps, d, 3, 0)

    k = t("04", "a_block_not_inside")
    d = slice22(k)
    s15 = k.ints("s15", 15, 5)
    k.watch(mixed(d))
    for at in (7, 22, -1, MAXI, MINI):
        k.call(next_, d, at)
        k.call(due, d, at, 10)
        k.call(due, d, at, -1)
        k.call(lamps, d, at, 1)
        k.call(lamps, d, at, 0)
    k.call(next_, s15, 0, watch=[mixed(s15)])
    k.call(due, s15, 0, 10, watch=[mixed(s15)])
    k.call(lamps, s15, 0, 1, watch=[mixed(s15)])
    k.note("the first and the last place inside")
    for at in (0, 6):
        k.load(d, 0, [9001 + i for i in range(EDGE)])
        block(k, d, 5, w9=-1, at=at)
        k.call(next_, d, at)
        k.call(due, d, at, 3)
        k.call(lamps, d, at, 1)


# ---- step 05: received ------------------------------------------------------------------


def step05():
    k = t("05", "a_report_is_counted")
    d = slice22(k)
    block(k, d, 5, w7=13, w8=2, w9=-1, w10=-14)
    k.watch(mixed(d))
    for got in (8, 1, 64, 2, MAXI):
        k.set(d, 11, got % 3 if got < 100 else 2)
        k.call(received, d, 3, got, also=[cells(d, 11, 12), cells(d, 14, 15)])
    k.note("word 11 is not raised past 1,000,000,000")
    for w11 in (CAP - 2, CAP - 1, CAP, CAP + 1, MAXI, -5, MINI, 0):
        k.set(d, 14, w11)
        k.set(d, 11, 2)
        k.call(received, d, 3, 8, also=[cells(d, 11, 12), cells(d, 14, 15)])
        k.call(received, d, 3, 8, also=[cells(d, 14, 15)])
    k.note("word 8 holding any number becomes 0")
    for w8 in (3, 7, -1, MAXI, MINI):
        k.set(d, 11, w8)
        k.call(received, d, 3, 1, also=[cells(d, 11, 12)])

    k = t("05", "nothing_came")
    d = slice22(k)
    block(k, d, 5, w7=13, w8=2, w9=-1, w10=-14, w11=40)
    k.watch(mixed(d))
    for w8 in (0, 1, 2, 3, -4):
        k.set(d, 11, w8)
        k.call(received, d, 3, 0)
        k.call(received, d, 3, -10)

    k = t("05", "lost")
    d = slice22(k)
    k.watch(mixed(d))
    for got in (-1, -2):
        for w7, w8, w9, w10, w11 in ((13, 2, -1, 0, 40), (0, 0, 5, -14, 0), (99, MAXI, MAXI, 6, CAP), (15, -3, MINI, 1, MINI)):
            block(k, d, 5, w7, w8, w9, w10, w11)
            before = list(d.data)
            k.call(received, d, 3, got, also=[cells(d, 3, 15)])
            k.note(diff(d, before))
            k.note("no longer reading")
            k.call(received, d, 3, got)
            k.call(received, d, 3, 8)

    k = t("05", "an_error_three_in_a_row_end_it")
    d = slice22(k)
    k.watch(mixed(d))
    for got in (-3, -14, -16, -11, -9, -4, -12, -100, MINI):
        block(k, d, 5, w7=13, w9=77, w11=40)
        for _ in range(2):
            k.call(received, d, 3, got, also=[cells(d, 11, 12)])
        before = list(d.data)
        k.call(received, d, 3, got, also=[cells(d, 3, 15)])
        k.note(diff(d, before))
        k.call(received, d, 3, got)
        k.call(received, d, 3, 0)
    k.note("a report between them puts the count back; nothing came does not")
    block(k, d, 5, w7=1)
    for got in (-14, -3, 8, -14, 0, -10, -16, 5, -3, -3, 0, -3):
        k.call(received, d, 3, got, also=[cells(d, 3, 4), cells(d, 11, 12), cells(d, 13, 15)])

    k = t("05", "an_error_whatever_word_8_holds",
          "settled: under 3 (a negative word too) it is raised by 1; 3 or more is left, and the keyboard ends")
    d = slice22(k)
    k.watch(mixed(d))
    for w8 in (0, 1, 2, 3, 4, 100, MAXI, -1, -5, MINI):
        block(k, d, 5, w7=6, w8=w8, w9=9, w10=-2, w11=3)
        before = list(d.data)
        k.call(received, d, 3, -14, also=[cells(d, 3, 4), cells(d, 11, 12), cells(d, 13, 14)])
        k.note(diff(d, before))

    k = t("05", "not_reading")
    d = slice22(k)
    block(k, d, 4, w7=1, w8=2)
    k.watch(mixed(d))
    for s in (0, 1, 2, 3, 4, 6, 7, -1, MAXI, MINI):
        k.set(d, 3, s)
        for got in (8, 0, -10, -1, -2, -14, MAXI, MINI):
            k.call(received, d, 3, got)

    k = t("05", "a_block_not_inside")
    d = slice22(k)
    s15 = k.ints("s15", 15, 5)
    k.watch(mixed(d))
    for at in (7, 22, -1, MAXI, MINI):
        for got in (8, 0, -1, -14):
            k.call(received, d, at, got)
    for got in (8, -1, -14):
        k.call(received, s15, 0, got, watch=[mixed(s15)])
    k.note("the first and the last place inside")
    for at in (0, 6):
        k.load(d, 0, [9001 + i for i in range(EDGE)])
        block(k, d, 5, w8=2, at=at)
        k.call(received, d, at, 8)
        k.call(received, d, at, -2)


# ---- step 06: answered ------------------------------------------------------------------

ANSWERS = (0, 1, 34, MAXI, -16, -1, -2, -3, -10, -14, -15, -17, MINI)


def step06():
    k = t("06", "an_answer_nobody_asked_for_is_refused")
    d = slice22(k)
    k.watch(mixed(d))
    for s in (0, 1, 2, 3, 4, 5, 6, 7, -1, MAXI, MINI):
        for w7 in (0, 1, 14, 15):
            block(k, d, s, w7=w7, w8=2, w9=44, w10=-3, w11=9)
            for action in (0, 1, 2, 3, 4, 5, 6, -1, MAXI, MINI):
                want_ok = (action in (1, 2, 3) and s == action + 1) or (action == 5 and s == 5 and w7 & 1)
                if want_ok:
                    continue
                k.call(answered, d, 3, action, 0, 1)
                if action in (1, 5):
                    k.call(answered, d, 3, action, -14, 0)
    k.note("the lamps answer with a flags word outside 0 to 15: the lamps are not due, so refused")
    for w7 in (17, 31, -1, 99, MAXI, MINI):
        block(k, d, 5, w7=w7)
        k.call(answered, d, 3, 5, 0, 1)
        k.call(answered, d, 3, 5, -1, 1)

    for action, s in ((1, 2), (2, 3), (3, 4)):
        k = t("06", "action_%d_every_answer" % action)
        d = slice22(k)
        k.watch(mixed(d))
        for a in ANSWERS:
            for w7, ln in ((0, 0), (1, 1), (4, 7), (8, 8), (15, 0), (14, 5), (3, -1), (13, 2)):
                if action != 3 and (w7, ln) not in ((0, 0), (14, 5), (15, 0)):
                    continue
                block(k, d, s, w7=w7, w8=2, w9=44, w10=77, w11=9)
                before = list(d.data)
                k.call(answered, d, 3, action, a, ln, also=[cells(d, 3, 4), cells(d, 10, 14)])
                k.note(diff(d, before))
        if action == 3:
            k.note("the lamps wanted at the end of the setup: 1 to 7 and no other number")
            for ln in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 16, -1, -7, 256, 257, MAXI, MINI):
                for w7 in (0, 1, 6, 15):
                    block(k, d, 4, w7=w7, w8=1, w9=3)
                    k.call(answered, d, 3, 3, 0, ln, also=[cells(d, 10, 13)])
                block(k, d, 4, w7=2)
                k.call(answered, d, 3, 3, -16, ln, also=[cells(d, 10, 13)])
        k.note("answered once: the same answer again is refused")
        block(k, d, s)
        k.call(answered, d, 3, action, 0, 0)
        k.call(answered, d, 3, action, 0, 0)

    k = t("06", "the_lamps_answer")
    d = slice22(k)
    k.watch(mixed(d))
    for a in ANSWERS:
        for w7, w8 in ((1, 0), (3, 1), (13, 2), (15, 0), (5, 2), (9, 3), (1, -1)):
            if w8 not in (0, 2) and a in (1, 34, MAXI, -10, -15, -17):
                continue
            block(k, d, 5, w7=w7, w8=w8, w9=44, w10=77, w11=9)
            before = list(d.data)
            k.call(answered, d, 3, 5, a, 7, also=[cells(d, 3, 4), cells(d, 10, 14)])
            k.note(diff(d, before))
    k.note("an answer of 0 or more does not put the error count back; three errors in a row end the keyboard")
    block(k, d, 5, w7=1)
    for a in (-14, 0, -3, 5, -16):
        k.call(answered, d, 3, 5, a, 0, also=[cells(d, 10, 12)])
        k.set(d, 10, d.data[10] | 1) if d.data[3] == 5 else None
    k.set(d, 10, 1)
    k.call(answered, d, 3, 5, -9, 0, also=[cells(d, 3, 4), cells(d, 10, 14)])
    k.call(answered, d, 3, 5, 0, 0)

    k = t("06", "a_flags_word_outside_0_to_15",
          "settled: read as 0, and the next write of a flag starts from 0; a call that writes no flag leaves the word")
    d = slice22(k)
    k.watch(mixed(d))
    k.note("flags written: the word becomes the flags alone")
    for w7 in (16, 17, 99, -1, MAXI, MINI):
        for action, a, ln in ((2, -16, 0), (3, 0, 1), (3, 0, 7), (3, -16, 0), (3, -16, 3)):
            block(k, d, action + 1, w7=w7)
            k.call(answered, d, 3, action, a, ln, also=[cells(d, 10, 11)])
    k.note("no flag written: the word is left")
    for w7 in (16, 99, -1, MAXI):
        for action, a in ((1, 0), (1, -14), (2, 0), (2, -14), (3, -14)):
            block(k, d, action + 1, w7=w7)
            k.call(answered, d, 3, action, a, 1, also=[cells(d, 10, 11)])

    k = t("06", "a_flags_word_outside_0_to_15_and_a_flag_cleared",
          "the request's reading: clearing a flag writes the word too, so it becomes 0")
    d = slice22(k)
    k.watch(mixed(d))
    for w7 in (16, 17, 99, -1, MAXI, MINI):
        for ln in (0, 8, -1):
            block(k, d, 4, w7=w7)
            k.call(answered, d, 3, 3, 0, ln, also=[cells(d, 10, 11)])

    k = t("06", "a_whole_life", "with the other blocks' functions: next, due, lamps, received")
    d = slice22(k)
    block(k, d, 2)
    k.watch(mixed(d))
    k.call(next_, d, 3)
    k.call(answered, d, 3, 2, 0, 0)
    k.call(answered, d, 3, 1, 0, 0)
    k.call(next_, d, 3)
    k.call(answered, d, 3, 2, -16, 0)
    k.call(next_, d, 3)
    k.call(lamps, d, 3, 1)
    k.call(answered, d, 3, 5, 0, 0)
    k.call(answered, d, 3, 3, 0, 2)
    k.call(next_, d, 3)
    k.call(lamps, d, 3, 0)
    k.call(due, d, 3, 0)
    k.call(due, d, 3, 0)
    k.call(received, d, 3, -14)
    k.call(answered, d, 3, 5, -14, 0)
    k.call(lamps, d, 3, 0)
    k.call(lamps, d, 3, 1)
    k.call(received, d, 3, 8)
    k.call(answered, d, 3, 5, 0, 0)
    k.call(lamps, d, 3, 1)
    k.call(answered, d, 3, 5, -16, 0)
    k.call(lamps, d, 3, 1)
    k.call(lamps, d, 3, 0)
    k.call(answered, d, 3, 5, 0, 0)
    k.call(received, d, 3, -3)
    k.call(received, d, 3, -3)
    k.call(due, d, 3, 1)
    k.call(received, d, 3, -3, also=[cells(d, 3, 19)])
    k.call(answered, d, 3, 5, 0, 0)
    k.call(next_, d, 3)

    k = t("06", "a_block_not_inside")
    d = slice22(k)
    s15 = k.ints("s15", 15, 2)
    k.watch(mixed(d))
    for at in (7, 22, -1, MAXI, MINI):
        for action in (1, 2, 3, 5, 0):
            k.call(answered, d, at, action, 0, 0)
    k.call(answered, s15, 0, 1, 0, 0, watch=[mixed(s15)])
    k.note("the first and the last place inside")
    for at in (0, 6):
        k.load(d, 0, [9001 + i for i in range(EDGE)])
        block(k, d, 4, at=at)
        k.call(answered, d, at, 3, -16, 1)
        k.call(answered, d, at, 5, -2, 0)


# ---- step 07: setup, asked --------------------------------------------------------------


def step07():
    k = t("07", "setup_splits_eight_bytes")
    b = k.bytes("b", 8, 0)
    out = k.ints("out", 5, 77)
    k.watch(cells(out))

    def put(arr, vals, at=0):
        for i, v in enumerate(vals):
            k.set(arr, at + i, v)
    for vals in ([128, 6, 0, 1, 0, 0, 18, 0], [33, 11, 0, 0, 0, 0, 0, 0], [161, 1, 0, 34, 0, 0, 65, 0],
                 [255, 255, 255, 255, 255, 255, 255, 255], [0, 0, 0, 0, 0, 0, 0, 0],
                 [1, 2, 3, 4, 5, 6, 7, 8], [0, 0, 255, 0, 0, 255, 1, 1], [0, 0, 1, 0, 0, 1, 0, 128]):
        put(b, vals)
        k.call(setup, b, out)

    k = t("07", "setup_longer_and_shorter")
    b9 = k.bytes("b9", 9, 9)
    b7 = k.bytes("b7", 7, 9)
    b0 = k.bytes("b0", 0, 9)
    b8 = k.bytes("b8", 8, 3)
    o6 = k.ints("o6", 6, 77)
    o4 = k.ints("o4", 4, 77)
    o0 = k.ints("o0", 0, 77)
    o5 = k.ints("o5", 5, 77)
    k.watch()
    for i, v in enumerate([33, 9, 2, 1, 4, 3, 6, 5, 200]):
        k.set(b9, i, v)
    k.call(setup, b9, o6, also=[cells(o6)])
    k.call(setup, b9, o5, also=[cells(o5)])
    k.call(setup, b8, o6, also=[cells(o6)])
    k.note("too short: -1 and nothing written")
    for i in range(6):
        k.set(o6, i, 55)
    for bb, oo in ((b7, o6), (b0, o6), (b7, o5), (b9, o4), (b8, o4), (b9, o0), (b0, o0), (b7, o4)):
        k.call(setup, bb, oo, also=[cells(oo)] if len(oo.data) else [])

    lines = ["usb", "usb trace", "usb keyboard", "usb keyboard on", "usb keyboard off",
             "usb keyboard layout us", "usb keyboard layout es"]
    k = t("07", "asked_every_length_of_the_seven_lines")
    for line in lines + ["usb keyboard layout es and more", "usb keyboard x", "usb keyboard  on"]:
        for n in range(-1, len(line) + 2):
            k.call(asked, line, n)
    for line in lines:
        k.call(asked, line, MAXI)
        k.call(asked, line, MINI)

    k = t("07", "asked_one_letter_away")
    seen = set()
    for line in lines:
        for i in range(len(line)):
            for ch in (chr(ord(line[i]) + 1), chr(ord(line[i]) - 1), line[i].upper(), "\t" if False else "_"):
                v = line[:i] + ch + line[i + 1:]
                if v == line or v in seen or ch in '"\\' or not 32 <= ord(ch) < 127:
                    continue
                seen.add(v)
                k.call(asked, v, len(v))
    k = t("07", "asked_other_lines")
    for line in ["", " ", "u", "us", "usbx", "usb ", " usb", "usb  trace", "usb trace ", "usb tracex", "usb keyboar",
                 "usb keyboardx", "usb keyboard ", "usb keyboard  ", "usb keyboard on ", "usb keyboard onn",
                 "usb keyboard off ", "usb keyboard of", "usb keyboard layout", "usb keyboard layout ",
                 "usb keyboard layout u", "usb keyboard layout uk", "usb keyboard layout us ",
                 "usb keyboard layout es es", "usb keyboard layout", "usb keyboard status", "usb keyboard 1",
                 "USB", "Usb keyboard on", "usb KEYBOARD on", "usb\tkeyboard on".replace("\t", "-"),
                 "keyboard", "keyboard on", "usb mouse", "usb traces", "usb trace on", "ethernet", "usb keyboardon",
                 "xusb keyboard on", "usb keyboard on usb keyboard off"]:
        k.call(asked, line, len(line))
        if len(line) > 13:
            k.call(asked, line, 13)
            k.call(asked, line, 12)
            k.call(asked, line, 14)
    k = t("07", "asked_bytes_that_are_not_letters")
    bl = k.bytes("line", 15, 32)
    for i, ch in enumerate(b"usb keyboard on"):
        k.set(bl, i, ch)
    for n in (15, 12, 3, 13, 14, 16, -1):
        k.call(asked, bl, n)
    for i, v in ((12, 0), (12, 160), (12, 9), (14, 0), (14, 238), (0, 245), (3, 0), (13, 255)):
        old = bl.data[i]
        k.set(bl, i, v)
        k.call(asked, bl, 15)
        k.call(asked, bl, 12)
        k.call(asked, bl, 3)
        k.set(bl, i, old)
    e = k.bytes("empty", 0, 0)
    for n in (0, 1, -1):
        k.call(asked, e, n)


# ---- writing the seven files ------------------------------------------------------------

ALL = [("01", step01), ("02", step02), ("03", step03), ("04", step04), ("05", step05), ("06", step06), ("07", step07)]


def proof_path(step):
    return os.path.join(PROOFS, "kbd_drive_proof%s_test.cho" % step)


def file_text(step):
    body = "\n".join(k.text() for k in STEPS[step])
    used = [h for h in HELPER_ORDER if re.search(r"\b%s\(" % h, body)]
    return ("edition 12;\n\nimport std.test;\nimport kbd_drive;\n\n"
            + "// Held-out test of step %s of kbd_drive. Written by judge/oracle.py from the design\n" % step
            + "// (docs/keyboard.md, 9.2): every number here is that script's answer, not a request's.\n\n"
            + "\n".join(HELPERS[h] for h in used) + ("\n" if used else "") + body)


def main():
    os.makedirs(PROOFS, exist_ok=True)
    for step, f in ALL:
        f()
        path = proof_path(step)
        with open(path, "w", newline="\n") as fh:
            fh.write(file_text(step))
        subprocess.run([CANCHO, "fmt", path], env=ENV, check=True, capture_output=True)
        text = open(path, "rb").read()
        assert b"\r" not in text and len(text) < 1 << 20
        print(step, len(STEPS[step]), "tests", sum(k.asserts for k in STEPS[step]), "assertions", len(text), "bytes")


if __name__ == "__main__":
    main()
