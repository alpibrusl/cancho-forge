#!/usr/bin/env python3
"""The judge's oracle for the hub ports module `hub_ports` (steps 01 to 06).

A second implementation in Python, written from the requests spec/01.md to spec/06.md alone, and the
generator of the shown examples (set/issues/NN.md) and the held-out tests (set/proofs/).

    python3 oracle.py     rewrites set/issues/NN.md and set/proofs/hub_ports_proofNN_test.cho

Standard library only; deterministic. A test oracle only.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
SCRATCH = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp/hubwatch2"
CANCHO = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho"
SPEC = os.path.join(RUN, "spec")
ISSUES = os.path.join(RUN, "set", "issues")
PROOFS = os.path.join(RUN, "set", "proofs")
ENV = dict(os.environ, TMPDIR=SCRATCH)
MAXI = 9223372036854775807
MINI = -MAXI - 1
BLOCK = 98
ENTRIES = 32


# ====================================================================================
# The oracle: steps 01 to 06 as the requests say them. A slice is a Python list of ints.
# ====================================================================================


def inside(h, at):
    """Step 01, the one judge of the block's place: at >= 0 and at <= len(h) - 98."""
    return at >= 0 and at <= len(h) - BLOCK


def key(h, at, e):
    return h[at + 2 + 3 * e]


def port(h, at, e):
    return h[at + 3 + 3 * e]


def said(h, at, e):
    return h[at + 4 + 3 * e]


def in_use(h, at, e):
    return key(h, at, e) != 0


def room():
    """Step 01, rule H1: the number of words in the block."""
    return 98


def begin(h, at):
    """Step 01, rule H2."""
    if not inside(h, at):
        return -1
    h[at] = 0
    h[at + 1] = 0
    for e in range(ENTRIES):
        h[at + 2 + 3 * e] = 0
        h[at + 3 + 3 * e] = 0
        h[at + 4 + 3 * e] = -1
    return 0


def add(h, at, hub, port_no):
    """Step 02, rule H3, in the request's order."""
    if not inside(h, at):
        return -1
    if hub < 1 or hub > 63:
        return -2
    if port_no < 1 or port_no > 15:
        return -3
    for e in range(ENTRIES):
        if in_use(h, at, e) and key(h, at, e) == hub and port(h, at, e) == port_no:
            return 0
    free = [e for e in range(ENTRIES) if key(h, at, e) == 0]
    if not free:
        return -4
    e = free[0]
    h[at + 2 + 3 * e] = hub
    h[at + 3 + 3 * e] = port_no
    h[at + 4 + 3 * e] = -1
    h[at + 1] = h[at + 1] + 1
    return 1


def forget_hub(h, at, hub):
    """Step 03, rule H4."""
    if not inside(h, at):
        return -1
    if hub < 1 or hub > 63:
        return -2
    freed = 0
    for e in range(ENTRIES):
        if in_use(h, at, e) and key(h, at, e) == hub:
            h[at + 2 + 3 * e] = 0
            h[at + 3 + 3 * e] = 0
            h[at + 4 + 3 * e] = -1
            freed += 1
    h[at + 1] = sum(1 for e in range(ENTRIES) if in_use(h, at, e))
    return freed


def next_(h, at):
    """Step 04, rule H5."""
    if not inside(h, at):
        return -1
    if h[at + 1] == 0:
        return -2
    c = h[at]
    if c < 0 or c > 31:
        c = 0
    for i in range(ENTRIES):
        e = (c + i) % ENTRIES
        if in_use(h, at, e):
            h[at] = (e + 1) % ENTRIES
            return e
    return -2


def hub_of(h, at, e):
    """Step 05, rule H6."""
    if not inside(h, at) or e < 0 or e > 31:
        return -1
    return key(h, at, e)


def port_of(h, at, e):
    """Step 05, rule H6."""
    if not inside(h, at) or e < 0 or e > 31:
        return -1
    return port(h, at, e)


def moves(h, at, f):
    """Step 05, rule H8."""
    if not inside(h, at):
        return -1
    if f in (1, 2, 3):
        return 1
    if f == 0:
        return 0
    return -2


def hub_says(status, change):
    """usb_port.hub_says: 0 to 7 for c + 2e + 4g; -1 when either word is outside 0..65535."""
    if status < 0 or status > 65535 or change < 0 or change > 65535:
        return -1
    c = status % 2
    e = status // 2 % 2
    g = change % 2
    return c + 2 * e + 4 * g


