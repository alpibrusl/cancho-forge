# Every WebSocket upgrade is counted as an upstream retry in the metrics

## What happens

Each request that becomes a WebSocket tunnel adds one to the upstream's retry counter (`retries` in the JSON metrics, `upstream_retries_total` in the Prometheus text), although the request was sent to the upstream exactly once. On a deployment that mostly carries WebSocket tunnels the retry counter therefore equals the number of upgrades, and an operator reading it sees an upstream that appears to drop every pooled connection.

## How to see it

1. Run the gateway with a WebSocket route and the admin listener (the deployment that `tests/websocket_test.py` builds is enough).
2. Read the metrics from the admin listener and note the upstream's `retries` and `responses`.
3. Open three WebSocket connections through the gateway, exchange a message on each, close them.
4. Read the metrics again.

Observed: `responses` went up by 3 and `retries` went up by 3 (0 -> 3). The upstream saw three connections and three upgrade requests, none of them twice.

Expected: `responses` up by 3, `retries` unchanged.

## What the documentation says

- `docs/observability.md` section 6, the counters table: `upstream_retries_total` counts "requests sent again on a fresh connection".
- `docs/websocket.md` section 10 ("Retry"): "An upgrade is never sent again", and an upgrade never uses a pooled connection.
- `docs/pool.md`: a retry is a request on a reused connection that got a hang-up before any response byte and was sent again once.

By the documents' own definitions an upgrade can never be a retry, so the counter must not move for one.

## Done when

- A WebSocket upgrade that is forwarded once leaves the upstream's retry counter where it was, in both the JSON and the Prometheus output.
- A plain request that really is sent again on a fresh connection after a dead pooled connection still counts one retry.
- A test covers the retry counter across a WebSocket upgrade.
