#!/usr/bin/env python3
"""Changed copies of the judge's reference (ref/src), each run against the held-out test of the step whose
function it is in. A changed copy no test fails on is a hole in that test, or a change no caller can see.

    python3 mutate.py           the named single-rule changes (at least three a step), then every mechanical one

A step's test runs alone, so a mutant is counted only against its own step's test."""
import os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
SCRATCH = os.path.dirname(RUN)
CANCHO = os.path.join(os.path.dirname(SCRATCH), "cancho-d44389e2", "bin", "cancho")
ENV = dict(os.environ, TMPDIR=os.path.join(SCRATCH, "tmp"))
REF = os.path.join(HERE, "ref", "src")
FILES = ["uvc_desc.cho", "uvc_budget.cho", "uvc_probe.cho", "uvc_frame.cho"]
OWNER = {"packet_split": ["01", "02"], "walk": ["02"], "video_alternates": ["02"], "le32": ["03"], "formats": ["03"],
         "rate": ["04"], "microframe_bytes": ["05"], "room": ["08"], "probe_write": ["08"], "next_step": ["10"],
         "header": ["11"]}
MODULE = {"01": "uvc_desc", "02": "uvc_desc", "03": "uvc_desc", "04": "uvc_budget", "05": "uvc_budget",
          "08": "uvc_probe", "10": "uvc_probe", "11": "uvc_frame"}
SWAPS = [(" < ", " <= "), (" <= ", " < "), (" > ", " >= "), (" >= ", " > "), (" == ", " != "), (" != ", " == "),
         (" && ", " || "), (" || ", " && "), (" + ", " - "), (" - ", " + "), (" < ", " > "), (" > ", " < "),
         (" * ", " + "), (" / ", " * "), (" & ", " | "), (" >> ", " << "), ("true", "false"), ("false", "true")]