def fate(holds, says):
    """usb_port.fate, read from the names the step 06 request gives: holds (keeps the slot) and the
    says bits (c connected, g changed). 0 leave, 1 went, 2 came, 3 went and another came."""
    if holds not in (0, 1):
        return -1
    if says < 0 or says > 7:
        return -1
    c = says % 2
    g = says // 4 % 2
    if holds == 0:
        return 0 if c == 0 else 2
    if c == 0:
        return 1
    return 0 if g == 0 else 3


def answered(h, at, e, status, change, holds):
    """Step 06, rule H7, in the request's order."""
    if not inside(h, at):
        return -1
    if e < 0 or e > 31 or not in_use(h, at, e):
        return -2
    if holds not in (0, 1):
        return -3
    says = hub_says(status, change)
    if says == -1:
        return -4
    f = fate(holds, says)
    h[at + 4 + 3 * e] = says
    return f


def noise(h, at, s):
    """The test's own filler: word i of the block becomes ((i * 37 + s) % 201) - 100."""
    for i in range(BLOCK):
        h[at + i] = ((i * 37 + s) % 201) - 100
    return 0


def py_mix(a):
    """The checksum the tests compare a whole slice with (the same as `mix` in the test files)."""
    h = 7
    for x in a:
        neg = 0
        if x < 0:
            x = -(x + 1)
            neg = 1000003
        h = (h * 131 + x % 1000003 + 1 + neg) % 1000000007
    return h


# ====================================================================================
# Writing cancho: each call runs on the Python mirror and is asserted with its answer
# and a checksum of every slice it was given (so a word written in error is caught).
# ====================================================================================

MIX_CHO = """fn mix[&a](a: &a [int]) -> [] int {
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
"""

NOISE_CHO = """fn noise[&h](h: &!h [int], at: int, s: int) -> [] int {
    var i = 0;
    while i < 98 {
        h[at + i] = ((i * 37 + s) % 201) - 100;
        i = i + 1;
    }
    return 0;
}
"""


def ci(n):
    """A cancho integer expression for n (no negative literals, no 2^63 literal)."""
    if n == MINI:
        return "0 - 9223372036854775807 - 1"
    if n < 0:
        return "0 - %d" % -n
    return str(n)


class Arr:
    def __init__(self, name, data):
        self.name = name
        self.data = data


class Case:
    """One test function: its slices (mirrored here), and its lines."""

    def __init__(self, name, note=None):
        self.name = name
        self.decl = []
        self.lines = []
        self.arrs = []
        self.asserts = 0
        if note:
            self.note(note)

    def ints(self, name, n, fill=0):
        self.decl.append("let %s = alloc_slice[r](%d, %s);" % (name, n, ci(fill)))
        a = Arr(name, [fill] * n)
        self.arrs.append(a)
        return a

    def note(self, text):
        self.lines.append("// " + text)

    def raw(self, line):
        self.lines.append(line)

    def set(self, arr, i, v):
        arr.data[i] = v
        self.lines.append("%s[%d] = %s;" % (arr.name, i, ci(v)))

    def noise(self, arr, at, s):
        noise(arr.data, at, s)
        self.lines.append("noise(%s, %d, %d);" % (arr.name, at, s))

    def call(self, fn, cho, *args):
        """fn is the oracle's function, cho the name in hub_ports; the answer is asserted, and every
        slice given is checked whole after the call."""
        res = fn(*[a.data if isinstance(a, Arr) else a for a in args])
        expr = "hub_ports.%s(%s)" % (cho, ", ".join(a.name if isinstance(a, Arr) else ci(a) for a in args))
        conds = ["%s == %s" % (expr, ci(res))]
        seen = []
        for a in args:
            if isinstance(a, Arr) and a.name not in seen:
                seen.append(a.name)
                conds.append("mix(%s) == %d" % (a.name, py_mix(a.data)))
        self.lines.append("test.assert(%s);" % " && ".join(conds))
        self.asserts += 1
        return res

    def word(self, arr, i):
        """One word of a slice is what the mirror says."""
        self.lines.append("test.assert(%s[%d] == %s);" % (arr.name, i, ci(arr.data[i])))
        self.asserts += 1

    def loop_add_full(self, arr, at, port_no):
        """The same add of hubs 1 to 32 at one port, as a cancho while loop (answers not asserted)."""
        for e in range(ENTRIES):
            add(arr.data, at, e + 1, port_no)
        self.lines += ["var i = 0;", "while i < 32 {",
                       "hub_ports.add(%s, %d, i + 1, %d);" % (arr.name, at, port_no),
                       "i = i + 1;", "}"]

    def check(self, arr):
        """Every word of a slice is what the mirror says (a whole-slice check, no call)."""
        self.lines.append("test.assert(mix(%s) == %d);" % (arr.name, py_mix(arr.data)))
        self.asserts += 1

    def text(self):
        out = ["fn %s() -> [] int {" % self.name]
        if self.decl:
            out.append("region r {")
            out += self.decl
        out += self.lines
        if self.decl:
            out.append("}")
        out.append("return 0;")
        out.append("}")
        return "\n".join(out) + "\n"


