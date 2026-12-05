#!/usr/bin/env python3
"""Changed copies of the judge's reference (ref/src), each run against the held-out test of the step whose
function it is in. A changed copy no test fails on is a hole in that test, or a change no caller can see.

    python3 mutate.py              the other readings of what is open (each must PASS), the named single-rule
                                   changes (each rule of each request changed once), then every mechanical one
    python3 mutate.py --named      readings and named changes only
    python3 mutate.py --step=14    mechanical mutants of one step's functions only

A step's test runs alone, so a mutant is counted only against its own step's test."""
import os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
SCRATCH = os.path.dirname(RUN)
CANCHO = os.path.join(os.path.dirname(SCRATCH), "cancho-d44389e2", "bin", "cancho")
ENV = dict(os.environ, TMPDIR=os.path.join(SCRATCH, "tmp"))
REF = os.path.join(HERE, "ref", "src")
FILES = ["usb_desc.cho", "uvc_desc.cho", "uvc_budget.cho", "uvc_probe.cho", "uvc_frame.cho"]
OWNER = {"one_camera": "06", "le4": "09", "probe_read": "09", "append": "12", "whole": "13", "ends_dropped": "14", "decide": "14"}
MODULE = {"06": "uvc_budget", "09": "uvc_probe", "12": "uvc_frame", "13": "uvc_frame", "14": "uvc_frame"}
FILE = {"06": "uvc_budget.cho", "09": "uvc_probe.cho", "12": "uvc_frame.cho", "13": "uvc_frame.cho", "14": "uvc_frame.cho"}
JOBS = int(os.environ.get("JOBS", "6"))
SWAPS = [(" < ", " <= "), (" <= ", " < "), (" > ", " >= "), (" >= ", " > "), (" == ", " != "), (" != ", " == "),
         (" && ", " || "), (" || ", " && "), (" + ", " - "), (" - ", " + "), (" < ", " > "), (" > ", " < "),
         (" * ", " + "), ("true", "false"), ("false", "true")]

