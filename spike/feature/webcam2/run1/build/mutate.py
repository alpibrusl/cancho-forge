#!/usr/bin/env python3
"""Mutation run for the judge's proofs (webcam-build4).

Each mutant is a changed copy of judge/ref/src (one file changed), put beside the seed's sources and tests in a
fresh directory under judge/work/mut/, and run against the proof of the step whose function was changed, exactly as
the judge runs a proof: `cancho test --std tests/<proof> src/*.cho`. Every run is its own process group, killed as a
whole on timeout.

Kinds of mutant:
  wrong  -- a named wrong reading of a request: must FAIL (killed)
  other  -- a named plausible other reading where the request is open: must PASS (survive)
  mech   -- mechanical (operator, literal, deleted write): should fail; a survivor is reviewed

Outcomes: killed (tests ran and failed, exit 4, or timed out), survived (test result: ok), invalid (did not compile).

Usage: python3 mutate.py [--jobs N] [--only STEP] [--no-mech]
"""
import concurrent.futures as cf
import os
import re
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(HERE)
SEED = os.path.join(W, "seed")
REF = os.path.join(HERE, "ref", "src")
PROOFS = os.path.join(W, "set", "proofs")
WORK = os.path.join(HERE, "work", "mut")
CANCHO = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho"
TMP = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp"
TIMEOUT = 120

PROOF = {
    "01": "uvc_ctl_proof01_test.cho", "02": "uvc_ctl_proof02_test.cho",
    "03": "uvc_pay_proof03_test.cho", "04": "uvc_pay_proof04_test.cho", "05": "uvc_pay_proof05_test.cho",
    "06": "uvc_check_proof06_test.cho", "07": "uvc_check_proof07_test.cho", "08": "uvc_check_proof08_test.cho",
}
FN_STEP = {
    "answer_meaning": "01", "buffer_rule": "01", "setup": "02", "interval_kind": "03", "drop_interval": "04",
    "take": "05", "markers": "06", "size_ok": "07", "crc32": "07", "judge": "08",
}
FILES = ["uvc_ctl.cho", "uvc_pay.cho", "uvc_check.cho"]

