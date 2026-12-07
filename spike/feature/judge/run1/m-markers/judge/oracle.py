#!/usr/bin/env python3
# judge/oracle.py -- the test oracle and the held-out-test generator for this run's cut.
#
#   python3 judge/oracle.py
#
# For every step of set/cut.tsv it writes set/proofs/<module>_proof<step>_test.cho.
# This run's cut: step 01, module uvc_check (the request is spec/01.md).

import random
import sys
import zlib


# ---------------------------------------------------------------------------
# 1. The oracle: every function the request names, each rule in the order
#    the request states it.
# ---------------------------------------------------------------------------

def markers(pic, n):
    # spec/01.md, "What `markers` must answer after the change":
    #   1. n under 4, or n over len(pic): -1
    #   2. pic[0] is not 255 or pic[1] is not 216: -2
    #   3. the last i with 2 <= i <= n-2 and pic[i] == 255, pic[i+1] == 217,
    #      searched from n-2 downward; none: -3
    #   4. any byte at index i+2 .. n-1 that is not 0: -3
    #   5. otherwise 0
    if n < 4 or n > len(pic):
        return -1
    if pic[0] != 255 or pic[1] != 216:
        return -2
    last = -1
    i = n - 2
    while i >= 2 and last < 0:
        if pic[i] == 255 and pic[i + 1] == 217:
            last = i
        i = i - 1
    if last < 0:
        return -3
    j = last + 2
    while j < n:
        if pic[j] != 0:
            return -3
        j = j + 1
    return 0


def size_ok(n, expected):
    # named by the request as unchanged: -2 when expected is under 0, 0 when
    # expected is 0 or n equals expected, -1 otherwise.
    if expected < 0:
        return -2
    if expected == 0:
        return 0
    if n == expected:
        return 0
    return -1


def crc32(pic, n):
    # named by the request as unchanged: -1 when n is under 0 or over len(pic),
    # else the CRC-32 (IEEE 802.3, reflected) of the first n bytes, 0..4294967295.
    if n < 0 or n > len(pic):
        return -1
    return zlib.crc32(bytes(bytearray(pic[:n]))) & 4294967295


def whole(s, at, expected):
    # uvc_frame.whole, which uvc_check.judge calls; uvc_frame is not in the cut,
    # so its rule is taken from the stub's own words.
    if at < 0 or at + 5 > len(s):
        return -1
    if expected < 0:
        return -2
    if s[at] == 2:
        return 6
    if expected == 0 or s[at + 2] == expected:
        return 1
    return 5


def judge(s, at, pic, expected, out, at_out):
    # named by the request as unchanged: -2 when expected < 0; the answer of
    # whole when that is -1, -2, 6 or 5; -5 when the state is not 3; -3 when the
    # count is not inside pic; -4 when at_out is not inside out; when expected
    # is 0 the markers are judged too and a refusal answers -40 plus its answer;
    # otherwise 0 and out[at_out] is written the CRC-32.
    if expected < 0:
        return -2
    w = whole(s, at, expected)
    if w == -1 or w == -2:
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
        if r == -1 or r == -2 or r == -3:
            return -40 + r
    c = crc32(pic, n)
    out[at_out] = c
    return 0


# ---------------------------------------------------------------------------
# 2. The generator.
# ---------------------------------------------------------------------------

CUT = [("01", "-", "uvc_check")]  # set/cut.tsv, one line per step


def int_lit(v):
    # an int argument; a negative is written 0 - k
    if v >= 0:
        return str(v)
    return "0 - %d" % (-v)


def exp_lit(v):
    # an expected answer; a negative is written (0 - k)
    if v >= 0:
        return str(v)
    return "(0 - %d)" % (-v)


def worked_cases():
    # Every worked answer spec/01.md gives, plus the marker answers its
    # "Present tests" section names.
    return [
        ([255, 216, 0, 0, 255, 217, 0, 0, 0], 9),        # FF D8 .. FF D9 00 00 00, n = length: 0
        ([255, 216, 65, 66, 67, 255, 217, 0, 0, 0], 10),  # a corrupt middle still answers 0
        ([255, 216, 0, 255, 217, 0, 1], 7),               # FF D8 .. FF D9 00 01, n = length: -3
        ([255, 216, 0, 0, 0, 0, 0, 0], 8),                # FF D8 and zeros only, n = 8: -3
        ([255, 216, 255, 217], 4),                        # FF D8 FF D9, n = 4: 0
        ([255, 216, 0, 0, 255], 5),                       # FF D8 00 00 FF, n = 5: -3
        ([0, 216, 255, 217], 4),                          # 00 D8 FF D9, n = 4: -2
        ([255, 216, 0, 0, 255, 217], 6),                  # six bytes FF D8 00 00 FF D9, n = 6: 0
        ([255, 216, 0, 0, 255, 217], 5),                  # n = 5 on the same bytes: -3
    ]


