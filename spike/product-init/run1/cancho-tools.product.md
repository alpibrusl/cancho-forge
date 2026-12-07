# cancho-tools: what Forge is told of this product

Status: draft. Started by `forge product init` (cancho-forge `docs/product-folder.md` section 6). Nothing here is
confirmed by the board, and Forge acts on no product whose status is draft.

<!-- The drafted half goes here: what it is for, whom it serves, what it will not do, and the intents in order. -->

## Facts

Derived by the program from the repository's own files; each says where it came from.

- Compiler pin: `0.1.1` (from `cancho.toml`).
- What CI runs, from `.github/workflows/ci.yml`:
    - `` echo "rev=$(sed -n 's/^cancho *= *"\([0-9a-f.]*\)".*/\1/p' tools/cancho.toml)" >> "$GITHUB_OUTPUT" ``
    - `` curl -fsSL https://raw.githubusercontent.com/alpibrusl/cancho/main/scripts/install.sh | sh -s "${{ steps.pin.outputs.rev }}" ``
    - `` echo "$HOME/.local/bin" >> "$GITHUB_PATH" ``
    - `` sudo apt-get update -q ``
    - `` sudo apt-get install -y -q jq strace ripgrep valgrind ``
    - `` pip install jsonschema zstandard ``
    - `` cancho fmt --check contract tools tests generated server dev ``
    - `` cancho build ``
    - `` cancho test ``
    - `` mkdir -p build/dev ``
    - `` for p in manifest package mcp variant run_build schemas demo_race site; do cancho build "dev/$p.cho" dev/lib/*.cho contract/*.cho --std -o "build/dev/$p"; done ``
    - `` build/dev/schemas --check ``
    - `` build/dev/manifest --cancho "$(command -v cancho)" --check ``
    - `` build/dev/demo_race --build "$PWD/build" --check ``
    - `` build/dev/package --cancho "$(command -v cancho)" --check ``
    - `` build/dev/mcp --check ``
    - `` build/dev/site --build "$PWD/build" --out "$RUNNER_TEMP/site" ``
    - `` python3 -W ignore -m unittest discover -s tests/conformance -v ``
    - `` echo "rev=$(sed -n 's/^cancho *= *"\([0-9a-f.]*\)".*/\1/p' tools/cancho.toml)" >> "$GITHUB_OUTPUT" ``
    - `` curl -fsSL https://raw.githubusercontent.com/alpibrusl/cancho/main/scripts/install.sh | sh -s "${{ steps.pin.outputs.rev }}" ``
    - `` echo "$HOME/.local/bin" >> "$GITHUB_PATH" ``
    - `` sudo apt-get update -q ``
    - `` sudo apt-get install -y -q valgrind ``
    - `` pip install jsonschema zstandard ``
    - `` python3 scripts/cli_mutants.py --check ``
    - `` python3 scripts/toolbench.py --self-test ``
- What CI runs, from `.github/workflows/pages.yml`:
    - `` echo "rev=$(sed -n 's/^cancho *= *"\([0-9a-f.]*\)".*/\1/p' tools/cancho.toml)" >> "$GITHUB_OUTPUT" ``
    - `` curl -fsSL https://raw.githubusercontent.com/alpibrusl/cancho/main/scripts/install.sh | sh -s "${{ steps.pin.outputs.rev }}" ``
    - `` echo "$HOME/.local/bin" >> "$GITHUB_PATH" ``
    - `` cancho build ``
    - `` mkdir -p build/dev ``
    - `` cancho build dev/site.cho dev/lib/*.cho contract/*.cho --std -o build/dev/site ``
    - `` build/dev/site --build "$PWD/build" --out site ``
- Siblings ([`siblings.tsv`](siblings.tsv)), each line and the file that gave it (a sibling's file is named within
  that sibling's repository):
    - cancho needs from cancho.toml
    - cancho-agent feeds from cancho-agent: tests/stage_check.sh
    - cancho-dns feeds from cancho-dns: scripts/manifest.py
    - cancho-fetch feeds from cancho-fetch: cancho.toml
    - cancho-flow feeds from cancho-flow: cancho.toml
    - cancho-ml feeds from cancho-ml: cancho.toml
    - cancho-mqtt feeds from cancho-mqtt: cancho.toml
    - cancho-os feeds from cancho-os: build.sh
    - cancho-rl feeds from cancho-rl: scripts/tools.sh
    - cancho-stats feeds from cancho-stats: cancho.toml
    - cancho-table feeds from cancho-table: cancho.toml
    - cancho-ui feeds from cancho-ui: scripts/check-islands.js
    - cancho-forge beside from rule 4 (Forge works beside every product)
