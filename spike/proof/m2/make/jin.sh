#!/bin/sh
# In the suite's container: build /src, keep its tools in /out, then run the finder's script (/proof.patch) as the repository's gate runs one. 0 passes, 1 fails, 10 does not build, 2 not run.
mkdir /tmp/w && cp -r /src/. /tmp/w/ && cd /tmp/w && rm -rf build || exit 2
cancho build > /tmp/o 2>&1 || { tail -c 1500 /tmp/o; exit 10; }
cp build/* /out/ 2>/dev/null
f=$(grep '^+++ ' /proof.patch | sed 's|^+++ b/||; s|^+++ ||' | head -1); rm -f "$f"
patch -p1 -s -f < /proof.patch && [ -s "$f" ] || { echo PROOF-NOAPPLY; exit 2; }
python3 -W ignore -m unittest discover -s tests/conformance -p "$(basename "$f")" > /tmp/o 2>&1; rc=$?
grep -E '^(FAIL|ERROR): |^Ran |^OK|ImportError|_FailedTest' /tmp/o | cut -c1-200
grep -qE 'ImportError|_FailedTest|^Ran 0 ' /tmp/o && exit 2
[ $rc = 0 ] || exit 1