# (step, file, name, kind, old, new); old must occur exactly once in the reference file
NAMED = [
    # ---- 01
    ("01", "uvc_ctl.cho", "refusal numbers judged before rule 1 (answer==want)", "wrong",
     "    if answer == want {\n        return 0;\n    }\n    if answer >= 0",
     "    if answer == 0 - 16 {\n        return 2;\n    }\n    if answer == want {\n        return 0;\n    }\n    if answer >= 0"),
    ("01", "uvc_ctl.cho", "a count over want is short (1)", "wrong",
     "if answer >= 0 && answer < want {", "if answer >= 0 && answer != want {"),
    ("01", "uvc_ctl.cho", "a count at most want is short (<=)", "wrong",
     "if answer >= 0 && answer < want {", "if answer >= 0 && answer <= want + 1 {"),
    ("01", "uvc_ctl.cho", "stall and timeout swapped", "wrong",
     "    if answer == 0 - 16 {\n        return 2;", "    if answer == 0 - 10 {\n        return 2;"),
    ("01", "uvc_ctl.cho", "-1 (nothing kept) is a retry (3)", "wrong",
     "    if answer == 0 - 10 {\n        return 3;", "    if answer == 0 - 10 || answer == 0 - 1 {\n        return 3;"),
    ("01", "uvc_ctl.cho", "unknown negatives are not 4 (answer 5)", "wrong",
     "        return 3;\n    }\n    return 4;",
     "        return 3;\n    }\n    if answer < 0 && answer != 0 - 1 && answer != 0 - 2 && answer != 0 - 3 && answer != 0 - 14 {\n        return 5;\n    }\n    return 4;"),
    ("01", "uvc_ctl.cho", "answer_meaning: same rules, other order of the tests (equivalent)", "other",
     "    if answer == want {\n        return 0;\n    }\n    if answer >= 0 && answer < want {\n        return 1;\n    }",
     "    if answer >= 0 && answer < want && answer != want {\n        return 1;\n    }\n    if answer == want {\n        return 0;\n    }"),
    ("01", "uvc_ctl.cho", "buffer range 26..33", "wrong", "if n < 26 || n > 34 {", "if n < 26 || n > 33 {"),
    ("01", "uvc_ctl.cho", "buffer range 27..34", "wrong", "if n < 26 || n > 34 {", "if n < 27 || n > 34 {"),
    ("01", "uvc_ctl.cho", "a negative count is refused -1", "wrong",
     "    if count == n {\n        return 0;\n    }\n    if count < n {",
     "    if count < 0 {\n        return 0 - 1;\n    }\n    if count == n {\n        return 0;\n    }\n    if count < n {"),
    ("01", "uvc_ctl.cho", "a count over n is short (1)", "wrong",
     "    if count < n {\n        return 1;\n    }\n    return 2;", "    return 1;"),
    ("01", "uvc_ctl.cho", "count judged before the length rule", "wrong",
     "pub fn buffer_rule(n: int, count: int) -> [] int {\n",
     "pub fn buffer_rule(n: int, count: int) -> [] int {\n    if count > n {\n        return 2;\n    }\n"),
    # ---- 02
    ("02", "uvc_ctl.cho", "short out (-5) checked last", "wrong",
     "    if len(out) < 8 {\n        return 0 - 5;\n    }\n    if kind < 0 || kind > 4 {\n        return 0 - 1;\n    }",
     "    if kind < 0 || kind > 4 {\n        return 0 - 1;\n    }\n    if len(out) < 8 {\n        return 0 - 5;\n    }"),
    ("02", "uvc_ctl.cho", "a negative interface is written (not refused)", "wrong",
     "if interface < 0 || interface > 255 {", "if interface > 255 {"),
    ("02", "uvc_ctl.cho", "a negative interface refused -2 after rules 3 and 4", "other",
     "if interface < 0 || interface > 255 {\n        return 0 - 2;\n    }",
     "if interface > 255 {\n        return 0 - 2;\n    }\n    if kind <= 2 && (length < 26 || length > 34) {\n        return 0 - 3;\n    }\n    if kind == 3 && (alt < 0 || alt > 255) {\n        return 0 - 4;\n    }\n    if interface < 0 {\n        return 0 - 2;\n    }"),
    ("02", "uvc_ctl.cho", "kinds 3 and 4 checked for length", "wrong",
     "if kind <= 2 && (length < 26 || length > 34) {", "if length < 26 || length > 34 {"),
    ("02", "uvc_ctl.cho", "kind 4 checked for alt", "wrong",
     "if kind == 3 && (alt < 0 || alt > 255) {", "if kind >= 3 && (alt < 0 || alt > 255) {"),
    ("02", "uvc_ctl.cho", "alt checked before length", "wrong",
     "    if kind <= 2 && (length < 26 || length > 34) {\n        return 0 - 3;\n    }\n    if kind == 3 && (alt < 0 || alt > 255) {\n        return 0 - 4;\n    }",
     "    if alt < 0 || alt > 255 {\n        return 0 - 4;\n    }\n    if kind <= 2 && (length < 26 || length > 34) {\n        return 0 - 3;\n    }"),
    ("02", "uvc_ctl.cho", "value written high byte first", "wrong",
     "    out[2] = byte_of(value & 255);\n    out[3] = byte_of(value >> 8);",
     "    out[2] = byte_of(value >> 8);\n    out[3] = byte_of(value & 255);"),
    ("02", "uvc_ctl.cho", "kind 3 writes the given length", "wrong",
     "        value = alt;\n        ln = 0;", "        value = alt;"),
    ("02", "uvc_ctl.cho", "kind 4 writes alt", "wrong",
     "        value = 0;\n        ln = 0;", "        value = alt;\n        ln = 0;"),
    ("02", "uvc_ctl.cho", "commit-set uses value 0x0100", "wrong",
     "        value = 0x0200;", "        value = 0x0100;"),
    ("02", "uvc_ctl.cho", "probe-get request is 0x01", "wrong", "        rq = 0x81;", "        rq = 0x01;"),
    ("02", "uvc_ctl.cho", "bytes written before the refusals", "wrong",
     "    if kind < 0 || kind > 4 {\n        return 0 - 1;\n    }\n    if interface",
     "    out[0] = byte_of(0);\n    if kind < 0 || kind > 4 {\n        return 0 - 1;\n    }\n    if interface"),
    ("02", "uvc_ctl.cho", "the rest of out is cleared", "wrong",
     "    out[7] = byte_of(ln >> 8);\n",
     "    out[7] = byte_of(ln >> 8);\n    var z = 8;\n    while z < len(out) {\n        out[z] = byte_of(0);\n        z = z + 1;\n    }\n"),
    # ---- 03
    ("03", "uvc_pay.cho", "status judged before n", "wrong",
     "    if n < 0 {\n        return 0 - 2;\n    }\n    if status < 0 || status > 2 {\n        return 0 - 1;\n    }",
     "    if status < 0 || status > 2 {\n        return 0 - 1;\n    }\n    if n < 0 {\n        return 0 - 2;\n    }"),
    ("03", "uvc_pay.cho", "empty decided before the status", "wrong",
     "    if status == 1 {\n        return 1;\n    }\n    if status == 2 {",
     "    if n == 0 && status >= 0 && status <= 2 {\n        return 3;\n    }\n    if status == 1 {\n        return 1;\n    }\n    if status == 2 {"),
    ("03", "uvc_pay.cho", "error with n 0 is empty", "wrong",
     "    if status == 2 {\n        return 2;\n    }\n    if n == 0 {",
     "    if status == 2 && n > 0 {\n        return 2;\n    }\n    if n == 0 {"),
    # ---- 04
    ("04", "uvc_pay.cho", "kind judged before inside", "wrong",
     "pub fn drop_interval[&s](s: &!s [int], at: int, kind: int) -> [] int {\n",
     "pub fn drop_interval[&s](s: &!s [int], at: int, kind: int) -> [] int {\n    if kind < 1 || kind > 3 {\n        return 0 - 23;\n    }\n"),
    ("04", "uvc_pay.cho", "inside is at + 5 < len", "wrong",
     "    if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }\n    if kind == 1 {",
     "    if at < 0 || at + 5 >= len(s) {\n        return 0 - 1;\n    }\n    if kind == 1 {"),
    ("04", "uvc_pay.cho", "an error interval is a drop", "wrong",
     "        if s[at] == 1 {\n            s[at] = 2;\n        }\n        return 0 - 21;",
     "        if s[at] == 1 || s[at] == 2 {\n            s[at + 3] = s[at + 3] + 1;\n            s[at + 4] = 6;\n            s[at] = 2;\n        }\n        return 0 - 21;"),
    ("04", "uvc_pay.cho", "a missed interval drops a delivered picture", "wrong",
     "if st == 1 || st == 2 {", "if st == 1 || st == 2 || st == 3 {"),
    ("04", "uvc_pay.cho", "drop reasons swapped (6 building, 7 damaged)", "wrong",
     "                s[at + 4] = 7;\n            } else {\n                s[at + 4] = 6;",
     "                s[at + 4] = 6;\n            } else {\n                s[at + 4] = 7;"),
    ("04", "uvc_pay.cho", "a drop also clears word 2", "wrong",
     "            s[at] = 0;\n        }\n        return 0 - 20;",
     "            s[at] = 0;\n            s[at + 2] = 0;\n        }\n        return 0 - 20;"),
    ("04", "uvc_pay.cho", "missed answers -20 only when it dropped (else -22)", "wrong",
     "            s[at] = 0;\n        }\n        return 0 - 20;",
     "            s[at] = 0;\n            return 0 - 20;\n        }\n        return 0 - 22;"),
    ("04", "uvc_pay.cho", "kind 0 is empty (-22)", "wrong", "    if kind == 3 {\n        return 0 - 22;",
     "    if kind == 3 || kind == 0 {\n        return 0 - 22;"),
    ("04", "uvc_pay.cho", "error on a delivered picture damages it", "wrong",
     "        if s[at] == 1 {\n            s[at] = 2;\n        }\n        return 0 - 21;",
     "        if s[at] == 1 || s[at] == 3 {\n            s[at] = 2;\n        }\n        return 0 - 21;"),
    ("04", "uvc_pay.cho", "a word 0 outside 0..3 is dropped on a miss (open: not judged)", "other",
     "if st == 1 || st == 2 {", "if st != 0 && st != 3 {"),
    # ---- 05
    ("05", "uvc_pay.cho", "block judged before interval_kind", "wrong",
     "    let k = interval_kind(n, status);\n",
     "    if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }\n    let k = interval_kind(n, status);\n"),
    ("05", "uvc_pay.cho", "block judged before header", "wrong",
     "    let h = uvc_frame.header(src, n, m);\n",
     "    if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }\n    let h = uvc_frame.header(src, n, m);\n"),
    ("05", "uvc_pay.cho", "header refusal as -30 - h", "wrong", "return 0 - 30 + h;", "return 0 - 30 - h;"),
    ("05", "uvc_pay.cho", "header refusal passed through", "wrong", "return 0 - 30 + h;", "return h;"),
    ("05", "uvc_pay.cho", "decide given n, not n - h", "wrong", "src, h, n - h);", "src, h, n);"),
    ("05", "uvc_pay.cho", "decide given offset 0", "wrong", "src, h, n - h);", "src, 0, n - h);"),
    ("05", "uvc_pay.cho", "decide given expected 0", "wrong", "decide(s, at, pic, expected,", "decide(s, at, pic, 0,"),
    ("05", "uvc_pay.cho", "fid and eof swapped", "wrong", "m[0], m[1], m[2]", "m[1], m[0], m[2]"),
    ("05", "uvc_pay.cho", "header given len(src)", "wrong", "uvc_frame.header(src, n, m)", "uvc_frame.header(src, len(src), m)"),
    ("05", "uvc_pay.cho", "drop's -1 answered -20", "wrong",
     "        if d == 0 - 1 {\n            return 0 - 1;\n        }\n", ""),
    ("05", "uvc_pay.cho", "decide's refusal answered as -5", "wrong",
     "    return uvc_frame.decide(s, at, pic, expected, m[0], m[1], m[2], src, h, n - h);",
     "    let dd = uvc_frame.decide(s, at, pic, expected, m[0], m[1], m[2], src, h, n - h);\n    if dd == 0 - 1 || dd == 0 - 3 {\n        return 0 - 5;\n    }\n    return dd;"),
    ("05", "uvc_pay.cho", "m restored when decide refuses (open: not judged)", "other",
     "    return uvc_frame.decide(s, at, pic, expected, m[0], m[1], m[2], src, h, n - h);",
     "    let dd = uvc_frame.decide(s, at, pic, expected, m[0], m[1], m[2], src, h, n - h);\n    if dd == 0 - 1 || dd == 0 - 2 || dd == 0 - 3 || dd == 0 - 5 {\n        m[0] = 0 - 9001;\n        m[1] = 0 - 9012;\n        m[2] = 0 - 9023;\n    }\n    return dd;"),
    # ---- 06
    ("06", "uvc_check.cho", "n of 4 too short", "wrong", "    if n < 4 {\n        return 0 - 1;\n    }\n    if n > len(pic)",
     "    if n <= 4 {\n        return 0 - 1;\n    }\n    if n > len(pic)"),
    ("06", "uvc_check.cho", "end marker read at len(pic), not n", "wrong",
     "int_of(pic[n - 2]) != 0xFF || int_of(pic[n - 1]) != 0xD9",
     "int_of(pic[len(pic) - 2]) != 0xFF || int_of(pic[len(pic) - 1]) != 0xD9"),
    ("06", "uvc_check.cho", "end judged before start", "wrong",
     "    if int_of(pic[0]) != 0xFF || int_of(pic[1]) != 0xD8 {\n        return 0 - 2;\n    }\n    if int_of(pic[n - 2]) != 0xFF || int_of(pic[n - 1]) != 0xD9 {\n        return 0 - 3;\n    }",
     "    if int_of(pic[n - 2]) != 0xFF || int_of(pic[n - 1]) != 0xD9 {\n        return 0 - 3;\n    }\n    if int_of(pic[0]) != 0xFF || int_of(pic[1]) != 0xD8 {\n        return 0 - 2;\n    }"),
    ("06", "uvc_check.cho", "only the second byte of each marker read", "wrong",
     "int_of(pic[0]) != 0xFF || int_of(pic[1]) != 0xD8", "int_of(pic[1]) != 0xD8"),
    ("06", "uvc_check.cho", "n over the slice answered -3", "wrong",
     "    if n > len(pic) {\n        return 0 - 1;\n    }", "    if n > len(pic) {\n        return 0 - 3;\n    }"),
    # ---- 07
    ("07", "uvc_check.cho", "size_ok: equal judged before a negative expected", "wrong",
     "pub fn size_ok(n: int, expected: int) -> [] int {\n",
     "pub fn size_ok(n: int, expected: int) -> [] int {\n    if n == expected {\n        return 0;\n    }\n"),
    ("07", "uvc_check.cho", "size_ok: expected 0 judged as a size", "wrong",
     "    if expected == 0 {\n        return 0;\n    }\n    if n == expected {",
     "    if n == expected {"),
    ("07", "uvc_check.cho", "crc32 without the final xor", "wrong", "return (c ^ 0xFFFFFFFF) & 0xFFFFFFFF;", "return c;"),
    ("07", "uvc_check.cho", "crc32 initial value 0", "wrong", "var c = 0xFFFFFFFF;", "var c = 0;"),
    ("07", "uvc_check.cho", "crc32 normal polynomial", "wrong", "^ 0xEDB88320)", "^ 0x04C11DB7)"),
    ("07", "uvc_check.cho", "crc32 over n - 1 bytes", "wrong", "    while i < n {\n        c = (c ^", "    while i < n - 1 {\n        c = (c ^"),
    ("07", "uvc_check.cho", "crc32 refuses n equal to the slice's length", "wrong",
     "    if n < 0 || n > len(pic) {\n        return 0 - 1;\n    }\n    var c", "    if n < 0 || n >= len(pic) {\n        return 0 - 1;\n    }\n    var c"),
    ("07", "uvc_check.cho", "crc32 without the 32-bit masks (equivalent: the register never grows)", "other",
     "            if (c & 1) == 1 {\n                c = ((c >> 1) ^ 0xEDB88320) & 0xFFFFFFFF;\n            } else {\n                c = (c >> 1) & 0xFFFFFFFF;\n            }",
     "            if (c & 1) == 1 {\n                c = (c >> 1) ^ 0xEDB88320;\n            } else {\n                c = c >> 1;\n            }"),
    # ---- 08
    ("08", "uvc_check.cho", "no expected < 0 check first (whole's -1 wins)", "wrong",
     "    if expected < 0 {\n        return 0 - 2;\n    }\n    let w = uvc_frame.whole", "    let w = uvc_frame.whole"),
    ("08", "uvc_check.cho", "markers judged when expected > 0 too", "wrong",
     "    if expected == 0 {\n        let r = markers(pic, n);", "    if expected >= 0 {\n        let r = markers(pic, n);"),
    ("08", "uvc_check.cho", "at_out judged before n", "wrong",
     "    if n < 0 || n > len(pic) {\n        return 0 - 3;\n    }\n    if at_out < 0 || at_out >= len(out) {\n        return 0 - 4;\n    }",
     "    if at_out < 0 || at_out >= len(out) {\n        return 0 - 4;\n    }\n    if n < 0 || n > len(pic) {\n        return 0 - 3;\n    }"),
    ("08", "uvc_check.cho", "delivered judged after n", "wrong",
     "    if s[at] != 3 {\n        return 0 - 5;\n    }\n    let n = s[at + 2];\n    if n < 0 || n > len(pic) {\n        return 0 - 3;\n    }",
     "    let n = s[at + 2];\n    if n < 0 || n > len(pic) {\n        return 0 - 3;\n    }\n    if s[at] != 3 {\n        return 0 - 5;\n    }"),
    ("08", "uvc_check.cho", "not delivered left to whole (no -5)", "wrong",
     "    if s[at] != 3 {\n        return 0 - 5;\n    }\n", ""),
    ("08", "uvc_check.cho", "markers' refusal as -40 - r", "wrong", "return 0 - 40 + r;", "return 0 - 40 - r;"),
    ("08", "uvc_check.cho", "markers judged before at_out", "wrong",
     "    if at_out < 0 || at_out >= len(out) {\n        return 0 - 4;\n    }\n    if expected == 0 {\n        let r = markers(pic, n);\n        if r < 0 {\n            return 0 - 40 + r;\n        }\n    }",
     "    if expected == 0 {\n        let r = markers(pic, n);\n        if r < 0 {\n            return 0 - 40 + r;\n        }\n    }\n    if at_out < 0 || at_out >= len(out) {\n        return 0 - 4;\n    }"),
    ("08", "uvc_check.cho", "checksum over the whole slice", "wrong", "let c = crc32(pic, n);", "let c = crc32(pic, len(pic));"),
    ("08", "uvc_check.cho", "at_out may equal len(out)", "wrong", "if at_out < 0 || at_out >= len(out) {", "if at_out < 0 || at_out > len(out) {"),
    ("08", "uvc_check.cho", "a redundant size_ok in rule 5 (other reading)", "other",
     "    let c = crc32(pic, n);",
     "    if expected > 0 && size_ok(n, expected) != 0 {\n        return 5;\n    }\n    let c = crc32(pic, n);"),
    ("08", "uvc_check.cho", "whole's answers mapped one by one (equivalent)", "other",
     "    if w != 1 {\n        return w;\n    }",
     "    if w == 0 - 1 || w == 0 - 2 {\n        return w;\n    }\n    if w == 6 {\n        return 6;\n    }\n    if w == 5 {\n        return 5;\n    }"),
]