def bounds_cases():
    # Both sides of every bound the request states: n under 4, n over len(pic),
    # slices too short, lengths over them, and bytes past n.
    pic8 = [255, 216, 0, 0, 0, 0, 0, 0]
    pic6 = [255, 216, 0, 0, 255, 217]
    return [
        (pic8, 3),                                        # n under 4: -1
        (pic8, 4),                                        # n = 4 is inside the bound
        (pic6, 5),                                        # n over len(pic): -1
        (pic6, 7),                                        # n over len(pic): -1
        (pic6, 0),                                        # n = 0: -1
        (pic6, -1),                                       # n = -1: -1
        ([255, 216, 255], 3),                             # slice too short, n = 3 = len: -1
        ([255, 216, 255], 4),                             # slice too short, n over len: -1
        ([255, 216], 4),                                  # length 2, n = 4: -1
        ([255, 216, 0, 0, 255, 217, 1, 1, 1, 1], 6),      # bytes past n are not read: 0
        ([255, 216, 0, 0, 0, 0, 255, 217, 9, 9], 6),      # an FF D9 past n is not seen: -3
    ]


def start_cases():
    # Both sides of the two start comparisons: pic[0] = 255 and pic[1] = 216.
    return [
        ([254, 216, 255, 217], 4),                        # pic[0] not 255: -2
        ([255, 215, 255, 217], 4),                        # pic[1] not 216: -2
        ([0, 0, 255, 217], 4),                            # neither: -2
        ([255, 216, 0, 0], 4),                            # good start, no end marker: -3
        ([255, 216, 255, 217, 0], 5),                     # good start and end, one zero: 0
    ]


def order_cases():
    # Each refusal alone and two refusals at once, to show their order.
    return [
        ([0, 216, 255], 3),                               # bad n and bad start: -1 (n first)
        ([0, 216, 255, 217], 5),                          # n over len and bad start: -1
        ([0, 216, 0, 0, 0, 0], 6),                        # bad start and no end marker: -2
        ([255, 216, 0, 0, 0, 0], 3),                      # bad n and no end marker: -1
        ([255, 0, 255, 217, 1], 5),                       # bad pic[1] and a dirty tail: -2
        ([255, 216, 0, 0, 255], 5),                       # no FF D9, last byte FF: -3 (alone)
    ]


def search_cases():
    # Both sides of the search range 2 <= i <= n-2, and only the last FF D9.
    return [
        ([255, 216, 255, 217, 0, 255, 217, 0, 0], 9),     # two FF D9, zeros after the last: 0
        ([255, 216, 255, 217, 1, 255, 217, 0], 8),        # dirty after the FIRST FF D9: still 0
        ([255, 216, 0, 0, 0, 255], 6),                    # a lone FF at n-1 never counts: -3
        ([255, 216, 0, 0, 255, 217], 6),                  # FF D9 at i = n-2 counts: 0
        ([255, 216, 255, 217, 1], 5),                     # non-zero right after the only FF D9: -3
        ([255, 216, 0, 0, 255, 217, 0, 0, 0, 0, 0, 0], 12),  # long zero padding: 0
        ([255, 216, 0, 255, 217, 0, 1, 0], 8),            # non-zero inside the padding: -3
        ([255, 216, 0, 255, 217, 1, 0, 0], 8),            # non-zero as first padding byte: -3
        ([255, 216, 0, 0, 255, 217, 0, 1], 8),            # non-zero as the last byte: -3
        ([255, 216, 255, 217, 0, 0, 255], 7),             # lone FF at n-1 after the last FF D9: -3
    ]


def padding_cases():
    # Zero padding of several lengths, then a non-zero byte in it.
    cases = [([255, 216, 255, 217] + [0] * k, 4 + k) for k in (1, 2, 3, 7, 8)]
    cases.append(([255, 216, 0, 0, 255, 217] + [0] * 7, 13))
    cases.append(([255, 216, 0, 0, 255, 217, 0, 0, 1], 9))
    return cases


