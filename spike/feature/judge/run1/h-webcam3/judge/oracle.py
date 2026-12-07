#!/usr/bin/env python3
# Judge oracle for module xhci_iso, steps 01-06. Written from spec/0N.md alone.
# Run: python3 judge/oracle.py   -> writes set/proofs/xhci_iso_proof0N_test.cho
import os
import random

M64 = (1 << 64) - 1


def s64(v):
    v &= M64
    return v - (1 << 64) if v >> 63 else v


# ---------------- step 01 ----------------
def slot_size(x):
    if x < 1 or x > 3072:
        return -1
    p = 64
    while p < x:
        p *= 2
    return p


def tds_in_ring(room, slot):
    if room < 0:
        return -1
    if slot < 1:
        return -3
    tds = min(255, room // slot)
    if tds < 2:
        return -2
    return tds


def td_buffer(buffers, slot, i, tds):
    if i < 0 or i > tds - 1:
        return -1
    return s64(buffers + i * slot)


# ---------------- step 02 ----------------
def isoch_trb(o, length, packet, buffer, cycle):
    """o: python list, mutated on success. Returns the answer."""
    if len(o) < 4:
        return -1
    if length < 1 or length > 4096:
        return -2
    if packet < 1 or packet > 1024:
        return -3
    if buffer < 0 or (buffer & 0xffff) + length > 0x10000:
        return -4
    if cycle not in (0, 1):
        return -5
    t = (length + packet - 1) // packet
    o[0] = buffer & 0xffffffff
    o[1] = (buffer >> 32) & 0xffffffff
    o[2] = length & 0x1ffff
    o[3] = s64((1 << 31) | ((t - 1) << 16) | (5 << 10) | (1 << 5) | (1 << 2) | cycle)
    return 0


# ---------------- step 03 ----------------
def iso_endpoint(o, attributes, address, speed, packet, binterval, ring, cycle):
    if len(o) < 5:
        return -1
    if (attributes & 3) != 1:
        return -2
    if ((address >> 7) & 1) == 0:
        return -3
    if speed not in (1, 3):
        return -4
    p = packet & 0x7ff
    if p == 0 or (speed == 1 and p > 1023) or (speed == 3 and p > 1024):
        return -5
    m = (packet >> 11) & 3
    if m == 3 or (speed == 1 and m != 0):
        return -6
    if binterval < 1 or binterval > 16:
        return -7
    if (ring & 15) != 0:
        return -8
    if cycle not in (0, 1):
        return -9
    E = binterval - 1 if speed == 3 else binterval + 2
    x = p * (m + 1)
    o[0] = s64((E << 16) | (((x >> 16) & 255) << 24))
    o[1] = s64((5 << 3) | (m << 8) | (p << 16))
    o[2] = s64((ring & 0xfffffff0) | cycle)
    o[3] = s64((ring >> 32) & 0xffffffff)
    o[4] = s64((x & 0xffff) | ((x & 0xffff) << 16))
    return 0


# ---------------- step 04 ----------------
def stop_endpoint(o, slot, endpoint, cycle):
    if len(o) < 4:
        return -1
    if slot < 1 or slot > 255:
        return -2
    if endpoint < 1 or endpoint > 31:
        return -3
    if cycle not in (0, 1):
        return -4
    o[0] = 0
    o[1] = 0
    o[2] = 0
    o[3] = s64((15 << 10) | (slot << 24) | (endpoint << 16) | cycle)
    return 0


def input_flags(o, dci, drop):
    if dci < 2 or dci > 31:
        return -1
    if drop not in (0, 1):
        return -2
    if len(o) < 2:
        return -3
    o[0] = s64(1 << dci) if drop == 1 else 0
    o[1] = s64(1 | (1 << dci))
    return 0


# ---------------- step 05 ----------------
CODE_KIND = {1: 0, 13: 0, 3: 0, 4: 0, 6: 0, 18: 0, 31: 0, 36: 0,
             23: 1, 15: 2, 14: 2, 26: 3, 27: 3, 28: 3}


def find_td(q, ring, tds):
    for i in range(tds):
        if q == ring + 16 * i:
            return i
    return None


def event_kind(c, r, q, ring, tds, expect, asked, skipping, w):
    if len(w) < 6:
        return -1
    if tds < 2 or tds > 255 or expect < 0 or expect > tds - 1 or asked < 1 or asked > 4096 \
            or skipping not in (0, 1):
        return -2
    if c not in CODE_KIND:
        return -5
    kind = CODE_KIND[c]
    if kind in (0, 3) and find_td(q, ring, tds) is None:
        return -3
    return kind


# ---------------- step 06 ----------------
def event_intervals(c, r, q, ring, tds, expect, asked, skipping, w):
    """Computes everything first; writes only when the answer is not negative."""
    kind = event_kind(c, r, q, ring, tds, expect, asked, skipping, w)
    if kind < 0:
        return kind
    if kind == 1:
        writes = {0: 0, 1: -1, 4: expect, 5: 1}
        ans = 1
    elif kind == 2:
        writes = {0: 0, 1: -1, 4: expect}
        ans = 2
    else:
        i = find_td(q, ring, tds)
        writes = {1: i, 0: (i - expect) % tds}
        if kind == 0:
            if c in (1, 13):
                if r > asked:
                    return -4
                writes[2] = asked - r
                writes[3] = 0
            else:
                writes[2] = 0
                writes[3] = 2
            writes[4] = (i + 1) % tds
            writes[5] = 0
            ans = 0
        else:
            writes[4] = i
            writes[5] = 0
            ans = 3
    for k, v in writes.items():
        w[k] = v
    return ans


# ---------------- test generation ----------------
MODULE = "xhci_iso"


def lit(v):
    return "(0 - %d)" % (-v) if v < 0 else str(v)


class Tests:
    """Collects test functions; each holds at most 60 asserts."""

    def __init__(self, prefix):
        self.prefix = prefix
        self.fns = []
        self.n = 0
        self.total = 0
        self.new()

    def new(self):
        self.fns.append((self.prefix + "_%d" % (len(self.fns) + 1), []))
        self.n = 0

    def _body(self):
        return self.fns[-1][1]

    def _budget(self, k):
        if self.n + k > 60:
            self.new()

    def assert_eq(self, call, expected):
        self._budget(1)
        self._body().append("    test.assert(%s == %s);" % (call, lit(expected)))
        self.n += 1
        self.total += 1

    def raw(self, lines, asserts):
        self._budget(asserts)
        self._body().extend("    " + l for l in lines)
        self.n += asserts
        self.total += asserts

    def render(self):
        out = ["edition 12;", "", "import std.test;", "import %s;" % MODULE, ""]
        for name, lines in self.fns:
            out.append("fn test_%s() -> [] int {" % name)
            out.extend(lines)
            out.append("    return 0;")
            out.append("}")
            out.append("")
        return "\n".join(out) + "\n"


def slice_assert(n, fill, call, ans, expect_words):
    """A region block: call on an n-word slice, the answer, then the words."""
    lines = ["region r {",
             "    let o = alloc_slice[r](%d, %s);" % (n, lit(fill)),
             "    test.assert(%s == %s);" % (call, lit(ans))]
    for k, v in expect_words:
        lines.append("    test.assert(o[%d] == %s);" % (k, lit(v)))
    lines.append("}")
    return lines, 1 + len(expect_words)


def step1(rng):
    t = Tests("step01")
    for x, e in [(128, 128), (800, 1024), (1600, 2048), (3072, 4096), (1, 64),
                 (0, -1), (3073, -1), (0 - 5, -1), (64, 64), (65, 128), (63, 64),
                 (2048, 2048), (2049, 4096), (1024, 1024), (1025, 2048)]:
        t.assert_eq("slot_size(%s)" % lit(x), slot_size(x))
    for _ in range(60):
        x = rng.randint(-100, 3200)
        t.assert_eq("slot_size(%s)" % lit(x), slot_size(x))
    for room, slot in [(-1, 64), (0, 0), (100, 0), (0, 64), (128, 64), (127, 64),
                       (4096, 1024), (300000, 64), (1024, 1024), (1023, 1024),
                       (-1, 0), (0, 1), (-1, -1), (1000000, 1)]:
        t.assert_eq("tds_in_ring(%s, %s)" % (lit(room), lit(slot)), tds_in_ring(room, slot))
    for _ in range(60):
        room = rng.randint(-10, 100000)
        slot = rng.choice([0, 1, 2, 64, 128, 256, 512, 1024, 2048, 4096, -1])
        t.assert_eq("tds_in_ring(%s, %s)" % (lit(room), lit(slot)), tds_in_ring(room, slot))
    for b, s, i, n in [(4096, 64, 0, 4), (4096, 64, 3, 4), (4096, 64, 4, 4),
                       (4096, 64, -1, 4), (0, 1024, 2, 3), (0, 1024, 3, 3),
                       (1000, 64, 0, 0), (1000, 64, 0, -2)]:
        t.assert_eq("td_buffer(%s, %s, %s, %s)" % (lit(b), lit(s), lit(i), lit(n)),
                    td_buffer(b, s, i, n))
    for _ in range(60):
        b = rng.randint(0, 1 << 40)
        s = rng.choice([64, 128, 256, 1024])
        n = rng.randint(-2, 20)
        i = rng.randint(-2, 22)
        t.assert_eq("td_buffer(%s, %s, %s, %s)" % (lit(b), lit(s), lit(i), lit(n)),
                    td_buffer(b, s, i, n))
    return t


def step2(rng):
    t = Tests("step02")
    # worked values (request: buffer 0x1048000, length 800, packet 800, cycle 1; and 3072/1024)
    for ln, pk, bf, cy in [(800, 800, 0x1048000, 1), (3072, 1024, 0x2000, 1)]:
        o = [0, 0, 0, 0]
        ans = isoch_trb(o, ln, pk, bf, cy)
        lines, k = slice_assert(4, 0, "isoch_trb(o, %s, %s, %s, %s)" % (lit(ln), lit(pk), lit(bf), lit(cy)),
                                ans, [(j, o[j]) for j in range(4)])
        t.raw(lines, k)
    # both sides of each bound, and refusal order
    cases = [(0, 800, 0, 1), (4096, 800, 0, 1), (4097, 800, 0, 1), (1, 800, 0, 1),
             (800, 0, 0, 1), (800, 1, 0, 1), (800, 1024, 0, 1), (800, 1025, 0, 1),
             (800, 800, -1, 1), (800, 800, 0xffff, 1), (800, 800, 0x10000 - 800, 1),
             (800, 800, 0x10000 - 799, 1), (800, 800, 0, 0), (800, 800, 0, 2),
             (800, 800, 0, -1), (0, 0, -1, 2), (0, 800, -1, 1), (4097, 0, -1, 1),
             (4096, 1024, 0x10000 - 4096, 1)]
    for n in (0, 1, 3, 4, 5):
        for ln, pk, bf, cy in cases:
            o = [0] * n
            ans = isoch_trb(o, ln, pk, bf, cy)
            words = [(j, o[j]) for j in range(min(n, 4))] if ans == 0 else []
            lines, k = slice_assert(n, 0, "isoch_trb(o, %s, %s, %s, %s)" % (lit(ln), lit(pk), lit(bf), lit(cy)),
                                    ans, words)
            t.raw(lines, k)
    for _ in range(60):
        n = rng.randint(3, 6)
        ln = rng.randint(-2, 4200)
        pk = rng.randint(-2, 1100)
        bf = rng.randint(-2, 1 << 40)
        cy = rng.randint(-1, 2)
        o = [0] * n
        ans = isoch_trb(o, ln, pk, bf, cy)
        words = [(j, o[j]) for j in range(4)] if ans == 0 else []
        lines, k = slice_assert(n, 0, "isoch_trb(o, %s, %s, %s, %s)" % (lit(ln), lit(pk), lit(bf), lit(cy)),
                                ans, words)
        t.raw(lines, k)
    return t


def step3(rng):
    t = Tests("step03")
    # check values from the design's section 4 example are not given in the request text;
    # use the two stated check values for the request's inputs is impossible here, so test
    # the rules only (the inputs of the section 4 example are not in the request).
    def chk(args, n=5, fill=0):
        o = [0] * n
        ans = iso_endpoint(o, *args)
        words = [(j, o[j]) for j in range(min(n, 5))] if ans == 0 else []
        call = "iso_endpoint(o, %s)" % ", ".join(lit(a) for a in args)
        lines, k = slice_assert(n, fill, call, ans, words)
        t.raw(lines, k)

    good = (1, 0x80, 3, 512, 8, 0x1000, 0)   # attributes, address, speed, packet, binterval, ring, cycle
    chk(good)
    chk((1, 0x80, 1, 64, 1, 0x1000, 1))
    # refusals in order, each alone
    refusals = [
        (2, 0x80, 3, 512, 8, 0x1000, 0),        # -2 attributes&3 != 1
        (0, 0x80, 3, 512, 8, 0x1000, 0),        # -2
        (1, 0x00, 3, 512, 8, 0x1000, 0),        # -3 bit7 0
        (1, 0x7f, 3, 512, 8, 0x1000, 0),        # -3
        (1, 0x80, 2, 512, 8, 0x1000, 0),        # -4
        (1, 0x80, 4, 512, 8, 0x1000, 0),        # -4
        (1, 0x80, 3, 0, 8, 0x1000, 0),          # -5 p == 0
        (1, 0x80, 3, 1025, 8, 0x1000, 0),       # -5 speed 3 p>1024 (1025&0x7ff=1025)
        (1, 0x80, 3, 1024, 8, 0x1000, 0),       # ok at boundary
        (1, 0x80, 1, 1024, 8, 0x1000, 0),       # -5 speed1 p>1023
        (1, 0x80, 1, 1023, 8, 0x1000, 0),       # ok at boundary, m 0
        (1, 0x80, 3, 3 << 11, 8, 0x1000, 0),    # -6 m 3
        (1, 0x80, 3, 1 << 11, 8, 0x1000, 0),    # m 1 ok at speed 3
        (1, 0x80, 1, 1 << 11, 8, 0x1000, 0),    # -6 speed 1 m != 0
        (1, 0x80, 3, 512, 0, 0x1000, 0),        # -7
        (1, 0x80, 3, 512, 17, 0x1000, 0),       # -7
        (1, 0x80, 3, 512, 16, 0x1000, 0),       # ok
        (1, 0x80, 3, 512, 8, 0x1001, 0),        # -8
        (1, 0x80, 3, 512, 8, 0x1000, 2),        # -9
        (1, 0x80, 3, 512, 8, 0x1000, -1),       # -9
        # two refusals at once: attributes (-2) before address (-3)
        (2, 0x00, 3, 512, 8, 0x1000, 0),
        # speed (-4) before packet (-5)
        (1, 0x80, 2, 0, 8, 0x1000, 0),
        # packet (-5) before binterval (-7)
        (1, 0x80, 3, 0, 0, 0x1000, 0),
        # binterval (-7) before ring (-8)
        (1, 0x80, 3, 512, 0, 0x1001, 0),
        # ring (-8) before cycle (-9)
        (1, 0x80, 3, 512, 8, 0x1001, 2),
    ]
    for args in refusals:
        chk(args)
    # short slices: len < 5 -> -1 (checked first, even with bad inputs)
    for n in (0, 1, 4):
        chk(good, n=n)
        chk((0, 0, 0, 0, 0, 1, 2), n=n)
    # length checks: exactly 5 ok; more than 5 writes only 5 words
    chk(good, n=5)
    chk(good, n=7, fill=9)
    # both sides of speed-dependent E: speed 1 binterval 1 -> E=3; speed 3 binterval 1 -> E=0
    for bi in (1, 16):
        chk((1, 0x80, 1, 64, bi, 0x1000, 0))
        chk((1, 0x80, 3, 64, bi, 0x1000, 0))
    # large x for the high byte: packet 1024 m 2 at speed 3 -> x = 3072; check word
    chk((1, 0x80, 3, 1024 | (2 << 11), 8, 0x1000, 1))
    chk((1, 0x80, 3, 1023 | (2 << 11), 1, 0xffffffff0, 1))
    # random
    for _ in range(60):
        n = rng.choice([4, 5, 6, 7])
        args = (rng.choice([0, 1, 2, 3, 5]),
                rng.choice([0x00, 0x80, 0xff, 0x7f]),
                rng.choice([0, 1, 2, 3, 4]),
                rng.randint(-1, 4100),
                rng.randint(0, 20),
                rng.randint(0, 0xffffffff) & ~0xf if rng.random() < 0.7 else rng.randint(0, 0xffff),
                rng.choice([0, 1, 2]))
        chk(args, n=n)
    return t
