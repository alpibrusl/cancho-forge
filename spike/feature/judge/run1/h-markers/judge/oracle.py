#!/usr/bin/env python3
# Held-out test oracle and generator for the JUDGE stage.
# Step 01: uvc_check.markers (changed by spec/01.md). The builder never sees this file.
# Run: python3 judge/oracle.py   -> writes set/proofs/uvc_check_proof01_test.cho
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROOFS = os.path.join(ROOT, "set", "proofs")


def markers(pic, n):
    """Oracle for uvc_check.markers, from spec/01.md, checks in the stated order."""
    # 1. n under 4, or over len(pic): -1
    if n < 4 or n > len(pic):
        return -1
    # 2. pic[0] not 255 or pic[1] not 216: -2
    if pic[0] != 255 or pic[1] != 216:
        return -2
    # 3. last i with 2 <= i <= n-2 and pic[i]==255, pic[i+1]==217; searched from n-2 downward
    i = n - 2
    found = -1
    while i >= 2:
        if pic[i] == 255 and pic[i + 1] == 217:
            found = i
            break
        i -= 1
    if found < 0:
        return -3
    # 4. any byte at found+2 .. n-1 not zero: -3
    for j in range(found + 2, n):
        if pic[j] != 0:
            return -3
    # 5. otherwise 0
    return 0


def fmt_int(v):
    return "(0 - %d)" % (-v) if v < 0 else str(v)


class Case:
    def __init__(self, pic, n):
        self.pic = list(pic)
        self.n = n

    def expected(self):
        return markers(self.pic, self.n)


def worked_cases():
    cases = []
    cases.append(Case([255, 216, 1, 2, 3, 255, 217, 0, 0, 0], 10))   # 0 (padding)
    cases.append(Case([255, 216, 1, 2, 3, 255, 217, 0, 1], 9))       # -3 (non-zero after)
    cases.append(Case([255, 216, 0, 0, 0, 0, 0, 0], 8))              # -3 (no FF D9)
    cases.append(Case([255, 216, 255, 217], 4))                      # 0 (no padding)
    cases.append(Case([255, 216, 0, 0, 255], 5))                     # -3
    cases.append(Case([0, 216, 255, 217], 4))                        # -2
    return cases


def bounds_cases():
    cases = []
    base = [255, 216, 255, 217, 0, 0, 0, 0]
    for n in [-1, 0, 1, 2, 3, 4, 5, 8, 9]:                           # both sides of n < 4 and n > len
        cases.append(Case(base, n))
    cases.append(Case([254, 216, 255, 217], 4))                      # start FF not 255
    cases.append(Case([255, 215, 255, 217], 4))                      # start D8 not 216
    cases.append(Case([255, 217, 255, 217], 4))
    cases.append(Case([216, 255, 255, 217], 4))
    cases.append(Case([255, 216, 0, 255, 217], 5))                   # FF D9 at n-3 .. n-2 (i = 3)
    cases.append(Case([255, 216, 0, 255, 217, 0], 6))                # i = 3, padding 1
    cases.append(Case([255, 216, 0, 0, 255, 217, 0], 7))             # i = 4
    cases.append(Case([255, 216, 255, 0, 0, 0], 6))                  # FF at 2 not followed by D9
    cases.append(Case([255, 216, 255, 217, 1], 5))                   # i = 2, byte n-1 non-zero
    cases.append(Case([255, 216, 255, 217, 0, 1, 0], 7))             # non-zero in padding
    cases.append(Case([255, 216, 0, 0, 0, 0], 6))                    # no end marker
    cases.append(Case([255, 216, 0, 255, 217, 0, 0, 0], 4))          # n=4 ends before FF D9
    cases.append(Case([255, 216, 255, 217], 3))                      # n=3 under 4
    return cases


def order_cases():
    cases = []
    cases.append(Case([0, 0, 0, 0], 5))           # n over len and bad start: -1 first
    cases.append(Case([0, 0, 0, 0], 3))           # n under 4 and bad start: -1 first
    cases.append(Case([0, 0, 0, 0], 4))           # bad start and no end: -2 first
    cases.append(Case([255, 216, 0, 0], 4))       # no end marker only: -3
    cases.append(Case([255, 216, 255, 217, 9, 0], 6))  # end marker, non-zero after: -3
    return cases


def padding_cases(rng):
    cases = []
    for length in range(4, 40):
        body = [rng.randrange(0, 256) for _ in range(length)]
        body[0] = 255
        body[1] = 216
        pad = rng.randrange(0, 9)
        hi = length - 2 - pad
        if hi < 2:
            continue
        p = rng.randrange(2, hi + 1)
        for j in range(2, length - 1):                # no earlier FF D9 disturbs the picture
            if body[j] == 255 and body[j + 1] == 217:
                body[j] = 0
        body[p] = 255
        body[p + 1] = 217
        for j in range(p + 2, length):
            body[j] = 0
        cases.append(Case(body, length))
        if p + 2 < length:
            b2 = list(body)
            k = rng.randrange(p + 2, length)
            b2[k] = rng.randrange(1, 256)
            cases.append(Case(b2, length))
    return cases


def random_cases(rng, count=80):
    cases = []
    for _ in range(count):
        length = rng.randrange(0, 20)
        pic = []
        for _ in range(length):
            pic.append(rng.choice([0, 255, 216, 217, rng.randrange(0, 256)]))
        n = rng.randrange(-2, length + 3)
        cases.append(Case(pic, n))
    return cases


def region_block(k, case):
    lines = []
    lines.append("    region r%d {" % k)
    lines.append("        let s = alloc_slice[r%d](%d, byte_of(0));" % (k, len(case.pic)))
    for j, b in enumerate(case.pic):
        if b != 0:
            lines.append("        s[%d] = byte_of(%d);" % (j, b))
    lines.append("        test.assert(uvc_check.markers(s, %s) == %s);"
                 % (fmt_int(case.n), fmt_int(case.expected())))
    lines.append("    }")
    return lines


def emit_functions(cases_by_name):
    out = []
    for name in cases_by_name:
        cases = cases_by_name[name]
        chunks = [cases[i:i + 50] for i in range(0, len(cases), 50)]
        for ci, chunk in enumerate(chunks):
            fname = name if ci == 0 else "%s_%d" % (name, ci)
            out.append("fn %s() -> [] int {" % fname)
            k = 0
            for case in chunk:
                out.extend(region_block(k, case))
                k += 1
            out.append("    return 0;")
            out.append("}")
            out.append("")
    return out


def build():
    rng = random.Random(1)
    cases_by_name = {
        "test_markers_worked_answers": worked_cases(),
        "test_markers_bounds_and_comparisons": bounds_cases(),
        "test_markers_refusal_order": order_cases(),
        "test_markers_zero_padding": padding_cases(rng),
        "test_markers_random_inputs": random_cases(rng, 80),
    }
    lines = []
    lines.append("edition 12;")
    lines.append("")
    lines.append("import std.test;")
    lines.append("import uvc_check;")
    lines.append("")
    lines.append("// Held-out examples of screen step 01 (uvc_check.markers), made by oracle.py. The builder never sees this file.")
    lines.append("")
    lines.extend(emit_functions(cases_by_name))
    return "\n".join(lines) + "\n"


def main():
    os.makedirs(PROOFS, exist_ok=True)
    text = build()
    path = os.path.join(PROOFS, "uvc_check_proof01_test.cho")
    with open(path, "w") as f:
        f.write(text)
    print("wrote", path, file=sys.stderr)


if __name__ == "__main__":
    main()
