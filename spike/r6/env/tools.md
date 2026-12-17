A script test of this repository is a cancho PROGRAM, tests/conformance/NAME.cho, never Python or any other language. It has its own
`fn main`, runs the built tools as processes and judges them from outside (exit status, what they print, the files on disk). It is
built and run as CI runs it:

    cancho build tests/conformance/NAME.cho dev/lib/*.cho contract/*.cho --std -o build/dev/NAME
    build/dev/NAME --build /abs/path/of/build

on Linux, in a container with no network. It passes when it exits 0; it exits 1 when a case fails (2 for bad usage). It is given
`--build DIR` and nothing else (`--strace PATH` is added only for a program whose source holds the string "--strace").

Write it in the shape of tests/conformance/dotdot_hint.cho, which you are shown whole: copy its imports, `usage`, `body` (which takes
`--build DIR` and nothing else: `n != 3` is bad usage) and `main` as they are, and change the module name, the comment at the top, the cases and
the scratch directory's name. The first two lines are `edition 12;` and `module tests.NAME;`.

What the program may use (read dev/lib/race.cho and dev/lib/judge.cho for the rest):
* `race.tool(heap, exec, clock, work, build, "TOOL", ARGS, INPUT)` runs build/TOOL in the directory `work` (a `Dir`) with the
  arguments ARGS, one per line (`"--root\nDIR\nfile.txt"`), and INPUT on its standard input (`""` for none). It answers
  `(exit status, standard output with the whitespace around it stripped)`: -1 when it could not be started, -2 when it was killed.
* `race.holds(text, part)`: does `text` hold `part`. Judge an answer by the JSON text it prints, e.g.
  `race.holds(out, "\"rule\":\"path.dotdot\"")`. A streaming tool (seek, hash, list, token) prints one JSON line per record.
* `judge.check(heap, why, condition, "what is wrong")` adds a problem to `why` when `condition` is false; a case passes when
  `judge.size_of(&why) == 0` at its end.
* Files: `race.made(dir, "a/b")` makes a directory beneath `dir` and opens it (`DirOpened::Ok(d)` / `Failed(errno)`; `dir_close` it);
  `judge.make(dir, "name", "data")` writes a new file (0 or an errno); `judge.holds(heap, dir, "name", "data")` checks a file's
  bytes; `judge.absent(dir, "name")` that there is nothing there; `devio.remove_tree(heap, dir, "name")` removes a directory tree.
* Make the scratch files beneath the build directory (open it with `open_dir(fs, build)`), under a directory named after the test,
  removed before and after the cases. A path a tool is given is absolute (build + "/NAME/...") or relative to `work`.

What the program may NOT do:
* No network, nothing outside the copy and the temporary directory. `cancho` is not run by the test: the tools are already built.
* Every tool is build/TOOL: seek, write, replace, peek, jsonq, tally, hash, list, move, archive, run, token.

A bug's test must FAIL on the code as it is now and pass with the fix: check the exact answer the issue asks for (exit status,
rule, message, files), not only that something changed. Prefer one new small test file to editing a long one.
