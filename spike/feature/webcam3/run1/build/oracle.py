#!/usr/bin/env python3
"""The judge's second implementation of xhci_iso (requests 01-06), and the writer of the held-out proofs.

Every function below is written from the words of judge/requests/NN.md alone. Slices are Python lists; a slice
handed in is filled with the sentinel 777, so a refusal can be seen to write nothing.

Running this script:
  1. asserts every example the requests give, and the design's worked values (see WORKED below);
  2. writes judge/proofs/xhci_iso_proofNN_test.cho for NN = 01..06. Every expected number in them comes from here.

Usage: python3 oracle.py
"""
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
PROOFS = os.path.join(HERE, "proofs")
S = 777  # sentinel


# ---------------------------------------------------------------- step 01
def slot_size(x):
    if x < 1 or x > 3072:
        return -1
    s = 1
    while s < x:
        s *= 2
    return max(s, 64)


def tds_in_ring(room, slot):
    if room < 0:
        return -1
    if slot < 1:
        return -3
    tds = min(255, room // slot)  # room >= 0, slot >= 1: floor == truncation
    if tds < 2:
        return -2
    return tds


def td_buffer(buffers, slot, i, tds):
    if i < 0 or i > tds - 1:
        return -1
    return buffers + i * slot


# ---------------------------------------------------------------- step 02
def isoch_trb(o, length, packet, buffer, cycle):
    if len(o) < 4:
        return -1
    if not (1 <= length <= 4096):
        return -2
    if not (1 <= packet <= 1024):
        return -3
    if buffer < 0 or (buffer & 0xffff) + length > 0x10000:
        return -4
    if cycle not in (0, 1):
        return -5
    t = (length + packet - 1) // packet
    o[0] = buffer & 0xffffffff
    o[1] = (buffer >> 32) & 0xffffffff
    o[2] = length & 0x1ffff
    o[3] = (1 << 31) | ((t - 1) << 16) | (5 << 10) | (1 << 5) | (1 << 2) | cycle
    return 0


# ---------------------------------------------------------------- step 03
def iso_endpoint(o, attributes, address, speed, packet, binterval, ring, cycle):
    if len(o) < 5:
        return -1
    if attributes & 3 != 1:
        return -2
    if (address >> 7) & 1 == 0:
        return -3
    if speed not in (1, 3):
        return -4
    p = packet & 0x7ff
    if p == 0 or (speed == 1 and p > 1023) or (speed == 3 and p > 1024):
        return -5
    m = (packet >> 11) & 3
    if m == 3 or (speed == 1 and m != 0):
        return -6
    if not (1 <= binterval <= 16):
        return -7
    if ring & 15 != 0:
        return -8
    if cycle not in (0, 1):
        return -9
    E = binterval - 1 if speed == 3 else binterval + 2
    x = p * (m + 1)
    o[0] = (E << 16) | (((x >> 16) & 255) << 24)
    o[1] = (5 << 3) | (m << 8) | (p << 16)
    o[2] = (ring & 0xfffffff0) | cycle
    o[3] = (ring >> 32) & 0xffffffff
    o[4] = (x & 0xffff) | ((x & 0xffff) << 16)
    return 0


# ---------------------------------------------------------------- step 04
def stop_endpoint(o, slot, endpoint, cycle):
    if len(o) < 4:
        return -1
    if not (1 <= slot <= 255):
        return -2
    if not (1 <= endpoint <= 31):
        return -3
    if cycle not in (0, 1):
        return -4
    o[0] = 0
    o[1] = 0
    o[2] = 0
    o[3] = (15 << 10) | (slot << 24) | (endpoint << 16) | cycle
    return 0


def input_flags(o, dci, drop):
    if not (2 <= dci <= 31):
        return -1
    if drop not in (0, 1):
        return -2
    if len(o) < 2:
        return -3
    o[0] = (1 << dci) if drop == 1 else 0
    o[1] = 1 | (1 << dci)
    return 0


# ---------------------------------------------------------------- step 05
TABLE = {1: 0, 13: 0, 3: 0, 4: 0, 6: 0, 18: 0, 31: 0, 36: 0, 23: 1, 15: 2, 14: 2, 26: 3, 27: 3, 28: 3}


def find_i(q, ring, tds):
    for i in range(0, tds):
        if q == ring + 16 * i:
            return i
    return None


def event_kind(c, r, q, ring, tds, expect, asked, skipping, w):
    if len(w) < 6:
        return -1
    if not (2 <= tds <= 255) or not (0 <= expect <= tds - 1) or not (1 <= asked <= 4096) or skipping not in (0, 1):
        return -2
    if c not in TABLE:
        return -5
    k = TABLE[c]
    if k in (0, 3) and find_i(q, ring, tds) is None:
        return -3
    return k


# ---------------------------------------------------------------- step 06
def event_intervals(c, r, q, ring, tds, expect, asked, skipping, w):
    k = event_kind(c, r, q, ring, tds, expect, asked, skipping, list(w))
    if k < 0:
        return k
    if k == 1:
        w[0] = 0; w[1] = -1; w[4] = expect; w[5] = 1
        return 1
    if k == 2:
        w[0] = 0; w[1] = -1; w[4] = expect
        return 2
    i = find_i(q, ring, tds)
    if k == 0 and c in (1, 13) and r > asked:
        return -4
    new = list(w)
    new[1] = i
    new[0] = (i - expect) % tds  # Python % on a positive tds is in 0..tds-1
    new[4] = (i + 1) % tds if k == 0 else i
    new[5] = 0
    if k == 0:
        if c in (1, 13):
            new[2] = asked - r
            new[3] = 0
        else:
            new[2] = 0
            new[3] = 2
    w[:] = new
    return 0 if k == 0 else 3


def sl(n):
    return [S] * n


# ---------------------------------------------------------------- the requests' examples
def check_examples():
    for x, want in [(128, 128), (800, 1024), (1600, 2048), (3072, 4096), (1, 64)]:
        assert slot_size(x) == want
    o = sl(4)
    assert isoch_trb(o, 800, 800, 0x1048000, 1) == 0
    assert o == [0x1048000, 0, 800, 0x80001425]
    o = sl(4)
    assert isoch_trb(o, 3072, 1024, 0x1048000, 1) == 0 and o[3] == 0x80021425
    # step 06 examples
    R = 0x1000
    w = sl(6); assert event_intervals(1, 0, R + 16 * 5, R, 8, 2, 800, 0, w) == 0 and w == [3, 5, 800, 0, 6, 0]
    w = sl(6); assert event_intervals(13, 100, R + 16 * 3, R, 8, 2, 800, 0, w) == 0 and w == [1, 3, 700, 0, 4, 0]
    w = sl(6); assert event_intervals(13, 900, R + 16 * 3, R, 8, 2, 800, 0, w) == -4 and w == sl(6)
    w = sl(6); assert event_intervals(26, 0, R, R, 8, 2, 800, 0, w) == 3 and w == [6, 0, S, S, 0, 0]
    w = sl(6); assert event_intervals(23, 0, 0, R, 8, 2, 800, 0, w) == 1 and w == [0, -1, S, S, 2, 1]
    w = sl(6); assert event_intervals(15, 0, 0, R, 8, 2, 800, 0, w) == 2 and w == [0, -1, S, S, 2, S]


# The design's worked values given to the judge, with the inputs the judge was told. attributes and address are
# not given; 0x05 (isochronous) and 0x81 (IN) are taken, and the words do not depend on them.
WORKED = []


def check_worked():
    o = sl(5)
    a = iso_endpoint(o, 0x05, 0x81, 3, 0x320, 1, 0x1050000, 1)
    WORKED.append(("iso_endpoint wMaxPacketSize 0x320 words", [0x0, 0x03200028, 0x1050001, 0x0, 0x03200320], o, a))
    o = sl(5)
    a = iso_endpoint(o, 0x05, 0x81, 3, 0x1400, 1, 0x1050000, 1)
    WORKED.append(("iso_endpoint wMaxPacketSize 0x1400 words 1,4", [0x04000228, 0x0c000c00], [o[1], o[4]], a))
    o = sl(4)
    a = isoch_trb(o, 800, 800, 0x1048000, 1)
    WORKED.append(("isoch_trb 800/800 dword 3", [0x80001425], [o[3]], a))
    o = sl(4)
    a = isoch_trb(o, 3072, 1024, 0x1048000, 1)
    WORKED.append(("isoch_trb 3072/1024 dword 3", [0x80021425], [o[3]], a))
    for name, want, got, a in WORKED:
        print("worked: %-45s %s" % (name, "AGREES" if (a == 0 and want == got) else "DIFFERS %r vs %r" % (got, want)))


# ---------------------------------------------------------------- writing cancho
def lit(v):
    return "(0 - %d)" % -v if v < 0 else "%d" % v


HEAD = """edition 12;

import std.test;
import xhci_iso;

// Held-out test of step %s (xhci_iso). Written by judge/oracle.py from judge/requests/%s.md: every expected
// number here is that script's answer. Slices are filled with the sentinel 777.
"""


def chunks(lines, name, per=150):
    out = []
    for k in range(0, len(lines), per):
        out.append("fn test_%s_%d() -> [] int {\n%s\n    return 0;\n}\n" % (name, k // per + 1, "\n".join(lines[k:k + per])))
    return out


def word_checks(n):
    return "\n".join("        if size > %d {\n            test.assert(o[%d] == w%d);\n        }" % (k, k, k) for k in range(n))


def helper(fname, call, params, nwords, slot_name="o"):
    ws = ", ".join("w%d: int" % k for k in range(nwords))
    return """fn {f}(size: int, {params}, want: int, {ws}) -> [] int {{
    region r {{
        let o = alloc_slice[r](size, 777);
        test.assert(xhci_iso.{call} == want);
{checks}
    }}
    return 0;
}}
""".format(f=fname, params=params, ws=ws, call=call, checks=word_checks(nwords))


def emit(path, step, parts):
    text = (HEAD % (step, step)) + "\n" + "\n".join(parts)
    with open(path, "w") as f:
        f.write(text)
    n = text.count("\n")
    assert n < 2000, (path, n)
    return n


COUNTS = {}


def proof01():
    lines_s, lines_t, lines_b = [], [], []
    xs = sorted({-(1 << 40), -100, -1, 0, 1, 2, 3, 31, 32, 33, 63, 64, 65, 100, 127, 128, 129, 255, 256, 257, 511, 512,
                 513, 800, 1000, 1023, 1024, 1025, 1500, 1600, 2047, 2048, 2049, 3000, 3071, 3072, 3073, 4095, 4096, 4097,
                 10000, 1 << 40})
    for x in xs:
        lines_s.append("    test.assert(xhci_iso.slot_size(%s) == %s);" % (lit(x), lit(slot_size(x))))
    rooms = [-(1 << 40), -1, 0, 1, 63, 64, 127, 128, 129, 1023, 1024, 2047, 2048, 4095, 4096, 8192, 16320, 16383, 16384,
             65280, 65535, 65536, 261120, 261119, 1044480, 1044479, 1048576, 1 << 40]
    slots = [-(1 << 40), -1, 0, 1, 2, 64, 100, 128, 1024, 4096]
    for room in rooms:
        for slot in slots:
            lines_t.append("    test.assert(xhci_iso.tds_in_ring(%s, %s) == %s);" % (lit(room), lit(slot), lit(tds_in_ring(room, slot))))
    for buffers in [0, 0x1048000]:
        for slot in [64, 1024, 4096, 100, 0, -64]:
            for tds in [-1, 0, 1, 2, 8, 255]:
                for i in sorted({-(1 << 40), -1, 0, 1, tds - 2, tds - 1, tds, tds + 1, 254, 255, 256}):
                    lines_b.append("    test.assert(xhci_iso.td_buffer(%s, %s, %s, %s) == %s);" % (
                        lit(buffers), lit(slot), lit(i), lit(tds), lit(td_buffer(buffers, slot, i, tds))))
    # explicit order checks of tds_in_ring (both refusals met: room's comes first)
    lines_t.append("    test.assert(xhci_iso.tds_in_ring((0 - 1), 0) == (0 - 1));")
    lines_t.append("    test.assert(xhci_iso.tds_in_ring(0, 0) == (0 - 3));")
    COUNTS["01"] = {"slot_size": len(lines_s), "tds_in_ring": len(lines_t), "td_buffer": len(lines_b)}
    parts = chunks(lines_s, "slot_size") + chunks(lines_t, "tds_in_ring") + chunks(lines_b, "td_buffer")
    return emit(os.path.join(PROOFS, "xhci_iso_proof01_test.cho"), "01", parts)


def case_line(fname, size, args, want, words, nwords):
    words = (words + [S] * nwords)[:nwords]
    return "    %s(%s, %s, %s, %s);" % (fname, lit(size), ", ".join(lit(a) for a in args), lit(want), ", ".join(lit(v) for v in words))


def proof02(rng):
    cases = set()
    L = [-1, 0, 1, 2, 799, 800, 1023, 1024, 1025, 3072, 4095, 4096, 4097]
    P = [-1, 0, 1, 2, 800, 1023, 1024, 1025]
    B = [-1, -(1 << 40), 0, 0x1048000, 0xf000, 0xf001, 0xfff0, 0xffff, 0x10000, 0x12345678000, (1 << 40) + 0xf800, 0x7fff_0000_0000_0000 >> 4]
    C = [-1, 0, 1, 2]
    Z = [3, 4, 5]
    base = (4, 800, 800, 0x1048000, 1)
    for i, vals in enumerate([Z, L, P, B, C]):
        for v in vals:
            c = list(base); c[i] = v; cases.add(tuple(c))
    for z in [4, 5]:
        for l in L:
            for p in P:
                cases.add((z, l, p, 0x1048000, 1))
        for l in L:
            for b in B:
                cases.add((z, l, 512, b, 0))
    # the -4 sum edge: (buffer & 0xffff) + length == 0x10000 accepted, one more refused
    for l in [1, 800, 3072, 4096]:
        for b in [0x10000 - l, 0x10000 - l + 1, (5 << 32) + 0x10000 - l, (5 << 32) + 0x10000 - l + 1]:
            cases.add((5, l, 1024, b, 1))
    allc = [(z, l, p, b, c) for z in Z for l in L for p in P for b in B for c in C]
    for c in rng.sample(allc, 500):
        cases.add(c)
    lines = []
    ex = [(4, 800, 800, 0x1048000, 1), (4, 3072, 1024, 0x1048000, 1)]
    for c in ex + sorted(cases - set(ex)):
        o = sl(c[0])
        a = isoch_trb(o, *c[1:])
        lines.append(case_line("trb", c[0], c[1:], a, o, 5))
    COUNTS["02"] = {"isoch_trb": len(lines)}
    parts = [helper("trb", "isoch_trb(o, length, packet, buffer, cycle)", "length: int, packet: int, buffer: int, cycle: int", 5)]
    parts += chunks(lines, "isoch_trb")
    return emit(os.path.join(PROOFS, "xhci_iso_proof02_test.cho"), "02", parts)


def proof03(rng):
    A = [0, 1, 2, 3, 5, 0x0d, 0x25, 0x101, -3]
    AD = [0x81, 0x01, 0x80, 0x7f, 0xff, 0x181, 0x100]
    SP = [0, 1, 2, 3, 4]
    PK = [0, 1, 0x3ff, 0x400, 0x401, 0x7ff, 0x800, 0x801, 0xc00, 0x1001, 0x1400, 0x1401, 0x1801, 0x1c00, 0x320, 0x8320, 0x9400]
    BI = [0, 1, 2, 15, 16, 17]
    RG = [0x1050000, 0x1050008, 0x1050001, 0x105000f, 0, 0x123456789a0, 0xffffffff0, 0x100000000]
    CY = [-1, 0, 1, 2]
    Z = [4, 5, 6]
    base = (5, 0x05, 0x81, 3, 0x320, 1, 0x1050000, 1)
    cases = set()
    for i, vals in enumerate([Z, A, AD, SP, PK, BI, RG, CY]):
        for v in vals:
            c = list(base); c[i] = v; cases.add(tuple(c))
    for sp in SP:
        for pk in PK:
            for bi in BI:
                cases.add((5, 0x01, 0x81, sp, pk, bi, 0x1050000, 0))
    for sp in [1, 3]:
        for rg in RG:
            for cy in CY:
                cases.add((6, 0x05, 0x82, sp, 0x200, 4, rg, cy))
    allc = [(z, a, ad, sp, pk, bi, rg, cy) for z in Z for a in A for ad in AD for sp in SP for pk in PK for bi in BI
            for rg in RG for cy in CY]
    for c in rng.sample(allc, 500):
        cases.add(c)
    ex = [(5, 0x05, 0x81, 3, 0x320, 1, 0x1050000, 1), (5, 0x05, 0x81, 3, 0x1400, 1, 0x1050000, 1)]
    lines = []
    for c in ex + sorted(cases - set(ex)):
        o = sl(c[0])
        a = iso_endpoint(o, *c[1:])
        lines.append(case_line("ep", c[0], c[1:], a, o, 6))
    COUNTS["03"] = {"iso_endpoint": len(lines)}
    parts = [helper("ep", "iso_endpoint(o, attributes, address, speed, packet, binterval, ring, cycle)",
                    "attributes: int, address: int, speed: int, packet: int, binterval: int, ring: int, cycle: int", 6)]
    parts += chunks(lines, "iso_endpoint")
    return emit(os.path.join(PROOFS, "xhci_iso_proof03_test.cho"), "03", parts)


def proof04():
    ls, lf = [], []
    for z in [3, 4, 5]:
        for slot in [-1, 0, 1, 2, 128, 254, 255, 256]:
            for ep in [-1, 0, 1, 2, 30, 31, 32]:
                for cy in [-1, 0, 1, 2]:
                    o = sl(z)
                    a = stop_endpoint(o, slot, ep, cy)
                    ls.append(case_line("stop", z, (slot, ep, cy), a, o, 5))
    for z in [0, 1, 2, 3]:
        for dci in [-1, 0, 1, 2, 3, 16, 30, 31, 32, 63]:
            for drop in [-1, 0, 1, 2]:
                o = sl(z)
                a = input_flags(o, dci, drop)
                lf.append(case_line("flags", z, (dci, drop), a, o, 3))
    COUNTS["04"] = {"stop_endpoint": len(ls), "input_flags": len(lf)}
    parts = [helper("stop", "stop_endpoint(o, slot, endpoint, cycle)", "slot: int, endpoint: int, cycle: int", 5),
             helper("flags", "input_flags(o, dci, drop)", "dci: int, drop: int", 3)]
    parts += chunks(ls, "stop_endpoint") + chunks(lf, "input_flags")
    return emit(os.path.join(PROOFS, "xhci_iso_proof04_test.cho"), "04", parts)


EV_PARAMS = "c: int, r: int, q: int, ring: int, tds: int, expect: int, asked: int, skipping: int"


def ev_cases(rng, n_random):
    cases = set()
    codes = list(range(0, 41)) + [255, -1, 1000]
    R = 0x1000
    # every code, a valid call, with a named TD, a bad pointer, and the TD at both ends
    for c in codes:
        for q in [R + 16 * 5, R + 8, R + 16 * 8, R - 16, R, R + 16 * 7, 0]:
            cases.add((6, c, 0, q, R, 8, 2, 800, 0))
    # the request's examples
    ex = [(6, 1, 0, R + 80, R, 8, 2, 800, 0), (6, 13, 100, R + 48, R, 8, 2, 800, 0), (6, 13, 900, R + 48, R, 8, 2, 800, 0),
          (6, 26, 0, R, R, 8, 2, 800, 0), (6, 23, 0, 0, R, 8, 2, 800, 0), (6, 15, 0, 0, R, 8, 2, 800, 0)]
    for e in ex:
        cases.add(e)
    # one-at-a-time sweeps from a valid base
    base = [6, 1, 100, R + 16 * 3, R, 8, 2, 800, 0]
    sweeps = {0: [0, 5, 6, 7], 2: [-1, 0, 799, 800, 801, 4096, 5000], 4: [0, 0x2000, R + 16], 5: [-1, 0, 1, 2, 3, 8, 254, 255, 256],
              6: [-1, 0, 1, 7, 8], 7: [-1, 0, 1, 799, 4096, 4097], 8: [-1, 0, 1, 2]}
    for i, vals in sweeps.items():
        for v in vals:
            for c in [1, 13, 4, 23, 14, 27, 99]:
                cc = list(base); cc[i] = v; cc[1] = c; cases.add(tuple(cc))
    # the TD search at the edges for each tds, kinds 0 and 3, and the wrap of w[0]/w[4]
    for tds in [2, 3, 8, 255]:
        for i in sorted({-1, 0, 1, tds - 1, tds}):
            for ex_ in sorted({0, tds - 1, min(2, tds - 1)}):
                for c in [1, 6, 26]:
                    cases.add((6, c, 0, R + 16 * i, R, tds, ex_, 4096, 1))
    # r against asked, codes 1 and 13 (-4), and other codes (no check)
    for c in [1, 13, 3, 31, 36, 28]:
        for r in [-5, 0, 1, 799, 800, 801]:
            cases.add((6, c, r, R + 32, R, 8, 2, 800, 1))
    # random cross product
    Z = [5, 6, 7]
    C = [1, 13, 3, 4, 6, 18, 31, 36, 23, 15, 14, 26, 27, 28, 0, 2, 5, 24, 99]
    RR = [-1, 0, 100, 800, 801, 4096, 5000]
    T = [1, 2, 3, 8, 255, 256]
    E = [-1, 0, 1, 2, 7, 254, 255]
    AS = [0, 1, 800, 4096, 4097]
    SK = [-1, 0, 1, 2]
    RINGS = [0x1000, 0, 0x123456780]
    for _ in range(n_random):
        tds = rng.choice(T)
        ring = rng.choice(RINGS)
        i = rng.choice([-1, 0, 1, 3, 7, tds - 1, tds, 254])
        q = rng.choice([ring + 16 * i, ring + 16 * i + 4])
        cases.add((rng.choice(Z), rng.choice(C), rng.choice(RR), q, ring, tds, rng.choice(E), rng.choice(AS), rng.choice(SK)))
    return ex, cases


def proof05(rng):
    ex, cases = ev_cases(rng, 700)
    lines = []
    for c in sorted(cases):
        w = sl(c[0])
        a = event_kind(*c[1:], w)
        assert w == sl(c[0])
        lines.append(case_line("kind", c[0], c[1:], a, w, 7))
    COUNTS["05"] = {"event_kind": len(lines)}
    parts = [helper("kind", "event_kind(c, r, q, ring, tds, expect, asked, skipping, o)", EV_PARAMS, 7)]
    parts += chunks(lines, "event_kind")
    return emit(os.path.join(PROOFS, "xhci_iso_proof05_test.cho"), "05", parts)


def proof06(rng):
    ex, cases = ev_cases(rng, 700)
    lines = []
    for c in ex + sorted(cases - set(ex)):
        w = sl(c[0])
        a = event_intervals(*c[1:], w)
        lines.append(case_line("iv", c[0], c[1:], a, w, 7))
    COUNTS["06"] = {"event_intervals": len(lines)}
    parts = [helper("iv", "event_intervals(c, r, q, ring, tds, expect, asked, skipping, o)", EV_PARAMS, 7)]
    parts += chunks(lines, "event_intervals")
    return emit(os.path.join(PROOFS, "xhci_iso_proof06_test.cho"), "06", parts)


def main():
    check_examples()
    check_worked()
    os.makedirs(PROOFS, exist_ok=True)
    rng = random.Random(20261206)
    for name, fn in [("01", proof01), ("02", lambda: proof02(rng)), ("03", lambda: proof03(rng)), ("04", proof04),
                     ("05", lambda: proof05(rng)), ("06", lambda: proof06(rng))]:
        n = fn()
        print("proof %s: %d lines, cases %s" % (name, n, COUNTS[name]))


if __name__ == "__main__":
    main()
