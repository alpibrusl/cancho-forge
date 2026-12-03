# archive: `create` writes an archive that `extract` refuses when a file is named twice

## What happens

`archive --op create` given the same path twice, or a file and the directory that holds it, adds the file twice and
answers `ok: true` with an `archive_sha256`. `archive --op extract` then refuses that archive with
`archive.duplicate-entry`. The tool makes, without a word, an archive it will not unpack. All of `--as tar`, `tgz`
and `zip` do it.

## How to see it

```console
$ mkdir -p pkg unpacked && printf 'one\n' > pkg/one.txt
$ archive --root . --op create --as tgz made.tgz pkg/one.txt pkg ; echo $?
{"type":"file","path":"pkg/one.txt","bytes":4,"sha256":"..."}
{"type":"dir","path":"pkg"}
{"type":"file","path":"pkg/one.txt","bytes":4,"sha256":"..."}
{"type":"end","ok":true,...,"complete":true,"op":"create","format":"tgz","entries":3,"bytes":8,"errors":0,"dry_run":false,"archive_sha256":"..."}
0
$ archive --root . --op extract --into unpacked made.tgz ; echo $?
{"type":"error","error":{"code":"PRECONDITION_FAILED","rule":"archive.duplicate-entry","message":"two entries name the same file","hint":null,"repair":null,"detail":{"path":"pkg/one.txt"}}}
{"type":"end","ok":false,...,"op":"extract","format":"tgz","entries":0,"bytes":0,"errors":1,"dry_run":false}
8
```

`archive --op create --as tar made.tar pkg pkg` and `--as zip made.zip pkg/one.txt pkg/one.txt` are the same.

## What should happen

`docs/archive.md` section 4.3 says two files whose names normalise equal are `archive.duplicate-entry`, so by the
tool's own rule the archive above is a bad one; section 7 (G1) claims a round trip for what `archive create` writes.
A `create` that answers `ok: true`, `complete: true` should have written something `extract` accepts. Either answer
would be sound: `create` refuses PATHs that name a file twice, by a rule and with no archive left behind, or it adds
each file once.

## Done when

* For PATHs that name a file more than once (the same path twice; a file and a directory above it), `create` either
  refuses with an error and leaves no archive, or writes an archive that `archive --op extract` unpacks with exit 0.
* That holds for `--as tar`, `tgz` and `zip`.
* A test makes the round trip.
