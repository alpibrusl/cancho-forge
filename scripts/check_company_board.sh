#!/bin/sh
# `forge company board` end to end (docs/company-board.md section 2). The oracle is outside the program: the exit status and the output of
# the forge binary on a company directory made here, read by python3 as JSON and compared with what `status` and `waiting` print for the same
# directory; and the page that scripts/company-board.sh makes, whose inlined document must be the same JSON. No worker runs: the change's
# spend is a record written here with printf, as a run would write it.
# Prints `ok ...` / `FAIL ...` lines; exit 1 if any FAIL or the build failed.
# Usage: CANCHO=path/to/cancho scripts/check_company_board.sh <scratch directory, empty>
set -u
C="${CANCHO:-cancho}"
cd "$(dirname "$0")/.." || exit 1
scratch=$1
fail=0
$C build src/*.cho --std -o "$scratch/forge" || { echo "FAIL company board: the build"; exit 1; }
F="$scratch/forge"
is() { if [ "$2" = "$3" ]; then echo "ok   company board: $1"; else echo "FAIL company board: $1 (got '$2', wanted '$3')"; fail=1; fi; }
q() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(eval(sys.argv[2]))' "$scratch/b.json" "$1" 2>&1 | tail -1; }
co="$scratch/co"
mkdir -p "$co/changes" || exit 1
cat > "$co/company.json" <<'EOT'
{"id":"co","mission":"m","model":{"provider":"stand","name":"m1"},
 "budget":{"input":1000,"output":1000,"cache_write":1000,"cache_read":1000,"max_cost":1,"price_table":"prices.json",
           "rolling":{"days":7,"max_cents":500},"per_change":{"max_cents":50}},
 "human_gates":["triage-ok"],"roles":["builder","product"],
 "repos":[{"id":"diff","kind":"library"}],
 "flows":{
  "bug":[{"id":"triage","role":"product","task_type":"none","needs":[],"input":"look","gate":"triage-ok"},
         {"id":"fix","role":"builder","task_type":"repo.change","needs":["triage"],"input":"ignored for a repo.change","check":"c.sh"}],
  "feature":[{"id":"design","role":"product","task_type":"none","needs":[],"input":"design it"}],
  "compiler-bump":[{"id":"bump","role":"product","task_type":"none","needs":[],"input":"bump it"}],
  "feedback":[{"id":"read","role":"product","task_type":"none","needs":[],"input":"read it"}]},
 "steps":[{"id":"boot","role":"product","task_type":"none","needs":[],"input":"start"}]}
EOT
printf '{"_note":"test","stand":{"m1":{"in":1.0,"cache_write":1.0,"cache_read":1.0,"out":1.0}}}\n' > "$co/prices.json"
printf 'the output is too noisy\n' > "$scratch/req.txt"
board() { "$F" company board "$co" > "$scratch/b.json"; }

# ---- a company where nothing happened
board; is "nothing yet: exit" $? 0
is "nothing yet: no change, no event" "$(q '(d["board"], d["company"], d["changes"], d["events"], d["events_left_out"])')" "(1, 'co', [], [], 0)"
is "nothing yet: the caps" "$(q '(d["windows"]["rolling_days"], d["windows"]["rolling_max_micro"], d["windows"]["per_change_max_micro"], d["windows"]["day"])')" "(7, 5000000, 500000, '')"

# ---- a bug admitted, a feature proposed, a day set, a gate decided, a spend recorded
"$F" company change add "$co" repo=diff kind=bug justification=defect "title=noisy" "file=$scratch/req.txt" now=2026-12-08 url=https://github.com/o/r/issues/7 > /dev/null 2>&1
"$F" company change add "$co" repo=diff kind=feature justification=operator "title=a </script> in a title" "file=$scratch/req.txt" now=2026-12-08 > /dev/null 2>&1
"$F" company decide "$co" triage-ok approved "ok" > /dev/null 2>&1
seq=$(($(grep -c . "$co/company.journal") + 1))
printf '{"v":1,"seq":%d,"kind":"company.spend.recorded","task":"chg-0001.fix","input":10,"output":5,"cache_write":0,"cache_read":0,"cost_micro":1234}\n' "$seq" >> "$co/company.journal"
before=$(ls -lR "$co" | cksum)
board; is "changes: exit" $? 0
is "changes: newest first, with their states" "$(q '[(c["id"], c["kind"], c["state"]) for c in d["changes"]]')" "[('chg-0002', 'feature', 'proposed'), ('chg-0001', 'bug', 'admitted')]"
is "changes: an admitted change lists its flow's steps in order; a proposed one none" "$(q '[c["steps"] for c in d["changes"]]')" "[[], ['chg-0001.triage', 'chg-0001.fix']]"
is "changes: the issue, the cost, the title as written" "$(q '(d["changes"][1]["issue"], d["changes"][1]["cost_micro"], d["changes"][0]["title"])')" "('https://github.com/o/r/issues/7', 1234, 'a </script> in a title')"
is "the costs of the changes add up to status's" "$(q 'sum(c["cost_micro"] for c in d["changes"]) == d["status"]["budget"]["cost_micro"] == 1234')" "True"
is "the day and the week's spend" "$(q '(d["windows"]["day"], d["windows"]["rolling_spent_micro"])')" "('2026-12-08', 1234)"
"$F" company status "$co" format=json > "$scratch/s.json"
"$F" company waiting "$co" format=json > "$scratch/w.json"
is "status in the board is what status prints" "$(q 'd["status"] == json.load(open(sys.argv[1].replace("b.json","s.json")))')" "True"
is "waiting in the board is what waiting prints" "$(q 'd["waiting"] == json.load(open(sys.argv[1].replace("b.json","w.json")))')" "True"
is "the events are the journal's records, in order" "$(q '[json.loads(e)["seq"] for e in d["events"]] == list(range(1, len(d["events"]) + 1)) and len(d["events"]) == d["status"]["journal"]["records"]')" "True"
is "it reads only: nothing of the company directory is made or changed" "$(ls -lR "$co" | cksum)" "$before"

# ---- a torn tail is not an event
printf '{"v":1,"seq":99,"kind":"company.cl' >> "$co/company.journal"
board; is "torn tail: exit" $? 0
is "torn tail: not an event" "$(q 'any("seq\":99" in e for e in d["events"])')" "False"

# ---- the page: its inlined document is the command's, and a title holding </script> does not end the script
sh scripts/company-board.sh "$F" "$co" "$scratch/page.html" > /dev/null; is "the page: made" $? 0
is "the page: its document is the command's" "$(python3 -c '
import json,re,sys
h=open(sys.argv[1]).read(); m=re.search(r"window\.BOARD = (.*)\n", h)
print(json.loads(m.group(1)) == json.load(open(sys.argv[2])), h.count("</script>"))' "$scratch/page.html" "$scratch/b.json")" "True 2"
is "the page: no json file is left beside it" "$(ls "$scratch" | grep -c 'page.html.json')" "0"

# ---- a step held by its check, then the change accepted, published and its pull request opened, judged and decided; the records are
# written here with printf as a run writes them (no worker). The document is compared byte for byte with one the oracle puts together.
co2="$scratch/co2"; mkdir -p "$co2/changes"; cp "$co/company.json" "$co/prices.json" "$co2/"
J="$co2/company.journal"
"$F" company change add "$co2" repo=diff kind=bug justification=defect "title=noisy" "file=$scratch/req.txt" now=2026-12-08 > /dev/null 2>&1
"$F" company decide "$co2" triage-ok approved "ok" > /dev/null 2>&1
n() { echo $(($(grep -c . "$J") + 1)); }
h=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef; c=0123456789abcdef0123456789abcdef01234567
printf '{"v":1,"seq":%d,"kind":"company.step.admitted","task":"chg-0001.triage","forge_task":"person"}\n' "$(n)" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.step.accepted","task":"chg-0001.triage","artifact":"t.txt","sha256":"%s"}\n' "$(n)" "$h" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.step.admitted","task":"chg-0001.fix","forge_task":"t-1"}\n' "$(n)" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.step.check_unavailable","task":"chg-0001.fix","reason":"review-diff-too-large"}\n' "$(n)" >> "$J"
"$F" company board "$co2" > "$scratch/b.json"; is "held: exit" $? 0
is "held: the step is held in the board's status, and waits for retry: in its waiting" "$(q '([s["state"] for s in d["status"]["steps"] if s["id"]=="chg-0001.fix"], [i["id"] for i in d["waiting"]["items"]])')" "(['held'], ['retry:chg-0001.fix'])"
"$F" company decide "$co2" retry:chg-0001.fix approved "again" > /dev/null 2>&1
printf '{"v":1,"seq":%d,"kind":"company.step.admitted","task":"chg-0001.fix","forge_task":"t-2"}\n' "$(n)" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.spend.recorded","task":"chg-0001.fix","input":10,"output":5,"cache_write":0,"cache_read":0,"cost_micro":777}\n' "$(n)" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.step.change","task":"chg-0001.fix","repo":"diff","base":"%s","tree":"%s","patch_sha256":"%s","files":2,"added":35}\n' "$(n)" "$c" "$c" "$h" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.step.accepted","task":"chg-0001.fix","artifact":"change.patch","sha256":"%s"}\n' "$(n)" "$h" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.step.published","task":"chg-0001.fix","branch":"forge/co-chg-0001.fix","commit":"%s"}\n' "$(n)" "$c" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.pr.opened","task":"chg-0001.fix","number":7,"url":"https://github.com/o/r/pull/7","commit":"%s"}\n' "$(n)" "$c" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.pr.verdict","task":"chg-0001.fix","url":"https://github.com/o/r/pull/7","would":"no","held":"merge-evidence-missing: gate"}\n' "$(n)" >> "$J"
printf '{"v":1,"seq":%d,"kind":"company.pr.outcome","task":"chg-0001.fix","url":"https://github.com/o/r/pull/7","board":"merged","would":"no","agreed":false,"reason":"merged by hand"}\n' "$(n)" >> "$J"
"$F" company board "$co2" > "$scratch/b.json"; is "pull request: exit" $? 0
"$F" company status "$co2" format=json > "$scratch/s2.json"; "$F" company waiting "$co2" format=json > "$scratch/w2.json"
is "pull request: the document, byte for byte" "$(python3 -c '
import json,sys
s=open(sys.argv[2],"rb").read().rstrip(b"\n"); w=open(sys.argv[3],"rb").read().rstrip(b"\n")
recs=[l for l in open(sys.argv[4],"rb").read().split(b"\n") if l]
dump=lambda v: json.dumps(v, separators=(",",":")).encode()
rest={"windows":{"day":"2026-12-08","rolling_days":7,"rolling_max_micro":5000000,"rolling_spent_micro":777,"per_change_max_micro":500000},
 "changes":[{"id":"chg-0001","repo":"diff","kind":"bug","title":"noisy","state":"admitted","issue":"","cost_micro":777,"tries":2,"steps":["chg-0001.triage","chg-0001.fix"]}],
 "events":[r.decode() for r in recs],"events_left_out":0}
want=b"{\"board\":1,\"company\":\"co\",\"status\":"+s+b",\"waiting\":"+w+b","+dump(rest)[1:]+b"\n"
print(open(sys.argv[1],"rb").read()==want)' "$scratch/b.json" "$scratch/s2.json" "$scratch/w2.json" "$J")" "True"
is "pull request: what waits is the open pull request" "$(q '[(i["id"], i["detail"]) for i in d["waiting"]["items"]]')" "[('pr:chg-0001.fix', 'https://github.com/o/r/pull/7')]"

# ---- refusals and usage
is "a relative path: path-invalid, exit 2" "$("$F" company board co; echo "rc=$?")" "refusal: path-invalid
rc=2"
mkdir "$scratch/empty"
is "no manifest: manifest-malformed, exit 1" "$("$F" company board "$scratch/empty"; echo "rc=$?")" "refusal: manifest-malformed
rc=1"
printf 'not json\n' > "$co/company.journal"
is "a corrupt journal: refused as status refuses it, exit 1" "$("$F" company board "$co" | head -1; "$F" company board "$co" > /dev/null; echo "rc=$?")" "$("$F" company status "$co" | grep refusal)
rc=1"
"$F" company board "$co" extra > /dev/null 2>&1; is "a trailing argument: usage, exit 2" $? 2
is "the page script refuses what forge refuses" "$(sh scripts/company-board.sh "$F" "$scratch/empty" "$scratch/p2.html" | head -1; ls "$scratch" | grep -c p2.html)" "forge refused: refusal: manifest-malformed
0"

if [ "$fail" -eq 0 ]; then echo "ok   company board: done"; fi
exit "$fail"
