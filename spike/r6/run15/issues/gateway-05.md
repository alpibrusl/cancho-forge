# Clients that stall their own upload are counted as failures of the upstream and open its circuit

## What happens

A client sends a request head with a body (`Content-Length: 10`), sends part of the body and then nothing more. The gateway has connected to the upstream and forwarded what it has; the upstream is waiting for the rest of the request, as it should. When `upstream_timeout_ms` has passed since the connect, the gateway answers the client `504 timeout.upstream` **and counts a failure against the upstream**.

`circuit_threshold` such requests in a row open the upstream's circuit: every other client of every route that uses that upstream then gets `503 proxy.circuit-open` for `circuit_open_ms`, although the upstream never failed. A single client can repeat this and keep a healthy upstream shut out indefinitely, with a handful of idle connections.

## How to see it

With `circuit_threshold = 3` and `upstream_timeout_ms = 1500`, and a healthy upstream:

1. Open three connections and on each send

       POST /echo HTTP/1.1
       Host: a
       Content-Length: 10

       ab

   and then send nothing.
2. Wait for the three access-log lines (each `"status":504,"rule":"timeout.upstream","bytes_in":2`).
3. Send an ordinary `GET /echo`.

Observed: the `GET` is refused `503` with `"rule":"proxy.circuit-open"`, and `upstream_failures_total` for the upstream went up by 3.

Expected: the `GET` is forwarded and answered `200`. The upstream was never given a whole request, so it has not failed to answer one.

## What the documentation says

- `docs/health.md` section 1 defines a failure as something the **upstream** did: it "would not connect, did not connect or answer in time (`timeout.connect`, `timeout.upstream`), hung up without answering on a fresh connection, or sent a response the gateway cannot read". An upstream that is still being sent the request has not failed to answer in time.
- `docs/proxy.md` section 3: `timeout.upstream` is "it accepted but did not start answering in time".
- `docs/health.md` section 1, on the half-open trial, states the property the circuit is meant to keep: "Otherwise anyone could keep an upstream shut out by sending bad requests". The same section says a client that leaves mid-upload must not cost the upstream anything. A client that stays and stalls mid-upload does today.

## Done when

- A request that times out while the client still owes part of its request body (a `Content-Length` body not fully received, or a chunked body without its last chunk) is not counted as a failure of the upstream: the circuit's count does not move and `upstream_failures_total` does not move. The client is still answered and its connection closed; the status and rule it gets may stay as they are.
- `circuit_threshold` such requests in a row leave the circuit closed, and the next request to that upstream is served.
- An upstream that has been sent the whole request and does not start answering within `upstream_timeout_ms` is still `504 timeout.upstream` and still counts as a failure, exactly as now.
- If the stalled request held the half-open trial, the trial is given back as for any other request the client abandoned.
- A test covers the circuit staying closed across stalled uploads.
