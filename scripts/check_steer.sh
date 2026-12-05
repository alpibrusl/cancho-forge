#!/bin/sh
# `forge feature next` and `forge feature ran` end to end (docs/feature-pipeline.md section 26). The oracle is outside the program:
# the exit status and output of the forge binary on run directories made here with printf, and the journal a whole run leaves when
# spike/feature/stages.sh starts a stand-in agent (a shell script that writes the files its recipe says: no model, no key).
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho scripts/check_steer.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
root=$(pwd)
scratch=$1
fail=0
if $C build src/*.cho --std -o "$scratch/forge"; then
  F="$scratch/forge"
  run() {
    name=$1; code=$2; want=$3; shift 3
    "$@" > "$scratch/out" 2> "$scratch/err"; rc=$?
    if [ "$rc" -eq "$code" ] && { [ "$want" = "-" ] || [ "$(cat "$scratch/out")" = "$want" ]; }; then
      echo "ok   steer: $name"
    else
      echo "FAIL steer: $name (exit $rc, wanted $code)"; cat "$scratch/out"; fail=1
    fi
  }
  mk() {
    r=$scratch/$1; rm -rf "$r"; mkdir -p "$r/out" "$r/asks" "$r/roles"
    printf 'design\t-\ncut\tdesign\nspecify\tdesign,cut\n' > "$r/flow.tsv"
    for s in design cut specify; do echo "the role of $s" > "$r/roles/$s.md"; done
  }
  # ---- the first decision, and usage
  mk a
  run "with nothing done the first stage runs" 0 "run design.1
write out/design.1.md" "$F" feature next "$scratch/a"
  if [ -e "$scratch/a/steer.tsv" ]; then echo "FAIL steer: next wrote a journal"; fail=1; else echo "ok   steer: next writes nothing"; fi
  run "no run directory is usage" 2 "" "$F" feature next
  run "ran with no stage is usage" 2 "" "$F" feature ran "$scratch/a"
  run "a bound that is no number is usage" 2 "" "$F" feature next "$scratch/a" returns=x
  run "a path that is not absolute: path-invalid" 2 "refusal: path-invalid" "$F" feature next a
  # ---- the flow
  run "flow-missing" 1 "flow.tsv: not read, or over 8192 bytes
refusal: flow-missing" "$F" feature next "$scratch/nowhere"
  mk bad; printf 'design\tcut\ncut\t-\n' > "$scratch/bad/flow.tsv"
  run "flow-invalid: a need that is a later stage" 1 "flow.tsv: not a flow: cut-need-unknown
refusal: flow-invalid" "$F" feature next "$scratch/bad"
  awk 'BEGIN { for (i = 0; i < 17; i++) print "s" i "\t-" }' > "$scratch/bad/flow.tsv"
  run "flow-invalid: seventeen stages" 1 "flow.tsv: not a flow: over 16 stages
refusal: flow-invalid" "$F" feature next "$scratch/bad"
  # ---- ran: what a stage left, by the files
  run "ran: a stage that is not next is refused and nothing is written" 1 "cut: not the stage that is next
refusal: stage-not-next" "$F" feature ran "$scratch/a" cut
  if [ -e "$scratch/a/steer.tsv" ]; then echo "FAIL steer: a refused ran wrote the journal"; fail=1; else echo "ok   steer: a refused ran writes nothing"; fi
  run "ran: nothing left" 0 "none	design	1" "$F" feature ran "$scratch/a" design
  echo d > "$scratch/a/out/design.2.md"
  run "ran: the output of this run" 0 "ran	design	2" "$F" feature ran "$scratch/a" design
  echo q > "$scratch/a/asks/cut.1-to-design.md"; echo c > "$scratch/a/out/cut.1.md"
  run "ran: an ask, though an output is there too" 0 "ask	cut	1	design" "$F" feature ran "$scratch/a" cut
  run "an ask is answered before any stage runs" 0 "answer design cut.1
read asks/cut.1-to-design.md
write asks/cut.1-to-design.answer.md
change out/design.2.md" "$F" feature next "$scratch/a"
  echo "it did not change" > "$scratch/a/asks/cut.1-to-design.answer.md"
  run "ran: an answer whose first line is not the one asked for is no answer" 0 "silent	cut	1	design" "$F" feature ran "$scratch/a" design
  printf 'changed: no\nas it stands\n' > "$scratch/a/asks/cut.1-to-design.answer.md"
  run "ran: an answer" 0 "answer	cut	1	design	no" "$F" feature ran "$scratch/a" design
  run "the asker runs again and is shown its answer" 0 "run cut.2
write out/cut.2.md
before asks/cut.1-to-design.answer.md
read out/design.2.md
ask asks/cut.2-to-design.md" "$F" feature next "$scratch/a"
  # ---- a start that did not end well left nothing, whatever files are there
  mk cutoff; echo "half a design" > "$scratch/cutoff/out/design.1.md"
  run "ran failed: an output is there and it is not a hand-on" 0 "none	design	1" "$F" feature ran "$scratch/cutoff" design failed
  echo d > "$scratch/cutoff/out/design.2.md"; "$F" feature ran "$scratch/cutoff" design > /dev/null
  echo q > "$scratch/cutoff/asks/cut.1-to-design.md"
  run "ran failed: an ask is there and it is not an ask" 0 "none	cut	1" "$F" feature ran "$scratch/cutoff" cut failed returns=3
  echo q > "$scratch/cutoff/asks/cut.2-to-design.md"; "$F" feature ran "$scratch/cutoff" cut > /dev/null
  printf 'changed: yes\n' > "$scratch/cutoff/asks/cut.2-to-design.answer.md"
  run "ran failed: an answer is there and it is no answer" 0 "silent	cut	2	design" "$F" feature ran "$scratch/cutoff" design failed
  run "ran: a word after the stage that is neither is usage" 2 "" "$F" feature ran "$scratch/cutoff" design broken
  run "ran: failed after the bound is usage" 2 "" "$F" feature ran "$scratch/cutoff" design returns=3 failed
  # ---- the refusals of a journal
  cp "$scratch/a/steer.tsv" "$scratch/keep"
  run "returns-exhausted at one ask over the bound" 1 "returns: 1, bound 0
refusal: returns-exhausted" "$F" feature next "$scratch/a" returns=0
  run "the bound it is under" 0 - "$F" feature next "$scratch/a" returns=1
  printf 'none\tcut\t2\nnone\tcut\t3\n' >> "$scratch/a/steer.tsv"
  run "stage-silent" 1 "cut: twice in a row it left nothing
refusal: stage-silent" "$F" feature next "$scratch/a"
  run "stage-silent refuses ran too" 1 - "$F" feature ran "$scratch/a" cut
  printf 'ran\tspecify\t1\n' > "$scratch/a/steer.tsv"
  run "steer-journal-invalid: a stage before its needs" 1 "steer.tsv: not read, over 65536 bytes, or not a journal of this flow
refusal: steer-journal-invalid" "$F" feature next "$scratch/a"
  printf 'ran\tdesign\t1' > "$scratch/a/steer.tsv"
  run "steer-journal-invalid: a torn last line" 1 - "$F" feature next "$scratch/a"
  # ---- a whole run, started by the script that decides nothing: cut asks design once (design changes nothing), specify asks
  # design once (design changes its output, so cut runs again), and then every stage hands on
  mk whole
  cat > "$scratch/agent.sh" <<'AGENT'
#!/bin/sh
# <stage> <run|answer> <order file>: writes what the order's lines name, by a recipe
stage=$1; kind=$2; order=$3
grep -q "^the role of $stage$" "$order" || { echo "the order does not begin with the role"; exit 1; }
w=$(sed -n 's/^write //p' "$order")
if [ "$kind" = answer ]; then
  case $w in *specify*) printf 'changed: yes\nthe design says more now\n' > "$w"; echo more >> "$(sed -n 's/^change //p' "$order")" ;; *) printf 'changed: no\n' > "$w" ;; esac
  exit 0
fi
case $w in
  out/cut.1.md|out/specify.1.md) echo "a question" > "$(sed -n 's/^ask //p' "$order" | head -1)" ;;
  *) for f in $(sed -n 's/^read //p;s/^before //p;s/^because //p' "$order"); do [ -f "$f" ] || { echo "handed a file that is not there: $f"; exit 1; }; done; echo "made by $stage" > "$w" ;;
esac
AGENT
  chmod +x "$scratch/agent.sh"
  sh spike/feature/stages.sh "$F" "$scratch/whole" "$scratch/agent.sh" > "$scratch/whole.out" 2>&1; rc=$?
  want="ran	design	1
ask	cut	1	design
answer	cut	1	design	no
ran	cut	2
ask	specify	1	design
answer	specify	1	design	yes
ran	cut	3
ran	specify	2"
  if [ $rc = 0 ] && [ "$(cat "$scratch/whole/steer.tsv")" = "$want" ]; then echo "ok   steer: a whole run: two returns, one of them making the stage between run again"; else echo "FAIL steer: a whole run (exit $rc)"; cat "$scratch/whole.out"; fail=1; fi
  if [ "$(tail -4 "$scratch/whole.out")" = "finished
read out/design.1.md
read out/cut.3.md
read out/specify.2.md" ]; then echo "ok   steer: finished names what each stage handed on last"; else echo "FAIL steer: the last lines"; tail -5 "$scratch/whole.out"; fail=1; fi
  if [ "$(cat "$scratch/whole/orders/7.txt.next")" = "run cut.3
write out/cut.3.md
before out/cut.2.md
because asks/specify.1-to-design.md
because asks/specify.1-to-design.answer.md
read out/design.1.md
ask asks/cut.3-to-design.md" ]; then echo "ok   steer: the stage between is told why it runs again: the question and the answer that changed what it read"; else echo "FAIL steer: the order of the stage that runs again"; cat "$scratch/whole/orders/7.txt.next"; fail=1; fi
  if [ "$(cat "$scratch/whole/orders/4.txt.next" "$scratch/whole/orders/8.txt.next" | grep -c '^because ')" = 0 ]; then echo "ok   steer: an asker that runs again, having handed on nothing, has no because"; else echo "FAIL steer: a because for a stage that had made nothing"; fail=1; fi
  if grep -q "not there\|does not begin" "$scratch/whole"/logs/*.log; then echo "FAIL steer: a stage was handed a file that is not there"; fail=1; else echo "ok   steer: every file a stage was handed was there"; fi
  sh spike/feature/stages.sh "$F" "$scratch/whole" "$scratch/agent.sh" > "$scratch/again.out" 2>&1
  if [ "$(head -1 "$scratch/again.out")" = finished ] && [ "$(cat "$scratch/whole/steer.tsv")" = "$want" ]; then echo "ok   steer: started again on a finished run, nothing runs"; else echo "FAIL steer: started again"; fail=1; fi
  # an agent that ends badly after leaving a file: the script tells Forge, and the stage runs again
  mk bad2
  cat > "$scratch/agent2.sh" <<'AGENT'
#!/bin/sh
w=$(sed -n 's/^write //p' "$3"); echo "made by $1" > "$w"
[ "$w" = out/cut.1.md ] && exit 1
exit 0
AGENT
  chmod +x "$scratch/agent2.sh"
  sh spike/feature/stages.sh "$F" "$scratch/bad2" "$scratch/agent2.sh" > "$scratch/bad2.out" 2>&1; rc=$?
  if [ $rc = 0 ] && [ "$(cat "$scratch/bad2/steer.tsv")" = "ran	design	1
none	cut	1
ran	cut	2
ran	specify	1" ]; then echo "ok   steer: an agent that ended badly left nothing, though its file is there"; else echo "FAIL steer: an agent that ended badly (exit $rc)"; cat "$scratch/bad2.out"; fail=1; fi
  # with `-` for the agent the script starts nothing: it leaves the order and says which stage to tell `ran` of
  mk hand
  sh spike/feature/stages.sh "$F" "$scratch/hand" - > "$scratch/hand.out" 2>&1; rc=$?
  if [ $rc = 3 ] && [ "$(tail -2 "$scratch/hand.out")" = "order $scratch/hand/orders/1.txt
then design" ] && grep -q "^write out/design.1.md$" "$scratch/hand/orders/1.txt" && [ ! -e "$scratch/hand/steer.tsv" ]; then echo "ok   steer: with no agent command the order is left and nothing is started"; else echo "FAIL steer: no agent command (exit $rc)"; cat "$scratch/hand.out"; fail=1; fi
  echo d > "$scratch/hand/out/design.1.md"; "$F" feature ran "$scratch/hand" design > /dev/null
  sh spike/feature/stages.sh "$F" "$scratch/hand" - > "$scratch/hand.out" 2>&1
  if [ "$(tail -2 "$scratch/hand.out")" = "order $scratch/hand/orders/2.txt
then cut" ]; then echo "ok   steer: started again, the next order has the next number"; else echo "FAIL steer: the second order"; cat "$scratch/hand.out"; fail=1; fi
  # a bound of one return stops the same run at the second ask, and the script stops with Forge's refusal
  mk bound
  sh spike/feature/stages.sh "$F" "$scratch/bound" "$scratch/agent.sh" 1 > "$scratch/bound.out" 2>&1; rc=$?
  if [ $rc = 1 ] && [ "$(tail -1 "$scratch/bound.out")" = "refusal: returns-exhausted" ]; then echo "ok   steer: a run stopped at its bound on returns"; else echo "FAIL steer: the bound (exit $rc)"; cat "$scratch/bound.out"; fail=1; fi
else
  echo "FAIL steer: the forge binary did not build"; fail=1
fi
exit $fail
