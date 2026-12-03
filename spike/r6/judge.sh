#!/bin/sh
# R-6's hand check (docs/request-writer.md section 6): the base, plus the written patch, plus the hand change's own test files copied over it;
# then `cancho build`, `cancho test` and the hand change's script tests, as the audit runs them; for gateway issue 57 also the LAN probe.
# Prints HAND pass|fail last. A test oracle, not product logic.
# Usage: judge.sh <issue dir (has checkout/ at the base)> <written patch> <hand patch> <repo> <issue> <pilot dir>
set -u
d=$1; written=$2; hand=$3; repo=$4; issue=$5; pilot=$6
C=/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho
here=$(cd "$(dirname "$0")" && pwd)
t=$d/judge-tree; h=$d/hand-tree
rm -rf "$t" "$h"; cp -R "$d/checkout" "$t"; cp -R "$d/checkout" "$h"
(cd "$t" && patch -p1 -s -i "$written") || { echo "the written patch does not apply"; echo "HAND fail"; exit 0; }
(cd "$h" && patch -p1 -s -i "$hand") || { echo "the hand patch does not apply"; echo "HAND fail"; exit 0; }
files=$(grep -E '^\+\+\+ (tree|b)/tests/' "$hand" | sed -E 's#^\+\+\+ (tree|b)/##; s#[[:space:]].*$##')
for f in $files; do mkdir -p "$t/$(dirname "$f")"; cp "$h/$f" "$t/$f"; echo "hand test file: $f"; done
ok=1
(cd "$t" && $C build) > "$d/judge-build.out" 2>&1 || { ok=0; echo "build failed:"; tail -8 "$d/judge-build.out"; }
[ $ok = 1 ] && { (cd "$t" && $C test) > "$d/judge-test.out" 2>&1 || { ok=0; echo "tests failed:"; grep -v ' \.\.\. ok' "$d/judge-test.out" | tail -12; }; }
for f in $files; do
  case "$f" in
    tests/e2e/*.py) [ $ok = 1 ] && { (cd "$t" && "$pilot/script-test.sh" gateway "$f") > "$d/judge-script.out" 2>&1 || { ok=0; echo "script $f failed:"; tail -6 "$d/judge-script.out"; }; } ;;
    tests/conformance/*.py) [ $ok = 1 ] && { (cd "$t" && "$pilot/script-test.sh" conformance "$(basename "$f")") > "$d/judge-script.out" 2>&1 || { ok=0; echo "script $f failed:"; tail -6 "$d/judge-script.out"; }; } ;;
  esac
done
if [ $ok = 1 ] && [ "$repo-$issue" = gateway-57 ]; then
  ip=$(ipconfig getifaddr en1 || ipconfig getifaddr en0)
  (cd "$t" && CANCHO=$C python3 -I "$here/lan_probe.py" "$ip") > "$d/judge-lan.out" 2>&1
  cat "$d/judge-lan.out"
  grep -q '^admin 127.0.0.1: .*200' "$d/judge-lan.out" && grep -q "^admin $ip: refused" "$d/judge-lan.out" && grep -q "^plain $ip: .*200" "$d/judge-lan.out" || ok=0
fi
[ $ok = 1 ] && echo "HAND pass" || echo "HAND fail"