def file_text(cases, title):
    head = ("edition 12;\n\nimport std.test;\nimport hub_ports;\n\n"
            "// %s\n\n" % title)
    body = "\n".join(c.text() for c in cases)
    helpers = MIX_CHO + "\n"
    if "noise(" in body:
        helpers += NOISE_CHO + "\n"
    return head + helpers + body


def format_file(path):
    subprocess.run([CANCHO, "fmt", path], env=ENV, check=True, capture_output=True)
    with open(path, "rb") as fh:
        return fh.read()


# ====================================================================================
# Step 01: room, begin
# ====================================================================================


def ex01():
    """The shown examples of step 01."""
    c = Case("test_room_and_begin")
    c.call(room, "room")
    d = c.ints("d", 105, 0)
    c.noise(d, 0, 4)
    c.call(begin, "begin", d, 3)
    c.word(d, 3)
    c.word(d, 4)
    c.word(d, 5)
    c.word(d, 7)
    c.word(d, 100)
    c.call(begin, "begin", d, 8)
    c.call(begin, "begin", d, -1)
    s = c.ints("s", 97, 2)
    c.call(begin, "begin", s, 0)
    c.check(d)
    return [c]


def pr01():
    """The held-out tests of step 01: room, and begin at every place and length."""
    cases = []
    c = Case("test_room_is_98")
    c.call(room, "room")
    cases.append(c)

    c = Case("test_begin_places_inside_the_slice")
    d = c.ints("d", 105, 7)
    for at in [0, 1, 3, 6, 7, 8, 100, -1, -7, MINI, MAXI]:
        c.noise(d, 0, abs(at) % 997 + 1)
        c.call(begin, "begin", d, at)
    cases.append(c)

    c = Case("test_begin_on_short_slices")
    for n in [0, 1, 40, 96, 97]:
        s = c.ints("s%d" % n, n, 5)
        c.call(begin, "begin", s, 0)
        c.call(begin, "begin", s, -1)
    s = c.ints("s98", 98, 5)
    c.call(begin, "begin", s, 0)
    c.call(begin, "begin", s, 1)
    cases.append(c)

    c = Case("test_begin_writes_only_its_block")
    d = c.ints("d", 105, 0)
    c.noise(d, 0, 11)
    c.call(begin, "begin", d, 7)
    c.noise(d, 0, 12)
    c.call(begin, "begin", d, 8)
    c.call(begin, "begin", d, MAXI)
    c.call(begin, "begin", d, MINI)
    cases.append(c)

    c = Case("test_begin_clears_whatever_it_held")
    d = c.ints("d", 105, 0)
    for s in range(0, 60, 7):
        c.noise(d, 3, s)
        c.call(begin, "begin", d, 3)
    c.set(d, 5, MAXI)
    c.set(d, 6, MINI)
    c.set(d, 7, MAXI)
    c.set(d, 4, MINI)
    c.call(begin, "begin", d, 3)
    cases.append(c)
    return cases


# ====================================================================================
# Step 02: add
# ====================================================================================


def ex02():
    """The shown examples of step 02."""
    c = Case("test_add_an_entry")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 5, 7)
    c.word(d, 4)
    c.word(d, 5)
    c.word(d, 6)
    c.word(d, 7)
    c.call(add, "add", d, 3, 5, 7)
    c.call(add, "add", d, 3, 5, 8)
    c.call(add, "add", d, 3, 0, 7)
    c.call(add, "add", d, 3, 64, 7)
    c.call(add, "add", d, 3, 5, 0)
    c.call(add, "add", d, 3, 5, 16)
    c.call(add, "add", d, 8, 5, 7)
    c.loop_add_full(d, 3, 2)
    c.call(add, "add", d, 3, 40, 2)
    c.check(d)
    return [c]


