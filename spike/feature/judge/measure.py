#!/usr/bin/env python3
"""Section 65's measure: the session's held-out tests and a judge stage's, against the same mutants of the accepted code.

A measurement's tool (Python as a test oracle, as CLAUDE.md allows); no part of Forge.

For one set (webcam2, webcam3 or markers):
  1. every proof of both judges is run on the accepted code, unchanged: it must pass;
  2. mechanical mutants (section 62's kinds: each comparison and logic operator, each literal plus and minus one, each
     assignment deleted) are made of every function the set's requests name, in the accepted modules;
  3. each mutant is run against every proof of its module, the session's and the stage's apart; a judge kills it when one of
     its proofs fails or runs past the time limit.

Usage: python3 measure.py <set> <stage proofs dir> <out dir> [--jobs N]
Prints a summary and writes <out>/mutants.tsv (id, function, change, session, stage) and <out>/baseline.tsv.
"""
import concurrent.futures as cf
import os
import re
import shutil
import signal
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FEAT = os.path.dirname(HERE)
CANCHO = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho"
TMP = "/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp"
TIMEOUT = 120

SETS = {
    "webcam2": {"src": "webcam2/run1/build/src", "extra": ["webcam2/run1/stages/stub/src/uvc_frame.cho.txt"],
                "proofs": "webcam2/run1/build/proofs", "spec": "webcam2/run1/stages/spec"},
    "webcam3": {"src": "webcam3/run1/build/src", "extra": [],
                "proofs": "webcam3/run1/build/proofs", "spec": "webcam3/run1/stages/spec"},
    "markers": {"src": "markers/run1/build/src", "extra": ["markers/run1/stages/stub/src/uvc_frame.cho.txt"],
                "proofs": "markers/run1/build/proofs", "spec": "markers/run1/stages/spec"},
}

OPS = [(r"<=", ["<", ">"]), (r">=", [">", "<"]), (r"(?<![<>=!-])<(?![=<])", ["<=", ">"]),
       (r"(?<![<>=!-])>(?![=>])", [">=", "<"]), (r"==", ["!="]), (r"!=", ["=="]),
       (r"&&", ["||"]), (r"\|\|", ["&&"])]


def plain(name):
    return name[:-4] if name.endswith(".txt") else name


def named_functions(spec_dir):
    names = set()
    for f in os.listdir(spec_dir):
        if f.endswith(".md"):
            for m in re.finditer(r"^(?:pub )?fn (\w+)", open(os.path.join(spec_dir, f)).read(), re.M):
                names.add(m.group(1))
    return names


def functions(text):
    out = []
    for mt in re.finditer(r"^(?:pub )?fn (\w+)", text, re.M):
        start = mt.start()
        nxt = re.search(r"^}\s*$", text[start:], re.M)
        out.append((mt.group(1), start, start + nxt.end()))
    return out


def mechanical(fname, text, wanted):
    muts = []
    for name, s, e in functions(text):
        if name not in wanted:
            continue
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
                        muts.append((name, fname, "'%s' %s->%s" % (line.strip(), mt.group(0), r), new))
            for mt in re.finditer(r"(?<![\w.])(0x[0-9A-Fa-f]+|\d+)(?![\w.])", code):
                v = int(mt.group(0), 0)
                for nv in sorted({v + 1, v - 1} - {-1}):
                    lit = str(nv) if not mt.group(0).startswith("0x") else hex(nv)
                    new = text[:lstart + mt.start()] + lit + text[lstart + mt.end():]
                    muts.append((name, fname, "'%s' %s->%s" % (line.strip(), mt.group(0), lit), new))
            st = code.strip()
            if re.match(r"^[\w\[\]\s+\-]+=[^=].*;$", st) and not st.startswith(("let ", "var ")):
                new = text[:lstart] + text[lstart + len(line) + 1:]
                muts.append((name, fname, "delete '%s'" % st, new))
    return muts


def run_proof(d, proof_path, srcs):
    shutil.copy(proof_path, os.path.join(d, "t_test.cho"))
    env = dict(os.environ, TMPDIR=TMP)
    p = subprocess.Popen([CANCHO, "test", "--std", "t_test.cho"] + srcs, cwd=d, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=TIMEOUT)
        out = out.decode(errors="replace")
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        return "timeout", ""
    if "test result: ok" in out:
        return "pass", out
    if "test result: FAILED" in out:
        return "fail", out
    return "invalid", out