def random_cases(rng, count):
    # Inputs drawn from the fixed seed of the step; the expected answer of each
    # is taken from the oracle above.
    cases = []
    for _ in range(count):
        style = rng.randint(0, 4)
        if style == 0:
            length = rng.randint(4, 20)
            pic = [rng.randint(0, 255) for _ in range(length)]
        elif style == 1:
            length = rng.randint(4, 20)
            pic = [rng.randint(0, 255) for _ in range(length)]
            pic[0] = 255
            pic[1] = 216
        elif style == 2:
            length = rng.randint(4, 24)
            pic = [rng.randint(0, 255) for _ in range(length)]
            pic[0] = 255
            pic[1] = 216
            for _ in range(rng.randint(1, 3)):
                i = rng.randint(2, length - 2)
                pic[i] = 255
                pic[i + 1] = 217
        elif style == 3:
            length = rng.randint(4, 24)
            pic = [255, 216] + [rng.randint(0, 255) for _ in range(length - 4)] + [255, 217]
            if rng.random() < 0.6:
                for j in range(rng.randint(2, length - 1), length):
                    pic[j] = 0
        else:
            length = rng.randint(1, 20)
            pic = [rng.randint(0, 255) for _ in range(length)]
            if length >= 1:
                pic[0] = rng.choice([255, 0, 254])
            if length >= 2:
                pic[1] = rng.choice([216, 215, 0])
        length = len(pic)
        choices = [length, length, length, length, rng.randint(0, 3), -1, -4, 3, 2,
                   length + 1, length + 2]
        if length >= 4:
            choices.append(rng.randint(4, length))
        cases.append((pic, rng.choice(choices)))
    return cases


def emit_function(name, comment, cases, module):
    lines = ["// " + comment, "fn %s() -> [] int {" % name, "    region r {"]
    for idx, (pic, n) in enumerate(cases):
        exp = markers(pic, n)
        lines.append("        let p%d = alloc_slice[r](%d, byte_of(0));" % (idx, len(pic)))
        for i, b in enumerate(pic):
            lines.append("        p%d[%d] = byte_of(%d);" % (idx, i, b))
        lines.append("        test.assert(%s.markers(p%d, %s) == %s);"
                     % (module, idx, int_lit(n), exp_lit(exp)))
    lines.append("    }")
    lines.append("    return 0;")
    lines.append("}")
    return lines, len(cases)


def main():
    total_asserts = 0
    for step, needs, module in CUT:
        rng = random.Random(int(step))
        groups = [
            ("test_worked_answers",
             "Every worked answer the request gives (spec/01.md), plus the marker answers its present tests name.",
             worked_cases()),
            ("test_bounds_and_lengths",
             "Both sides of every bound the request states: n under 4, n over len(pic), slices too short, lengths over them, bytes past n.",
             bounds_cases()),
            ("test_start_marker",
             "Both sides of the start comparisons pic[0] = 255 and pic[1] = 216; a good start with no end marker.",
             start_cases()),
            ("test_order_of_refusals",
             "Each refusal alone, and two refusals at once to show their order: -1 before -2 before -3.",
             order_cases()),
            ("test_last_end_marker",
             "Both sides of the search range 2 <= i <= n-2; only the last FF D9 counts; any non-zero byte after it refuses.",
             search_cases()),
            ("test_zero_padding",
             "Zero padding after the last FF D9 of several lengths, and a non-zero byte in the padding.",
             padding_cases()),
        ]
        rand = random_cases(rng, 72)
        for k in range(0, len(rand), 18):
            groups.append(("test_seed_%d" % (k // 18 + 1),
                           "Inputs drawn from random.Random(%s), expected answers from the oracle." % step,
                           rand[k:k + 18]))

        out = ["edition 12;", "",
               "import std.test;",
               "import %s;" % module, "",
               "// Held-out tests for step %s (%s.markers), made by judge/oracle.py." % (step, module),
               "// The builder never sees this file.",
               ""]
        counts = []
        for name, comment, cases in groups:
            lines, count = emit_function(name, comment, cases, module)
            out.extend(lines)
            out.append("")
            counts.append("%s: %d asserts" % (name, count))
            total_asserts += count
        path = "set/proofs/%s_proof%s_test.cho" % (module, step)
        with open(path, "w") as f:
            f.write("\n".join(out) + "\n")
        for c in counts:
            print(c)
        answers = {}
        for name, comment, cases in groups:
            for pic, n in cases:
                answers[markers(pic, n)] = answers.get(markers(pic, n), 0) + 1
        print("wrote %s: %d asserts in %d test functions; answers seen: %s"
              % (path, total_asserts, len(groups), sorted(answers.items())))


if __name__ == "__main__":
    main()
