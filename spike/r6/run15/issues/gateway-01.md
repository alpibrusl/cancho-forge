# A request refused with `timeout.total` is answered with the 504 over and over until the client goes away

## What happens

When a request runs past `total_timeout_ms` before the upstream has begun its response, the gateway answers `504` with rule `timeout.total`, as documented. But it does not stop there: as long as the client keeps its connection open, the gateway writes the same complete 504 response again and again, as fast as the socket takes it. A client that simply waits (does not close first) receives tens of megabytes of repeated `HTTP/1.1 504 Gateway Timeout` responses during the three seconds the gateway keeps a refused connection open, and the event loop spends that time doing nothing else.

The access-log line for the request then reports all of it as `bytes_out` (about 50,000,000 for one refused request, where one response is 270 bytes).

## How to see it

Deploy with a whole-request limit shorter than the upstream limit, so the total deadline is the one that fires:

    header_timeout_ms = 500
    connect_timeout_ms = 500
    upstream_timeout_ms = 3000
    total_timeout_ms = 1000

with one upstream that accepts the request and never answers (the test upstream's `/stall`). Send

    GET /stall HTTP/1.1
    Host: a

and keep reading from the connection for two seconds without closing it.

Observed: about 180,000 copies of the 504 response (48 MB) in two seconds; the access log has one line with `"rule":"timeout.total"` and `"bytes_out":50276160`.

Expected: exactly one 504 response, then the connection closes (after at most the documented linger); `bytes_out` is the size of that one response.

The other timeouts (`timeout.upstream`, `timeout.connect`, `timeout.header`) answer once; only `timeout.total` repeats.

## What the documentation says

- `docs/proxy.md` section 3 ("Limits, deadlines, refusals"): `timeout.total` is a 504 for "the whole request ran out of time", one row of a table of refusals; `docs/framing.md` section 3 says "Every refusal closes the connection."
- `docs/observability.md` section 2 ("The line"): `bytes_out` is the "response bytes (head and body) queued for the client" for the request: one response.
- RFC 9112 section 9.3: a server sends one response per request; unsolicited further responses on the connection are a framing error for the client.

## Done when

- A request refused with `timeout.total` gets exactly one 504 response on its connection, however long the client stays connected afterwards, and the connection is then closed as for every other refusal.
- The access-log line of such a request has `bytes_out` equal to the bytes of that single response.
- A test covers a client that stays connected after a `timeout.total` refusal.