def pr02():
    """The held-out tests of step 02: every refusal in its order, the lowest free entry, the count."""
    cases = []
    c = Case("test_refusals_in_the_rules_order")
    d = c.ints("d", 105, 0)
    c.noise(d, 3, 2)
    for hub in [0, 64, MINI, MAXI, -1, 1, 63]:
        for port_no in [0, 16, 1, 15, MINI]:
            c.call(add, "add", d, 3, hub, port_no)
    for at in [-1, 8, MAXI, MINI]:
        for hub, port_no in [(0, 5), (5, 5), (5, 0)]:
            c.call(add, "add", d, at, hub, port_no)
    cases.append(c)

    c = Case("test_duplicate_is_0_even_when_full")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.loop_add_full(d, 3, 1)
    c.call(add, "add", d, 3, 1, 1)
    c.call(add, "add", d, 3, 32, 1)
    c.call(add, "add", d, 3, 32, 2)
    c.call(add, "add", d, 3, 0, 1)
    c.call(add, "add", d, 3, 1, 0)
    c.call(add, "add", d, 3, 1, 16)
    c.call(add, "add", d, 3, 64, 1)
    cases.append(c)

    c = Case("test_a_free_entry_is_the_lowest_numbered_one")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    for hub in [1, 2, 3, 4, 5]:
        c.call(add, "add", d, 3, hub, 2)
    c.set(d, 8, 0)
    c.call(add, "add", d, 3, 40, 4)
    c.set(d, 5, 0)
    c.set(d, 6, 9)
    c.set(d, 7, 3)
    c.call(add, "add", d, 3, 41, 5)
    c.check(d)
    cases.append(c)

    c = Case("test_negative_keys_are_in_use")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    for e in range(ENTRIES):
        c.set(d, 5 + 3 * e, 0 if e == 20 else 0 - (e + 1))
    c.call(add, "add", d, 3, 7, 3)
    c.call(add, "add", d, 3, 7, 3)
    c.call(add, "add", d, 3, 1, 1)
    cases.append(c)

    c = Case("test_the_count_is_its_old_value_plus_one")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.set(d, 4, -40)
    c.call(add, "add", d, 3, 9, 9)
    c.word(d, 4)
    c.set(d, 4, MINI)
    c.call(add, "add", d, 3, 10, 10)
    c.word(d, 4)
    c.set(d, 4, 0)
    c.call(add, "add", d, 3, 11, 11)
    cases.append(c)

    c = Case("test_hub_and_port_edges")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 1, 1)
    c.call(add, "add", d, 3, 63, 15)
    c.call(add, "add", d, 3, 63, 15)
    c.call(add, "add", d, 3, 1, 15)
    c.call(add, "add", d, 3, 63, 1)
    c.call(add, "add", d, 3, 0, 15)
    c.call(add, "add", d, 3, 64, 1)
    cases.append(c)

    c = Case("test_refused_outside_the_block")
    s = c.ints("s97", 97, 0)
    c.call(add, "add", s, 0, 5, 5)
    c.call(add, "add", s, -1, 5, 5)
    s = c.ints("s98", 98, 0)
    c.call(add, "add", s, 0, 5, 5)
    c.call(add, "add", s, 1, 5, 5)
    d = c.ints("d", 105, 0)
    c.call(add, "add", d, 8, 5, 5)
    c.call(add, "add", d, -1, 5, 5)
    c.call(add, "add", d, MAXI, 5, 5)
    c.call(add, "add", d, MINI, 5, 5)
    c.call(add, "add", d, 7, 5, 5)
    cases.append(c)

    c = Case("test_random_states_against_the_oracle")
    d = c.ints("d", 105, 0)
    for s in [0, 3, 11, 19, 42, 77, 130, 500]:
        c.noise(d, 3, s)
        for hub in [1, 5, 17, 40, 63]:
            for port_no in [1, 2, 8, 15]:
                c.call(add, "add", d, 3, hub, port_no)
    cases.append(c)
    return cases


# ====================================================================================
# Step 03: forget_hub
# ====================================================================================


def ex03():
    """The shown examples of step 03."""
    c = Case("test_forget_a_hub")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 5, 1)
    c.call(add, "add", d, 3, 5, 2)
    c.call(add, "add", d, 3, 6, 1)
    c.call(add, "add", d, 3, 5, 4)
    c.call(forget_hub, "forget_hub", d, 3, 5)
    c.word(d, 4)
    c.word(d, 5)
    c.word(d, 6)
    c.word(d, 7)
    c.call(forget_hub, "forget_hub", d, 3, 5)
    c.call(forget_hub, "forget_hub", d, 3, 0)
    c.call(forget_hub, "forget_hub", d, 3, 64)
    c.call(forget_hub, "forget_hub", d, 8, 6)
    c.call(forget_hub, "forget_hub", d, 3, 6)
    c.word(d, 4)
    c.check(d)
    return [c]


