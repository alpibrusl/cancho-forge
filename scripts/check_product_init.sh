#!/bin/sh
# `forge product init` end to end (docs/product-folder.md section 6). The oracle is outside the program: the exit status, the
# output and the files of the forge binary on checkouts and sibling directories made here with printf and ln.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho scripts/check_product_init.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
scratch=$1
fail=0
ok() { echo "ok   product init: $1"; }
no() { echo "FAIL product init: $1"; fail=1; }
if ! $C build src/*.cho --std -o "$scratch/forge"; then
  echo "FAIL product init: the forge binary did not build"; exit 1
fi
F="$scratch/forge"
run() { # name, exit wanted, first line wanted (- for any), command...
  name=$1; code=$2; want=$3; shift 3
  "$@" > "$scratch/out" 2> "$scratch/err"; rc=$?
  if [ "$rc" -eq "$code" ] && { [ "$want" = "-" ] || [ "$(head -1 "$scratch/out")" = "$want" ]; }; then
    ok "$name"
  else
    no "$name (exit $rc, wanted $code)"; cat "$scratch/out"
  fi
}

# The product: a pin, a sibling dependency, a dependency elsewhere, a workflow with a block.
p=$scratch/prod; mkdir -p "$p/.github/workflows"
printf '[package]\nname = "prod"\ncancho = "0.1.1"   # the compiler\n\n[dependencies.x]\ngit = "https://github.com/alpibrusl/eee"\nrev = "1"\n[dependencies.y]\ngit = "https://example.org/alpibrusl/fff"\n' > "$p/cancho.toml"
printf 'on: push\njobs:\n  gate:\n    steps:\n      - run: sh scripts/gate.sh\n      - run: |\n          cancho test\n          echo `x`\n' > "$p/.github/workflows/ci.yml"
printf 'not a workflow: run: no\n' > "$p/.github/workflows/notes.txt"

# The siblings.
s=$scratch/sib; mkdir -p "$s"
mkdir -p "$s/aaa/tests"; printf 'TOOL=<prod>/build/x sh run\n' > "$s/aaa/tests/use.sh"                       # rule 3: tests/
mkdir -p "$s/bbb/docs"; printf 'prod is used here\n' > "$s/bbb/docs/use.md"; printf 'see prod\n' > "$s/bbb/README.md" # talk, not use
mkdir -p "$s/ccc"; printf 'cancho = "1"\n[dependencies.p]\ngit = "https://github.com/alpibrusl/prod.git"\n' > "$s/ccc/cancho.toml" # rule 3: dependency
mkdir -p "$s/ddd/scripts" "$scratch/outside"; printf 'prod\n' > "$scratch/outside/x.sh"; ln -s "$scratch/outside/x.sh" "$s/ddd/scripts/x.sh"; ln -s "$scratch/outside" "$s/ddd/tests" # links: not followed
mkdir -p "$s/cancho-forge/tests"; printf 'prod\n' > "$s/cancho-forge/tests/t.sh"                                 # rule 4, never feeds
mkdir -p "$s/deep/tests/a/b/c"; printf 'x prod y\n' > "$s/deep/tests/a/b/c/t.sh"                                 # deep enough
mkdir -p "$s/deeper/tests/a/b/c/d/e/f/g"; printf 'prod\n' > "$s/deeper/tests/a/b/c/d/e/f/g/t.sh"                  # past the depth
mkdir -p "$s/eee/scripts"; printf 'prod\n' > "$s/eee/scripts/s.sh"                                               # needs wins over feeds
mkdir -p "$s/ggg"; printf 'cp prod-extra x\n' > "$s/ggg/build.sh"                                                # not a word
mkdir -p "$s/hhh/.github/workflows"; printf 'run: git clone https://github.com/alpibrusl/prod\n' > "$s/hhh/.github/workflows/ci.yml" # rule 3: CI
mkdir -p "$s/prod/tests"; printf 'prod\n' > "$s/prod/tests/self.sh"                                              # the product itself
mkdir -p "$s/Bad_Name/tests"; printf 'prod\n' > "$s/Bad_Name/tests/t.sh"                                         # not a name
printf 'prod\n' > "$s/zzz"                                                                                       # a file, not a checkout

run "the folder is made" 0 "cancho needs from cancho.toml" "$F" product init "$p" prod "$s"
printf 'cancho\talpibrusl/cancho\tneeds\tdraft\neee\talpibrusl/eee\tneeds\tdraft\naaa\talpibrusl/aaa\tfeeds\tdraft\nccc\talpibrusl/ccc\tfeeds\tdraft\ndeep\talpibrusl/deep\tfeeds\tdraft\nhhh\talpibrusl/hhh\tfeeds\tdraft\ncancho-forge\talpibrusl/cancho-forge\tbeside\tdraft\n' > "$scratch/want.tsv"
if cmp -s "$p/forge/siblings.tsv" "$scratch/want.tsv"; then ok "siblings.tsv by rules 1 to 4, links and talk and names not counted"; else no "siblings.tsv"; diff "$scratch/want.tsv" "$p/forge/siblings.tsv"; fi
printf 'cancho needs from cancho.toml\neee needs from cancho.toml\naaa feeds from aaa: tests/use.sh\nccc feeds from ccc: cancho.toml\ndeep feeds from deep: tests/a/b/c/t.sh\nhhh feeds from hhh: .github/workflows/ci.yml\ncancho-forge beside from rule 4 (Forge works beside every product)\nwrote %s\n' "$p" > "$scratch/want.out"
if cmp -s "$scratch/out" "$scratch/want.out"; then ok "each line printed with the file that gave it"; else no "printed sources"; diff "$scratch/want.out" "$scratch/out"; fi
[ -f "$p/forge/features.tsv" ] && [ ! -s "$p/forge/features.tsv" ] && ok "features.tsv is there and empty" || no "features.tsv"
grep -q '^Status: draft\.' "$p/forge/product.md" && ok "product.md says draft" || no "product.md status"
grep -qF -- '- Compiler pin: `0.1.1` (from `cancho.toml`).' "$p/forge/product.md" && ok "the pin and its source" || no "the pin fact"
grep -qF -- '- What CI runs, from `.github/workflows/ci.yml`:' "$p/forge/product.md" && grep -qF -- '    - `` sh scripts/gate.sh ``' "$p/forge/product.md" && grep -qF -- '    - `` echo `x` ``' "$p/forge/product.md" && ok "what CI runs, the block's lines included" || no "the CI facts"
grep -q 'notes.txt' "$p/forge/product.md" && no "a file that is not a workflow was read" || ok "only .yml and .yaml files are workflows"
grep -qF -- '    - ccc feeds from ccc: cancho.toml' "$p/forge/product.md" && ok "product.md names each line's source" || no "sources in product.md"
grep -q 'what Forge may do for prod\. It is the board' "$p/forge/README.md" && ok "README.md names the product" || no "README.md"
[ "$(ls -A "$p/forge" | tr '\n' ' ')" = "README.md features.tsv product.md siblings.tsv " ] && ok "four files and nothing else (no temporary left)" || { no "the folder's files"; ls -A "$p/forge"; }
run "the made siblings.tsv is one forge product issue reads" 0 "draft alpibrusl/aaa" "$F" product issue "$p" aaa

before=$(ls -lR "$p" | cksum)
run "init-folder-exists: a folder is never overwritten" 1 "refusal: init-folder-exists" "$F" product init "$p" prod "$s"
[ "$(ls -lR "$p" | cksum)" = "$before" ] && ok "and nothing changed" || no "the checkout changed"
q=$scratch/q1; mkdir -p "$q"; printf 'x\n' > "$q/forge"
run "init-folder-exists: a file named forge" 1 "refusal: init-folder-exists" "$F" product init "$q" prod "$s"
q=$scratch/q2; mkdir -p "$q"; ln -s "$scratch/outside" "$q/forge"
run "init-folder-exists: a link named forge" 1 "refusal: init-folder-exists" "$F" product init "$q" prod "$s"
run "init-name-invalid" 1 "refusal: init-name-invalid" "$F" product init "$scratch/q3" Prod "$s"
run "init-checkout-missing" 1 "refusal: init-checkout-missing" "$F" product init "$scratch/nowhere" prod "$s"
q=$scratch/q4; mkdir -p "$q"
run "init-siblings-missing" 1 "refusal: init-siblings-missing" "$F" product init "$q" prod "$scratch/nosib"
printf 'cancho = 0.1.1\n' > "$q/cancho.toml"
run "init-toml-invalid: a pin that is not a quoted string" 1 "refusal: init-toml-invalid" "$F" product init "$q" prod "$s"
printf 'cancho = "1"\n[dependencies.a]\ngit = https://github.com/alpibrusl/a\n' > "$q/cancho.toml"
run "init-toml-invalid: a git that is not a quoted string" 1 "refusal: init-toml-invalid" "$F" product init "$q" prod "$s"
rm "$q/cancho.toml"; mkdir "$q/cancho.toml"
run "init-toml-invalid: a cancho.toml that is not a file" 1 "refusal: init-toml-invalid" "$F" product init "$q" prod "$s"
[ ! -e "$q/forge" ] && ok "a refusal writes nothing" || no "a refusal wrote a folder"
rmdir "$q/cancho.toml"
m=$scratch/many; mkdir -p "$m"; i=0; while [ $i -lt 33 ]; do mkdir -p "$m/s$i/tests"; printf 'prod\n' > "$m/s$i/tests/t"; i=$((i + 1)); done
run "init-siblings-invalid: over 32 lines" 1 "refusal: init-siblings-invalid" "$F" product init "$q" prod "$m"
[ ! -e "$q/forge" ] && ok "and nothing written" || no "init-siblings-invalid wrote a folder"
run "no cancho.toml and no .cancho-rev: only cancho-forge" 0 "cancho-forge beside from rule 4 (Forge works beside every product)" "$F" product init "$q" prod "$scratch/outside"
grep -qF -- '- Compiler pin: none' "$q/forge/product.md" && grep -qF -- '- What CI runs: no workflow' "$q/forge/product.md" && ok "and product.md says what it did not find" || no "the none facts"
r=$scratch/q5; mkdir -p "$r"; printf 'd44389e2badad0cff5cb3b25b027f01e296b5f38\n' > "$r/.cancho-rev"
run "the pin from .cancho-rev" 0 "cancho needs from .cancho-rev" "$F" product init "$r" prod "$scratch/outside"
w=$scratch/q6; mkdir -p "$w"; chmod 555 "$w"
run "init-write-failed: a checkout that cannot be written" 1 "refusal: init-write-failed" "$F" product init "$w" prod "$scratch/outside"
chmod 755 "$w"
run "a relative checkout: path-invalid" 2 "refusal: path-invalid" "$F" product init q prod "$s"
run "a relative siblings directory: path-invalid" 2 "refusal: path-invalid" "$F" product init "$q" prod sib
run "too few words is usage" 2 "-" "$F" product init "$q" prod
exit $fail
