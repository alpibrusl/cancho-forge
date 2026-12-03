# archive: `--as gz` with two PATHs reads both files and prints receipts before refusing the invocation

## What happens

`archive --op create --as gz` (and `--as zst`) compresses exactly one file; two PATHs are `args.too-many-operands`,
exit 2. But the refusal comes last: the tool first opens, reads and hashes every PATH and prints a `file` record with
a `sha256` for each, then says the invocation was malformed. Nothing is written. If one of the PATHs does not exist,
the answer is `io.not-found`, exit 3, for an invocation that was never valid. `--dry-run` does the same.

## How to see it

```console
$ printf 'first\n' > first.txt && printf 'second\n' > second.txt
$ archive --root . --op create --as gz out.gz first.txt second.txt ; echo $?
{"type":"file","path":"first.txt","bytes":6,"sha256":"..."}
{"type":"file","path":"second.txt","bytes":7,"sha256":"..."}
{"type":"error","error":{"code":"INVALID_ARGS","rule":"args.too-many-operands","message":"--as gz and --as zst compress exactly one file","hint":"archive --op create --as gz ARCHIVE FILE","repair":null,"detail":{"flags":"PATH"}}}
{"type":"end","ok":false,"command":"archive","schema":"archive.v1","complete":false,"op":"create","format":"gz","entries":0,"bytes":0,"errors":1,"dry_run":false}
2
$ ls out.gz
ls: out.gz: No such file or directory
$ archive --root . --op create --as gz out.gz first.txt absent.txt ; echo $?     # exit 3, io.not-found
```

## What should happen

* `archive introspect` gives exit 2 as "the invocation is malformed or names something of the wrong kind; nothing was
  read" (the README's table: "malformed invocation; nothing was read"). Here two files were read.
* `docs/archive.md` section 4.4 says a `file` record is written "per file written (or, with `--dry-run`, that would
  be)", and section 6 that an extract or create is undone "by naming what it reports". These records report files
  that were not written and would not be.
* Every other malformed `archive` invocation (`--into` with `--op list`, `--max-entries 0`, no PATH for create) is
  refused with the error record and the `end` record alone.

## Done when

* `--as gz` or `--as zst` with more than one PATH answers `args.too-many-operands`, exit 2, with no `file` record,
  with and without `--dry-run`, and whether or not the PATHs exist.
* One PATH still works as before.
* A test holds it.