def pr03():
    """The held-out tests of step 03: the refusals, the count, the freeing, the word 1 recount."""
    cases = []
    c = Case("test_refusals_write_nothing")
    d = c.ints("d", 105, 0)
    c.noise(d, 3, 4)
    for hub in [0, 64, MINI, MAXI, -1]:
        c.call(forget_hub, "forget_hub", d, 3, hub)
    for at in [-1, 8, MAXI, MINI]:
        c.call(forget_hub, "forget_hub", d, at, 5)
        c.call(forget_hub, "forget_hub", d, at, 0)
    cases.append(c)

    c = Case("test_word1_is_counted_even_when_nothing_is_freed")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 1, 1)
    c.call(add, "add", d, 3, 2, 2)
    c.call(add, "add", d, 3, 3, 3)
    c.set(d, 4, 1000)
    c.call(forget_hub, "forget_hub", d, 3, 9)
    c.word(d, 4)
    c.set(d, 4, MINI)
    c.call(forget_hub, "forget_hub", d, 3, 63)
    c.word(d, 4)
    cases.append(c)

    c = Case("test_every_entry_with_the_hub_is_freed")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    for e in range(ENTRIES):
        if e < 15:
            c.call(add, "add", d, 3, 7, e % 15 + 1)
        else:
            c.call(add, "add", d, 3, 8, (e - 15) % 15 + 1)
    c.call(forget_hub, "forget_hub", d, 3, 7)
    c.call(forget_hub, "forget_hub", d, 3, 7)
    c.call(forget_hub, "forget_hub", d, 3, 8)
    c.word(d, 4)
    cases.append(c)

    c = Case("test_other_entries_and_words_are_not_written")
    d = c.ints("d", 105, 0)
    for s in [0, 3, 11, 19, 42]:
        c.noise(d, 3, s)
        for hub in [1, 5, 17, 40, 63]:
            c.call(forget_hub, "forget_hub", d, 3, hub)
    cases.append(c)

    c = Case("test_the_cursor_is_never_written")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 9, 1)
    c.call(add, "add", d, 3, 9, 2)
    c.call(add, "add", d, 3, 10, 1)
    c.set(d, 3, 17)
    c.call(forget_hub, "forget_hub", d, 3, 9)
    c.word(d, 3)
    c.set(d, 3, MAXI)
    c.call(forget_hub, "forget_hub", d, 3, 10)
    c.word(d, 3)
    cases.append(c)

    c = Case("test_word1_is_recounted_from_any_old_value")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 2, 1)
    c.call(add, "add", d, 3, 2, 2)
    c.call(add, "add", d, 3, 3, 1)
    c.set(d, 4, MAXI)
    c.call(forget_hub, "forget_hub", d, 3, 2)
    c.word(d, 4)
    cases.append(c)

    c = Case("test_negative_keys_stay_in_the_count")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.set(d, 5, 0 - 5)
    c.set(d, 8, 0 - 1)
    c.call(add, "add", d, 3, 9, 1)
    c.call(forget_hub, "forget_hub", d, 3, 9)
    c.word(d, 4)
    c.call(forget_hub, "forget_hub", d, 3, 0 - 9)
    cases.append(c)

    c = Case("test_hub_edges")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 1, 1)
    c.call(add, "add", d, 3, 63, 15)
    c.call(add, "add", d, 3, 63, 1)
    c.call(forget_hub, "forget_hub", d, 3, 1)
    c.word(d, 4)
    c.call(forget_hub, "forget_hub", d, 3, 63)
    c.word(d, 4)
    c.call(forget_hub, "forget_hub", d, 3, 0)
    c.call(forget_hub, "forget_hub", d, 3, 64)
    cases.append(c)
    return cases


# ====================================================================================
# Step 04: next
# ====================================================================================


def ex04():
    """The shown examples of step 04."""
    c = Case("test_next_walks_the_entries")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 5, 1)
    c.call(add, "add", d, 3, 6, 1)
    c.call(add, "add", d, 3, 7, 1)
    c.call(next_, "next", d, 3)
    c.word(d, 3)
    c.call(next_, "next", d, 3)
    c.call(next_, "next", d, 3)
    c.call(next_, "next", d, 3)
    c.call(forget_hub, "forget_hub", d, 3, 6)
    c.call(next_, "next", d, 3)
    c.call(next_, "next", d, 3)
    c.call(next_, "next", d, 8)
    c.call(next_, "next", d, -1)
    c.set(d, 4, 0)
    c.call(next_, "next", d, 3)
    c.call(begin, "begin", d, 3)
    c.set(d, 4, 2)
    c.call(next_, "next", d, 3)
    c.check(d)
    return [c]


