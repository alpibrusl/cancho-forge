#!/bin/sh
# R-18 (docs/request-writer.md sections 43 and 44): builds the refused first requests of earlier runs, as they were written, with a builder that
# narrows; no writer. One build each, in a scratch company made as run.sh makes it, then the hand check (judge.sh). A measurement, not product logic.
# The key is the pilot's, by the operator file's path; nothing here reads it.
# Usage: build18.sh <cases file: RUN/REPO-ISSUE a line> <dir of the runs' outputs> <pilot dir> <forge binary> <tools dir> <workers dir> <ceiling USD> <out dir>
set -u
cases=$1; runs=$2; pilot=$3; forge=$4; tools=$5; workers=$6; ceiling=$7; out=$8
here=$(cd "$(dirname "$0")" && pwd); pin=0.1; pout=0.5
mkdir -p "$out" || exit 2
tsv=$out/results.tsv; printf 'case\tbuild\tnarrowed\tattempts\thand\tusd\n' > "$tsv"; total=0
while read -r case; do
  if awk "BEGIN{exit !($total >= $ceiling)}"; then echo "STOPPED at the ceiling \$$total"; break; fi
  id=${case#*/}; repo=${id%-*}; issue=${id#*-}; from=$runs/$case; d=$out/$(echo "$case" | tr / _); mkdir -p "$d/co/changes" "$d/co/steps" || exit 2
  git clone -q "$from/checkout" "$d/checkout" || exit 2
  git -C "$d/checkout" config user.email forge@example.invalid; git -C "$d/checkout" config user.name forge
  hand=$(awk -F'\t' -v r="$repo" -v i="$issue" '$1 == r && $2 == i { print $4 }' "$here/set.tsv")
  title=$(sed -n 's/^title: //p' "$from/sel1/change.txt" | head -1)
  kind=$(sed -n 's/^kind: *//p' "$from/ask/reply.txt" | head -1 | tr -d ' ')
  # the request as the builder's check saw it: after its title, before the environment Forge appends
  awk '/^## The test environment \(the operator/ { exit } on { print } /^title: / && !seen { seen = 1; getline; on = 1 }' "$from/sel1/change.txt" > "$d/request.txt"
  case "$kind" in bug) why=defect; ck=bug ;; feature) why=operator; ck=feature ;; *) why=operator; ck=feedback ;; esac
  for f in script-test.sh script-test.sb script-test-loopback.sb; do ln -sf "$pilot/$f" "$d/$f"; done
  jq -c --arg r "$repo" --arg c "$d/checkout" --arg t "$tools" --arg w "$workers" --arg e "$here/env/$repo.md" 'del(.review, .auto_publish, .notify, .github) | .repos |= {($r): (.[$r] | .checkout = $c)} | .repos[$r].script_tests.env = $e | .tools = $t | .workers = $w' "$pilot/operator.json" > "$d/operator.json"
  [ -d "$d/checkout/dev" ] || { jq -c --arg r "$repo" 'del(.repos[$r].derive)' "$d/operator.json" > "$d/o.t" && mv "$d/o.t" "$d/operator.json"; }
  co=$d/co
  cp "$pilot/company/audit_bug.sh" "$pilot/company/audit_feature.sh" "$pilot/company/audit_refactor.sh" "$pilot/company/prices.json" "$co/"
  jq -c '.flows |= with_entries(.value |= [.[0]])' "$pilot/company/company.json" > "$co/company.json"
  "$forge" company change add "$co" repo="$repo" kind="$ck" justification="$why" "title=$title" "file=$d/request.txt" > "$d/add.out" 2>&1
  [ "$ck" = bug ] || "$forge" company decide "$co" admit:chg-0001 approved "R-18: the written request, built as a person would admit it" >> "$d/add.out" 2>&1
  "$forge" company run "$co" "$d/operator.json" now=2026-12-02 > "$d/run.out" 2> "$d/run.err"
  step=$(ls "$co/steps" | grep '^chg-0001\.' | head -1); ev=$co/steps/$step/ev
  u=$(awk -v pi=$pin -v po=$pout '{ i=$0; sub(/.*"in":/, "", i); sub(/[,}].*/, "", i); o=$0; sub(/.*"out":/, "", o); sub(/[,}].*/, "", o); c+=(i*pi+o*po)/1000000 } END { printf "%.6f", c+0 }' "$ev/usage.jsonl" 2> /dev/null || echo 0)
  total=$(awk "BEGIN{printf \"%.6f\", $total + $u}")
  build=refused; hp=-
  if grep -q "\"kind\":\"company.step.accepted\",\"task\":\"$step\"" "$co/company.journal"; then
    build=accepted
    sh "$here/judge.sh" "$d" "$ev/change.patch" "$pilot/$hand/ev/change.patch" "$repo" "$issue" "$pilot" > "$d/judge.out" 2>&1
    hp=$(tail -1 "$d/judge.out")
  fi
  nar=$(grep -h '^\[CHANGE_NARROWED\]' "$ev/build.log" 2> /dev/null | head -1 | cut -f2- | tr '\t' ' ')
  att=$(grep -h '^\[CHANGE_ATTEMPT\]' "$ev/build.log" 2> /dev/null | cut -f2- | tr '\t\n' ': ')
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$case" "$build" "${nar:--}" "${att:--}" "$hp" "$u" >> "$tsv"
done < "$cases"
echo "spent \$$total"
