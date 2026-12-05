#!/usr/bin/env python3
# A test ORACLE for section 38's rule: what of a Cut and a Specify can be judged without reading them. Not product logic.
# Usage: check_set.py <run dir> [<cancho compiler>]
# Prints one line a check, `ok` or `NO`, and ends 0 only when all hold. With a compiler, every stub is checked with it
# (`cancho test --std stub/tests/x_test.cho` and every file under stub/src, in the run directory); without, that line is `NO`.
import re, sys, os, subprocess
run = sys.argv[1]; cc = sys.argv[2] if len(sys.argv) > 2 else None; bad = 0
def check(name, cond, detail=""):
    global bad
    print(("ok  " if cond else "NO  ") + name + (" (" + str(detail) + ")" if detail != "" else ""))
    if not cond: bad += 1
def text(p):
    try: return open(os.path.join(run, p), encoding="utf-8").read()
    except OSError: return None
cut = text("set/cut.tsv"); steps = []; shape = cut is not None and cut.endswith("\n")
for l in (cut or "").split("\n")[:-1]:
    p = l.split("\t")
    if len(p) != 3 or not re.fullmatch(r"\d\d", p[0]) or not re.fullmatch(r"[a-z][a-z0-9_]*", p[2]) or not re.fullmatch(r"-|\d\d(,\d\d)*", p[1]): shape = False; continue
    steps.append((p[0], [] if p[1] == "-" else p[1].split(","), p[2]))
names = [s[0] for s in steps]
check("set/cut.tsv: every line is a step, its needs and a module, apart by one tab", shape and len(steps) > 0, len(steps))
check("steps are 01, 02, ... in order", names == ["%02d" % (i + 1) for i in range(len(steps))])
check("a step needs only earlier steps", all(n < s[0] and n in names for s in steps for n in s[1]))
check("between 4 and 20 steps", 4 <= len(steps) <= 20, len(steps))
mods = sorted(set(s[2] for s in steps))
check("every module is named for the class (begins uvc_)", all(m.startswith("uvc_") for m in mods), " ".join(mods))
specs = {s[0]: text("spec/%s.md" % s[0]) for s in steps}
check("a request for every step", all(v is not None for v in specs.values()), " ".join(k for k, v in specs.items() if v is None))
sizes = {k: len(v.encode()) for k, v in specs.items() if v is not None}
check("every request is at most 8,000 bytes", all(n <= 8000 for n in sizes.values()), " ".join("%s:%d" % kv for kv in sorted(sizes.items())))
check("no request holds a test part", all("## The test" not in v for v in specs.values() if v is not None))
fns = {}; nofn = []
for k, v in sorted(specs.items()):
    found = re.findall(r"^(?:pub )?fn ([a-z_][a-z0-9_]*)", v or "", re.M)
    if not found: nofn.append(k)
    for f in found: fns.setdefault(f, k)
check("every request names at least one function on a line beginning fn or pub fn", not nofn, " ".join(nofn))
stubs = {m: text("stub/src/%s.cho" % m) for m in mods}
check("a stub for every module of the cut", all(v is not None for v in stubs.values()), " ".join(k for k, v in stubs.items() if v is None))
allstub = "\n".join(v for v in stubs.values() if v is not None)
missing = [f for f in sorted(fns) if not re.search(r"^(?:pub )?fn %s\b" % re.escape(f), allstub, re.M)]
check("every function a request names is in a stub", not missing and len(fns) > 0, "%d functions; missing: %s" % (len(fns), " ".join(missing[:8])))
ok = False; why = "no compiler given"
if cc and stubs and all(v is not None for v in stubs.values()):
    # as the stage is told to: a throwaway test that imports every module, with every file under stub/src (a copied module of the checkout among them)
    if text("stub/tests/x_test.cho") is None: why = "no stub/tests/x_test.cho"
    else:
        files = sorted("stub/src/" + f for f in os.listdir(os.path.join(run, "stub/src")) if f.endswith(".cho"))
        r = subprocess.run([cc, "test", "--std", "stub/tests/x_test.cho"] + files, capture_output=True, text=True, cwd=run)
        ok = r.returncode == 0; why = (r.stdout + r.stderr).strip().split("\n")[0][:160] if not ok else "%d files" % len(files)
check("the stubs are accepted by the compiler", ok, why)
sys.exit(1 if bad else 0)