def pr04():
    """The held-out tests of step 04: the cursor walk, its wrap, its range, the freed entries, rule 4."""
    cases = []
    c = Case("test_refusals_write_nothing")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 4, 4)
    c.set(d, 4, 0)
    c.call(next_, "next", d, 3)
    c.set(d, 4, 3)
    c.call(next_, "next", d, 3)
    for at in [-1, 8, MAXI, MINI]:
        c.call(next_, "next", d, at)
    cases.append(c)

    c = Case("test_cursor_outside_0_to_31_is_read_as_0")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.loop_add_full(d, 3, 1)
    for hub in range(2, 32):
        c.call(forget_hub, "forget_hub", d, 3, hub)
    for cur in [-1, 32, MINI, MAXI, 31, 5, 0, 1, 2]:
        c.set(d, 3, cur)
        c.call(next_, "next", d, 3)
    cases.append(c)

    c = Case("test_a_freed_entry_is_skipped_and_negative_keys_count")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.set(d, 5 + 3 * 4, 0 - 3)
    c.set(d, 6 + 3 * 4, 1)
    c.set(d, 5 + 3 * 9, 7)
    c.set(d, 6 + 3 * 9, 2)
    c.set(d, 4, 2)
    for _ in range(4):
        c.call(next_, "next", d, 3)
    c.call(forget_hub, "forget_hub", d, 3, 7)
    for _ in range(3):
        c.call(next_, "next", d, 3)
    cases.append(c)

    c = Case("test_word1_not_0_is_not_checked_against_the_entries")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 12, 3)
    c.set(d, 4, 0 - 3)
    c.call(next_, "next", d, 3)
    c.set(d, 4, 5)
    c.call(next_, "next", d, 3)
    cases.append(c)

    c = Case("test_rule_4_no_entry_in_use_with_word1_not_0")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.set(d, 4, 1)
    c.call(next_, "next", d, 3)
    c.set(d, 4, MINI)
    c.call(next_, "next", d, 3)
    c.set(d, 3, 9)
    c.call(next_, "next", d, 3)
    c.set(d, 4, 0)
    c.call(next_, "next", d, 3)
    cases.append(c)

    c = Case("test_walks_on_noise_against_the_oracle")
    d = c.ints("d", 105, 0)
    for s in [0, 3, 11, 19, 42, 77]:
        c.noise(d, 3, s)
        for _ in range(3):
            c.call(next_, "next", d, 3)
    cases.append(c)
    return cases


# ====================================================================================
# Step 05: hub_of, port_of, moves
# ====================================================================================


def ex05():
    """The shown examples of step 05."""
    c = Case("test_reads_of_an_entry")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 9, 4)
    c.call(add, "add", d, 3, 12, 15)
    c.call(hub_of, "hub_of", d, 3, 0)
    c.call(port_of, "port_of", d, 3, 0)
    c.call(hub_of, "hub_of", d, 3, 2)
    c.call(hub_of, "hub_of", d, 3, 32)
    c.call(port_of, "port_of", d, 3, -1)
    c.call(hub_of, "hub_of", d, 8, 0)
    c.call(moves, "moves", d, 3, 0)
    c.call(moves, "moves", d, 3, 1)
    c.call(moves, "moves", d, 3, 3)
    c.call(moves, "moves", d, 3, 4)
    c.call(moves, "moves", d, 3, -1)
    c.call(moves, "moves", d, 8, 1)
    c.check(d)
    return [c]


