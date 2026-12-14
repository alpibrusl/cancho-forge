#!/bin/sh
# The acceptance proof's runner (workers/proof_run.cho) against stand-in tools (shell scripts), its answers read with grep: every exit code and
# every rule it can end with, each kind of file it places, and what a case cannot reach.
# Usage: proof_run.sh <the built proof_run> <an empty directory, absolute>
set -u
R=$1; D=$2; umask 022
mkdir "$D/tools" "$D/in" "$D/w" || exit 1
n=0
# `echoer`: says its arguments, its input and a file, as JSON. `old`/`fixed`: refuse `--bad`, or not.
cat > "$D/tools/echoer" <<'X'
#!/bin/sh
in=$(cat); body=$(cat "$2" 2>/dev/null)
printf '{"arg":"%s","stdin":"%s","body":"%s","cwd":"%s","path":"%s","home":"%s"}\n' "$1" "$in" "$body" "$(pwd -P)" "$PATH" "${HOME-none}"
X
cat > "$D/tools/fixed" <<'X'
#!/bin/sh
[ "$1" = introspect ] && { echo '{"rules":[{"rule":"args.bad","exit":2}]}'; exit 0; }
[ "$1" = --bad ] && { echo '{"error":{"rule":"args.bad"}}'; exit 2; }
echo '{"ok":true}'
X
cat > "$D/tools/trap" <<'X'
#!/bin/sh
kill -TRAP $$
X
cat > "$D/tools/flip" <<X
#!/bin/sh
[ -e "$D/flipped" ] && exit 1
: > "$D/flipped"
X
cat > "$D/tools/writer" <<'X'
#!/bin/sh
printf new > out.txt; rm gone.txt
X
printf '#!/bin/sh\necho out\necho err >&2\n' > "$D/tools/both"
chmod +x "$D"/tools/*
mkdir "$D/tools-old"; printf '#!/bin/sh\necho "{\\"ok\\":true}"\n' > "$D/tools-old/fixed"; chmod +x "$D/tools-old/fixed"

# t <what> <exit> <the last line's verdict> <base|change> <tools> : the cases on standard input
t() {
  n=$((n + 1)); cat > "$D/in/$n.json"; mkdir "$D/w/$n"
  "$R" "$D/in/$n.json" "$D/$5" "$D/w/$n" "$4" > "$D/in/$n.out" 2>&1; rc=$?
  if [ $rc = "$2" ] && tail -1 "$D/in/$n.out" | grep -q "\"verdict\":\"$3\""; then echo "ok   $1"; else echo "FAIL $1: exit $rc"; cat "$D/in/$n.out"; fi
}
P='{"cases":[{"name":"refused","covers":[1],"run":[{"argv":["fixed","--bad"],"expect":{"exit":2,"json":[{"at":"/error/rule","is":"args.bad"},{"at":"/error/rule","declared":true}]}}]},{"name":"still works","covers":[2],"holds_today":true,"run":[{"argv":["fixed"],"expect":{"exit":0}}]}]}'
echo "$P" > "$D/p"; t "a proof of a defect, on the commit before the fix" 0 ok base tools-old < "$D/p"
echo "$P" > "$D/p"; t "the same proof, on the fix" 0 ok change tools < "$D/p"
echo "$P" > "$D/p"; t "the same proof, on a change that does nothing" 1 proof-failed change tools-old < "$D/p"
echo "$P" > "$D/p"; t "a proof that passes before the fix" 1 proof-passes-on-base base tools < "$D/p"
echo "$P" | sed 's/"holds_today":true,//' > "$D/p"; t "a proof with nothing that holds today" 1 proof-wrong-about-today base tools-old < "$D/p"
t "a case marked holds_today that does not hold" 1 proof-wrong-about-today base tools-old <<'J'
{"cases":[{"name":"a","covers":[1],"run":[{"argv":["fixed","--bad"],"expect":{"exit":2}}]},{"name":"b","covers":[1],"holds_today":true,"run":[{"argv":["fixed"],"expect":{"exit":9}}]}]}
J
t "a case that passes once and fails once" 1 proof-unsteady base tools <<'J'
{"cases":[{"name":"a","covers":[1],"run":[{"argv":["flip"],"expect":{"exit":0}}]}]}
J
t "a path that leaves the directory" 2 proof-unreadable change tools <<'J'
{"cases":[{"name":"a","covers":[1],"files":[{"path":"../x","content":"x"}],"run":[{"argv":["fixed"],"expect":{"exit":0}}]}]}
J
[ ! -e "$D/w/x" ] && echo "ok   and nothing was written outside" || echo "FAIL a file was written outside"
t "a tool named by a path" 2 proof-unreadable change tools <<'J'
{"cases":[{"name":"a","covers":[1],"run":[{"argv":["/bin/sh","-c","true"],"expect":{"exit":0}}]}]}
J
t "a key the form does not have" 2 proof-unreadable change tools <<'J'
{"cases":[{"name":"a","covers":[1],"shell":"true","run":[{"argv":["fixed"],"expect":{"exit":0}}]}]}
J
echo cases > "$D/p"; t "a file that is not JSON" 2 proof-unreadable change tools < "$D/p"
t "two files of one name" 2 proof-unreadable change tools <<'J'
{"cases":[{"name":"a","covers":[1],"files":[{"path":"x"},{"path":"x"}],"run":[{"argv":["fixed"],"expect":{"exit":0}}]}]}
J
t "a file beneath a link the proof placed" 2 proof-unreadable change tools <<'J'
{"cases":[{"name":"a","covers":[1],"files":[{"path":"l","kind":"link","target":"/"},{"path":"l/x"}],"run":[{"argv":["fixed"],"expect":{"exit":0}}]}]}
J
t "an argument with a NUL in it" 2 proof-unreadable change tools <<'J'
{"cases":[{"name":"a","covers":[1],"run":[{"argv":["fixed",[{"hex":"00"}]],"expect":{"exit":0}}]}]}
J
t "a tool the build does not have" 3 proof-unavailable change tools <<'J'
{"cases":[{"name":"a","covers":[1],"run":[{"argv":["nothing"],"expect":{"exit_not":4}}]}]}
J
t "a tool that traps meets no expectation, exit_not included" 1 proof-failed change tools <<'J'
{"cases":[{"name":"a","covers":[1],"run":[{"argv":["trap"],"expect":{"exit_not":4}}]}]}
J
t "arguments, input, files, the directory and the environment a tool sees" 0 ok change tools <<J
{"cases":[{"name":"a","covers":[1],"files":[{"path":"d/e/f.txt","content":[{"text":"ab","times":2},{"hex":"63"}]}],"run":[{"argv":["echoer",[{"dir":""},{"text":"/q"}],"d/e/f.txt"],"stdin":"in","expect":{"json":[
 {"at":"/arg","is":"$D/w/$((n + 1))/case-1/q"},{"at":"/stdin","is":"in"},{"at":"/body","is":"ababc"},{"at":"/path","is":"/usr/local/bin:/usr/bin:/bin"},{"at":"/home","is":"none"}]}}]}]}
J
t "each kind of file is placed, and looked at" 0 ok change tools <<'J'
{"cases":[{"name":"a","covers":[1],"files":[{"path":"d","kind":"directory","mode":"700"},{"path":"x","mode":"755","content":"#!"},{"path":"l","kind":"link","target":"x"},{"path":"p","kind":"fifo"}],
 "run":[{"argv":["fixed"],"expect":{"files":[{"path":"d","kind":"directory","mode":"700"},{"path":"x","kind":"file","mode":"755","content":"#!"},{"path":"l","kind":"link"},{"path":"p","kind":"fifo"},{"path":"no/where","kind":"absent"}]}}]}]}
J
t "a file check does not read through a link" 1 proof-failed change tools <<'J'
{"cases":[{"name":"a","covers":[1],"files":[{"path":"x","content":"#!"},{"path":"l","kind":"link","target":"x"}],"run":[{"argv":["fixed"],"expect":{"files":[{"path":"l","content":"#!"}]}}]}]}
J
# no <what> <an expectation that does not hold, on d (700), x (755, "#!") and echoer's answer>
no() {
  printf '{"cases":[{"name":"a","covers":[1],"files":[{"path":"d","kind":"directory","mode":"700"},{"path":"x","mode":"755","content":"#!"}],"run":[{"argv":["both"],"expect":%s}]}]}' "$2" > "$D/p"
  t "$1" 1 proof-failed change tools < "$D/p"
}
no "a case that fails says at which command and with what exit code" '{"exit":7}'
grep -q '"run":1,"exit":0}' "$D/in/$n.out" && [ "$(cat "$D/w/$n/case-1.1.out")" = out ] && echo "ok   and what the command printed is kept" || { echo "FAIL the command's answer is not kept"; cat "$D/in/$n.out"; }
no "a mode that is another" '{"files":[{"path":"x","mode":"644"}]}'
no "a kind that is another" '{"files":[{"path":"d","kind":"file"}]}'
no "a file that should be there and is not" '{"files":[{"path":"y","kind":"file"}]}'
no "a file that should not be there and is" '{"files":[{"path":"x","kind":"absent"}]}'
no "a file that holds more than it should" '{"files":[{"path":"x","content":"#"}]}'
no "a text standard output does not have" '{"stdout":[{"has":"err"}]}'
no "a text standard error does not have" '{"stderr":[{"has":"out"}]}'
t "a directory that is there cannot be given a mode" 2 proof-unreadable change tools <<'J'
{"cases":[{"name":"a","covers":[1],"files":[{"path":"d/x"},{"path":"d","kind":"directory","mode":"700"}],"run":[{"argv":["fixed"],"expect":{"exit":0}}]}]}
J
t "what a tool wrote and removed" 0 ok change tools <<'J'
{"cases":[{"name":"a","covers":[1],"files":[{"path":"gone.txt"}],"run":[{"argv":["writer"],"expect":{"files":[{"path":"out.txt","content":"new"},{"path":"gone.txt","kind":"absent"}]}}]}]}
J
t "one of two answers is enough" 0 ok change tools <<'J'
{"cases":[{"name":"a","covers":[1],"run":[{"argv":["fixed","--bad"],"expect":{"any_of":[{"exit":0},{"exit":2,"json":[{"at":"/error/rule","starts":"args."}]}]}}]}]}
J
t "neither of two answers is not" 1 proof-failed change tools <<'J'
{"cases":[{"name":"a","covers":[1],"run":[{"argv":["fixed","--bad"],"expect":{"any_of":[{"exit":0},{"exit":3}]}}]}]}
J
echo "$P" > "$D/in/p.json"; mkdir "$D/w/used" "$D/w/used/case-1"
for a in "$D/in/p.json $D/tools $D/w/used change" "$D/in/p.json $D/tools $D/none change" "$D/in/none.json $D/tools $D/w change" "$D/in/p.json tools $D/w change" "$D/in/p.json $D/tools $D/w both" "$D/in/p.json"; do
  # shellcheck disable=SC2086
  "$R" $a > "$D/o" 2>&1; rc=$?
  if [ $rc = 3 ] && grep -q proof-unavailable "$D/o"; then echo "ok   cannot run: $(sed 's/.*"why":"\([^"]*\)".*/\1/' "$D/o")"; else echo "FAIL cannot run ($a): exit $rc"; cat "$D/o"; fi
done
