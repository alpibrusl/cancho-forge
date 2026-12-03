# peek: a `--bytes` range that stops before the end answers `eof: false` and no `next`

## What happens

`peek --lines A:B` on a range that stops before the end of the file answers `eof: false` and `next: {"line": B+1}`,
so the caller can go on. `peek --bytes A:B` on a range that stops before the end answers `eof: false`,
`truncated: false` and `next: null`: there is more, and no cursor to it. A byte cursor is only given when
`--max-bytes` cut the range short.

## How to see it

```console
$ printf '0123456789' > ten.bin
$ peek --root . --bytes 2:5 ten.bin
{"ok":true,"command":"peek","schema":"peek.v1","data":{"path":"ten.bin","size":10,"binary":false,"mode":"bytes","from":2,"to":5,"text":"234","eof":false,"truncated":false,"next":null,"total_lines":null},"meta":{"version":"0.1.0"}}
$ peek --root . --bytes 2:9 --max-bytes 3 ten.bin        # only a truncated range has a cursor
{...,"from":2,"to":5,"text":"234","eof":false,"truncated":true,"next":{"byte":5},...}
$ printf 'a\nb\nc\nd\n' > four.txt && peek --root . --lines 2:3 four.txt     # lines mode, for comparison
{...,"mode":"lines","from":2,"to":3,...,"eof":false,"truncated":false,"next":{"line":4},"total_lines":null}
```

## What should happen

`peek`'s summary (`introspect`, `skill`) is "Read a range of a file -- lines with numbers and offsets, or bytes --
with its size, a binary flag and a cursor to the rest". `docs/reference.md` ("`peek`: read part of a file") says of
both modes: "`--bytes A:B` (`-c`) reads a byte range instead, `--count-lines` fills in `total_lines`, and `next` says
where to continue." So a byte range that ends before the end of the file answers `next: {"byte": B}`, as a line range
answers `{"line": B+1}`, and `next` is `null` only at the end. A caller reading a file four bytes at a time by
following `next` should arrive at the end.

## Done when

* `peek --bytes 2:5` on a ten-byte file answers `eof: false` and `next: {"byte": 5}`.
* A range that reaches the end (`--bytes 2:10`) answers `eof: true` and `next: null`.
* Following `next` from `--bytes 0:4` reads the whole file.
* A test holds it; the answers still validate against `schemas/peek.v1.json`.
