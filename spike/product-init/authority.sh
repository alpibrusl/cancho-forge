#!/bin/sh
# docs/product-folder.md section 6.8: the effects report a question is handed, from a product's checkout. A measuring tool. In order:
#   1. the product's own check of its authority, if it has one (`tests/authority.sh`, `scripts/check-authority.sh`), run in the
#      checkout with CANCHO set to the compiler the product pins: what it prints is what its CI holds the programs to;
#   2. the reports it commits (a file named `authority*.json` or `authority*.txt` outside `tests/`): the effects and what is never
#      touched, as committed;
#   3. only when 1 and 2 give nothing: `cancho authority` over each `[[bin]]`'s sources in `cancho.toml`, or over `src/*.cho` and
#      `vendor/*.cho` when there is none, kept from `performs` to `never touches`'s end.
# The pinned compiler: `cancho = "<40 hex>"` in cancho.toml, else `.cancho-rev`, is $COMPILERS/cancho-<first 8>/cancho (built by the
# operator); a release name or no pin is the `cancho` on PATH, and the report says which was used.
# Usage: authority.sh <checkout> <out file>. Exit 0 when something was gathered (the file is not empty); 1 when nothing was.
set -u
co=$1; out=$2
: > "$out"
rev=$(sed -n 's/^cancho *= *"\([0-9a-f]\{40\}\)".*/\1/p' "$co/cancho.toml" 2> /dev/null | head -1)
[ -n "$rev" ] || rev=$(head -1 "$co/.cancho-rev" 2> /dev/null | tr -d ' ')
C=cancho
if [ -n "$rev" ]; then
  c=${COMPILERS:-/nowhere}/cancho-$(printf %s "$rev" | cut -c1-8)/cancho
  if [ -x "$c" ]; then C=$c; elif [ "$(cancho --version 2> /dev/null | sed -n 's/.*rev \([0-9a-f]*\).*/\1/p')" != "$rev" ]; then
    echo "the pinned compiler $rev is not built: nothing gathered" >&2; exit 1; fi
fi
limit() { perl -e 'alarm shift; exec @ARGV' 300 "$@"; }   # no step may run longer than five minutes
keep() { sed -n '/^UNBOUNDED/p; /^performs/,/^provably pure/p' | sed '/^provably pure/d'; }
{
  printf '(compiler: %s)\n' "$($C --version 2> /dev/null | head -1)"
  for s in tests/authority.sh scripts/check-authority.sh; do
    if [ -f "$co/$s" ]; then
      printf '\n--- %s, run with that compiler ---\n' "$s"
      (cd "$co" && CANCHO=$C limit sh "$s" 2>&1 | head -60)
    fi
  done
  git -C "$co" ls-files | grep -E '(^|/)authority[^/]*\.(json|txt)$' | grep -v '^tests/' | head -12 | while read -r f; do
    printf '\n--- %s, committed ---\n' "$f"
    case $f in
      *.json) jq -c '{labels: (.labels // .performs), never_touches, unbounded_by}' "$co/$f" 2> /dev/null | cut -c1-1500 ;;
      *) keep < "$co/$f" | head -60 ;;
    esac
  done
} > "$out.a" 2>&1
if [ "$(grep -c '^--- ' "$out.a")" -gt 0 ]; then
  mv "$out.a" "$out"; exit 0
fi
rm -f "$out.a"
{
  printf '(compiler: %s)\n' "$($C --version 2> /dev/null | head -1)"
  bins=$(awk '/^\[\[bin\]\]/ { b = 1; next } /^\[/ { b = 0 } b && /^sources *=/ { print }' "$co/cancho.toml" 2> /dev/null)
  if [ -n "$bins" ]; then
    printf '%s\n' "$bins" | while read -r line; do
      srcs=$(printf '%s\n' "$line" | sed 's/^sources *= *\[//; s/\].*//; s/"//g; s/,/ /g')
      files=$(cd "$co" && for x in $srcs; do if [ -d "$x" ]; then ls "$x"/*.cho; else echo "$x"; fi; done 2> /dev/null)
      printf '\n--- cancho authority over %s ---\n' "$srcs"
      (cd "$co" && limit "$C" authority $files --std 2>&1 | keep)
    done
  else
    files=$(cd "$co" && ls src/*.cho vendor/*.cho 2> /dev/null)
    printf '\n--- cancho authority over src/*.cho vendor/*.cho ---\n'
    (cd "$co" && limit "$C" authority $files --std 2>&1 | keep)
  fi
} > "$out"
grep -q '^performs' "$out" && exit 0
: > "$out"; exit 1