# (step, the text, what it becomes, the rule changed). Each text occurs once in its file (white space not compared).
NAMED = [
    # ---- 06
    ("06", "if n < 1 || len(c) < 6 * n {", "if n < 0 || len(c) < 6 * n {", "n of 0 not refused"),
    ("06", "if n < 1 || len(c) < 6 * n {", "if n < 1 || len(c) < 6 * n - 1 {", "c one number short taken"),
    ("06", "if n < 1 || len(c) < 6 * n {\n        return 0 - 1;", "if n < 1 || len(c) < 6 * n {\n        return 0 - 2;", "a bad n answered -2"),
    ("06", "if bus < 0 {\n        return 0 - 2;", "if bus < 1 {\n        return 0 - 2;", "a bus of 0 refused -2"),
    ("06", "if bus < 0 {\n        return 0 - 2;\n    }", "", "a negative bus not refused (-3 instead)"),
    ("06", "if n < 1 || len(c) < 6 * n {\n        return 0 - 1;\n    }\n    if bus < 0 {\n        return 0 - 2;\n    }",
     "if bus < 0 {\n        return 0 - 2;\n    }\n    if n < 1 || len(c) < 6 * n {\n        return 0 - 1;\n    }", "the bus judged before n"),
    ("06", "let over = alt <= 0 ||", "let over = alt < 0 ||", "alternate 0 not passed over"),
    ("06", "iv < 1 ||", "iv < 0 ||", "interval 0 not passed over"),
    ("06", "rsv < 1 ||", "rsv < 0 ||", "R of 0 not passed over"),
    ("06", "mean < 0;", "mean < 1;", "M of 0 passed over"),
    ("06", "mean < 0;", "false;", "negative M not passed over"),
    ("06", "let fits = rsv <= bus &&", "let fits = rsv < bus &&", "R equal to the bus does not fit"),
    ("06", "&& mean <= rsv;", "&& mean < rsv;", "M equal to R does not fit"),
    ("06", "&& mean <= rsv;", ";", "M over R fits"),
    ("06", "if mean > bm {", "if mean < bm {", "smallest M chosen"),
    ("06", "if alt < ba {", "if alt > ba {", "largest alternate on a tie"),
    ("06", "if fmt < bf {", "if fmt > bf {", "largest format index on a tie"),
    ("06", "if frm < br {", "if frm > br {", "largest frame index on a tie"),
    ("06", "if frm < br {", "if frm <= br {", "the last position on a full tie"),
    ("06", "if alt < ba {\n                        better = true;\n                    } else if alt == ba {",
     "if fmt < bf {\n                        better = true;\n                    } else if fmt == bf && alt < ba {\n                        better = true;\n                    } else if alt == ba && fmt == bf {", "format before alternate in the order"),
    ("06", "while k < n {", "while k < len(c) / 6 {", "candidates after n read"),
    ("06", "if best < 0 {\n        return 0 - 3;", "if best < 0 {\n        return 0 - 1;", "nothing fits answered -1"),
    # ---- 09
    ("09", "if size < 26 || size > 34 || size > len(p) {", "if size < 26 || size > 34 {", "size over len(p) not refused (traps)"),
    ("09", "if size < 26 || size > 34 ||", "if size < 25 || size > 34 ||", "size 25 taken"),
    ("09", "size > 34 || size > len(p)", "size > 35 || size > len(p)", "size 35 taken"),
    ("09", "if len(m) < 5 {", "if len(m) < 4 {", "m of four taken (traps)"),
    ("09", "if nl < 0 || len(list) < 2 * nl {", "if len(list) < 2 * nl {", "negative nl not refused"),
    ("09", "if nl < 0 || len(list) < 2 * nl {", "if nl < 0 || len(list) < nl {", "list half long enough taken"),
    ("09", "if interval < 0 {\n        return 0 - 1;", "if interval < 0 - 1 {\n        return 0 - 1;", "interval -1 taken"),
    ("09", "if interval < 0 {\n        return 0 - 1;", "if interval < 0 {\n        return 0 - 3;", "a negative interval answered -3"),
    ("09", "if af == 0 || ar == 0 {", "if af == 0 {", "frame index 0 not refused"),
    ("09", "if af == 0 || ar == 0 {", "if ar == 0 {", "format index 0 not refused"),
    ("09", "if af == 0 || ar == 0 {\n        return 0 - 2;", "if af == 0 || ar == 0 {\n        return 0 - 3;", "index 0 answered -3"),
    ("09", "let ai = le4(p, 4);", "let ai = le4(p, 5);", "interval read from byte 5"),
    ("09", "m[3] = le4(p, 18);", "m[3] = le4(p, 17);", "dwMaxVideoFrameSize from byte 17"),
    ("09", "m[4] = le4(p, 22);", "m[4] = le4(p, 21);", "dwMaxPayloadTransferSize from byte 21"),
    ("09", "m[4] = le4(p, 22);", "m[4] = le4(p, 18);", "m[4] the frame size"),
    ("09", "int_of(p[at + 3]) * 16777216", "int_of(p[at + 3]) * 65536", "the fourth byte weighed wrong"),
    ("09", "return int_of(p[at]) + int_of(p[at + 1]) * 256 + int_of(p[at + 2]) * 65536 + int_of(p[at + 3]) * 16777216;",
     "return int_of(p[at + 3]) + int_of(p[at + 2]) * 256 + int_of(p[at + 1]) * 65536 + int_of(p[at]) * 16777216;", "big-endian"),
    ("09", "var pair = af == fmt && ar == frm;", "var pair = af == fmt;", "the frame asked not compared"),
    ("09", "var pair = af == fmt && ar == frm;", "var pair = af == fmt || ar == frm;", "either number of the pair asked"),
    ("09", "if list[2 * j] == af && list[2 * j + 1] == ar {", "if list[2 * j] == af || list[2 * j + 1] == ar {", "a listed pair matched by one number"),
    ("09", "if list[2 * j] == af && list[2 * j + 1] == ar {", "if list[2 * j] == ar && list[2 * j + 1] == af {", "a listed pair read backwards"),
    ("09", "while j < nl {", "while j < len(list) / 2 {", "pairs after nl read"),
    ("09", "while j < nl {", "while j < nl - 1 {", "the last listed pair not read"),
    ("09", "if !pair || ai < interval {", "if !pair || ai > interval {", "a lower rate refused, a higher taken"),
    ("09", "if !pair || ai < interval {", "if !pair || ai <= interval {", "the interval asked refused"),
    ("09", "if !pair || ai < interval {", "if ai < interval {", "the pair not judged"),
    ("09", "m[2] = ai;", "m[2] = interval;", "m[2] the interval asked"),
    ("09", "m[0] = af;", "m[0] = fmt;", "m[0] the format asked"),
    # ---- 12
    ("12", "if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }\n    if from < 0 || n < 0 || from + n > len(src) {\n        return 0 - 2;\n    }\n    let w = s[at + 2];",
     "if at < 0 || at + 4 > len(s) {\n        return 0 - 1;\n    }\n    if from < 0 || n < 0 || from + n > len(src) {\n        return 0 - 2;\n    }\n    let w = s[at + 2];", "a block of four inside taken"),
    ("12", "if from < 0 || n < 0 || from + n > len(src) {\n        return 0 - 2;\n    }\n    let w = s[at + 2];",
     "if from < 0 || from + n > len(src) {\n        return 0 - 2;\n    }\n    let w = s[at + 2];", "negative n not refused"),
    ("12", "if from < 0 || n < 0 || from + n > len(src) {\n        return 0 - 2;\n    }\n    let w = s[at + 2];",
     "if from < 0 || n < 0 || from + n >= len(src) {\n        return 0 - 2;\n    }\n    let w = s[at + 2];", "data reaching the end of src refused"),
    ("12", "if w < 0 || w > len(pic) {\n        return 0 - 3;", "if w < 0 || w >= len(pic) {\n        return 0 - 3;", "word 2 at len(pic) refused -3"),
    ("12", "if w < 0 || w > len(pic) {\n        return 0 - 3;", "if w > len(pic) {\n        return 0 - 3;", "negative word 2 not refused"),
    ("12", "if w + n > len(pic) {\n        s[at] = 2;", "if w + n >= len(pic) {\n        s[at] = 2;", "filling pic exactly refused"),
    ("12", "if w + n > len(pic) {\n        s[at] = 2;\n        return 0 - 4;", "if w + n > len(pic) {\n        return 0 - 4;", "-4 leaves word 0"),
    ("12", "if w + n > len(pic) {\n        s[at] = 2;\n        return 0 - 4;", "if w + n > len(pic) {\n        s[at] = 2;\n        s[at + 2] = len(pic);\n        return 0 - 4;", "-4 sets word 2 to the room"),
    ("12", "pic[w + i] = src[from + i];", "pic[i] = src[from + i];", "copied to the start of pic"),
    ("12", "pic[w + i] = src[from + i];", "pic[w + i] = src[i];", "copied from the start of src"),
    ("12", "s[at + 2] = w + n;\n    return 0;\n}", "s[at + 2] = n;\n    return 0;\n}", "word 2 set to n"),
    ("12", "s[at + 2] = w + n;\n    return 0;\n}", "s[at + 2] = w + n;\n    s[at] = 1;\n    return 0;\n}", "an append sets word 0 to building"),
    ("12", "if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }\n    if from < 0 || n < 0 || from + n > len(src) {\n        return 0 - 2;\n    }\n    let w = s[at + 2];\n    if w < 0 || w > len(pic) {\n        return 0 - 3;\n    }",
     "if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }\n    let w = s[at + 2];\n    if w < 0 || w > len(pic) {\n        return 0 - 3;\n    }\n    if from < 0 || n < 0 || from + n > len(src) {\n        return 0 - 2;\n    }", "word 2 judged before the source"),
    # ---- 13
    ("13", "if expected < 0 {\n        return 0 - 2;\n    }\n    if s[at] == 2 {", "if expected < 1 {\n        return 0 - 2;\n    }\n    if s[at] == 2 {", "expected 0 refused"),
    ("13", "if s[at] == 2 {\n        return 6;", "if s[at] != 1 {\n        return 6;", "every state but building damaged"),
    ("13", "if s[at] == 2 {\n        return 6;\n    }\n    if expected == 0 || s[at + 2] == expected {\n        return 1;\n    }",
     "if expected == 0 || s[at + 2] == expected {\n        return 1;\n    }\n    if s[at] == 2 {\n        return 6;\n    }", "the size judged before the damage"),
    ("13", "if expected == 0 || s[at + 2] == expected {", "if s[at + 2] == expected {", "expected 0 judged as a size"),
    ("13", "if expected == 0 || s[at + 2] == expected {", "if expected == 0 || s[at + 2] >= expected {", "a picture over the size whole"),
    ("13", "if expected == 0 || s[at + 2] == expected {", "if expected == 0 || s[at + 3] == expected {", "word 3 read for the size"),
    ("13", "    return 5;\n}", "    return 6;\n}", "size wrong answered 6"),
    ("13", "if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }\n    if expected < 0 {", "if at < 0 || at + 5 > len(s) + 1 {\n        return 0 - 1;\n    }\n    if expected < 0 {", "a block one past the end taken (traps)"),
    # ---- 14
    ("14", "if s[at] < 0 || s[at] > 3 ||", "if s[at] < 0 || s[at] > 4 ||", "word 0 of 4 taken"),
    ("14", "s[at + 2] < 0 || s[at + 2] > len(pic) {\n        return 0 - 1;\n    }\n    if from",
     "s[at + 2] < 0 || s[at + 2] > len(pic) + 1 {\n        return 0 - 1;\n    }\n    if from", "word 2 one past pic taken"),
    ("14", "s[at + 2] < 0 || s[at + 2] > len(pic) {\n        return 0 - 1;\n    }\n    if from", "s[at + 2] > len(pic) {\n        return 0 - 1;\n    }\n    if from", "negative word 2 taken"),
    ("14", "if from < 0 || n < 0 || from + n > len(src) {\n        return 0 - 2;\n    }\n    if expected", "if from < 0 || n < 0 {\n        return 0 - 2;\n    }\n    if expected", "data past src not refused"),
    ("14", "if expected < 0 {\n        return 0 - 3;\n    }\n    if fid", "if expected < 0 {\n        return 0 - 5;\n    }\n    if fid", "-3 answered -5"),
    ("14", "if expected < 0 {\n        return 0 - 3;\n    }\n    if fid < 0 || fid > 1 || eof < 0 || eof > 1 || err < 0 || err > 1 {\n        return 0 - 5;\n    }",
     "if fid < 0 || fid > 1 || eof < 0 || eof > 1 || err < 0 || err > 1 {\n        return 0 - 5;\n    }\n    if expected < 0 {\n        return 0 - 3;\n    }", "the bits judged before expected"),
    ("14", "eof < 0 || eof > 1 ||", "eof < 0 ||", "an EOF of 2 taken"),
    ("14", "|| err < 0 || err > 1 {", "|| err < 0 {", "an ERR of 2 taken"),
    ("14", "if s[at] == 1 {\n            ends_dropped(s, at, 7);", "if s[at] == 1 {\n            ends_dropped(s, at, 6);", "a picture not ended dropped as damaged (6)"),
    ("14", "if s[at] == 1 {\n            ends_dropped(s, at, 7);", "if s[at] == 1 {\n            s[at] = 0;", "a picture not ended not counted"),
    ("14", "} else if s[at] == 2 {\n            ends_dropped(s, at, 6);", "} else if s[at] == 2 {\n            ends_dropped(s, at, 7);", "a damaged picture on a new FID dropped as 7"),
    ("14", "} else if s[at] == 2 {\n            ends_dropped(s, at, 6);", "} else if s[at] == 2 {\n            s[at] = 0;", "a damaged picture on a new FID not counted"),
    ("14", "} else if s[at] == 3 {\n            s[at] = 0;\n        }", "} else if s[at] == 3 {\n            ends_dropped(s, at, 7);\n        }", "a delivered picture counted again"),
    ("14", "} else if s[at] == 3 {\n            s[at] = 0;\n        }", "}", "a delivered picture held on a new FID"),
    ("14", "if s[at] == 3 {\n        return 0 - 12;\n    }", "if s[at] == 3 {\n        s[at] = 0;\n        return 0 - 12;\n    }", "a repeat clears the delivered picture"),
    ("14", "if s[at] == 2 {\n        if eof == 1 {\n            ends_dropped(s, at, 6);\n        }\n        return 0 - 16;",
     "if s[at] == 2 {\n        return 0 - 16;", "a damaged picture's EOF does not end it"),
    ("14", "if s[at] == 2 {\n        if eof == 1 {\n            ends_dropped(s, at, 6);\n        }\n        return 0 - 16;",
     "if s[at] == 2 {\n        if eof == 1 {\n            ends_dropped(s, at, 6);\n        }\n        return 0 - 11;", "a damaged picture's payload answered -11"),
    ("14", "if err == 1 {\n            return 0 - 11;\n        }\n        s[at] = 1;", "if err == 1 {\n            s[at] = 2;\n            return 0 - 11;\n        }\n        s[at] = 1;", "ERR on nothing starts a damaged picture"),
    ("14", "s[at] = 1;\n        s[at + 1] = fid;\n        s[at + 2] = 0;", "s[at] = 1;\n        s[at + 2] = 0;", "word 1 not set on a new picture"),
    ("14", "s[at] = 1;\n        s[at + 1] = fid;\n        s[at + 2] = 0;", "s[at] = 1;\n        s[at + 1] = fid;", "word 2 not reset on a new picture"),
    ("14", "if err == 1 {\n        s[at] = 2;\n        if eof == 1 {", "if err == 1 {\n        if eof == 1 {", "ERR while building does not damage"),
    ("14", "if err == 1 {\n        s[at] = 2;\n        if eof == 1 {\n            ends_dropped(s, at, 6);\n        }\n        return 0 - 11;",
     "if err == 1 {\n        s[at] = 2;\n        return 0 - 11;", "ERR with EOF does not end the picture"),
    ("14", "if append(s, at, pic, src, from, n) != 0 {\n        if eof == 1 {\n            ends_dropped(s, at, 6);\n        }",
     "if append(s, at, pic, src, from, n) != 0 {", "an overflow with EOF does not end the picture"),
    ("14", "if append(s, at, pic, src, from, n) != 0 {\n        if eof == 1 {\n            ends_dropped(s, at, 6);\n        }",
     "if append(s, at, pic, src, from, n) != 0 {\n        if eof == 1 {\n            ends_dropped(s, at, 5);\n        }", "an overflow dropped as size wrong (5)"),
    ("14", "if eof == 0 {\n        return 0 - 10;\n    }", "if eof == 0 {\n        return 0 - 14;\n    }", "not yet answered -14"),
    ("14", "if whole(s, at, expected) == 1 {", "if whole(s, at, 0) == 1 {", "the size never judged"),
    ("14", "s[at] = 3;\n        return s[at + 2];", "s[at] = 0;\n        return s[at + 2];", "a delivered picture leaves state none"),
    ("14", "s[at] = 3;\n        return s[at + 2];", "s[at] = 3;\n        return 0;", "delivery answers 0"),
    ("14", "ends_dropped(s, at, 5);\n    return 0 - 15;", "s[at] = 0;\n    return 0 - 15;", "a size-wrong picture not counted"),
    ("14", "ends_dropped(s, at, 5);\n    return 0 - 15;", "ends_dropped(s, at, 6);\n    return 0 - 15;", "size wrong dropped as 6"),
    ("14", "s[at + 3] = s[at + 3] + 1;", "s[at + 3] = 1;", "word 3 set to 1, not counted up"),
    ("14", "if fid != s[at + 1] {", "if fid != s[at + 1] && eof == 0 {", "a new FID with EOF not seen as new"),
]