def pr05():
    """The held-out tests of step 05: the refusals of the reads, the values of every entry, moves."""
    cases = []
    c = Case("test_hub_of_and_port_of_refusals")
    d = c.ints("d", 105, 0)
    c.noise(d, 3, 9)
    for e in [-1, 32, MAXI, MINI, 0, 31]:
        c.call(hub_of, "hub_of", d, 3, e)
        c.call(port_of, "port_of", d, 3, e)
    for at in [-1, 8, MAXI, MINI]:
        c.call(hub_of, "hub_of", d, at, 0)
        c.call(port_of, "port_of", d, at, 31)
    cases.append(c)

    c = Case("test_every_entry_reads_what_it_holds")
    d = c.ints("d", 105, 0)
    for s in [0, 4, 9]:
        c.noise(d, 3, s)
        for e in range(ENTRIES):
            c.call(hub_of, "hub_of", d, 3, e)
            c.call(port_of, "port_of", d, 3, e)
    cases.append(c)

    c = Case("test_short_slices")
    s97 = c.ints("s97", 97, 0)
    c.call(hub_of, "hub_of", s97, 0, 0)
    c.call(port_of, "port_of", s97, 0, 0)
    s98 = c.ints("s98", 98, 0)
    c.call(hub_of, "hub_of", s98, 0, 0)
    c.call(port_of, "port_of", s98, 0, 31)
    c.call(hub_of, "hub_of", s98, 1, 0)
    c.call(port_of, "port_of", s98, 1, 0)
    cases.append(c)

    c = Case("test_moves_values_and_refusals")
    d = c.ints("d", 105, 0)
    c.noise(d, 3, 5)
    for f in [0, 1, 2, 3, 4, -1, -2, 5, MAXI, MINI]:
        c.call(moves, "moves", d, 3, f)
    for at in [-1, 8, MAXI, MINI]:
        c.call(moves, "moves", d, at, 0)
        c.call(moves, "moves", d, at, 1)
        c.call(moves, "moves", d, at, 4)
    cases.append(c)

    c = Case("test_reads_after_the_earlier_steps")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.loop_add_full(d, 3, 6)
    c.call(forget_hub, "forget_hub", d, 3, 5)
    c.call(next_, "next", d, 3)
    for e in [0, 4, 5, 31]:
        c.call(hub_of, "hub_of", d, 3, e)
        c.call(port_of, "port_of", d, 3, e)
    c.call(moves, "moves", d, 3, 2)
    cases.append(c)
    return cases


# ====================================================================================
# Step 06: answered
# ====================================================================================


def ex06():
    """The shown examples of step 06."""
    c = Case("test_answer_to_an_asked_port")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 9, 4)
    c.call(answered, "answered", d, 3, 0, 1, 0, 0)
    c.call(answered, "answered", d, 3, 0, 1, 0, 1)
    c.call(answered, "answered", d, 3, 0, 0, 0, 1)
    c.call(answered, "answered", d, 3, 0, 3, 1, 1)
    c.call(answered, "answered", d, 3, 1, 3, 1, 1)
    c.call(answered, "answered", d, 3, 0, 65536, 0, 0)
    c.call(answered, "answered", d, 3, 0, 0, 0, 2)
    c.call(answered, "answered", d, 3, 32, 0, 0, 0)
    c.call(answered, "answered", d, 8, 0, 0, 0, 0)
    c.word(d, 7)
    c.check(d)
    return [c]


def pr06():
    """The held-out tests of step 06: every refusal in its order, the whole fate table, the said word."""
    cases = []
    c = Case("test_refusal_order")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 9, 4)
    for at in [3, 8, -1]:
        for e in [0, 1, 32, -1]:
            for holds in [0, 1, 2, -1]:
                c.call(answered, "answered", d, at, e, 1, 0, holds)
    for status, change in [(-1, 0), (0, -1), (65536, 0), (0, 65536), (MAXI, MINI), (1, 0)]:
        for holds in [0, 1, 2]:
            c.call(answered, "answered", d, 3, 0, status, change, holds)
    cases.append(c)

    c = Case("test_holds_and_status_give_every_says_and_fate")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 9, 4)
    for status in [0, 1, 2, 3]:
        for change in [0, 1]:
            for holds in [0, 1]:
                c.call(answered, "answered", d, 3, 0, status, change, holds)
    for status, change in [(65535, 65535), (65534, 2), (4, 65535)]:
        for holds in [0, 1]:
            c.call(answered, "answered", d, 3, 0, status, change, holds)
    cases.append(c)

    c = Case("test_refusals_write_nothing")
    d = c.ints("d", 105, 0)
    for s in [0, 3, 11]:
        c.noise(d, 3, s)
        for e in [0, 5, 31, 32, -1]:
            c.call(answered, "answered", d, 3, e, 1, 1, 1)
            c.call(answered, "answered", d, 3, e, 0, 0, 2)
        c.call(answered, "answered", d, 3, 0, 0 - 1, 0, 0)
        c.call(answered, "answered", d, 8, 0, 1, 0, 0)
    cases.append(c)

    c = Case("test_entry_with_a_negative_key_is_in_use")
    d = c.ints("d", 105, 0)
    c.noise(d, 3, 9)
    c.set(d, 5 + 3 * 7, 0 - 2)
    c.call(answered, "answered", d, 3, 7, 2, 1, 0)
    c.call(answered, "answered", d, 3, 7, 1, 0, 1)
    cases.append(c)

    c = Case("test_a_whole_life_with_the_earlier_functions")
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 9, 4)
    c.call(add, "add", d, 3, 10, 5)
    c.call(next_, "next", d, 3)
    c.call(answered, "answered", d, 3, 0, 1, 0, 0)
    c.call(answered, "answered", d, 3, 0, 1, 0, 0)
    c.call(next_, "next", d, 3)
    c.call(answered, "answered", d, 3, 1, 2, 1, 1)
    c.call(forget_hub, "forget_hub", d, 3, 9)
    c.call(next_, "next", d, 3)
    c.call(answered, "answered", d, 3, 0, 1, 0, 0)
    c.call(hub_of, "hub_of", d, 3, 1)
    c.call(port_of, "port_of", d, 3, 1)
    c.call(moves, "moves", d, 3, 2)
    c.check(d)
    cases.append(c)

    c = Case("test_not_inside_and_short_slices")
    s97 = c.ints("s97", 97, 0)
    c.call(answered, "answered", s97, 0, 0, 1, 0, 0)
    s98 = c.ints("s98", 98, 0)
    c.call(answered, "answered", s98, 0, 0, 1, 0, 0)
    c.call(answered, "answered", s98, 1, 0, 1, 0, 0)
    d = c.ints("d", 105, 0)
    c.call(begin, "begin", d, 3)
    c.call(add, "add", d, 3, 9, 4)
    for at in [-1, 8, MAXI, MINI]:
        c.call(answered, "answered", d, at, 0, 1, 0, 0)
    cases.append(c)
    return cases


