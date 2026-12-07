# cancho-agent: what Forge is told of this product

Status: draft. Started by `forge product init` (cancho-forge `docs/product-folder.md` section 6). Nothing here is
confirmed by the board, and Forge acts on no product whose status is draft.

## What it is for

- A provider-neutral agent library for cancho: the conversation and tool model, adapters for the model APIs, and the decisions of the agent loop, all pure and tested without a model (from `README.md`)
- One piece of work done by a model with tools, from a prompt file to the end, run as a program (from #2, `README.md`)
- The Anthropic adapter reads a model's refusal as a refusal, not as an answer (from #1)

## Whom it serves first

- Board to confirm: cancho-ota, the group-trip service it was built for first (from `README.md`)
- Board to confirm: cancho-code, which keeps its own copy of the transport this library was taken from and may reuse the library (from `README.md`)
- Operators who run a stage from a prompt file with the MCP servers they name (from #2, `README.md`)

## What it will not do

- Board to confirm: It never holds a model's API key or bearer token; the caller passes the header in (from `README.md`)
- Board to confirm: The loop's decisions stay pure, and the transport carries a request only for the caller, so the tests use a scripted model and no network (from `README.md`)
- Board to confirm: Live model calls are opt-in and stay out of the normal tests (from `README.md`)

## Intents, in order (draft)

1. The OpenAI-compatible adapter reads a refusal as a refusal, as the Anthropic adapter now does (from #1, `README.md`)
2. Board to confirm: The stage program's run is checked in the normal test script, not only in the opt-in check against the scripted model (from #2, `README.md`)
3. Board to confirm: The MCP-over-HTTP client is checked against a real server, beyond the fake-server checks it has now (from `README.md`)
4. Board to confirm: The AG-UI checker and frames get an endpoint to be served from, as the README says none exists yet (from `README.md`)
5. Board to confirm: The items in `docs/design.md` that the README lists as not built are worked through, starting with those the stage program relies on (from `README.md`)

## Facts

Derived by the program from the repository's own files; each says where it came from.

- README.md: last changed at `324cdf9` (2026-12-05); 1 commits after it touch code, outside `docs/` and `*.md`, merges not counted
  (from the operator's `git log`, cancho-forge `spike/product-init/run.sh`).
- The effects of the programs (`cancho authority`) could not be gathered; no line names them.
- Compiler pin: none (no `cancho = "..."` in `cancho.toml`, no `.cancho-rev`).
- What CI runs: no workflow in `.github/workflows`.
- Siblings ([`siblings.tsv`](siblings.tsv)), each line and the file that gave it (a sibling's file is named within
  that sibling's repository):
    - cancho-code feeds from cancho-code: scripts/build-agent.sh
    - cancho-os feeds from cancho-os: build.sh
    - cancho-forge beside from rule 4 (Forge works beside every product)