# (step, file, the text, what it becomes, the rule changed). Each text occurs once in its file.
NAMED = [
    ("02", "uvc_desc.cho", "if bad < 0 {\n        return bad;\n    }\n    if found < 0 {", "if bad < 0 && (k == 0 || put == 0 && k == 0) {\n        return bad;\n    }\n    if found < 0 {", "a broken descriptor after an alternate: the alternates before it are the answer"),
    ("02", "uvc_desc.cho", "nx != 0 - 5 {\n                    bad = 0 - 12;", "nx != 0 - 5 {\n                    bad = 0 - 9;", "a descriptor running past the cut is -9"),
    ("02", "uvc_desc.cho", "going = false;\n                if cut == 1 {\n                    bad = 0 - 12;\n                }", "going = false;", "a cut configuration walked to its cut is not refused"),
    ("01", "uvc_desc.cho", "if size > 1024 {\n        return 0 - 2;", "if size > 1023 {\n        return 0 - 2;", "a packet of 1,024 refused"),
    ("01", "uvc_desc.cho", "if size > 1024 {\n        return 0 - 2;", "if size > 1025 {\n        return 0 - 2;", "a packet of 1,025 taken"),
    ("01", "uvc_desc.cho", "if extra == 3 {\n        return 0 - 4;\n    }\n", "", "the reserved count not refused"),
    ("01", "uvc_desc.cho", "if size == 0 && extra != 0 {\n        return 0 - 5;", "if size == 0 && extra != 0 {\n        return 0 - 3;", "the refusal -5 answered as -3"),
    ("01", "uvc_desc.cho", "if size == 0 && extra != 0 {", "if size == 0 {", "a field of 0 refused"),
    ("01", "uvc_desc.cho", "m[1] = extra + 1;", "m[1] = extra;", "the count is the bits, not the bits plus 1"),
    ("01", "uvc_desc.cho", "if field < 0 || field > 65535 {\n        return 0 - 1;\n    }\n    let size = field & 2047;\n    let extra = field >> 11 & 3;\n    if size > 1024 {\n        return 0 - 2;\n    }\n    if extra == 3 {\n        return 0 - 4;\n    }",
     "if field < 0 || field > 65535 {\n        return 0 - 1;\n    }\n    let size = field & 2047;\n    let extra = field >> 11 & 3;\n    if extra == 3 {\n        return 0 - 4;\n    }\n    if size > 1024 {\n        return 0 - 2;\n    }", "the count judged before the size"),
    ("01", "uvc_desc.cho", "let extra = field >> 11 & 3;", "let extra = field >> 11 & 7;", "bit 13 read as part of the count"),
    ("01", "uvc_desc.cho", "pub fn packet_split[&m](field: int, m: &!m [int]) -> [] int {\n    if len(m) < 2 {\n        return 0 - 7;\n    }\n    if field < 0 || field > 65535 {\n        return 0 - 1;\n    }",
     "pub fn packet_split[&m](field: int, m: &!m [int]) -> [] int {\n    if field < 0 || field > 65535 {\n        return 0 - 1;\n    }\n    if len(m) < 2 {\n        return 0 - 7;\n    }", "the field judged before m"),
    ("02", "uvc_desc.cho", "if int_of(b[at + 5]) == 14 && int_of(b[at + 6]) == 2 {", "if int_of(b[at + 5]) == 14 {", "the subclass not asked"),
    ("02", "uvc_desc.cho", "if int_of(b[at + 2]) == found && int_of(b[at + 3]) != 0 {", "if int_of(b[at + 3]) != 0 {", "an alternate of another streaming interface taken"),
    ("02", "uvc_desc.cho", "if int_of(b[at + 2]) == found && int_of(b[at + 3]) != 0 {", "if int_of(b[at + 2]) == found {", "alternate 0 written"),
    ("02", "uvc_desc.cho", "m[o] = pending;", "m[o] = k + 1;", "the alternate's place written, not its setting byte"),
    ("02", "uvc_desc.cho", "m[o + 3] = field & 2047;", "m[o + 3] = field;", "the whole packet field written"),
    ("02", "uvc_desc.cho", "if l < 7 {", "if l < 6 {", "an endpoint of 6 bytes taken"),
    ("02", "uvc_desc.cho", "if packet_split(field, s) < 0 { bad = 0 - 10;", "if packet_split(field, s) < 0 { bad = 0 - 9;", "a refused packet field answered -9"),
    ("02", "uvc_desc.cho", "    let dry = walk(b, cnt, cut, m, 0);\n    if dry < 0 {\n        return dry;\n    }\n", "", "written while walking: a refusal after an alternate leaves numbers in m"),
    ("02", "uvc_desc.cho", "pending = 0 - 1;\n                            if int_of(b[at + 5]) == 14", "if int_of(b[at + 5]) == 14", "an endpoint of a later interface taken for an alternate without one"),
    ("02", "uvc_desc.cho", "if len(m) < 6 {\n        return 0 - 8;\n    }\n", "", "no -8"),
    ("02", "uvc_desc.cho", "if cnt < 0 {\n        return cnt;\n    }", "if cnt < 0 {\n        return 0 - 9;\n    }", "the header's refusal not passed through"),
    ("02", "uvc_desc.cho", "if k == room {\n                                        going = false;\n                                    }", "", "the walk does not stop when m is full"),
    ("03", "uvc_desc.cho", "m[w + 4] = le32(c, at + 17);", "m[w + 4] = le32(c, at + 13);", "dwMaxBitRate written for the largest picture"),
    ("03", "uvc_desc.cho", "if cnt == 0 {\n                                    cnt = 3;", "if cnt == 0 {\n                                    cnt = 1;", "a continuous frame read as one interval"),
    ("03", "uvc_desc.cho", "if wd == 0 || ht == 0 {", "if wd == 0 && ht == 0 {", "refused only when both width and height are 0"),
    ("03", "uvc_desc.cho", "if l < 26 + 4 * cnt {", "if l < 25 + 4 * cnt {", "a frame one byte short of its intervals taken"),
    ("03", "uvc_desc.cho", "m[fpos + 2] = m[fpos + 2] + 1;", "m[fpos + 2] = int_of(c[at + 4]);", "the frame count not counted"),
    ("03", "uvc_desc.cho", "m[w + 2] = 0;", "m[w + 2] = int_of(c[at + 4]);", "the format's own byte 4 as its count of frames"),
    ("03", "uvc_desc.cho", "if t == 36 && (st == 5 || st == 7) {", "if st == 5 || st == 7 {", "a type that is not 0x24 read as a frame"),
    ("03", "uvc_desc.cho", "if fpos < 0 {\n                    bad = 0 - 2;", "if fpos < 0 {\n                    bad = 0 - 3;", "a frame before any format answered -3"),
    ("03", "uvc_desc.cho", "if l < 3 || at + l > n {", "if l < 3 || at + l > len(c) {", "an item past n but inside the slice taken"),
    ("03", "uvc_desc.cho", "m[w + 1] = int_of(c[at + 3]);\n                                        m[w + 2] = wd;", "m[w + 1] = int_of(c[at + 3]);\n                                        m[w + 2] = ht;", "the height written as the width"),
    ("03", "uvc_desc.cho", "m[w + 7 + i] = le32(c, at + 26 + 4 * i);", "m[w + 7 + i] = le32(c, at + 26);", "every interval is the first"),
    ("04", "uvc_budget.cho", "if interval <= 0 {", "if interval < 0 {", "an interval of 0 not refused"),
    ("04", "uvc_budget.cho", "if bpp == 0 && max_frame <= 0 {\n        return 0 - 5;", "if bpp == 0 && max_frame <= 0 {\n        return 0 - 4;", "the refusal -5 answered as -4"),
    ("04", "uvc_budget.cho", "let top = 2147483648;", "let top = 2147483647;", "2^31 itself refused"),
    ("04", "uvc_budget.cho", "if all > top {\n        return 0 - 4;\n    }\n", "", "the bytes a second not judged"),
    ("04", "uvc_budget.cho", "if bpp < 0 {", "if bpp <= 0 {", "bpp 0 refused"),
    ("04", "uvc_budget.cho", "m[0] = all;\n    m[1] = fps;", "m[0] = fps;\n    m[1] = all;", "the two numbers exchanged"),
    ("04", "uvc_budget.cho", "if interval <= 0 {\n        return 0 - 1;\n    }\n    if width <= 0 || height <= 0 {\n        return 0 - 2;\n    }", "if width <= 0 || height <= 0 {\n        return 0 - 2;\n    }\n    if interval <= 0 {\n        return 0 - 1;\n    }", "width and height judged before the interval"),
    ("04", "uvc_budget.cho", "let fps = 10000000 / interval;", "let fps = (10000000 + interval / 2) / interval;", "frames a second rounded to the nearest"),
    ("05", "uvc_budget.cho", "if packet < 0 || packet > 1024 {", "if packet < 0 || packet > 1023 {", "a packet of 1,024 refused"),
    ("05", "uvc_budget.cho", "if trans < 1 || trans > 3 {", "if trans < 1 || trans > 4 {", "four transactions taken"),
    ("05", "uvc_budget.cho", "if alt == 0 {\n        return 0;\n    }\n", "", "alternate 0 gives bytes"),
    ("05", "uvc_budget.cho", "    if trans < 1 || trans > 3 {\n        return 0 - 2;\n    }\n    if alt == 0 {\n        return 0;\n    }", "    if alt == 0 {\n        return 0;\n    }\n    if trans < 1 || trans > 3 {\n        return 0 - 2;\n    }", "alternate 0 answers 0 before the transactions are judged"),
    ("05", "uvc_budget.cho", "if packet == 0 {\n        return 0 - 3;\n    }\n", "", "a zero packet is no refusal"),
    ("08", "uvc_probe.cho", "p[0] = byte_of(1);", "p[0] = byte_of(0);", "the hint written 0"),
    ("08", "uvc_probe.cho", "if len < 26 || len > 34 {", "if len < 26 || len > 35 {", "a length of 35 taken"),
    ("08", "uvc_probe.cho", "if len < 26 || len > 34 {", "if len != 26 && len != 34 {", "only 26 and 34 taken"),
    ("08", "uvc_probe.cho", "if fmt <= 0 || fmt > 255 {", "if fmt <= 0 || fmt > 256 {", "a format index of 256 taken"),
    ("08", "uvc_probe.cho", "if interval < 0 || interval > 4294967295 {", "if interval < 0 || interval > 4294967296 {", "an interval of 2^32 taken"),
    ("08", "uvc_probe.cho", "p[4] = byte_of(interval % 256);\n    p[5] = byte_of(interval / 256 % 256);\n    p[6] = byte_of(interval / 65536 % 256);\n    p[7] = byte_of(interval / 16777216 % 256);",
     "p[7] = byte_of(interval % 256);\n    p[6] = byte_of(interval / 256 % 256);\n    p[5] = byte_of(interval / 65536 % 256);\n    p[4] = byte_of(interval / 16777216 % 256);", "the interval high byte first"),
    ("08", "uvc_probe.cho", "p[7] = byte_of(interval / 16777216 % 256);\n", "p[7] = byte_of(interval / 16777216 % 256);\n    p[8] = byte_of(0);\n", "byte 8 cleared"),
    ("08", "uvc_probe.cho", "if len > room(p) {\n        return 0 - 2;\n    }\n    if fmt <= 0 || fmt > 255 {\n        return 0 - 3;\n    }", "if fmt <= 0 || fmt > 255 {\n        return 0 - 3;\n    }\n    if len > room(p) {\n        return 0 - 2;\n    }", "the format index judged before the slice"),
    ("10", "uvc_probe.cho", "if for_step == 3 {\n        return 4;\n    }\n", "", "COMMIT's success answers 4 only by chance of 3 + 1 (the same number: must survive)"),
    ("10", "uvc_probe.cho", "if ok == 0 {\n        return 4;", "if ok == 0 {\n        return for_step;", "a refused step asked again"),
    ("10", "uvc_probe.cho", "if done < 0 - 1 || done > 3 {", "if done < 0 - 1 || done > 2 {", "done 3 refused"),
    ("10", "uvc_probe.cho", "if done < 0 - 1 || done > 3 {", "if done < 0 || done > 3 {", "done -1 refused"),
    ("10", "uvc_probe.cho", "return for_step + 1;", "return for_step + 2;", "a step skipped"),
    ("10", "uvc_probe.cho", "    if for_step != done + 1 {\n        return 0 - 2;\n    }\n    if ok != 0 && ok != 1 {\n        return 0 - 3;\n    }", "    if ok != 0 && ok != 1 {\n        return 0 - 3;\n    }\n    if for_step != done + 1 {\n        return 0 - 2;\n    }", "ok judged before the step"),
    ("10", "uvc_probe.cho", "if ok != 0 && ok != 1 {\n        return 0 - 3;\n    }\n", "", "any ok but 0 is a success"),
    ("11", "uvc_frame.cho", "need = need + 6;", "need = need + 4;", "the clock taken for 4 bytes"),
    ("11", "uvc_frame.cho", "if l < 2 || l > n {", "if l < 2 || l >= n {", "a header that is the whole payload refused"),
    ("11", "uvc_frame.cho", "m[2] = f >> 6 & 1;", "m[2] = f >> 7 & 1;", "ERR read from the end-of-header bit"),
    ("11", "uvc_frame.cho", "if l < need {\n        return 0 - 3;\n    }\n    if len(m) < 3 {\n        return 0 - 4;\n    }", "if len(m) < 3 {\n        return 0 - 4;\n    }\n    if l < need {\n        return 0 - 3;\n    }", "m judged before the flags"),
    ("11", "uvc_frame.cho", "if l < 2 || l > n {", "if l < 1 || l > n {", "a header length of 1 taken"),
    ("11", "uvc_frame.cho", "if l < 2 || l > n {", "if l < 2 || l > len(p) {", "a header past n but inside the slice taken"),
    ("11", "uvc_frame.cho", "return l;\n}", "return need;\n}", "the offset is what the flags need, not byte 0"),
]


