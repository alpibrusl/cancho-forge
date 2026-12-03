# write: `--content-file=PATH` looks for a file called `--content-file=PATH`

## What happens

`write` accepts `--content-file=PATH` (the parser takes it, no `args.*` error), then tries to open a file whose name
is the whole argument, flag and `=` included. The write fails with `io.not-found` for a path the caller never named.
`--content-file PATH`, with a space, works.

## How to see it

```console
$ printf 'first line\n' > content.txt
$ write --root . --create --content-file content.txt spaced.txt ; echo $?
{"ok":true,"command":"write","schema":"write.v1","data":{"path":"spaced.txt","changed":true,"created":true,...},...}
0
$ write --root . --create --content-file=content.txt joined.txt ; echo $?
{"ok":false,"command":"write","schema":"write.v1","error":{"code":"NOT_FOUND","rule":"io.not-found","message":"no such file","hint":"check the path; it is relative to --root when one is given, otherwise to the working directory","repair":null,"detail":{"path":"--content-file=content.txt","errno":2}},...}
3
```

The same without `--root`.

## What should happen

The two spellings are one flag with one value. The tools say so themselves: the hint of `args.missing-value` is "put
the value after the flag, or write the two as --flag=value", and every other valued flag of `write` honours it
(`--root=.`, `--max-bytes=10`, `--if-sha256=...`). `write introspect` describes `--content-file` as "read the new
content from this file". So `--content-file=content.txt` reads `content.txt`, and when that file is missing the
error's `detail.path` is `content.txt`.

## Done when

* `write --create --content-file=content.txt joined.txt` creates `joined.txt` with the bytes of `content.txt`, with
  and without `--root`, exactly as the spaced spelling does.
* A missing content file given with `=` is `io.not-found` with `detail.path` naming that file, not the argument.
* A test holds it.
