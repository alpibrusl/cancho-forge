#!/usr/bin/env python3
# A test ORACLE for section 35's rule (and 38's, which added the last line): what of a design document can be judged without reading it. Not product logic.
# Usage: check_design.py <design.md> <checkout>
# Prints one line a check, `ok` or `NO`, and ends 0 only when all hold.
import re, sys, os
doc = open(sys.argv[1], encoding="utf-8").read(); top = sys.argv[2]
lines = doc.split("\n"); bad = 0
def check(name, cond, detail=""):
    global bad
    print(("ok  " if cond else "NO  ") + name + (" (" + detail + ")" if detail else ""))
    if not cond: bad += 1
heads = [l for l in lines if l.startswith("## ")]
nums = [re.match(r"## (\d)", h).group(1) for h in heads if re.match(r"## (\d)", h)]
check("five headings numbered 1 to 5", nums == ["1", "2", "3", "4", "5"], " ".join(nums))
check("at most 400 lines", len(lines) <= 400, str(len(lines)))
marks = re.findall(r"\*\*(host|machine|decision)\*\*", doc)
n = {k: marks.count(k) for k in ("host", "machine", "decision")}
check("at least 6 host items, 2 machine items, 1 decision", n["host"] >= 6 and n["machine"] >= 2 and n["decision"] >= 1, str(n))
cites = sorted(set(re.findall(r"((?:src|docs)/[A-Za-z0-9_./-]+\.(?:cho|md)):(\d+)", doc)))
good = 0; wrong = []
for f, ln in cites:
    p = os.path.join(top, f)
    if os.path.isfile(p) and 1 <= int(ln) <= sum(1 for _ in open(p, encoding="utf-8", errors="replace")): good += 1
    else: wrong.append(f + ":" + ln)
check("at least 8 places named as file:line", len(cites) >= 8, str(len(cites)))
check("every place named is a file of the checkout with that many lines", not wrong, ", ".join(wrong[:6]))
check("says what is not known", "not known" in doc.lower())
check("marks what is from memory", "from memory" in doc.lower())
check("speaks of isochronous transfers", "isochronous" in doc.lower())
check("says the cameras' configuration is 1,155 bytes (over the layer's 1,024)", ("1,155" in doc or "1155" in doc) and ("1,024" in doc or "1024" in doc))
sys.exit(1 if bad else 0)
