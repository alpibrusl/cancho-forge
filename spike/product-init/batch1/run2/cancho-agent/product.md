# cancho-agent: what Forge is told of this product

Status: draft. Started by `forge product init` (cancho-forge `docs/product-folder.md` section 6). Nothing here is
confirmed by the board, and Forge acts on no product whose status is draft.

## What it is for

- A provider-neutral agent library for cancho: a conversation and tool model, adapters for the model APIs, and the decisions of the agent loop, all pure and tested without a model (from `README.md`)
- One piece of work done by a model with tools, from a prompt file to the end, run as a program with bounds on steps and money (from `README.md`)
- Meant to be reused, not only built for one project: cancho-code has its own copy of the transport it was taken from (from `README.md`)

## Whom it serves first

- cancho-ota, the group-trip service it was built for first (from `README.md`)
- Other agent programs that reuse it, starting with cancho-code (from `README.md`)

## What it will not do

- No AG-UI endpoint yet: `src/agui.cho` holds the event frames and an ordering checker, and no endpoint (from `README.md`)
- The Streamable HTTP client is checked only against fake servers, not a real one (from `README.md`)
- Live model calls are not part of the normal tests; `scripts/live.sh` is opt-in (from `README.md`)

## Intents, in order (draft)

1. Build the AG-UI endpoint that `src/agui.cho` does not yet have (from `README.md`)
2. Check `src/mcp_http.cho` against a real Streamable HTTP server, beyond the fake-server checks (from `README.md`)
3. Build the parts that `docs/design.md` names as not built, one at a time (from `README.md`)
4. Let cancho-code use this library's `src/transport.cho` in place of its own copy (from `README.md`)

## Facts

Derived by the program from the repository's own files; each says where it came from.

- Compiler pin: none (no `cancho = "..."` in `cancho.toml`, no `.cancho-rev`).
- What CI runs: no workflow in `.github/workflows`.
- Siblings ([`siblings.tsv`](siblings.tsv)), each line and the file that gave it (a sibling's file is named within
  that sibling's repository):
    - cancho-code feeds from cancho-code: scripts/build-agent.sh
    - cancho-os feeds from cancho-os: build.sh
    - cancho-forge beside from rule 4 (Forge works beside every product)