# ====================================================================================
# Writing the files: the shown examples into the issues, the held-out tests into proofs
# ====================================================================================

STEPS = {
    "01": (ex01, pr01, "Hub ports step 01: room, begin"),
    "02": (ex02, pr02, "Hub ports step 02: add"),
    "03": (ex03, pr03, "Hub ports step 03: forget_hub"),
    "04": (ex04, pr04, "Hub ports step 04: next"),
    "05": (ex05, pr05, "Hub ports step 05: hub_of, port_of, moves"),
    "06": (ex06, pr06, "Hub ports step 06: answered"),
}

EXAMPLE_NOTE = {
    "01": "The examples of this step are right: they were made by another implementation of the rules above, and\nthe builder writes this file as it stands.",
    "02": "The examples of this step are right: they were made by another implementation of the rules above, and\nthe builder writes this file as it stands.",
    "03": "The examples of this step are right: they were made by another implementation of the rules above, and\nthe builder writes this file as it stands.",
    "04": "The examples of this step are right: they were made by another implementation of the rules above, and\nthe builder writes this file as it stands.",
    "05": "The examples of this step are right: they were made by another implementation of the rules above, and\nthe builder writes this file as it stands.",
    "06": "The examples of this step are right: they were made by another implementation of the rules above, and\nthe builder writes this file as it stands. The run's `in/src/usb_port.cho` is compiled in with it.",
}


def write_step(step):
    ex, pr, title = STEPS[step]
    # the shown examples, as the builder writes them (formatted by the compiler)
    shown = os.path.join(SCRATCH, "tests", "hub_ports_step%s_test.cho" % step)
    with open(shown, "w", newline="\n") as fh:
        fh.write(file_text(ex(), "Shown examples of %s, made by the judge's oracle." % title))
    text = format_file(shown).decode()
    # the held-out test, formatted in the set's proofs
    proof = os.path.join(PROOFS, "hub_ports_proof%s_test.cho" % step)
    with open(proof, "w", newline="\n") as fh:
        fh.write(file_text(pr(), "Held-out test of %s, made by the judge's oracle (the builder never sees it)." % title))
    ptext = format_file(proof)
    # the issue: the request unchanged, then the part beginning with `## The test`
    with open(os.path.join(SPEC, "%s.md" % step), encoding="utf-8") as fh:
        spec = fh.read()
    if not spec.endswith("\n"):
        spec += "\n"
    part = (
        "\n## The test\n\n"
        "Add the file `tests/hub_ports_step%s_test.cho`, new, exactly as below (it is written with `edition 12;`, imports\n"
        "`std.test` and `hub_ports`, and calls only the functions of this step and the ones before it). %s\n\n"
        "Run it as `cancho test --std tests/hub_ports_step%s_test.cho src/hub_ports.cho` (with `src/usb_port.cho` as well\n"
        "where the module imports it). It must pass `cancho fmt --check`.\n\n"
        "```\n%s```\n" % (step, EXAMPLE_NOTE[step], step, text)
    )
    with open(os.path.join(ISSUES, "%s.md" % step), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(spec + part)
    print(step, "shown", len(text.encode()), "bytes; part", len(part.encode()), "bytes; issue",
          len((spec + part).encode()), "bytes; proof", len(ptext), "bytes")


def main():
    for step in STEPS:
        write_step(step)


if __name__ == "__main__":
    main()
