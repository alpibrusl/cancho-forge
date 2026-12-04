#!/bin/sh
# `forge feature check` end to end (docs/feature-pipeline.md section 23). The oracle is outside the program: the exit status and
# output of the forge binary on sets made here with printf, and on the keyboard's own set (spike/feature/keyboard), where what each
# held-out test calls is worked out a second time with grep, sed and awk and compared. The verb is read-only: no file appears in
# the set and none changes.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho scripts/check_feature.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
root=$(pwd)
scratch=$1
fail=0
T=$(printf '\t')
if $C build src/*.cho --std -o "$scratch/forge"; then
  F="$scratch/forge"
  # run <name> <exit wanted> <stdout wanted exactly; '-' means any> <command...>; stdout in $scratch/out
  run() {
    name=$1; code=$2; want=$3; shift 3
    "$@" > "$scratch/out" 2> "$scratch/err"; rc=$?
    if [ "$rc" -eq "$code" ] && { [ "$want" = "-" ] || [ "$(cat "$scratch/out")" = "$want" ]; }; then
      echo "ok   feature: $name"
    else
      echo "FAIL feature: $name (exit $rc, wanted $code)"; cat "$scratch/out"; fail=1
    fi
  }
  # a set of two steps in one module: step a shows `press`, step b shows `release`; a's test calls press, b's calls both
  mk() {
    s=$scratch/$1; rm -rf "$s"; mkdir -p "$s/issues" "$s/proofs"
    printf 'a\t-\tkeys\nb\ta\tkeys\n' > "$s/cut.tsv"
    printf '# step a\n\nfn press(k: int) -> [] int\n' > "$s/issues/a.md"
    printf '# step b\n\npub fn release(k: int) -> [] int\n' > "$s/issues/b.md"
    printf 'fn test_a() -> [] int {\n    test.assert(keys.press(1) == 1);\n    return 0;\n}\n' > "$s/proofs/keys_proofa_test.cho"
    printf 'fn test_b() -> [] int {\n    test.assert(keys.press(1) == keys.release(1));\n    return 0;\n}\n' > "$s/proofs/keys_proofb_test.cho"
  }
  # ---- a set that may be built
  mk good
  ( cd "$scratch/good" && find . -type f | sort | xargs cksum ) > "$scratch/before"
  run "a set of two steps is valid" 0 "a: keys, test calls -
b: keys, test calls a
valid: 2 steps" "$F" feature check "$scratch/good"
  ( cd "$scratch/good" && find . -type f | sort | xargs cksum ) > "$scratch/after"
  if cmp -s "$scratch/before" "$scratch/after"; then echo "ok   feature: the set is not changed and no file appears in it"; else echo "FAIL feature: the set changed"; fail=1; fi
  run "a bound the requests are under" 0 - "$F" feature check "$scratch/good" bound=43
  # ---- usage and the path
  run "no set is usage" 2 "" "$F" feature check
  run "a bound that is no number is usage" 2 "" "$F" feature check "$scratch/good" bound=4x
  run "a bound with no number is usage" 2 "" "$F" feature check "$scratch/good" bound=
  run "a fifth word that is no bound is usage" 2 "" "$F" feature check "$scratch/good" limit=40
  run "a sixth word is usage" 2 "" "$F" feature check "$scratch/good" bound=40 more
  run "a path that is not absolute: path-invalid" 2 "refusal: path-invalid" "$F" feature check good
  # ---- request-too-large: one refusal a request over the bound, and the rest is still read
  sa=$(wc -c < "$scratch/good/issues/a.md" | tr -d ' '); sb=$(wc -c < "$scratch/good/issues/b.md" | tr -d ' ')   # 37 and 43
  run "request-too-large at one byte over the bound" 1 "b: request $sb bytes, bound 42
refusal: request-too-large
a: keys, test calls -
b: keys, test calls a" "$F" feature check "$scratch/good" bound=42
  run "request-too-large, each named" 1 "a: request $sa bytes, bound 35
refusal: request-too-large
b: request $sb bytes, bound 35
refusal: request-too-large
a: keys, test calls -
b: keys, test calls a" "$F" feature check "$scratch/good" bound=35
  mk huge; awk 'BEGIN { for (i = 0; i < 6600; i++) print "123456789" }' >> "$scratch/huge/issues/a.md"
  run "a request past what is kept is too large and the calls are not read" 1 "a: request over 65536 bytes, bound 12000
refusal: request-too-large
a: keys, test calls not read (a request is missing)
b: keys, test calls not read (a request is missing)" "$F" feature check "$scratch/huge"
  # ---- the cut
  mk nocut; rm "$scratch/nocut/cut.tsv"
  run "cut-missing: no cut.tsv" 1 "cut.tsv: not read, or over 8192 bytes
refusal: cut-missing" "$F" feature check "$scratch/nocut"
  run "cut-missing: no such directory" 1 "cut.tsv: not read, or over 8192 bytes
refusal: cut-missing" "$F" feature check "$scratch/nowhere"
  mk bigcut; awk 'BEGIN { for (i = 0; i < 700; i++) print "s" i "\t-\tkeys" }' > "$scratch/bigcut/cut.tsv"
  run "cut-missing: a cut over 8192 bytes" 1 "cut.tsv: not read, or over 8192 bytes
refusal: cut-missing" "$F" feature check "$scratch/bigcut"
  mk badcut; printf 'a - keys\n' > "$scratch/badcut/cut.tsv"
  run "cut-malformed" 1 "cut.tsv: not a cut
refusal: cut-malformed" "$F" feature check "$scratch/badcut"
  : > "$scratch/badcut/cut.tsv"
  run "cut-malformed: an empty cut" 1 "cut.tsv: not a cut
refusal: cut-malformed" "$F" feature check "$scratch/badcut"
  printf 'a\t-\tkeys\na\t-\tkeys\n' > "$scratch/badcut/cut.tsv"
  run "cut-step-duplicate" 1 "cut.tsv: not a cut
refusal: cut-step-duplicate" "$F" feature check "$scratch/badcut"
  printf 'a\tb\tkeys\nb\t-\tkeys\n' > "$scratch/badcut/cut.tsv"
  run "cut-need-unknown: a need that is a later step" 1 "cut.tsv: not a cut
refusal: cut-need-unknown" "$F" feature check "$scratch/badcut"
  # ---- a request or a held-out test that is not there
  mk noreq; rm "$scratch/noreq/issues/b.md"
  run "request-missing" 1 "b: no request is read at issues/b.md
refusal: request-missing
a: keys, test calls not read (a request is missing)
b: keys, test calls not read (a request is missing)" "$F" feature check "$scratch/noreq"
  mk noproof; rm "$scratch/noproof/proofs/keys_proofa_test.cho"
  run "proof-missing: no file" 1 "a: no held-out test is read at proofs/keys_proofa_test.cho
refusal: proof-missing
b: keys, test calls a" "$F" feature check "$scratch/noproof"
  mk nomodule; printf 'a\t-\tkeys\nb\ta\n' > "$scratch/nomodule/cut.tsv"
  run "proof-missing: the cut names no module" 1 "a: keys, test calls -
b: the cut names no module, so no held-out test
refusal: proof-missing" "$F" feature check "$scratch/nomodule"
  # ---- what a held-out test calls
  mk unknown; printf 'fn test_b() -> [] int {\n    test.assert(keys.hold(1) == keys.hold(2) + keys.tap(1) + keys.release(1) + bytes.len(1));\n    return 0;\n}\n' > "$scratch/unknown/proofs/keys_proofb_test.cho"
  run "proof-call-unknown: the first such call, once" 1 "a: keys, test calls -
b: the test calls keys.hold, which no request shows
refusal: proof-call-unknown
b: keys, test calls -" "$F" feature check "$scratch/unknown"
  mk later; printf 'fn test_a() -> [] int {\n    test.assert(keys.press(1) == keys.release(1));\n    return 0;\n}\n' > "$scratch/later/proofs/keys_proofa_test.cho"
  run "proof-need-later" 1 "a: keys, test calls b
a: the test calls a function of step b, which is built later
refusal: proof-need-later
b: keys, test calls a" "$F" feature check "$scratch/later"
  # ---- several at once: every refusal is printed
  mk many; rm "$scratch/many/proofs/keys_proofb_test.cho"
  printf 'fn test_a() -> [] int {\n    test.assert(keys.release(1) == keys.gone(1));\n    return 0;\n}\n' > "$scratch/many/proofs/keys_proofa_test.cho"
  run "four refusals of four rules in one set" 1 - "$F" feature check "$scratch/many" bound=40
  if [ "$(grep '^refusal: ' "$scratch/out" | sort | tr '\n' ' ')" = "refusal: proof-call-unknown refusal: proof-missing refusal: proof-need-later refusal: request-too-large " ]; then echo "ok   feature: each of the four is printed once"; else echo "FAIL feature: the four refusals"; cat "$scratch/out"; fail=1; fi
  # ---- the keyboard's own set: valid, and what each test calls is what grep, sed and awk make of the same files
  K=$root/spike/feature/keyboard
  run "the keyboard's set is valid" 0 - "$F" feature check "$K"
  if [ "$(tail -1 "$scratch/out")" = "valid: 19 steps" ]; then echo "ok   feature: the keyboard: 19 steps"; else echo "FAIL feature: the keyboard's last line"; fail=1; fi
  # where a function is first shown: `module.name<TAB>step`, from the requests in the cut's order
  while IFS="$T" read -r st needs mod; do
    sed -n 's/^\(pub \)\{0,1\}fn \([A-Za-z_][A-Za-z0-9_]*\).*/\2/p' "$K/issues/$st.md" | while read -r f; do printf '%s.%s\t%s\n' "$mod" "$f" "$st"; done
  done < "$K/cut.tsv" | awk -F'\t' '!seen[$1]++' > "$scratch/fmap"
  while IFS="$T" read -r st needs mod; do
    calls=$(grep -o '[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*(' "$K/proofs/${mod}_proof${st}_test.cho" | tr -d '(' | sort -u | while read -r c; do awk -F'\t' -v c="$c" -v me="$st" '$1 == c && $2 != me { print $2 }' "$scratch/fmap"; done | sort -u)
    # in the cut's order, as the command prints them
    list=$(cut -f1 "$K/cut.tsv" | while read -r x; do echo "$calls" | grep -qx "$x" && printf '%s,' "$x"; done | sed 's/,$//')
    printf '%s: %s, test calls %s\n' "$st" "$mod" "${list:--}"
  done < "$K/cut.tsv" > "$scratch/oracle"
  echo "valid: 19 steps" >> "$scratch/oracle"
  if cmp -s "$scratch/oracle" "$scratch/out"; then echo "ok   feature: the keyboard: every line is the oracle's"; else echo "FAIL feature: the keyboard differs from the oracle"; diff "$scratch/oracle" "$scratch/out"; fail=1; fi
else
  echo "FAIL feature: the forge binary did not build"; fail=1
fi
exit $fail
