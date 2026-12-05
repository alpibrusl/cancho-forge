#!/bin/sh
# The harness's own test (docs/feature-pipeline.md, section 21): run.sh with a stand-in for the build tool, no model and no key.
# Six steps: 02 is never built; 03 needs it; 04 does not, but its held-out test calls 02's function; 05 is stuck once and built
# when put again from a fresh start; 06 needs 05. Then, on the keyboard's real set and no build at all, what the harness reads of
# the held-out tests. Usage: [FORGE=<forge binary>] test-run.sh <cancho>      Exit 0: every line held.
set -u
cancho=$1; here=$(cd "$(dirname "$0")" && pwd)
forge=${FORGE:-}; unset FORGE   # only the last two runs are given it
d=$(mktemp -d "${TMPDIR:-/tmp}/forge-harness-XXXXXX") || exit 2
fail=0; expect() { if [ "$2" = "$3" ]; then echo "ok: $1"; else echo "FAIL: $1: got '$2', wanted '$3'"; fail=1; fi; }
mkdir -p "$d/set/issues" "$d/set/proofs" "$d/seed/src" "$d/seed/tests" "$d/recipes"
printf 'edition 12;\n\nmodule boot;\n\npub fn zero() -> [] int {\n    return 0;\n}\n' > "$d/seed/src/boot.cho"
# step <NN> <module> <fn> <value> <proof calls: module.fn ...>
step() {
  n=$1; m=$2; f=$3; v=$4; shift 4
  printf '# step %s\n\n```\npub fn %s() -> [] int\n```\n' "$n" "$f" > "$d/set/issues/$n.md"
  { printf 'edition 12;\n\nimport std.test;\n'; for c in "$m.$f" "$@"; do echo "import ${c%%.*};"; done | sort -u
    printf '\nfn test_it() -> [] int {\n    test.assert(%s.%s() == %s);\n' "$m" "$f" "$v"; for c in "$@"; do printf '    test.assert(%s() > 0);\n' "$c"; done
    printf '    return 0;\n}\n'; } > "$d/set/proofs/${m}_proof${n}_test.cho"
  mkdir -p "$d/p/base/src" "$d/p/tree/src"; rm -f "$d/p/tree/src"/*
  printf 'edition 12;\n\nmodule %s;\n\npub fn %s() -> [] int {\n    return %s;\n}\n' "$m" "$f" "$v" > "$d/p/tree/src/$m.cho"
  ( cd "$d/p" && diff -ruN base tree > "$d/recipes/$n.patch" )
}
step 01 a one 1; step 02 b two 2; step 03 c three 3; step 04 e four 4 b.two; step 05 f five 5; step 06 g six 6
printf '01\t-\n02\t-\n03\t02\n04\t01\n05\t-\n06\t05\n' > "$d/set/needs.tsv"
# the stand-in: step 02 is always stuck; step 05 is stuck the first time it is asked; the others are built at once
cat > "$d/fake.sh" <<'FAKE'
#!/bin/sh
while [ $# -gt 0 ]; do case "$1" in --change) c=$2;; --work) w=$2;; esac; shift; done
n=$(basename "$(dirname "$c")"); mkdir -p "$w"; echo x >> "$RECIPES/$n.asked"
if [ "$n" = 02 ] || { [ "$n" = 05 ] && [ "$(wc -l < "$RECIPES/$n.asked")" -lt 2 ]; }; then
  printf '[CHANGE_ATTEMPT]\t1\trefused\ttests-failed\n[CHANGE_VERDICT]\tstuck\n'; exit 1; fi
cp "$RECIPES/$n.patch" "$w/change.patch"; printf '[CHANGE_ATTEMPT]\t1\tpassed\n[CHANGE_VERDICT]\tdone\n'
FAKE
chmod +x "$d/fake.sh"; printf '#!/bin/sh\nexit 9\n' > "$d/never.sh"; chmod +x "$d/never.sh"
echo '{"agent":"none"}' > "$d/op.json"
RECIPES=$d/recipes sh "$here/run.sh" "$d/set" "$d/seed" "$cancho" "$d/fake.sh" "$d/op.json" 1 "$d/out" > "$d/run.out" 2>&1
row() { awk -F'\t' -v s="$1" '$1 == s { print $2 "|" $3 "|" $4 }' "$d/out/results.tsv"; }
expect "01 is built and judged" "$(row 01)" "accepted|1|pass"
expect "02 is stuck, and was put again once from a fresh start" "$(row 02)" "refused (tests-failed)|1+1|-"
expect "03 needs 02: not built, nothing asked" "$(row 03)$(ls "$d/recipes/03.asked" 2> /dev/null)" "skipped (needs 02)|0|-"
expect "04 is built; its held-out test calls 02's function: not judged, not failed" "$(row 04)" "accepted|1|unjudged (needs 02)"
expect "05 is stuck once and built when put again" "$(row 05)" "accepted|1+1|pass"
expect "06 needs 05, which is done" "$(row 06)" "accepted|1|pass"
# FRESH=0: a stuck step is not put again
RECIPES=$d/recipes2; mkdir -p "$RECIPES"; cp "$d/recipes"/*.patch "$RECIPES/"
RECIPES=$RECIPES FRESH=0 sh "$here/run.sh" "$d/set" "$d/seed" "$cancho" "$d/fake.sh" "$d/op.json" 1 "$d/out0" > "$d/run0.out" 2>&1
expect "FRESH=0: 05 stays stuck, and 06 is skipped" "$(awk -F'\t' '$1 == "05" || $1 == "06" { printf "%s|%s ", $2, $3 }' "$d/out0/results.tsv")" "refused (tests-failed)|1 skipped (needs 05)|0 "
# a set with no needs.tsv behaves as before: everything is tried, and a held-out test that cannot compile fails
rm "$d/set/needs.tsv"; RECIPES=$d/recipes3; mkdir -p "$RECIPES"; cp "$d/recipes"/*.patch "$RECIPES/"
RECIPES=$RECIPES FRESH=0 sh "$here/run.sh" "$d/set" "$d/seed" "$cancho" "$d/fake.sh" "$d/op.json" 1 "$d/out1" > "$d/run1.out" 2>&1
expect "no needs.tsv: 03 is built and 04's held-out test fails, as in section 18" "$(awk -F'\t' '$1 == "03" || $1 == "04" { printf "%s|%s ", $2, $4 }' "$d/out1/results.tsv")" "accepted|pass accepted|fail "
# the keyboard's set, nothing built: what its held-out tests are read to need (section 18's three steps)
k=$here/keyboard; mkdir -p "$d/k"; printf 'step\tbuild\tattempts\tproof\tusd\n' > "$d/k/results.tsv"
for s in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15; do printf '%s\taccepted\t1\tpass\t0\n' "$s" >> "$d/k/results.tsv"; done
printf '16a\trefused (tests-failed)\t4\t-\t0\n' >> "$d/k/results.tsv"
RECIPES=$d/recipes sh "$here/run.sh" "$k" "$d/seed" "$cancho" "$d/never.sh" "$d/op.json" 1 "$d/k" > "$d/runk.out" 2>&1
expect "keyboard, 16a not built: 16b and 17 are skipped" "$(awk -F'\t' '$1 == "16b" || $1 == "17" { printf "%s ", $2 }' "$d/k/results.tsv")" "skipped (needs 16a) skipped (needs 16a) "
expect "keyboard: step 18's held-out test is read to need 16a" "$(grep -c '^typed.begun	16a$' "$d/k/functions.tsv")" 1
# FORGE=<forge binary>, when the caller gives one: a set forge refuses is not built, and one it accepts is built as before
if [ -n "$forge" ]; then
  mkdir -p "$d/set/proofs"; printf '01\t-\n02\t-\n03\t02\n04\t01\n05\t-\n06\t05\n' > "$d/set/cut.tsv"
  RECIPES=$d/recipes FORGE=$forge sh "$here/run.sh" "$d/set" "$d/seed" "$cancho" "$d/fake.sh" "$d/op.json" 1 "$d/outf" > "$d/runf.out" 2>&1
  expect "FORGE: a cut that names no module is refused and nothing is built" "$?|$(grep -c '^refusal: proof-missing' "$d/outf/check.out")|$(ls "$d/outf/repo" 2> /dev/null)" "1|6|"
  FORGE=$forge sh "$here/run.sh" "$k" "$d/seed" "$cancho" "$d/never.sh" "$d/op.json" 0 "$d/kf" > "$d/runkf.out" 2>&1
  expect "FORGE: the keyboard's set is accepted, and the run goes on to its ceiling" "$(tail -1 "$d/kf/check.out")|$(grep -c '^STOPPED at the ceiling' "$d/runkf.out")" "valid: 19 steps|1"
fi
if [ $fail = 0 ]; then echo "harness: ok"; else echo "harness: FAILED (kept: $d)"; fi
exit $fail