# Other readings of what a request leaves open (judge-list.md): each must PASS its step's test, since the test
# may not take a side there.
OPEN = [
    ("01", "uvc_desc.cho", "if size == 0 && extra != 0 {", "if size == 0 && field >> 11 != 0 {", "0x2000 refused -5, as the request's example says"),
    ("02", "uvc_desc.cho", "if l < 9 {\n                        bad = 0 - 10;", "if l < 4 {\n                        bad = 0 - 10;", "an interface of 4 to 8 bytes is read"),
    ("03", "uvc_desc.cho", "if w + 7 + cnt > len(m) {", "if w + 8 + cnt > len(m) {", None),
    ("08", "uvc_probe.cho", "if fmt <= 0 || fmt > 255 {", "if fmt == 0 || fmt > 255 || fmt < 0 - 5 {", "an index under 0 is not refused by -3 (down to -5)"),
    ("10", "uvc_probe.cho", "if for_step == 3 {", "if for_step >= 3 {", "step 4 succeeded: the stop"),
]
EIGHT = [("m[w + 7 + i] = le32(c, at + 26 + 4 * i);", "m[w + 8 + i] = le32(c, at + 26 + 4 * i);"),
         ("m[w + 6] = cnt;", "m[w + 6] = cnt;\n m[w + 7] = int_of(c[at + 25]);"),
         ("w = w + 7 + cnt;", "w = w + 8 + cnt;")]