def judge_run(d, proofs, srcs):
    """killed when one proof fails or times out; invalid when none ran (a mutant that does not compile)."""
    seen_invalid = False
    for pf in proofs:
        r, _ = run_proof(d, pf, srcs)
        if r in ("fail", "timeout"):
            return "killed"
        if r == "invalid":
            seen_invalid = True
    return "invalid" if seen_invalid else "survived"


def proofs_of(dirpath, module):
    return sorted(os.path.join(dirpath, f) for f in os.listdir(dirpath)
                  if plain(f).startswith(module + "_proof") and plain(f).endswith("_test.cho"))


def setup(work, files):
    os.makedirs(work, exist_ok=True)
    for name, text in files.items():
        with open(os.path.join(work, name), "w") as f:
            f.write(text)
    return sorted(files)


def main():
    args = sys.argv[1:]
    jobs = 8
    if "--jobs" in args:
        i = args.index("--jobs")
        jobs = int(args[i + 1])
        del args[i:i + 2]
    set_, stage_dir, out = args
    conf = SETS[set_]
    os.makedirs(out, exist_ok=True)
    work_root = os.path.join(out, "work")
    shutil.rmtree(work_root, ignore_errors=True)
    files = {}
    srcdir = os.path.join(FEAT, conf["src"])
    for f in os.listdir(srcdir):
        files[plain(f)] = open(os.path.join(srcdir, f)).read()
    for e in conf["extra"]:
        files[plain(os.path.basename(e))] = open(os.path.join(FEAT, e)).read()
    session_dir = os.path.join(FEAT, conf["proofs"])
    wanted = named_functions(os.path.join(FEAT, conf["spec"]))
    built = sorted(m for m in files if any(proofs_of(session_dir, m[:-4])))

    # 1. the baseline: every proof on the accepted code
    base = []
    d = os.path.join(work_root, "base")
    srcs = setup(d, files)
    for who, pdir in (("session", session_dir), ("stage", stage_dir)):
        for m in built:
            for pf in proofs_of(pdir, m[:-4]):
                r, o = run_proof(d, pf, srcs)
                base.append((who, os.path.basename(pf), r))
    with open(os.path.join(out, "baseline.tsv"), "w") as f:
        for row in base:
            f.write("\t".join(row) + "\n")

    # 2 and 3. the mutants
    muts = []
    for m in built:
        muts += mechanical(m, files[m], wanted)

    def one(i):
        name, fname, desc, text = muts[i]
        d = os.path.join(work_root, "m%05d" % i)
        fs = dict(files)
        fs[fname] = text
        srcs = setup(d, fs)
        mod = fname[:-4]
        s = judge_run(d, proofs_of(session_dir, mod), srcs)
        t = judge_run(d, proofs_of(stage_dir, mod), srcs)
        shutil.rmtree(d, ignore_errors=True)
        return i, name, desc, s, t

    rows = []
    with cf.ThreadPoolExecutor(max_workers=jobs) as ex:
        for r in ex.map(one, range(len(muts))):
            rows.append(r)
    with open(os.path.join(out, "mutants.tsv"), "w") as f:
        f.write("id\tfunction\tchange\tsession\tstage\n")
        for i, name, desc, s, t in rows:
            f.write("%d\t%s\t%s\t%s\t%s\n" % (i, name, desc.replace("\t", " "), s, t))
    shutil.rmtree(work_root, ignore_errors=True)

    sk = [r for r in rows if r[3] == "killed"]
    both = [r for r in sk if r[4] == "killed"]
    stage_only = [r for r in rows if r[4] == "killed" and r[3] == "survived"]
    bad_base = [b for b in base if b[2] != "pass"]
    print("set %s: %d proofs on the accepted code, %d not passing %s" % (set_, len(base), len(bad_base),
          [b[:2] for b in bad_base]))
    print("mutants %d (invalid for the session %d); session kills %d; stage kills %d of those (%.1f%%); stage alone kills %d"
          % (len(rows), sum(1 for r in rows if r[3] == "invalid"), len(sk), len(both),
             100.0 * len(both) / max(1, len(sk)), len(stage_only)))


if __name__ == "__main__":
    main()