# The other reading of what a request leaves open: each must PASS (the test takes no side).
OPEN = [
    ("13", "if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }\n    if expected < 0 {\n        return 0 - 2;\n    }",
     "if expected < 0 {\n        return 0 - 2;\n    }\n    if at < 0 || at + 5 > len(s) {\n        return 0 - 1;\n    }",
     "both refusals met: -2 before -1"),
]


def pattern(old):
    return re.compile(r"\s+".join(re.escape(tok) for tok in old.split()))


def swap(text, old, new):
    pat = pattern(old)
    found = pat.findall(text)
    assert len(found) == 1, (old, len(found))
    return pat.sub(lambda _m: new, text, count=1)


def line_of(text, pos):
    return text[text.rfind("\n", 0, pos) + 1:text.find("\n", pos)]


def fn_of(text, pos):
    m = None
    for m in re.finditer(r"^(?:pub )?fn (\w+)", text[:pos], re.M):
        pass
    return m.group(1) if m else None


def mutants(text):
    """Every mechanical change inside the functions of these steps (OWNER)."""
    out = []

    def ours(pos):
        return OWNER.get(fn_of(text, pos)) is not None and not line_of(text, pos).lstrip().startswith("//")

    for m in re.finditer(r"(?<![\w\[&])(\d+)(?![\w\]])", text):
        if not ours(m.start()):
            continue
        v = int(m.group(1))
        out.append((m.start(), m.end(), str(v + 1)))
        if v > 0:
            out.append((m.start(), m.end(), str(v - 1)))
    for a, b in SWAPS:
        for m in re.finditer(re.escape(a), text):
            if ours(m.start()):
                out.append((m.start(), m.end(), b))
    for m in re.finditer(r"^[ ]+((?:s|m|pic)\[[^\n]*\] = [^\n]*;|(?:best|better|pair|ok)\s*= [^\n]*;|ends_dropped\([^\n]*\);)\n", text, re.M):
        if ours(m.start()):
            out.append((m.start(), m.end(), ""))
    for m in re.finditer(r"!(?=pair|over)", text):
        if ours(m.start()):
            out.append((m.start(), m.end(), ""))
    return out