def swap(text, old, new):
    pat = re.compile(r"\s+".join(re.escape(tok) for tok in old.split()))
    assert len(pat.findall(text)) == 1, old
    return pat.sub(lambda _m: new, text, count=1)


def readings(texts):
    print("== other readings of what is open: each must pass ==", flush=True)
    jobs = []
    for i, (step, fname, old, new, what) in enumerate(OPEN):
        text = swap(texts[fname], old, new)
        if what is None:
            for o, n in EIGHT:
                text = swap(text, o, n)
            what = "a frame is eight numbers (the eighth is bFrameIntervalType) and then its intervals"
            OPEN[i] = (step, fname, old, new, what)
        jobs.append((5000 + i, fname, text, [step]))
    bad = 0
    with ThreadPoolExecutor(4) as ex:
        for (step, fname, old, new, what), (killed, broken) in zip(OPEN, ex.map(run_one, jobs)):
            bad += bool(killed or broken)
            print("step %s  %-8s %s" % (step, "DID NOT COMPILE" if broken else ("FAILS" if killed else "passes"), what), flush=True)
    return bad


def line_of(text, pos):
    return text[text.rfind("\n", 0, pos) + 1:text.find("\n", pos)]


def fn_of(text, pos):
    m = None
    for m in re.finditer(r"^(?:pub )?fn (\w+)", text[:pos], re.M):
        pass
    return m.group(1) if m else None


