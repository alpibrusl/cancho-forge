# peek: `--count-lines` is silently ignored with `--bytes`

## What happens

`peek --bytes A:B --count-lines` is accepted and answers `ok: true` with `total_lines: null`: the same answer as
without the flag. Nothing is counted and nothing says so.

## How to see it

```console
$ printf 'a\nb\nc\nd\ne\n' > five.txt
$ peek --root . --lines 1:2 --count-lines five.txt
{...,"mode":"lines",...,"eof":false,"truncated":false,"next":{"line":3},"total_lines":5},...}
$ peek --root . --bytes 0:3 --count-lines five.txt ; echo $?
{"ok":true,"command":"peek","schema":"peek.v1","data":{"path":"five.txt","size":10,"binary":false,"mode":"bytes","from":0,"to":3,"text":"a\nb","eof":false,"truncated":false,"next":null,"total_lines":null},"meta":{"version":"0.1.0"}}
0
```

## What should happen

`peek introspect` describes `--count-lines` as "read to the end and report total_lines", with no exception, and
`docs/reference.md` ("`peek`: read part of a file") says "`--count-lines` fills in `total_lines`" in the sentence
about `--bytes`. The toolbox's stated rule for flags (`contract/cli.cho`, and the `skill` text: "An unknown flag is
refused, never ignored") is that a flag is acted on or refused. `peek` already refuses a pair of flags that cannot
both be honoured (`--lines` with `--bytes` is `args.conflict`). So with `--bytes`, `--count-lines` either reports the
file's line count in `total_lines`, or the pair is refused as `args.conflict`, exit 2. An answer of `ok: true` and
`total_lines: null` is neither.

## Done when

* `peek --bytes 0:3 --count-lines` on a five-line file answers `total_lines: 5` beside the bytes asked for, or is
  refused with `args.conflict`, exit 2.
* `introspect`'s help for the flag and `docs/reference.md` agree with whichever it is.
* A test holds it.