def run_one(job):
    k, fname, text, step = job
    d = os.path.join(HERE, "work", "mut", "m%d" % k)
    os.makedirs(d, exist_ok=True)
    srcs = []
    for x in FILES:
        dst = os.path.join(d, x)
        if x == fname:
            with open(dst, "w") as f:
                f.write(text)
        else:
            shutil.copy(os.path.join(REF, x), dst)
        srcs.append(dst)
    proof = os.path.join(d, "%s_proof%s_test.cho" % (MODULE[step], step))
    shutil.copy(os.path.join(RUN, "set", "proofs", os.path.basename(proof)), proof)
    killed = broken = False
    # a mutant can loop forever: its own process group, killed whole on the time limit (the test program is a
    # grandchild that would otherwise keep the pipes open)
    p = subprocess.Popen([CANCHO, "test", "--std", proof] + srcs, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, cwd=d, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=480)
        if "running " not in out:
            broken = True
        elif p.returncode != 0:
            killed = True
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, 9)
        p.communicate()
        killed = True
    shutil.rmtree(d, ignore_errors=True)
    return killed, broken


def main():
    texts = {x: open(os.path.join(REF, x)).read() for x in FILES}
    only = [x[7:] for x in sys.argv if x.startswith("--step=")]
    bad = 0
    if not only:
        print("== other readings of what is open: each must PASS ==", flush=True)
        jobs = [(5000 + i, FILE[st], swap(texts[FILE[st]], o, n), st) for i, (st, o, n, _) in enumerate(OPEN)]
        with ThreadPoolExecutor(JOBS) as ex:
            for (st, _, _, what), (killed, broken) in zip(OPEN, ex.map(run_one, jobs)):
                bad += killed or broken
                print("step %s  %-15s %s" % (st, "DID NOT COMPILE" if broken else ("FAILS (takes a side)" if killed else "passes"), what), flush=True)
        print("== named single-rule changes ==", flush=True)
        jobs = [(i, FILE[st], swap(texts[FILE[st]], o, n), st) for i, (st, o, n, _) in enumerate(NAMED)]
        tally = {}
        with ThreadPoolExecutor(JOBS) as ex:
            for (st, _, _, what), (killed, broken) in zip(NAMED, ex.map(run_one, jobs)):
                t = tally.setdefault(st, [0, 0, 0])
                t[0] += 1
                t[1] += killed
                t[2] += broken
                print("step %s  %-15s %s" % (st, "DID NOT COMPILE" if broken else ("fails" if killed else "PASSES"), what), flush=True)
        for st in sorted(tally):
            print("step %s: %d of %d named changes fail its test (%d did not compile)" % (st, tally[st][1], tally[st][0], tally[st][2]))
        if "--named" in sys.argv:
            return bad
    print("== mechanical changes ==", flush=True)
    jobs, meta = [], []
    k = 1000
    for fname in ("uvc_budget.cho", "uvc_probe.cho", "uvc_frame.cho"):
        text = texts[fname]
        for s, e, new in mutants(text):
            fn = fn_of(text, s)
            if only and OWNER[fn] not in only:
                continue
            jobs.append((k, fname, text[:s] + new + text[e:], OWNER[fn]))
            meta.append((fn, line_of(text, s).strip(), text[s:e].strip(), new.strip()))
            k += 1
    print(len(jobs), "mutants", flush=True)
    per = {}
    broken_n = 0
    with ThreadPoolExecutor(JOBS) as ex:
        for (fn, line, old, new), job, (killed, broken) in zip(meta, jobs, ex.map(run_one, jobs)):
            if broken:
                broken_n += 1
                continue
            t = per.setdefault(job[3], [0, 0])
            t[0] += 1
            t[1] += killed
            if not killed:
                print("ALIVE step %s in %s: `%s` -> `%s` in: %s" % (job[3], fn, old, new, line), flush=True)
    print("did not compile: %d" % broken_n)
    for st in sorted(per):
        print("step %s: %d of %d mechanical mutants of its functions fail its own test" % (st, per[st][1], per[st][0]))
    return bad


if __name__ == "__main__":
    sys.exit(main())
