#!/bin/sh
# One company per repository, end to end (docs/repo-owners.md): `forge company run`, `publish` and `pr` with an operator file that names an
# owners file. The program under test is the forge binary; this script, the owners files it writes and the journals it reads back are the
# oracle. For each command: each of `registry-invalid`, `repo-unregistered` and `repo-owned`, with the journal unchanged; and a company that owns
# its repository is not refused by the check (it goes on to the command's next refusal, the one it gives with no `registry` at all).
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho tests/conformance/company_owners.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/../.." || exit 1
scratch=$1
fail=0
w="$scratch/cow"
mkdir "$w" "$w/workers" || exit 1
if ! $C build src/*.cho --std -o "$w/forge"; then
  echo "FAIL company owners: forge did not build"
  exit 1
fi
F="$w/forge"
ok() { echo "ok   company owners: $1"; }
bad() { echo "FAIL company owners: $1"; fail=1; }
check() { # name, command...
  name=$1; shift
  if "$@"; then ok "$name"; else bad "$name"; fi
}
expect() { # name, status, text
  if [ "$(cat "$w/rc")" = "$2" ] && { [ -z "$3" ] || grep -qxF -- "$3" "$w/out"; }; then ok "$1"; else bad "$1 (status $(cat "$w/rc"): $(cat "$w/out"))"; fi
}
sum() { if [ -f "$1" ]; then cksum < "$1"; else echo none; fi; }

# ---- the company `co`: one repo.change step `s` of the repository `tools`; its journal says `s` was accepted and published
head='"model":{"provider":"stand","name":"m1"},"budget":{"input":1,"output":1,"cache_write":1,"cache_read":1,"max_cost":1,"price_table":"prices.json"},"human_gates":[],"roles":["builder"]'
step='{"id":"s","role":"builder","task_type":"repo.change","needs":[],"input":"x","check":"c.sh","repo":"tools","change_kind":"bug"}'
co="$w/co"
mkdir -p "$co/steps/s/ev" || exit 1
printf '{"id":"co","mission":"m",%s,"repos":[{"id":"tools","kind":"library"}],"steps":[%s]}' "$head" "$step" > "$co/company.json"
printf '{"_note":"test","stand":{"m1":{"in":1.0,"cache_write":1.0,"cache_read":1.0,"out":1.0}}}' > "$co/prices.json"
SHA=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
{
  printf '{"v":1,"seq":1,"kind":"company.step.admitted","task":"s","forge_task":"steps/s"}\n'
  printf '{"v":1,"seq":2,"kind":"company.step.accepted","task":"s","artifact":"steps/s/ev/change.patch","sha256":"%s"}\n' "$SHA"
  printf '{"v":1,"seq":3,"kind":"company.step.published","task":"s","branch":"forge/co-s","commit":"0123456789abcdef0123456789abcdef01234567"}\n'
} > "$co/company.journal"
"$F" company status "$co" > "$w/out" 2>&1; echo $? > "$w/rc"
expect "the fixture's journal replays" 0 ""

# ---- operator files: one row for `tools`, slug alpibrusl/cancho-tools; with and without `registry`
row='{"kind":"library","slug":"alpibrusl/cancho-tools","checkout":"'"$w"'/nowhere","compiler_rev":"0123456789abcdef0123456789abcdef01234567","publish_allow":["**"],"max_patch_files":9,"max_patch_lines":99}'
noslug='{"kind":"library","checkout":"'"$w"'/nowhere","compiler_rev":"0123456789abcdef0123456789abcdef01234567","publish_allow":["**"],"max_patch_files":9,"max_patch_lines":99}'
op() { # file, owners file (or ""), row
  if [ -n "$2" ]; then printf '{"workers":"%s","registry":"%s","repos":{"tools":%s}}' "$w/workers" "$2" "$3" > "$1"
  else printf '{"workers":"%s","repos":{"tools":%s}}' "$w/workers" "$3" > "$1"; fi
}
printf '{"repos":{"alpibrusl/cancho-tools":{"company":"co"}}}' > "$w/own.json"
printf '{"repos":{"alpibrusl/cancho-tools":{"company":"cancho-tools"}}}' > "$w/other.json"
printf '{"repos":{"alpibrusl/cancho-os":{"company":"co"}}}' > "$w/none.json"
printf '{"repos":{"alpibrusl/cancho-tools":{"company":"co","gate":"g"}}}' > "$w/bad.json"
printf '{"repos":' > "$w/torn.json"
op "$w/op-plain.json" "" "$row"
op "$w/op-own.json" "$w/own.json" "$row"
op "$w/op-other.json" "$w/other.json" "$row"
op "$w/op-none.json" "$w/none.json" "$row"
op "$w/op-noslug.json" "$w/own.json" "$noslug"
op "$w/op-bad.json" "$w/bad.json" "$row"
op "$w/op-torn.json" "$w/torn.json" "$row"
op "$w/op-gone.json" "$w/missing.json" "$row"
op "$w/op-rel.json" "relative/own.json" "$row"

# ---- each command, each case
before=$(sum "$co/company.journal")
for verb in run publish pr; do
  go() { # operator file
    case $verb in
      run) "$F" company run "$co" "$1" > "$w/out" 2>&1 ;;
      publish) "$F" company publish "$co" "$1" s forge/co-x > "$w/out" 2>&1 ;;
      pr) "$F" company pr "$co" "$1" s > "$w/out" 2>&1 ;;
    esac
    echo $? > "$w/rc"
  }
  go "$w/op-other.json";  expect "$verb: a repository another company owns is repo-owned, exit 1" 1 "refusal: repo-owned"
  check "$verb: it names the repository and its company" sh -c "grep -qx 'repo: tools' '$w/out' && grep -qx 'company: cancho-tools' '$w/out'"
  go "$w/op-none.json";   expect "$verb: a slug on no row is repo-unregistered, exit 1" 1 "refusal: repo-unregistered"
  check "$verb: it names the repository" grep -qx 'repo: tools' "$w/out"
  go "$w/op-noslug.json"; expect "$verb: a row with no slug is repo-unregistered, exit 1" 1 "refusal: repo-unregistered"
  go "$w/op-bad.json";    expect "$verb: a row with a key more is registry-invalid, exit 1" 1 "refusal: registry-invalid"
  check "$verb: with its reason" grep -qx 'reason: a row is not an object whose one key is company' "$w/out"
  go "$w/op-torn.json";   expect "$verb: a file that is not JSON is registry-invalid, exit 1" 1 "refusal: registry-invalid"
  go "$w/op-gone.json";   expect "$verb: a file that is not there is registry-invalid, exit 1" 1 "refusal: registry-invalid"
  go "$w/op-rel.json";    expect "$verb: a relative registry path is operator-invalid, exit 1" 1 "refusal: operator-invalid"
  check "$verb: with its reason" grep -qx 'reason: registry is not an absolute path' "$w/out"
  check "$verb: no refusal changed the journal" [ "$(sum "$co/company.journal")" = "$before" ]
  go "$w/op-plain.json"; plain_rc=$(cat "$w/rc"); grep '^refusal: ' "$w/out" > "$w/plain.ref"
  go "$w/op-own.json";   grep '^refusal: ' "$w/out" > "$w/own.ref"
  check "$verb: an owned repository goes on as with no registry (status $plain_rc, $(cat "$w/plain.ref"))" sh -c "[ '$(cat "$w/rc")' = '$plain_rc' ] && cmp -s '$w/plain.ref' '$w/own.ref' && ! grep -q 'repo-owned\|repo-unregistered\|registry-invalid' '$w/own.ref'"
done

exit "$fail"