def mutants(text):
    out = []
    start = text.index("\npub fn ") if "\nfn " not in text else min(text.index("\npub fn "), text.index("\nfn "))
    for m in re.finditer(r"(?<![\w\[&])(\d+)(?![\w\]])", text):
        line = line_of(text, m.start())
        if m.start() < start or line.lstrip().startswith("//"):
            continue
        v = int(m.group(1))
        out.append((m.start(), m.end(), str(v + 1)))
        if v > 0:
            out.append((m.start(), m.end(), str(v - 1)))
    for a, b in SWAPS:
        for m in re.finditer(re.escape(a), text):
            line = line_of(text, m.start())
            if m.start() < start or line.lstrip().startswith("//"):
                continue
            out.append((m.start(), m.end(), b))
    for m in re.finditer(r"^[ ]+((?:m|p)\[[^\n]*\] = [^\n]*;|(?:pending|found|bad|going|need|size|cnt|fpos|w|at|k) = [^\n]*;)\n", text, re.M):
        if m.start() >= start:
            out.append((m.start(), m.end(), ""))
    return out


def run_one(job):
    k, fname, text, steps = job
    d = os.path.join(HERE, "work", "mut", "m%d" % k)
    os.makedirs(d, exist_ok=True)
    srcs = []
    for x in ["usb_desc.cho"] + FILES:
        dst = os.path.join(d, x)
        if x == fname:
            with open(dst, "w") as f:
                f.write(text)
        else:
            shutil.copy(os.path.join(REF, x), dst)
        srcs.append(dst)
    killed, broken = [], False
    for step in steps:
        proof = os.path.join(RUN, "set", "proofs", "%s_proof%s_test.cho" % (MODULE[step], step))
        try:
            p = subprocess.run([CANCHO, "test", "--std", proof] + srcs, env=ENV, capture_output=True, text=True, timeout=300, cwd=d)
            if "running " not in p.stdout + p.stderr:
                broken = True
                break
            if p.returncode != 0:
                killed.append(step)
        except subprocess.TimeoutExpired:
            killed.append(step)
    shutil.rmtree(d)
    return killed, broken


