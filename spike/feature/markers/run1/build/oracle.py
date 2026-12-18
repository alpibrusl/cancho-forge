#!/usr/bin/env python3
"""Judge oracle for uvc_check.markers (from request.md only) and test generator."""
import random, os

def markers(pic, n):
    if n < 4 or n > len(pic):
        return -1
    if pic[0] != 255 or pic[1] != 216:
        return -2
    last = -1
    i = n - 2
    while i >= 2:
        if pic[i] == 255 and pic[i + 1] == 217:
            last = i
            break
        i -= 1
    if last < 0:
        return -3
    for k in range(last + 2, n):
        if pic[k] != 0:
            return -3
    return 0

FF, D8, D9 = 255, 216, 217
SOI = [FF, D8]
EOI = [FF, D9]
cases = []  # (comment, bytes, n)

def add(comment, b, n=None):
    cases.append((comment, list(b), len(b) if n is None else n))

# Worked answers of the request
add("worked: FF D8 .. FF D9 00 00 00", SOI + [1, 2, 3] + EOI + [0, 0, 0])
add("worked: FF D8 .. FF D9 00 00 00 (empty middle)", SOI + EOI + [0, 0, 0])
add("worked: FF D8 .. FF D9 00 01", SOI + [1, 2, 3] + EOI + [0, 1])
add("worked: FF D8 00*6 n=8", SOI + [0] * 6, 8)
add("worked: FF D8 FF D9 n=4", SOI + EOI, 4)
add("worked: FF D8 00 00 FF n=5", SOI + [0, 0, FF], 5)
add("worked: 00 D8 FF D9 n=4", [0, D8, FF, D9], 4)
# Present tests of the module (as described in the request)
add("present: FF D8 00 00 FF D9", SOI + [0, 0] + EOI)
add("present: FF D8 00 00 FF D9 n=5", SOI + [0, 0] + EOI, 5)
add("present: corrupt middle", SOI + [99, 99] + EOI)
add("present: bad start 00 D8 00 FF D9", [0, D8, 0, FF, D9])
add("present: four n=5", SOI + EOI, 5)
add("present: four n=3", SOI + EOI, 3)
add("present: four n=-1", SOI + EOI, -1)
# Zero padding of lengths 0..9
for p in range(10):
    add("padding %d zeros" % p, SOI + [5, 6] + EOI + [0] * p)
    add("padding %d zeros, minimal" % p, SOI + EOI + [0] * p)
# Non-zero byte at each position of the padding
for p in range(1, 10):
    for j in range(p):
        for v in (1, FF, D8):
            pad = [0] * p
            pad[j] = v
            add("padding %d, byte %d = %d" % (p, j, v), SOI + [7] + EOI + pad)
# Padding byte FF then D9 is a new last marker (followed by zeros) -> passes
add("pad contains FF D9 then zeros", SOI + EOI + [0, FF, D9, 0, 0])
add("pad contains FF only", SOI + EOI + [0, 0, FF])
add("pad contains D9 only", SOI + EOI + [0, D9, 0])
# No end marker
add("no end: all zeros after SOI", SOI + [0] * 10)
add("no end: D9 FF reversed", SOI + [0, D9, FF, 0])
add("no end: FF D8 at end", SOI + [1, FF, D8])
add("no end: FF FF", SOI + [FF, FF])
add("no end: D9 D9", SOI + [D9, D9])
add("no end: only start n=4", SOI + [0, 0], 4)
add("no end: FF at n-1 only", SOI + [1, 2, 3, FF])
# Middle FF D9 then non-zero then final FF D9 + padding
add("mid EOI, data, EOI, pad", SOI + [1] + EOI + [3, 4] + EOI + [0, 0, 0])
add("mid EOI, data, EOI no pad", SOI + EOI + [3, 4] + EOI)
add("two EOI adjacent + pad", SOI + EOI + EOI + [0, 0])
add("mid EOI, data, no final EOI", SOI + EOI + [3, 4, 0, 0])
add("mid EOI, zeros, junk", SOI + EOI + [0, 0, 1])
# Middle FF D9 followed only by zeros to n
add("mid EOI then zeros to n", SOI + [1, 2] + EOI + [0] * 7)
add("mid EOI then zeros to n (n<len, junk beyond)", SOI + [1, 2] + EOI + [0, 0, 9, 9], 8)
# Overlapping FF FF D9
add("FF FF D9", SOI + [FF, FF, D9, 0])
add("FF D9 D9", SOI + [FF, D9, D9])
# n checks
base = SOI + [1] + EOI + [0, 0, 0]  # len 8
for n in (-5, -1, 0, 1, 2, 3):
    add("n=%d (under 4)" % n, base, n)
