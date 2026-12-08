# A ceiling on one start: the per-change cap that holds while a build runs

*Designed 2026-12-08, at the board's word ("build the per-start cap"). Not built. Found on the first day of slice B's week
(`docs/tick.md`, always-on branch).*

## 1. What was found

`company.md` section 23 checks the rolling and per-change caps **before a model step starts**, and says so: "a running step can pass a cap
by one step". On cancho-tools, chg-0004 (cancho-tools#84) was started with $0.00 of its $0.50 spent, and its one start, a `cancho-build`
of four attempts that ended `stuck`, spent **$0.83** (1,233,904 tokens in, 83,560 out). `docs/tick.md` B3 had promised more: "a change
whose worst cost would pass either ceiling is not started". Nothing bounds the worst cost of a start, so that sentence was false (corrected
in place). For D3's 0.50 USD a change to mean anything, the cap must hold **inside** a start.

## 2. Where the spend is made

Forge's change worker (`workers/repo_change.cho`) runs `cancho-build` (cancho-code) in a process group under one `process.capture` with a
deadline; nothing runs between the start and the exit. `cancho-build` runs attempts; each attempt calls the agent command
(`scripts/cancho-agent.sh`, `build/cancho-agent`) for one or more samples, and the agent appends one `usage.jsonl` line per sample, after
the sample. Forge prices those lines after the build (`company.spend.recorded`).

## 3. Options

1. **Forge watches and kills.** The worker replaces `capture` by its own wait loop (`std.process` exposes only `capture` and
   `capture_both`, so the loop is new code over the poller), reads `usage.jsonl` every few seconds, prices it, and kills the group when the
   spend reaches what the caps leave. A ceiling to within one sample; the killed attempt's work is lost; the worker must hold the price
   row. All in this repository.
2. **The spender stops itself.** `cancho-build` takes `--spend-cap-micro N` and the price row from Forge, sums `usage.jsonl` before every
   agent call, and does not make a call whose worst cost (the request's input tokens, known before the call, plus `--max-tokens` of
   output, at the over-limit price when the input is over the prompt limit) would pass the cap: it ends `[CHANGE_VERDICT] stuck` with
   `spend-cap` in its log. Forge passes the smallest of what the lifetime, rolling and per-change caps leave. A true ceiling: a call
   that could pass it is never made. Two repositories (cancho-code first, then the pin and the worker grant here).
3. **Fewer attempts.** Forge passes `--attempts k` from the remaining cap and a measured cost per attempt. Not a ceiling (an attempt's
   cost varies: 0.09 to 0.41 USD per accepted change on day 1).

**Proposed: option 2**, because only it keeps B3's sentence true ("not started" means the call is not made), and the stop is the tool's
own verdict, not a kill. Option 1 stays the fallback for a build tool that does not take the flag.

## 4. What it changes

- cancho-code: `cancho-build --spend-cap-micro N --prices <file>` (the price row, the shape of Forge's `prices.json` entry); a call it
  will not make is logged and counted; the verdict is `stuck`, exit 1. Tests: a stand-in agent whose usage reaches the cap stops the
  build before the next call; a cap of 0 makes no call.
- cancho-forge: the change worker's request gains `spend_cap_micro` and the price row; `repo_task.build_script` passes them; the runner
  computes the cap as `min(lifetime left, rolling left, per-change left)`. A refusal tag for the build's stop: `change-spend-cap`
  (the worker maps the tool's `spend-cap` line to it), a `step-failed` like `change-stuck`, documented in section 23.
- The cancho-company `bin/` is rebuilt from both.

## 5. Pass rule (fixed before it is built)

1. A stand-in agent that spends a fixed amount per call, under a cap of 2.5 calls' worth: exactly 2 calls are made, the step ends
   `change-spend-cap`, and the recorded spend is at most the cap.
2. A cap of 0: no call is made.
3. Without the flag, `cancho-build` behaves byte for byte as today (its existing tests).
4. On cancho-tools, after it lands: no change's recorded spend passes 0.50 USD for the rest of the week.
