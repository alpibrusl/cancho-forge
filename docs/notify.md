# Telling a person Forge is waiting on them: `forge company waiting` and `forge company notify`

> **Status: built and tested with a stand-in for `fetch` (`tests/conformance/company_notify.sh`), and run once end to end with a real cancho-hooks and a
> real cancho-fetch on loopback (section 8).** The last hop, from cancho-hooks to the person (a phone, a chat, mail), is **not decided** and not
> built: section 7 lists the options.

## 1. The gap

A company that runs on a timer (intake, run, publish, pull request) still stops where a person must decide: a proposed change to admit, a gate,
a step held by its check, a published branch nobody has put on GitHub. Forge records all of these in its journal and prints some of them in
`status`, but nothing tells the person. Running on its own then means the person has to look.

## 2. What a person is waited on

Derived from the journal by replay, against the manifest, and nothing else (no file but `company.json`, `company.journal` and the price table).
Each item has a **stable id**: the same thing waited on gives the same id on every replay, so a notifier can tell new from old.

| id | kind | when | cleared by | `gate` (what `decide` takes) |
|---|---|---|---|---|
| `admit:<change>` | `admit` | a change is *proposed* | `decide admit:<change>` either way, or `abandon:` | `admit:<change>` |
| `gate:<name>` | `gate` | a step of the manifest waits on a human gate with no decision (`go`) | `decide <name>` | `<name>` |
| `retry:<step>` | `held` | a step is held by its check (`check-failed`, `check-unavailable`, ...; the tag is `detail`) | `decide retry:<step> approved`, or acceptance | `retry:<step>` |
| `publish:<step>` | `unpushed` | a `repo.change` step is published on a local branch, no pull request is recorded, and no `repo.pr` step of the manifest will open one | `forge company pr` (the item becomes `pr:`) | none |
| `pr:<step>` | `pr` | a pull request is recorded for the step (`company.pr.opened`; the URL is `detail`) | **never**: Forge cannot see a merge | none |
| `cap:<change>` | `cap` | an admitted change is held by its per-change caps (`budget.per_change`) with a model step left; `detail` is the facts of its last start ([`cap-waiting.md`](cap-waiting.md)) | `decide cap:<change> approved` (one more start), `abandon:`, or acceptance | `cap:<change>` |
| `budget:lifetime` | `budget` | the lifetime budget is spent (the test of `company_run.next_action`: tokens or cost over the manifest's ceilings, the cost priced as the run prices it) | raising the budget in the manifest | none |

Not items: a step that is merely `ready` or `waiting` on another step (Forge itself will run it); the rolling cap (a run that
meets it says so; it is not derived here *(designed, not built)*). The per-change caps are the item `cap:<change>` (*built 2026-12-08*).

A `pr:` item stays for good. It is sent once (section 4) and then only listed. A merged pull request is the person's own act on GitHub, and
Forge has no network to see it.

### 2.1 Why a new verb and not `status format=json`

`status format=json` has a documented, pinned shape (`docs/company.md` section 5) that answers "what state is each step in". `waiting` answers
"what is a person needed for", with ids built for comparison across runs. Folding one into the other would change a shape scripts already
read, for a question it was not built to answer. **`forge company waiting <company-dir> [format=json]`**: a pure read with the rows `status`
holds (`fs_read`, `file_read`, `io_write`), no lock.

## 3. The notifier: `forge company notify <company-dir> <operator-file>`

For each item of `waiting` not yet sent, it posts one event to cancho-hooks through the operator's `fetch`, and records it as sent.

* **The sent list is the operator's file, not the company journal.** Delivery is not a fact about the company; a company directory copied
  elsewhere must not believe it notified someone. The file (`notify.state` in the operator file, an absolute path outside the company
  directory) is **append-only**: lines `sent <id>` and `cleared <id>`, each appended and synced as the journal is. An id is *sent* when its last
  line is `sent`. Nothing is rewritten, so a crash leaves a file that still reads.
* **Once, and again when it comes back.** An item already sent is not posted again. An id the file holds as sent that is no longer waiting gets
  a `cleared` line, so if it is waited on again (a step held, retried, held again) it is posted again.
* **At least once, not exactly once.** The post and the `sent` line are two acts. A crash between them posts the item again on the next run.
  cancho-hooks takes an `Idempotency-Key` header, which would close this, but cancho-fetch sends no header the caller names *(a fetch flag,
  designed elsewhere, not built)*.
* **A failure leaves the item unsent**, for the next run: a refusal of `fetch`, an answer that is not 2xx, a worker that dies. The others are
  still tried. The verb prints one line per item (`sent <id>` or `unsent <id>: <tag>`) and ends with exit 1 and the first tag when any is unsent.
* It takes the company's lock, so it never runs beside a `run` and two notifiers never interleave their lines.

### 3.1 The operator file

```json
"notify": {"fetch": "/abs/path/fetch", "host": "127.0.0.1:8080", "path": "/events", "state": "/abs/path/notify.log"}
```

A closed object, every key required. `fetch` and `state` are absolute, `state` outside the company directory; `host` is a host or `host:port` of
1 to 255 letters, digits and `.-:[]`; `path` begins with `/` and is at most 255 bytes of visible ASCII. Nothing in it is secret: the
credential, if cancho-hooks has an `ingest-token`, is baked into the `fetch` build (cancho-fetch section 8.6), which today allows a credential
only for an `https` host (section 6).

### 3.2 How the post is made

As `forge company pr` does (`docs/pr-publish.md` section 3): Forge starts a worker, `notify_send`, beneath the operator's workers directory, with
a request on standard input; the worker runs the operator's `fetch` through `/bin/sh` with the values as positional arguments, never in the
script; it answers one JSON line. Forge's own authority is unchanged; the worker's is `exec("/bin/sh")`, a clock and pipes
(`docs/authority-notify-send.txt`).

## 4. The event

`POST <path>` with a closed JSON object (cancho-hooks needs a string `type`):

```json
{"type": "forge.waiting", "company": "<manifest id>", "id": "admit:chg-0002", "kind": "admit", "gate": "admit:chg-0002",
 "detail": "", "change": "chg-0002", "title": "<the change's title>", "text": "A change request waits to be admitted or rejected."}
```

* `text` is one fixed sentence per kind, written by Forge.
* `title` is the change's title as the journal holds it: **untrusted text**. For a change from an issue it was written by whoever can open an
  issue. It goes out because a person cannot judge "admit chg-0002" without it; a receiver must show it as text and never act on it. Nothing else
  from an issue, a request file or a model's output is in the event.
* `detail` is a held step's tag, a pull request's URL, or the budget's window; empty otherwise.
* No path of this machine is in the event (the company is named by its manifest id).

## 5. Refusals

| tag | when | exit |
|---|---|---|
| `notify-not-configured` | the operator file has no `notify` object | 1 |
| `operator-invalid` | `notify` is not of the shape (a `reason:` line says which key) | 1 |
| `notify-state-invalid` | the sent list cannot be read, or a line is not `sent <id>` / `cleared <id>` | 1 |
| `notify-worker-failed` | the worker did not answer with a reply of the shape (per item) | 1 |
| `notify-fetch-failed` | `fetch` refused (its rule on a `rule:` line) (per item) | 1 |
| `notify-http-status` | cancho-hooks answered other than 2xx (per item) | 1 |
| `notify-answer-malformed` | `fetch`'s answer is not an envelope (per item) | 1 |

And the ones every company verb has: `path-invalid`, `workspace-locked`, the manifest's and the replay's own, `price-table-missing`.

## 6. cancho-hooks, read for this (alpibrusl/cancho-hooks at its main of 2026-11-28)

* `POST /events` takes a JSON object with a string `type` and answers `202 {"id":N}` only after the flush that covers it (`docs/api.md`).
* With no `ingest-token` the route is **open**; with one it needs `Authorization: Bearer`. The service listens on every interface
  (`tcp_listen(nn, port, 1024, 0)` in `src/hooks.cho`, read), so an open ingest on a laptop is open to its network. cancho-fetch sends a
  credential only to an `https` host, and cancho-hooks serves only plain HTTP. **So today the choice is an open ingest reached on loopback, or
  cancho-gateway in front of cancho-hooks terminating TLS so a token can be used.** Neither is decided here.
* Deliveries to subscribers are signed (Standard Webhooks) and retried for about three days, then dead-lettered and replayable.

## 7. The last hop: options, not decided

cancho-hooks delivers to an HTTP endpoint. What turns that into a message a person sees:

1. **A Matrix bot** on the self-hosted homeserver (cancho-matrix): a small receiver that verifies the signature and posts to a room. Self-hosted,
   phone apps exist. Needs the receiver written (cancho-web would fit) and a homeserver running.
2. **A self-hosted ntfy-like push server** (OSS): the receiver turns the event into a push; the phone runs its app. One more service to run.
3. **Mail through a self-hosted relay**: the receiver sends mail. Everyone has a client; deliverability from a home server is the cost.
4. **A page** (cancho-web) listing the items, which the receiver keeps; no push, but it is also where a `decide` could be made from a phone,
   once `decide` authenticates someone (it does not: `company.md` section 5).

## 8. Measured

*(measured, 2026-11-28, macOS arm64, compiler 0.1.1 for Forge and cancho-hooks, 5a5dd1f for cancho-fetch)* On loopback: a real cancho-hooks
(main of 2026-11-28, `--allow-private-hosts 1`, no `ingest-token`), a real cancho-fetch built `--host http://127.0.0.1:18090 --allow-private`
(main `1183a5f`), the worker built from this branch, and a local HTTP receiver (a test double for the last hop):

* A company with a proposed change and the open gate `go`: `notify` posted both (`sent admit:chg-0001`, `sent gate:go`, exit 0); cancho-hooks
  stored them as events 1 and 2 with the bodies of section 4, and delivered each, **signed** (`webhook-id` `evt_1`, `evt_2`, a
  `webhook-signature`), to the receiver.
* A second `notify` sent nothing (`0 sent`).
* cancho-hooks stopped, the gate approved and a second change filed: `unsent admit:chg-0002: notify-fetch-failed rule=fetch.connect-failed`,
  `cleared gate:go`, exit 1; the sent list held `sent admit:chg-0001`, `sent gate:go`, `cleared gate:go` and nothing for `chg-0002`.

The script that did this is not in the repository: it needs builds of two other repositories. The behaviour it shows is the one
`tests/conformance/company_notify.sh` checks against the stand-in.
