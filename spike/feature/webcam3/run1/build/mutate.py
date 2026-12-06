#!/usr/bin/env python3
"""Mutation run for the judge's proofs (xhci_iso, steps 01-06).

Each mutant is a changed copy of judge/ref/src/xhci_iso.cho, written to its own directory under judge/work/mut/, and
run against the proof of the step whose function was changed, exactly as the judge runs a proof:
`cancho test --std proofs/<proof> xhci_iso.cho`. Every run is its own process group, killed as a whole on timeout.

Kinds of mutant:
  wrong  -- a named wrong reading of a request (off-by-one, swapped refusal order, wrong bit, missing check, ...):
            must FAIL (killed)
  mech   -- mechanical (comparison/logic operator, literal +-1, deleted assignment): should fail; survivors are
            listed for review (some are equivalent: e.g. `s < x` -> `s <= x` on a power-of-two loop)

Outcomes: killed (tests ran and failed, or timed out), survived (test result: ok), invalid (did not compile).

Usage: python3 mutate.py [--jobs N] [--only STEP] [--no-mech] [--show-survivors]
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
REF = os.path.join(HERE, "ref", "src", "xhci_iso.cho")
PROOFS = os.path.join(HERE, "proofs")
WORK = os.path.join(HERE, "work", "mut")
CANCHO = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho"
TMP = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp"
TIMEOUT = 180

PROOF = {s: "xhci_iso_proof%s_test.cho" % s for s in ["01", "02", "03", "04", "05", "06"]}
FN_STEP = {"slot_size": "01", "tds_in_ring": "01", "td_buffer": "01", "isoch_trb": "02", "iso_endpoint": "03",
           "stop_endpoint": "04", "input_flags": "04", "event_kind": "05", "event_intervals": "06"}

# (step, name, old, new); old must occur exactly once in the reference
NAMED = [
    # ---- 01
    ("01", "slot_size: floor 32 not 64", "    var s = 64;\n", "    var s = 32;\n"),
    ("01", "slot_size: upper bound 3071", "if x < 1 || x > 3072 {", "if x < 1 || x > 3071 {"),
    ("01", "slot_size: x 0 accepted", "if x < 1 || x > 3072 {", "if x < 0 || x > 3072 {"),
    ("01", "slot_size: next power strictly above x", "    while s < x {", "    while s <= x {"),
    ("01", "tds_in_ring: slot checked before room", "    if room < 0 {\n        return 0 - 1;\n    }\n    if slot < 1 {\n        return 0 - 3;\n    }",
     "    if slot < 1 {\n        return 0 - 3;\n    }\n    if room < 0 {\n        return 0 - 1;\n    }"),
    ("01", "tds_in_ring: cap 256", "    if tds > 255 {\n        tds = 255;", "    if tds > 256 {\n        tds = 256;"),
    ("01", "tds_in_ring: no cap", "    if tds > 255 {\n        tds = 255;\n    }\n", ""),
    ("01", "tds_in_ring: 1 TD accepted", "    if tds < 2 {", "    if tds < 1 {"),
    ("01", "tds_in_ring: tds<2 is -1", "    if tds < 2 {\n        return 0 - 2;", "    if tds < 2 {\n        return 0 - 1;"),
    ("01", "tds_in_ring: no slot<1 check (traps on 0)", "    if slot < 1 {\n        return 0 - 3;\n    }\n", ""),
    ("01", "td_buffer: i == tds accepted", "if i < 0 || i > tds - 1 {", "if i < 0 || i > tds {"),
    ("01", "td_buffer: negative i accepted", "if i < 0 || i > tds - 1 {", "if i > tds - 1 {"),
    ("01", "td_buffer: (i+1)*slot", "return buffers + i * slot;", "return buffers + (i + 1) * slot;"),
    # ---- 02
    ("02", "length refused at 4096", "if length < 1 || length > 4096 {", "if length < 1 || length > 4095 {"),
    ("02", "packet refused at 1024", "if packet < 1 || packet > 1024 {", "if packet < 1 || packet > 1023 {"),
    ("02", "packet checked before length", "    if length < 1 || length > 4096 {\n        return 0 - 2;\n    }\n    if packet < 1 || packet > 1024 {\n        return 0 - 3;\n    }",
     "    if packet < 1 || packet > 1024 {\n        return 0 - 3;\n    }\n    if length < 1 || length > 4096 {\n        return 0 - 2;\n    }"),
    ("02", "len(o) checked last", "    if len(o) < 4 {\n        return 0 - 1;\n    }\n    if length < 1",
     "    if length < 1"),
    ("02", "boundary sum >= 0x10000 refused", "(buffer & 0xffff) + length > 0x10000", "(buffer & 0xffff) + length >= 0x10000"),
    ("02", "negative buffer accepted", "if buffer < 0 || (buffer & 0xffff)", "if (buffer & 0xffff)"),
    ("02", "cycle checked before buffer", "    if buffer < 0 || (buffer & 0xffff) + length > 0x10000 {\n        return 0 - 4;\n    }\n    if cycle != 0 && cycle != 1 {\n        return 0 - 5;\n    }",
     "    if cycle != 0 && cycle != 1 {\n        return 0 - 5;\n    }\n    if buffer < 0 || (buffer & 0xffff) + length > 0x10000 {\n        return 0 - 4;\n    }"),
    ("02", "TLBPC is t not t-1", "((t - 1) << 16)", "(t << 16)"),
    ("02", "t is floor not ceil", "let t = (length + packet - 1) / packet;", "let t = length / packet;"),
    ("02", "TLBPC masked to 4 bits", "((t - 1) << 16)", "(((t - 1) & 15) << 16)"),
    ("02", "TRB type 4 not 5", "(5 << 10) | (1 << 5) | (1 << 2) | cycle", "(4 << 10) | (1 << 5) | (1 << 2) | cycle"),
    ("02", "IOC bit 4 not 5", "(5 << 10) | (1 << 5) | (1 << 2) | cycle", "(5 << 10) | (1 << 4) | (1 << 2) | cycle"),
    ("02", "ISP bit missing", "(5 << 10) | (1 << 5) | (1 << 2) | cycle", "(5 << 10) | (1 << 5) | cycle"),
    ("02", "high dword shift 31", "o[1] = (buffer >> 32) & 0xffffffff;", "o[1] = (buffer >> 31) & 0xffffffff;"),
    ("02", "length mask 0xfff (12 bits)", "o[2] = length & 0x1ffff;", "o[2] = length & 0xfff;"),
    ("02", "o[4] written", "    o[3] = (1 << 31) | ((t - 1) << 16)", "    if len(o) > 4 {\n        o[4] = 0;\n    }\n    o[3] = (1 << 31) | ((t - 1) << 16)"),
    # ---- 03
    ("03", "attributes: 0 accepted", "if (attributes & 3) != 1 {", "if (attributes & 3) > 1 {"),
    ("03", "address bit 6", "if (address & 128) == 0 {", "if (address & 64) == 0 {"),
    ("03", "speed 2 accepted", "if speed != 1 && speed != 3 {", "if speed < 1 || speed > 3 {"),
    ("03", "full speed p 1024 accepted", "(speed == 1 && p > 1023)", "(speed == 1 && p > 1024)"),
    ("03", "high speed p 1024 refused", "(speed == 3 && p > 1024)", "(speed == 3 && p > 1023)"),
    ("03", "check 5 on packet not p", "    let p = packet & 0x7ff;\n    if p == 0 || (speed == 1 && p > 1023) || (speed == 3 && p > 1024) {",
     "    let p = packet & 0x7ff;\n    if p == 0 || (speed == 1 && packet > 1023) || (speed == 3 && packet > 1024) {"),
    ("03", "m from bits 12:11 read at shift 12", "let m = (packet >> 11) & 3;", "let m = (packet >> 12) & 3;"),
    ("03", "m 3 accepted", "if m == 3 || (speed == 1 && m != 0) {", "if speed == 1 && m != 0 {"),
    ("03", "m checked before p", "    if p == 0 || (speed == 1 && p > 1023) || (speed == 3 && p > 1024) {\n        return 0 - 5;\n    }\n    let m = (packet >> 11) & 3;\n    if m == 3 || (speed == 1 && m != 0) {\n        return 0 - 6;\n    }",
     "    let m = (packet >> 11) & 3;\n    if m == 3 || (speed == 1 && m != 0) {\n        return 0 - 6;\n    }\n    if p == 0 || (speed == 1 && p > 1023) || (speed == 3 && p > 1024) {\n        return 0 - 5;\n    }"),
    ("03", "binterval 0 accepted", "if binterval < 1 || binterval > 16 {", "if binterval < 0 || binterval > 16 {"),
    ("03", "ring checked for 8-alignment only", "if (ring & 15) != 0 {", "if (ring & 7) != 0 {"),
    ("03", "full-speed E = binterval - 1", "        e = binterval + 2;", "        e = binterval - 1;"),
    ("03", "high-speed E = binterval", "    var e = binterval - 1;", "    var e = binterval;"),
    ("03", "EP type 4 (iso OUT)", "o[1] = (5 << 3) | (m << 8) | (p << 16);", "o[1] = (1 << 3) | (m << 8) | (p << 16);"),
    ("03", "Mult in o[0] bits 9:8", "o[0] = (e << 16) | (((x >> 16) & 255) << 24);", "o[0] = (e << 16) | (m << 8) | (((x >> 16) & 255) << 24);"),
    ("03", "CErr 3 in o[1]", "o[1] = (5 << 3) | (m << 8) | (p << 16);", "o[1] = (5 << 3) | (3 << 1) | (m << 8) | (p << 16);"),
    ("03", "x = p (no m+1)", "let x = p * (m + 1);", "let x = p;"),
    ("03", "o[4] average TRB length 0", "o[4] = (x & 0xffff) | ((x & 0xffff) << 16);", "o[4] = (x & 0xffff) << 16;"),
    ("03", "o[2] without cycle", "o[2] = (ring & 0xfffffff0) | cycle;", "o[2] = ring & 0xfffffff0;"),
    ("03", "o[3] not shifted", "o[3] = (ring >> 32) & 0xffffffff;", "o[3] = 0;"),
    ("03", "len(o) < 4", "    if len(o) < 5 {\n        return 0 - 1;\n    }\n    if (attributes", "    if len(o) < 4 {\n        return 0 - 1;\n    }\n    if (attributes"),
    # ---- 04
    ("04", "stop: slot 0 accepted", "if slot < 1 || slot > 255 {", "if slot < 0 || slot > 255 {"),
    ("04", "stop: endpoint 32 accepted", "if endpoint < 1 || endpoint > 31 {", "if endpoint < 1 || endpoint > 32 {"),
    ("04", "stop: endpoint before slot", "    if slot < 1 || slot > 255 {\n        return 0 - 2;\n    }\n    if endpoint < 1 || endpoint > 31 {\n        return 0 - 3;\n    }",
     "    if endpoint < 1 || endpoint > 31 {\n        return 0 - 3;\n    }\n    if slot < 1 || slot > 255 {\n        return 0 - 2;\n    }"),
    ("04", "stop: type 16", "o[3] = (15 << 10) | (slot << 24)", "o[3] = (16 << 10) | (slot << 24)"),
    ("04", "stop: Suspend bit set", "o[3] = (15 << 10) | (slot << 24) | (endpoint << 16) | cycle;", "o[3] = (15 << 10) | (1 << 23) | (slot << 24) | (endpoint << 16) | cycle;"),
    ("04", "stop: o[0..2] not cleared", "    o[0] = 0;\n    o[1] = 0;\n    o[2] = 0;\n    o[3] = (15", "    o[3] = (15"),
    ("04", "flags: len checked first", "    if dci < 2 || dci > 31 {\n        return 0 - 1;\n    }\n    if drop != 0 && drop != 1 {\n        return 0 - 2;\n    }\n    if len(o) < 2 {\n        return 0 - 3;\n    }",
     "    if len(o) < 2 {\n        return 0 - 3;\n    }\n    if dci < 2 || dci > 31 {\n        return 0 - 1;\n    }\n    if drop != 0 && drop != 1 {\n        return 0 - 2;\n    }"),
    ("04", "flags: dci 1 accepted", "if dci < 2 || dci > 31 {", "if dci < 1 || dci > 31 {"),
    ("04", "flags: drop sense inverted", "    if drop == 1 {\n        o[0] = 1 << dci;", "    if drop == 0 {\n        o[0] = 1 << dci;"),
    ("04", "flags: add without slot bit", "o[1] = 1 | (1 << dci);", "o[1] = 1 << dci;"),
    ("04", "flags: o[0] untouched when drop 0", "    } else {\n        o[0] = 0;\n    }\n    o[1] = 1 | (1 << dci);", "    }\n    o[1] = 1 | (1 << dci);"),
    # ---- 05
    ("05", "event_kind: len < 5", "    if len(w) < 6 {\n        return 0 - 1;\n    }\n    if tds < 2", "    if len(w) < 5 {\n        return 0 - 1;\n    }\n    if tds < 2"),
    ("05", "event_kind: pointer checked before the table", "    if kind == 0 - 5 {\n        return 0 - 5;\n    }\n    if kind == 0 || kind == 3 {",
     "    if kind == 0 || kind == 3 || kind == 0 - 5 {"),
    ("05", "event_kind: pointer checked for kinds 1, 2", "    if kind == 0 || kind == 3 {\n        var found", "    if kind >= 0 {\n        var found"),
    ("05", "event_kind: Missed Service is 2", "    if c == 23 {\n        kind = 1;", "    if c == 23 {\n        kind = 2;"),
    ("05", "event_kind: Short Packet unknown", "if c == 1 || c == 13 || c == 3", "if c == 1 || c == 3"),
    ("05", "event_kind: 36 unknown", " || c == 31 || c == 36 {", " || c == 31 {"),
    ("05", "event_kind: 28 unknown", "if c == 26 || c == 27 || c == 28 {", "if c == 26 || c == 27 {"),
    ("05", "event_kind: Ring Underrun unknown", "if c == 15 || c == 14 {", "if c == 15 {"),
    ("05", "event_kind: pointer i up to tds", "        while i < tds {\n            if q == ring + 16 * i {\n                found = 1;",
     "        while i <= tds {\n            if q == ring + 16 * i {\n                found = 1;"),
    ("05", "event_kind: pointer stride 8", "            if q == ring + 16 * i {\n                found = 1;", "            if q == ring + 8 * i {\n                found = 1;"),
    ("05", "event_kind: expect == tds accepted", "expect > tds - 1", "expect > tds"),
    ("05", "event_kind: tds 256 accepted", "tds < 2 || tds > 255", "tds < 2 || tds > 256"),
    ("05", "event_kind: asked 0 accepted", "asked < 1 || asked > 4096", "asked < 0 || asked > 4096"),
    ("05", "event_kind: skipping not checked", " || (skipping != 0 && skipping != 1)", ""),
    # ---- 06
    ("06", "intervals: -4 not checked", "    if kind == 0 && (c == 1 || c == 13) && r > asked {\n        return 0 - 4;\n    }\n", ""),
    ("06", "intervals: -4 at r >= asked", "&& r > asked {", "&& r >= asked {"),
    ("06", "intervals: -4 for every kind-0 code", "    if kind == 0 && (c == 1 || c == 13) && r > asked {", "    if kind == 0 && r > asked {"),
    ("06", "intervals: no wrap of w[0]", "    if d < 0 {\n        d = d + tds;\n    }\n", ""),
    ("06", "intervals: w[0] = expect - i", "    var d = at - expect;", "    var d = expect - at;"),
    ("06", "intervals: kind 0 w[4] no wrap", "        w[4] = (at + 1) % tds;", "        w[4] = at + 1;"),
    ("06", "intervals: kind 3 w[4] = i + 1", "    } else {\n        w[4] = at;\n    }", "    } else {\n        w[4] = (at + 1) % tds;\n    }"),
    ("06", "intervals: kind 2 sets w[5]", "        w[4] = expect;\n        return 2;", "        w[4] = expect;\n        w[5] = 0;\n        return 2;"),
    ("06", "intervals: kind 1 w[5] = skipping", "        w[5] = 1;\n        return 1;", "        w[5] = skipping;\n        return 1;"),
    ("06", "intervals: kind 1 w[1] = 0", "        w[1] = 0 - 1;\n        w[4] = expect;\n        w[5] = 1;", "        w[1] = 0;\n        w[4] = expect;\n        w[5] = 1;"),
    ("06", "intervals: error codes w[3] = 1", "            w[3] = 2;", "            w[3] = 1;"),
    ("06", "intervals: kind 3 writes w[2], w[3]", "        return 0;\n    }\n    return 3;", "        return 0;\n    }\n    w[2] = 0;\n    w[3] = 0;\n    return 3;"),
    ("06", "intervals: w[2] = asked", "            w[2] = asked - r;", "            w[2] = asked;"),
    ("06", "intervals: words written before -4", "    if kind == 0 && (c == 1 || c == 13) && r > asked {\n        return 0 - 4;\n    }\n    var d",
     "    w[5] = 0;\n    if kind == 0 && (c == 1 || c == 13) && r > asked {\n        return 0 - 4;\n    }\n    var d"),
    ("06", "intervals: kind 1 and 2 answers swapped", "        w[5] = 1;\n        return 1;", "        w[5] = 1;\n        return 2;"),
]


def functions(text):
    out = []
    for mt in re.finditer(r"^pub fn (\w+)", text, re.M):
        start = mt.start()
        nxt = re.search(r"^}\s*$", text[start:], re.M)
        out.append((mt.group(1), start, start + nxt.end()))
    return out


OPS = [(r"<=", ["<", ">"]), (r">=", [">", "<"]), (r"(?<![<>=!-])<(?![=<])", ["<=", ">"]),
       (r"(?<![<>=!-])>(?![=>])", [">=", "<"]), (r"==", ["!="]), (r"!=", ["=="]),
       (r"&&", ["||"]), (r"\|\|", ["&&"])]


def mechanical(text):
    muts = []
    for name, s, e in functions(text):
        body = text[s:e]
        hdr = body.index("{") + 1
        lines = body[hdr:].split("\n")
        base = s + hdr
        off = 0
        for line in lines:
            lstart = base + off
            off += len(line) + 1
            code = line.split("//")[0]
            if not code.strip():
                continue
            for pat, reps in OPS:
                for mt in re.finditer(pat, code):
                    for r in reps:
                        new = text[:lstart + mt.start()] + r + text[lstart + mt.end():]
                        muts.append((FN_STEP[name], "%s: '%s' %s->%s" % (name, line.strip(), mt.group(0), r), new))
            for mt in re.finditer(r"(?<![\w.])(0x[0-9A-Fa-f]+|\d+)(?![\w.])", code):
                v = int(mt.group(0), 0)
                for nv in sorted({v + 1, v - 1} - {-1}):
                    lit = str(nv) if not mt.group(0).startswith("0x") else hex(nv)
                    new = text[:lstart + mt.start()] + lit + text[lstart + mt.end():]
                    muts.append((FN_STEP[name], "%s: '%s' %s->%s" % (name, line.strip(), mt.group(0), lit), new))
            st = code.strip()
            if re.match(r"^[\w\[\]\s+\-]+=[^=].*;$", st) and not st.startswith(("let ", "var ")):
                new = text[:lstart] + text[lstart + len(line) + 1:]
                muts.append((FN_STEP[name], "%s: delete '%s'" % (name, st), new))
    return muts


def run(d, proof_path, src_text):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "xhci_iso.cho"), "w") as f:
        f.write(src_text)
    env = dict(os.environ, TMPDIR=TMP)
    p = subprocess.Popen([CANCHO, "test", "--std", proof_path, "xhci_iso.cho"], cwd=d, env=env,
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
    args = sys.argv[1:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 6
    only = args[args.index("--only") + 1] if "--only" in args else None
    mech = "--no-mech" not in args
    show = "--show-survivors" in args
    os.makedirs(WORK, exist_ok=True)
    ref = open(REF).read()
    todo = []
    for step, name, old, new in NAMED:
        assert ref.count(old) == 1, (name, ref.count(old))
        todo.append((step, name, "wrong", ref.replace(old, new)))
    if mech:
        for step, name, new in mechanical(ref):
            todo.append((step, name, "mech", new))
    if only:
        todo = [x for x in todo if x[0] == only]
    results = []
    t0 = time.time()
    with cf.ThreadPoolExecutor(jobs) as ex:
        futs = {ex.submit(run, os.path.join(WORK, "m%04d" % i), os.path.join(PROOFS, PROOF[step]), text): (step, name, kind)
                for i, (step, name, kind, text) in enumerate(todo)}
        for fu in cf.as_completed(futs):
            step, name, kind = futs[fu]
            outcome, out = fu.result()
            results.append((step, kind, name, outcome, out))
    results.sort()
    print("%-4s %-6s %-16s %s" % ("step", "kind", "outcome", "mutant"))
    for step, kind, name, outcome, out in results:
        bad = not outcome.startswith("killed")
        if kind == "wrong" or (bad and (show or outcome == "invalid" or kind == "mech")):
            print("%-4s %-6s %-16s %s%s" % (step, kind, outcome, name, "  <-- " + outcome.upper() if bad else ""))
    print()
    print("summary by step: named killed/made; mechanical killed/made (survived, invalid); all valid killed/valid")
    for step in sorted(PROOF):
        r = [x for x in results if x[0] == step]
        w = [x for x in r if x[1] == "wrong"]
        m = [x for x in r if x[1] == "mech"]
        k = lambda xs: sum(x[3].startswith("killed") for x in xs)
        valid = [x for x in r if x[3] != "invalid"]
        print("  %s: named %d/%d; mech %d/%d (survived %d, invalid %d); all valid %d/%d" % (
            step, k(w), len(w), k(m), len(m), sum(x[3] == "survived" for x in m), sum(x[3] == "invalid" for x in m),
            k(valid), len(valid)))
    print("elapsed %.0fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