def main():
    texts = {x: open(os.path.join(REF, x)).read() for x in FILES}
    if "--readings" in sys.argv:
        sys.exit(readings(texts))
    print("== named single-rule changes ==", flush=True)
    jobs = []
    for i, (step, fname, old, new, what) in enumerate(NAMED):
        pat = re.compile(r"\s+".join(re.escape(tok) for tok in old.split()))      # white space is not compared
        found = pat.findall(texts[fname])
        assert len(found) == 1, (step, what, len(found))
        tail = "\n" if old.endswith("\n") else ""
        jobs.append((i, fname, pat.sub(lambda _m: new.rstrip("\n") + tail if new else "", texts[fname], count=1), [step]))
    tally = {}
    with ThreadPoolExecutor(8) as ex:
        for (step, fname, old, new, what), (killed, broken) in zip(NAMED, ex.map(run_one, jobs)):
            t = tally.setdefault(step, [0, 0])
            t[0] += 1
            t[1] += bool(killed)
            print("step %s  %-8s %s" % (step, "DID NOT COMPILE" if broken else ("fails" if killed else "PASSES"), what), flush=True)
    for step in sorted(tally):
        print("step %s: %d of %d named changes fail its test" % (step, tally[step][1], tally[step][0]))
    if "--named" in sys.argv:
        return
    only = [x[7:] for x in sys.argv if x.startswith("--step=")]
    print("== mechanical changes ==", flush=True)
    jobs, meta = [], []
    k = 1000
    for fname in FILES:
        text = texts[fname]
        for s, e, new in mutants(text):
            fn = fn_of(text, s)
            if only and OWNER[fn][0] not in only:
                continue
            jobs.append((k, fname, text[:s] + new + text[e:], OWNER[fn]))
            meta.append((fn, line_of(text, s).strip(), text[s:e].strip(), new.strip()))
            k += 1
    print(len(jobs), "mutants", flush=True)
    per = {}
    total = broken_n = 0
    with ThreadPoolExecutor(8) as ex:
        for (fn, line, old, new), (killed, broken) in zip(meta, ex.map(run_one, jobs)):
            if broken:
                broken_n += 1
                continue
            total += 1
            own = OWNER[fn][0]
            t = per.setdefault(own, [0, 0])
            t[0] += 1
            if own in killed:
                t[1] += 1
            else:
                print("ALIVE step %s in %s: `%s` -> `%s` in: %s%s" % (own, fn, old, new, line, " (02's test fails)" if killed else ""), flush=True)
    print("did not compile: %d; ran: %d" % (broken_n, total))
    for step in sorted(per):
        print("step %s: %d of %d mechanical mutants of its functions fail its own test" % (step, per[step][1], per[step][0]))


def sweep():
    # the compiler builds a test's program beside the test file and can leave it there when runs overlap
    proofs = os.path.join(RUN, "set", "proofs")
    for x in os.listdir(proofs):
        if ".cancho-test." in x:
            os.remove(os.path.join(proofs, x))


if __name__ == "__main__":
    try:
        main()
    finally:
        sweep()
