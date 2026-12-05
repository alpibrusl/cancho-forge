#!/bin/sh
# `forge feature board` end to end (docs/feature-pipeline.md section 37). The oracle is outside the program: the exit status and
# the output of the forge binary on run directories made here with printf, the output read by python3 as JSON; and the page that
# scripts/feature-board.sh makes, whose inlined document must be the same JSON.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho scripts/check_board.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
scratch=$1
fail=0
$C build src/*.cho --std -o "$scratch/forge" || { echo "FAIL board: the build"; exit 1; }
F="$scratch/forge"
is() { if [ "$2" = "$3" ]; then echo "ok   board: $1"; else echo "FAIL board: $1 (got '$2', wanted '$3')"; fail=1; fi; }
q() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(eval(sys.argv[2]))' "$scratch/b.json" "$1" 2>&1; }
r=$scratch/run; mkdir -p "$r/logs"
printf 'design\t-\ncut\tdesign\nspecify\tdesign,cut\n' > "$r/flow.tsv"
before=$(ls -R "$r" | cksum)
# ---- a run not begun: no journal, no logs
"$F" feature board "$r" > "$scratch/b.json"; is "not begun: exit" $? 0
is "not begun: three stages, none run" "$(q '[s["state"] for s in d["stages"]]')" "['not-run', 'not-run', 'not-run']"
is "not begun: the needs" "$(q 'd["stages"][2]["needs"]')" "['design', 'cut']"
is "not begun: next" "$(q 'd["next"]')" "{'what': 'run', 'stage': 'design', 'run': 1}"
is "not begun: no starts" "$(q 'd["starts"]')" "None"
# ---- an ask open, with logs: one with a line of cost after other lines, one with none, one whose last object is not the last line
printf 'ran\tdesign\t1\nran\tcut\t1\nask\tspecify\t1\tdesign\n' > "$r/steer.tsv"
printf 'step 1\n{"total_cost_usd": 0.25, "steps": 7}\n' > "$r/logs/1.log"
printf 'the agent said nothing\n{not json\n' > "$r/logs/2.log"
printf '{"total_cost_usd": 0.5}\nstage ended: cut-off\n' > "$r/logs/3.log"
printf '{"total_cost_usd": 9}\n' > "$r/logs/5.log"
"$F" feature board "$r" > "$scratch/b.json"; is "ask open: exit" $? 0
is "ask open: states" "$(q '[s["state"] for s in d["stages"]]')" "['handed-on', 'handed-on', 'asked']"
is "ask open: next is the answer" "$(q 'd["next"]')" "{'what': 'answer', 'stage': 'design', 'run': 1, 'asker': 'specify'}"
is "ask open: the events" "$(q '[(e["kind"], e["stage"], e["run"], e.get("to")) for e in d["events"]]')" "[('ran', 'design', 1, None), ('ran', 'cut', 1, None), ('ask', 'specify', 1, 'design')]"
is "ask open: returns" "$(q 'd["returns"]')" "{'asked': 1, 'bound': 6}"
is "the starts: three, up to the first log that is not there" "$(q '[s["n"] for s in d["starts"]]')" "[1, 2, 3]"
is "the starts: a line of cost, none, and one before a last line" "$(q '[(s["log"] or {}).get("total_cost_usd") for s in d["starts"]]')" "[0.25, None, 0.5]"
# ---- answered with a change; the bound said; the refusals of the decision are part of the board
printf 'answer\tspecify\t1\tdesign\tyes\n' >> "$r/steer.tsv"
"$F" feature board "$r" returns=3 > "$scratch/b.json"; is "answered: exit" $? 0
is "answered: cut must run again" "$(q '(d["stages"][1]["state"], d["events"][3]["changed"], d["next"], d["returns"]["bound"])')" "('must-run-again', True, {'what': 'run', 'stage': 'cut', 'run': 2}, 3)"
"$F" feature board "$r" returns=0 > "$scratch/b.json"; is "returns exhausted: exit 0, it is a board" $? 0
is "returns exhausted: next" "$(q 'd["next"]')" "{'what': 'refused', 'rule': 'returns-exhausted'}"
printf 'none\tdesign\t1\nnone\tdesign\t2\n' > "$r/steer.tsv"
"$F" feature board "$r" > "$scratch/b.json"; is "stage silent: exit 0" $? 0
is "stage silent: next" "$(q '(d["next"], d["stages"][0]["silent"])')" "({'what': 'refused', 'rule': 'stage-silent', 'stage': 'design'}, 2)"
# ---- it reads only: nothing of the run directory is made or changed
printf 'ran\tdesign\t1\n' > "$r/steer.tsv"; before=$(ls -lR "$r" | cksum); "$F" feature board "$r" > /dev/null
is "nothing is written" "$(ls -lR "$r" | cksum)" "$before"
# ---- the page: its inlined document is the command's, and a text that would close the script does not
printf '{"total_cost_usd": 1, "result": "a </script> in a log"}\n' > "$r/logs/1.log"
"$F" feature board "$r" > "$scratch/b.json"
sh scripts/feature-board.sh "$F" "$r" "$scratch/page.html" > /dev/null; is "the page: made" $? 0
is "the page: its document is the command's" "$(python3 -c '
import json,re,sys
h=open(sys.argv[1]).read(); m=re.search(r"window\.BOARD = (.*)\n", h)
print(json.loads(m.group(1)) == json.load(open(sys.argv[2])), h.count("</script>"))' "$scratch/page.html" "$scratch/b.json")" "True 2"
# ---- refusals of the command, and usage
printf 'ran\tcut\t1\n' > "$r/steer.tsv"
is "a journal that is not one of this flow" "$("$F" feature board "$r" | tail -1; "$F" feature board "$r" > /dev/null; echo $?)" "refusal: steer-journal-invalid
1"
rm "$r/flow.tsv"
is "no flow" "$("$F" feature board "$r" | tail -1; "$F" feature board "$r" > /dev/null; echo $?)" "refusal: flow-missing
1"
"$F" feature board > /dev/null 2>&1; is "usage: no directory" $? 2
"$F" feature board "$r" returns=x > /dev/null 2>&1; is "usage: a bound that is not a number" $? 2
"$F" feature board "$r" a b > /dev/null 2>&1; is "usage: too many words" $? 2
exit $fail
