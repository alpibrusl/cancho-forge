#!/bin/sh
# The proof step's text (workers/proof_prompt.cho), its answers read with grep: each of its three modes, every rule and exit code, and the runner's
# verdict given back with what a command really printed.
# Usage: proof_prompt.sh <the built proof_prompt> <the built proof_run> <the sheets> <an empty directory, absolute>
set -u
P=$1; R=$2; S=$3; D=$4; umask 022
mkdir "$D/texts" "$D/tools" "$D/w" || exit 1
printf 'alpha\nbeta\n' > "$D/texts/tools.txt"; echo 'ALPHA SAYS' > "$D/texts/alpha.txt"; echo 'BETA SAYS' > "$D/texts/beta.txt"
printf 'alpha: `--bad` is ignored\n\ntext\n\n## Done when\n\n- `alpha --bad` is refused.\n- alone it works.\n- A test holds it.\n' > "$D/issue.md"
printf '#!/bin/sh\n[ "$1" = introspect ] && { echo "{}"; exit 0; }\nprintf "{\\"really\\":\\"printed\\"}\\n"\n' > "$D/tools/alpha"; chmod 755 "$D/tools/alpha"
# t <name> <exit code wanted> <text the output holds, or -> <command...>
t() { name=$1; want=$2; has=$3; shift 3; "$@" > "$D/o" 2>&1; rc=$?
  if [ "$rc" = "$want" ] && { [ "$has" = - ] || grep -qF -- "$has" "$D/o"; }; then echo "ok   $name"; else echo "FAIL $name: exit $rc, wanted $want with $has: $(head -c 300 "$D/o")"; fi; }
t "first: the issue's lines are numbered" 0 '2. alone it works.' "$P" first "$S" "$D/issue.md" "$D/texts"
cp "$D/o" "$D/prompt.txt"
grep -q 'ALPHA SAYS' "$D/prompt.txt" && ! grep -q 'BETA SAYS' "$D/prompt.txt" && echo "ok   first: the tool the issue is about, and no other" || echo "FAIL first: the tools shown are not the issue's"
cmp -s "$S/instruction.txt" - << X && echo "ok   first: the sheet is at the head" || echo "FAIL first: the sheet is not at the head"
$(head -c "$(wc -c < "$S/instruction.txt")" "$D/prompt.txt")
X
echo 'nothing here' > "$D/none.md"
t "first: an issue about none of the tools" 3 'the issue is about none of the tools' "$P" first "$S" "$D/none.md" "$D/texts"
echo '`gamma`' >> "$D/none.md"; echo gamma >> "$D/texts/tools.txt"
t "first: a tool whose text is missing" 3 'could not be read' "$P" first "$S" "$D/none.md" "$D/texts"
t "first: a file that is missing" 3 proof-unavailable "$P" first "$S" "$D/no" "$D/texts"
t "a mode that is not one" 3 usage "$P" second "$S"
good='{"cases":[{"name":"refused","covers":[1],"run":[{"argv":["alpha","--bad"],"expect":{"exit":2}}]},{"name":"works","covers":[2],"holds_today":true,"run":[{"argv":["alpha"],"expect":{"exit":0}}]}],"not_covered":[{"line":3,"why":"a-test"}]}'
printf 'Here it is:\n```json\n%s\n```\n' "$good" > "$D/reply.txt"
t "cases: the proof of a reply, without its fence" 0 "$good" "$P" cases "$D/reply.txt" "$D/issue.md"
cp "$D/o" "$D/cases.json"
echo 'I cannot.' > "$D/r"; t "cases: no JSON" 1 'the answer holds no JSON object' "$P" cases "$D/r" "$D/issue.md"
echo '{"cases":[}' > "$D/r"; t "cases: broken JSON" 1 'the file is not JSON' "$P" cases "$D/r" "$D/issue.md"
echo '{"cases":[]}' > "$D/r"; t "cases: not of the form" 1 '"verdict":"proof-unreadable"' "$P" cases "$D/r" "$D/issue.md"
echo "$good" | sed 's/"covers":\[2\]/"covers":[1]/' > "$D/r"; t "cases: a line nothing answers for" 1 '"verdict":"proof-line-missing","why":"no case covers the line and not_covered does not list it","case":2' "$P" cases "$D/r" "$D/issue.md"
echo "$good" | sed 's/"covers":\[2\]/"covers":[2,4]/' > "$D/r"; t "cases: a line the issue does not have" 1 '"why":"the proof names a line the issue does not have","case":4' "$P" cases "$D/r" "$D/issue.md"
t "cases: a file that is missing" 3 proof-unavailable "$P" cases "$D/no" "$D/issue.md"
# the runner refuses it (today's tool takes no notice of --bad, and `works` is made to expect another code), and the step gives it back
sed 's/"exit":0/"exit":5/' "$D/cases.json" > "$D/bad.json"
"$R" "$D/bad.json" "$D/tools" "$D/w" base > "$D/verdict"
t "again: the rule" 0 'The verdict: {"verdict":"proof-wrong-about-today"' "$P" again "$S" "$D/prompt.txt" "$D/reply.txt" "$D/verdict" "$D/w"
[ "$(grep -c 'of that command: {"really":"printed"}' "$D/o")" = 2 ] && echo "ok   again: what each case's command really printed" || { echo "FAIL again: what was printed is not shown"; tail -8 "$D/o"; }
n=$(wc -c < "$D/prompt.txt" | tr -d ' '); head -c "$n" "$D/o" | cmp -s - "$D/prompt.txt" && echo "ok   again: the first prompt is at the head, whole" || echo "FAIL again: the first prompt is not at the head"
t "again: a proof that was never run" 0 'The verdict: {"verdict":"proof-line-missing"' sh -c '"$1" cases "$2/r" "$2/issue.md" > "$2/v"; "$1" again "$3" "$2/prompt.txt" "$2/r" "$2/v" "$2/w"' x "$P" "$D" "$S"
grep -q 'How each case ended' "$D/o" && echo "FAIL again: endings are shown though nothing ran" || echo "ok   again: no endings when nothing ran"
t "again: a file that is missing" 3 proof-unavailable "$P" again "$S" "$D/no" "$D/reply.txt" "$D/verdict" "$D/w"