add("n = len+1", base, len(base) + 1)
add("n = len+100", base, len(base) + 100)
add("n = len", base, len(base))
for n in range(4, len(base) + 1):
    add("n=%d of base" % n, base, n)
# n < len: bytes beyond n are ignored (non-zero)
tail = SOI + [1] + EOI + [0, 0, 7, FF, 3]
for n in range(4, len(tail) + 1):
    add("n=%d, non-zero beyond" % n, tail, n)
add("n cuts after EOI, junk beyond", SOI + EOI + [5, 5, 5], 4)
add("n cuts EOI in half", SOI + [0] + EOI + [0], 4)
# n=4 exactly variants
add("n=4 FF D8 00 00", SOI + [0, 0], 4)
add("n=4 FF D8 FF D8", SOI + [FF, D8], 4)
add("n=4 FF D8 D9 FF", SOI + [D9, FF], 4)
# Start marker faults
add("start 00 D8", [0, D8] + EOI + [0])
add("start FF 00", [FF, 0] + EOI + [0])
add("start FF D9", [FF, D9] + EOI)
add("start D8 FF", [D8, FF] + EOI)
add("start FE D8", [254, D8] + EOI)
add("start FF D7", [FF, 215] + EOI)
add("start 00 00 no end", [0, 0, 0, 0, 0])
add("start FF D9 FF D9 (FF D9 at 0 is not a start)", [FF, D9, FF, D9])
# Order of checks
add("order: bad start and n=3 -> -1", [0, 0, 0, 0], 3)
add("order: bad start and n>len -> -1", [0, 0, 0, 0], 5)
add("order: bad start and no end -> -2", [0, 0, 1, 2, 3])
add("order: bad start and junk after end -> -2", [0, D8] + EOI + [1])
add("order: bad start, good end -> -2", [FF, 0, 0] + EOI + [0, 0])
add("order: good start, n=2 -> -1", SOI + EOI, 2)
add("order: good start no end, n>len -> -1", SOI + [0, 0], 9)
add("order: start FF D8 only with n=4 out of 4 len 3?", SOI + [FF], 4)

# Pseudo-random set
rng = random.Random(20261207)
alphabet = [0x00, 0xFF, 0xD8, 0xD9, 0x01]
rand_cases = []
for k in range(200):
    L = rng.randint(0, 16)
    b = [rng.choice(alphabet) if rng.random() < 0.9 else rng.randint(0, 255) for _ in range(L)]
    r = rng.random()
    if L >= 2 and r < 0.6:
        b[0], b[1] = FF, D8
    if L >= 4 and rng.random() < 0.5:
        # put an EOI then zero pad
        pos = rng.randint(2, L - 2)
        b[pos], b[pos + 1] = FF, D9
        if rng.random() < 0.6:
            for q in range(pos + 2, L):
                b[q] = 0
    rn = rng.random()
    if rn < 0.7:
        n = L
    elif rn < 0.85:
        n = rng.randint(0, L) if L > 0 else 0
    else:
        n = rng.choice([L + 1, L + 3, -1, -4, 3])
    rand_cases.append(("random %d" % k, b, n))

def lit(v):
    return "(0 - %d)" % (-v) if v < 0 else str(v)

def emit(path):
    all_cases = cases + rand_cases
    skipped = [c for c in all_cases if len(c[1]) == 0]
    use = [c for c in all_cases if len(c[1]) > 0]
    out = ["edition 12;", "", "import std.test;", "import uvc_check;", "",
           "// Generated by oracle.py from request.md. Do not edit by hand.", ""]
    chunk = 50
    nfn = 0
    count = 0
    for s in range(0, len(use), chunk):
        nfn += 1
        out.append("fn test_markers_judge_%02d() -> [] int {" % nfn)
        out.append("    region r {")
        for idx, (comment, b, n) in enumerate(use[s:s + chunk]):
            name = "p%d" % idx
            exp = markers(b, n)
            out.append("        // %s: n=%d -> %d" % (comment, n, exp))
            out.append("        let %s = alloc_slice[r](%d, byte_of(0));" % (name, len(b)))
            for i, v in enumerate(b):
                if v != 0:
                    out.append("        %s[%d] = byte_of(%d);" % (name, i, v))
            out.append("        test.assert(uvc_check.markers(%s, %s) == %s);" % (name, lit(n), lit(exp)))
            count += 1
        out.append("    }")
        out.append("    return 0;")
        out.append("}")
        out.append("")
    with open(path, "w") as f:
        f.write("\n".join(out))
    return count, nfn, len(skipped)

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    c, f, sk = emit(os.path.join(here, "uvc_check_proof01_test.cho"))
    print("asserts=%d functions=%d skipped_len0=%d" % (c, f, sk))