def functions(text):
    """[(name, start_offset, end_offset)] of each top-level fn body."""
    out = []
    for mt in re.finditer(r"^pub fn (\w+)", text, re.M):
        start = mt.start()
        nxt = re.search(r"^}\s*$", text[start:], re.M)
        out.append((mt.group(1), start, start + nxt.end()))
    return out


OPS = [(r"<=", ["<", ">"]), (r">=", [">", "<"]), (r"(?<![<>=!-])<(?![=<])", ["<=", ">"]),
       (r"(?<![<>=!-])>(?![=>])", [">=", "<"]), (r"==", ["!="]), (r"!=", ["=="]),
       (r"&&", ["||"]), (r"\|\|", ["&&"])]


def mechanical(fname, text):
    muts = []
    for name, s, e in functions(text):
        body = text[s:e]
        hdr = body.index("{") + 1  # skip the signature
        lines = body[hdr:].split("\n")
        base = s + hdr
        off = 0
        for li, line in enumerate(lines):
            lstart = base + off
            off += len(line) + 1
            code = line.split("//")[0]
            if not code.strip():
                continue
            for pat, reps in OPS:
                for mt in re.finditer(pat, code):
                    for r in reps:
                        new = text[:lstart + mt.start()] + r + text[lstart + mt.end():]
                        muts.append((FN_STEP[name], fname, "%s: line '%s' %s->%s" % (name, line.strip(), mt.group(0), r), new))
            for mt in re.finditer(r"(?<![\w.])(0x[0-9A-Fa-f]+|\d+)(?![\w.])", code):
                v = int(mt.group(0), 0)
                for nv in sorted({v + 1, v - 1} - {-1}):
                    lit = str(nv) if not mt.group(0).startswith("0x") else hex(nv)
                    new = text[:lstart + mt.start()] + lit + text[lstart + mt.end():]
                    muts.append((FN_STEP[name], fname, "%s: line '%s' %s->%s" % (name, line.strip(), mt.group(0), lit), new))
            st = code.strip()
            if re.match(r"^[\w\[\]\s+\-]+=[^=].*;$", st) and not st.startswith(("let ", "var ")):
                new = text[:lstart] + text[lstart + len(line) + 1:]
                muts.append((FN_STEP[name], fname, "%s: delete '%s'" % (name, st), new))
    return muts


