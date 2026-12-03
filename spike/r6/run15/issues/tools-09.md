# `path.*` errors name a path that is not UTF-8 with U+FFFD, so two paths look like one

## What happens

When a path argument holds bytes that are not UTF-8, an `io.*` error names it without loss, as `{"b64": ...}`. A
`path.*` error (`path.dotdot`, `path.absolute`, `path.outside-root`, ...) names it in `detail.path` as a plain string
with each such byte replaced by U+FFFD. The bytes are gone: two different paths are reported as the same one.

## How to see it

```console
$ peek "$(printf 'caf\351-absent.txt')"                       # io.not-found: the bytes are kept
{"ok":false,...,"error":{"code":"NOT_FOUND","rule":"io.not-found",...,"detail":{"path":{"b64":"Y2Fm6S1hYnNlbnQudHh0"},"errno":2}},...}
$ peek "$(printf 'caf\351/../notes.txt')"                     # path.dotdot: they are not
{"ok":false,...,"error":{"code":"INVALID_ARGS","rule":"path.dotdot",...,"detail":{"path":"caf�/../notes.txt","position":1}},...}
$ peek "$(printf 'caf\350/../notes.txt')"                     # another path, the same detail
{...,"detail":{"path":"caf�/../notes.txt","position":1}},...}
$ peek --root /srv/work "$(printf '/elsewhere/caf\351.txt')"  # path.outside-root: the same loss
{...,"rule":"path.outside-root",...,"detail":{"path":"/elsewhere/caf�.txt","position":3}},...}
```

## What should happen

The README ("Why an agent would use these instead") says: "Bytes that are not UTF-8 come back as `{"b64": …}`, so
nothing is lost", and the schemas call that shape `text_or_bytes`. `contract/fail.cho` gives the rule for error
details: bytes that may not be UTF-8, "a path or a key from the data", are written as `text_or_bytes`, and a plain
string is "for text the tool wrote itself". The `io.*` errors follow it for the very same argument. So
`detail.path` of a `path.*` error is the string when the path is UTF-8 (as now) and `{"b64": ...}` when it is not.

This is about `detail.path` only. (`repair.argv` is an array of strings by the schema and is a separate question.)

## Done when

* `detail.path` of `path.dotdot`, `path.absolute` and `path.outside-root` for a path with a non-UTF-8 byte is
  `{"b64": <the path's bytes>}`, the same value `io.not-found` gives for those bytes.
* A UTF-8 path is still a plain string.
* A test holds it.
