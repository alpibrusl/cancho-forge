# jsonq: a pointer to a key that holds `|` is refused as a jq filter

## What happens

`jsonq` refuses any `--pointer` that has a `|` anywhere in it with `query.unsupported-syntax` ("this looks like a jq
filter"), even when the pointer is plain RFC 6901 syntax and names a member whose key holds a `|`. Such a member
cannot be looked up at all: there is no escape for `|` in a JSON Pointer, because it needs none.

## How to see it

```console
$ printf '{"a|b":1,"plain":{"x|y":[10,20]}}' > doc.json
$ jsonq --root . --pointer '/a|b' doc.json ; echo $?
{"ok":false,"command":"jsonq","schema":"jsonq.v1","error":{"code":"INVALID_ARGS","rule":"query.unsupported-syntax","message":"this looks like a jq filter; jsonq takes one JSON Pointer and nothing more","hint":"write .a[0].b as the pointer /a/0/b, or use jq for filters","repair":{"kind":"none","reason":"a filter is jq's job; jsonq will not grow to answer it"},"detail":{"pointer":"/a|b"}},...}
2
$ jsonq --root . --pointer '/plain/x|y/1' doc.json ; echo $?      # the same refusal
2
$ jsonq --root . --keys doc.json                                  # the key is there
{"ok":true,...,"data":{"pointer":"","kind":"object","keys":["a|b","plain"]},...}
```

## What should happen

`jsonq introspect` says `--pointer` is "the JSON Pointer (RFC 6901) to look up", and the tool's own
`query.bad-pointer` message defines the syntax: "empty, or starting with / and with every ~ followed by 0 or 1".
`/a|b` is that syntax, so it is a pointer and names the member `a|b`; the answer is `"value":1`, exit 0.
`docs/reference.md` ("`jsonq`: one value from a JSON document") says what is refused: "A jq-style filter such as
`.a[0]` is refused as `query.unsupported-syntax`". A string that starts with `/` is not a jq filter.

## Done when

* `jsonq --pointer '/a|b'` on the document above answers `value: 1`, exit 0, and `/plain/x|y/1` answers `20`.
* A jq filter (`.a[0]`, `.a[0] | length`) is still `query.unsupported-syntax`, exit 2.
* A test holds both.