def run_one(idx, step, fname, text):
    d = os.path.join(WORK, "m%04d" % idx)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(SEED, d)
    for f in FILES:
        shutil.copy(os.path.join(REF, f), os.path.join(d, "src", f))
    with open(os.path.join(d, "src", fname), "w") as f:
        f.write(text)
    proof = PROOF[step]
    shutil.copy(os.path.join(PROOFS, proof), os.path.join(d, "tests", proof))
    env = dict(os.environ, TMPDIR=TMP)
    srcs = sorted("src/" + x for x in os.listdir(os.path.join(d, "src")) if x.endswith(".cho"))
    p = subprocess.Popen([CANCHO, "test", "--std", "tests/" + proof] + srcs, cwd=d, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=TIMEOUT)
        out = out.decode(errors="replace")
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        shutil.rmtree(d, ignore_errors=True)
        return "killed(timeout)", ""
    shutil.rmtree(d, ignore_errors=True)
    if "test result: ok" in out:
        return "survived", out
    if "test result: FAILED" in out:
        return "killed", out
    return "invalid", out


def main():
    jobs = 4
    only = None
    mech = True
    args = sys.argv[1:]
    if "--jobs" in args:
        jobs = int(args[args.index("--jobs") + 1])
    if "--only" in args:
        only = args[args.index("--only") + 1]
    if "--no-mech" in args:
        mech = False
    os.makedirs(WORK, exist_ok=True)
    texts = {f: open(os.path.join(REF, f)).read() for f in FILES}
    todo = []
    for step, fname, name, kind, old, new in NAMED:
        t = texts[fname]
        assert t.count(old) == 1, (name, t.count(old))
        todo.append((step, fname, name, kind, t.replace(old, new)))
    if mech:
        for f in FILES:
            for step, fname, name, new in mechanical(f, texts[f]):
                todo.append((step, fname, name, "mech", new))
    if only:
        todo = [x for x in todo if x[0] == only]
    results = []
    t0 = time.time()
    with cf.ThreadPoolExecutor(jobs) as ex:
        futs = {ex.submit(run_one, i, step, fname, text): (step, fname, name, kind)
                for i, (step, fname, name, kind, text) in enumerate(todo)}
        for fu in cf.as_completed(futs):
            step, fname, name, kind = futs[fu]
            outcome, out = fu.result()
            results.append((step, kind, name, outcome, out))
    results.sort()
    bad = []
    print("%-4s %-6s %-16s %s" % ("step", "kind", "outcome", "mutant"))
    for step, kind, name, outcome, out in results:
        ok = (kind == "other" and outcome == "survived") or (kind != "other" and outcome.startswith("killed"))
        flag = "" if ok else ("  <-- " + ("SHOULD PASS" if kind == "other" else "SURVIVOR" if outcome == "survived" else "INVALID"))
        if kind != "mech" or not ok:
            print("%-4s %-6s %-16s %s%s" % (step, kind, outcome, name, flag))
        if not ok:
            bad.append((step, kind, name, outcome, out))
    print()
    print("summary by step (named wrong killed/total, other passed/total, mech killed/survived/invalid):")
    for step in sorted(PROOF):
        r = [x for x in results if x[0] == step]
        w = [x for x in r if x[1] == "wrong"]
        o = [x for x in r if x[1] == "other"]
        m = [x for x in r if x[1] == "mech"]
        print("  %s: wrong %d/%d  other %d/%d  mech %d/%d/%d" % (
            step, sum(x[3].startswith("killed") for x in w), len(w), sum(x[3] == "survived" for x in o), len(o),
            sum(x[3].startswith("killed") for x in m), sum(x[3] == "survived" for x in m),
            sum(x[3] == "invalid" for x in m)))
    print("elapsed %.0fs" % (time.time() - t0))
    for step, kind, name, outcome, out in bad:
        if kind == "other" and outcome != "survived":
            print("---- %s %s: %s\n%s" % (step, name, outcome, "\n".join(out.splitlines()[-12:])))
        if kind == "wrong" and outcome == "invalid":
            print("---- %s %s: INVALID\n%s" % (step, name, "\n".join(out.splitlines()[-8:])))


if __name__ == "__main__":
    main()
