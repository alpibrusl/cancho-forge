# The model review as a step: `repo.review`

**Status (2026-11-29: the brief corrected, section 4; R-4 measured, section 9c): slices RV1, RV2 and RV3 built (the verdict parser, the operator `review` form check, the task type and `review_step.preflight`; the worker, offline-measured, section 5; the Forge runner `Runner::Review`, section 9). RV4 is measured (section 5.2 once, section 5.3 on the pilot's own changes: large diffs are not reviewable with `claude-haiku-5-5`, a cut call's usage went unrecorded and is fixed, the prompt now forbids the double quote). Open: the review inside a real pilot build.** Written before the code (`CONTRIBUTING.md`). Every claim marked *(designed)* is a proposal; one marked *(read)* was read from the source or document
named; each *measure* is a case that must exist before this document says it is true. It is step 4 of the order in [`reviewer.md`](reviewer.md) section 6, and it builds only what
that document's section 3 and section 9 allow: **a review that is recorded and shown and counts for nothing.**

**What was read** (2026-11-04, `main` at `2b748c4`): `reviewer.md` (all), `company.md` sections 9, 25 to 27, `worker-contract.md` section 13 (headings), `docs/authority.txt` (Forge `never touches the
network`), `src/company_manifest.cho` (`type_code`: `repo.authority` 5, `repo.publish` 6), `spike/r1/ask.cho` and `review.sh` (the measured call), `wc -l src/company_runner.cho` (1987 of
2000). **Not read:** where the change worker leaves the brief it was given (this document needs one file and says which), the body of `company_budget.cho`, and the Cancho Code provider
transport's TLS roots handling beyond what `ask.cho` does.

## 1. What it is, and what it is not

A reviewer-role step of a new task type **`repo.review`** (code 7) that, once a `repo.change` step is accepted, asks a model one question about it and **records the answer**. The
model sees **the brief and the diff and nothing else**: not the builder's reply, its attempts, its journal, its spend, the audit or the other steps. That is what makes it
independent, and it is enforced by what Forge puts in front of the worker, not by what the model is told.

It is **evidence, never a decision** (`reviewer.md` section 3). In this slice:

* the step is **accepted whatever the verdict**, once the verdict was obtained and was well formed;
* a `concerns` verdict is journaled and **printed with its items**, so a person sees it at the demo and in `status`, and it holds nothing;
* no policy reads it, and nothing is ever accepted or refused because of it.

This is not a limitation to remove quietly: R-1 (`reviewer.md` section 9) has two runs and a 95% upper bound near 15% on a false approval; the rule is a bound of 10%. The step that makes
the verdict *count* is a later change that cites a larger measurement from another author's seeds, and it is a different mode (section 9), not an edit of this one.

## 2. The step *(designed)*

```json
{"id": "review", "role": "reviewer", "task_type": "repo.review", "needs": ["fix"]}
```

* Role `reviewer` only (any other role: `task-type-unsupported`). It names no `repo` and takes no `check` (`repo-task-invalid`).
* It `needs` **exactly one** `repo.change` step, else `review-step-invalid` (exit 1, nothing written, not admitted). It may be listed after `qa`, `ceiling` or `pub` by naming them in `needs` as well;
  Forge adds no hidden ordering (as for `repo.publish`, `auto-publish.md` section 2). The review does **not** need the publish: the patch is what is reviewed, not the commit.
* *Ready* when the step it reviews is accepted. The runner is `Runner::Review`; its artifact is `review.json`.
* It is a **model step** for the budget (`company.md` section 9): the scheduler will not start it when the budget is exhausted, and its spend is recorded (section 6).

## 3. The grant: the operator's `review` *(designed)*

The manifest says what happens; the operator file says what is allowed (as `auto_publish`, `authority`, `checker`). A company file cannot grant itself a model call.

```json
"review": {"worker": "repo_review", "provider": "anthropic", "model": "claude-sonnet-5-5", "key_file": "/abs/path/key",
           "host": "api.anthropic.com", "max_tokens": 2048, "max_diff_bytes": 65536, "mode": "advisory"}
```

* Form-checked with the file (`operator-invalid` with a `reason:`): `worker` a file name of the workers directory; `provider` and `model` plain tokens that **the budget's price table prices**;
  `key_file` an absolute path; `host` a host name (letters, digits, `.`, `-`); `max_tokens` 1 to 8192; `max_diff_bytes` 1 to 262144; `mode` exactly `advisory` (the only value; the field exists so that the
  mode that counts is a visible, separate decision). No other key.
* No `review` in the operator file: a `repo.review` step is refused `review-not-granted` (exit 1, not admitted).
* **The key is a path, never a value.** Forge never opens `key_file`; it passes the path to the worker, which reads it inside its own authority and never prints, logs or journals it
  (the rule already applied to `ask.cho`: *measure* the worker's output and the journal for the key text in the conformance case).
* The address is resolved by the worker (it performs the lookup); nothing else about the network is configurable. (An operator-given `ip` was considered and left out of RV1: the form allows exactly the eight keys above. It is added with a measured need, not before.)
* The default model is a decision for the operator, not for this document. The measured one (R-1) is `claude-sonnet-5-5`: 4 of 63 false approvals (1 of 60 once the one seed whose request asked for the fault is set aside)
  and 5 of 63 false concerns. Haiku had 0 of 42 false approvals and 11 of 42 false concerns.

## 4. What the worker is given *(designed)*

Forge writes, in the step's execution directory and nowhere else the worker can read:

* `brief.txt`: the brief of the **reviewed change step**, exactly the file Forge wrote for the builder before it ran (the change request's title and body and the step's `input`): nothing the builder produced.
  *Corrected 2026-11-29: as built until then, `brief.txt` was the **review step's own** `input` (in the pilot's flows the 100-byte "Read the change request and the diff, and say whether the diff does what was asked and nothing else."), not the reviewed step's, so every review before this date, the measured ones of section 9a and the pilot's included, saw **no change request**: only the instruction and the diff. The conformance case checked the brief was the review's own input, so it held the defect in place. Found by reading `steps/<review>/ev/brief.txt` of the pilot while preparing the measurement of section 9b; fixed in `company_review_step.review_run` (the reviewed step's input, decoded: the same bytes as its `change.txt`), and `tests/conformance/company_review.sh` now fails on the old code (11 of 23 checks) and passes on the fix.*
* `change.patch`: the reviewed step's `change.patch`, as Forge read and bounded it (`patch_check`). A patch over `max_diff_bytes` is not sent: `review-diff-too-large`, a step **held** (exit 14,
  `check-unavailable`, reason `review-diff-too-large`); the operator raises the bound or `decide retry:<id>`.
  *Corrected 2026-12-08: the files the reviewed repository's regeneration command wrote (its row's `derive.writes`) are left out of this copy
  before the bound is judged (section 11).*

Both are copies Forge made, regular files, no link followed. The prompt is a **constant of the worker** (the one measured in `spike/r1/review.sh`: the instruction, the brief, the diff), its
SHA-256 is written into `review.json`, so a change of the words is a visible change of the instrument. Changing it re-opens R-1.

## 5. The worker `workers/repo_review.cho` *(designed)*

A `sync` worker of the stdio binding (`worker-contract.md` sections 1 to 4), one process per call, as `authority_review` is. Request: the verb `execute`, the grants (execution directory; the operator's `review` fields).
It reads `brief.txt` and `change.patch`, builds the request body (`anthropic.request_body`), makes **one** call through Cancho Code's provider transport (`provider.exchange`, the code `spike/r1/ask.cho` already
runs) with no retry, no tools, no thinking, and writes into the execution directory:

* `reply.txt`: the model's text, verbatim;
* `usage.jsonl`: one line `{"in":N,"out":N,"cache_write":N,"cache_read":N}` (the format `company.md` section 9 already reads);
* `report.json`: model, prompt SHA-256, byte counts, the HTTP status, nothing secret.

**It answers no verdict.** Forge parses `reply.txt` itself (section 6); the worker's claim is not read, as `ceiling.txt`/`head.txt` are recomputed for `repo.authority`.

**Authority.** The worker's authority is its own ceiling, checked in as `docs/authority-repo-review.txt` and compared by the gate, as every worker's is: `fs_read` and `file_write` of the execution directory, `fs_read` of one file
(the key), and a network connection (`net_connect`) for the provider's host. It starts **no external program**. Forge's own `docs/authority.txt` keeps `never touches the network`: **the gate fails if this slice widens it.** That is
the reason the call is a worker and not a function of Forge.

### 5.1 As built in RV2

*(read from the code, 2026-11-04.)* `workers/repo_review.cho` is edition 9 and links the provider transport **vendored verbatim** from cancho-code `6fcac18` into `vendor/cancho-code/` (`provider`, `anthropic`, `reply`, `fetch_io`; the TLS client and HTTP client are the compiler's `packages/`, found by `scripts/packages.sh`: `CANCHO_PACKAGES`, else `packages` next to the compiler, as cancho-code's `build-agent.sh` does). Editions mix in one build; `cancho check` accepts the whole. The gate builds the worker and compares its authority report with `docs/authority-repo-review.txt`: `clock`, `conn_read`, `conn_write`, `file_write`, `fs_read("")`, `fs_write("")`, `heap`, `io_read`, `io_write`, `net_out("")` **unbounded** (a host a name resolves to cannot be bounded by a report, so the host is a grant and the report says so), `poll`, `udp_recv`, `udp_send`; it does not touch the command line, signals, other programs or foreign code. **Forge's own `docs/authority.txt` is unchanged**: the worker is a separate program.

Differences from the text above, corrected here: the grants are `execution_dir` and `review` (`key_file`, `host`, `model`, `max_tokens`, `max_diff_bytes`) in the request's `grants`, and the task's `input` is empty; the task check is the pure `forge.review_prompt.check` with the codes `task-type-invalid`, `path-invalid`, `scope-invalid` and `limits-invalid`; a missing, empty or over-bound `brief.txt` or `change.patch` is `input-unreadable`; every way the model was not reached or its answer cannot be kept (key unreadable, no CA bundle, resolver unreadable, host unresolved, TLS or transport failure, a status other than 200, a reply cut at `max_tokens`, no text) is `review-unavailable` with the reason in the message. The address is resolved by a UDP query (`spike/lib/dns.cho`) to the first IPv4 `nameserver` of `/etc/resolv.conf` (`forge.review_net`), and the connection goes to that address; the CA bundle is the first of `/etc/ssl/cert.pem`, `/etc/ssl/certs/ca-certificates.crt`, `/etc/pki/tls/certs/ca-bundle.crt`.

**What RV2 measures and what it does not.** `scripts/check_repo_review.sh` runs the real worker offline: capabilities, each refusal of the task, each missing input, a key file it cannot read, a host that does not resolve, no file written beside the inputs, the key text in no answer and no directory, garbage on standard input is exit 4. The prompt, the usage line, the report and the status mapping are pure and unit-tested (`tests/review_prompt_test.cho`, `tests/review_net_test.cho`). **Not measured in RV2: the TLS call itself and the provider's answer** (the positive path of the resolver, the certificate check, a 200, a 429, a cut reply, the key reaching only the provider's host). That needs the provider; it is measured once, on a real change, by RV4, and the earlier text of this table row that promised a stand-in TLS server is withdrawn: a stand-in would need a test-only port and trust knob in a worker that holds a key. The contract cases with a stand-in *worker* (an approve, a `concerns`, a held review) are RV3's, on Forge's side.

### 5.2 The first real call *(measured, 2026-11-05)*

`workers/repo_review.cho` (RV2, built from this repository's `main`) was run once against the provider with `claude-haiku-5-5`, `max_tokens` 4096, on a real change: the diff of the `path+` check added to the audit's spec language (3,741 bytes of patch, 150 of brief). The key file was passed by path; it was not read by anything but the worker.

* **It works end to end**: resolve, TLS with the chain checked, the call, a 200, `reply.txt`, `usage.jsonl`, `report.json`, state `succeeded`. The positive path RV2 could not measure offline is now measured once.
* **Usage: 2,012 tokens in, 1,819 out**, no cache. At the Haiku price I assume ($1 and $5 per million tokens in and out; **not read from a price list in this run**) that is about one cent and a half. A first attempt with `max_tokens` 1024 was cut (`the reply was cut at max_tokens`, the worker's `review-unavailable`, correctly refused) and cost a little under that again. **1,819 tokens out for a 733-byte reply (about 200 tokens of text) leaves roughly 1,600 tokens that are not in the reply**: the model spends output tokens that are not in the reply (thinking-like overhead) although the worker asks for none; a ceiling of 1024 is too low for this model and 4096 is the working number. The budget line for a review must count the larger number.
* **The answer parses by reading**: one JSON object, `"verdict":"concerns"`, three items with `file`, `line`, `claim`, every string plain printable ASCII within the bounds. (Run through `forge.review_verdict` in RV3, not here.)
* **What the review was worth, read by a person**: of three concerns, one is a real if minor observation (a field path containing `+` would now be cut at the `+`; true, and no field name in the audit has one), one asks to confirm that two std functions exist (they do, the file builds and its tests pass: noise), and one asks for a test of the first (reasonable). Advisory, as designed; it found nothing that was wrong and nothing that was missed by the tests. One sample says nothing about its hit rate: R-3 stays open until the review runs on the pilot's own changes.
* **Found**: a key file under a hidden directory (`~/.config/...`) is refused `path-invalid` by the path rule (`gate_task.path_ok` refuses a component that starts with a dot). That is the right rule for the grant, and the operator's key file must live under a path without one.

### 5.3 RV4 on the pilot's own changes *(measured, 2026-11-05)*

The review worker, built from `main` plus the two changes below, was run against the provider with `claude-haiku-5-5` on real diffs of this repository's pilot work (commits of the audit: the mutator, the expectation checks, the resolver, the results log), the key by path through a link under a path without a dot, `max_diff_bytes` 65,536. The full tables are `spike/RESULTS.md` R-3. What it showed:

* **Large diffs are not reviewable with this model at this ceiling.** The five whole commits (36 to 56 KB of patch) were cut at `max_tokens` 4,096, and again at 8,192, the worker's maximum (`review_prompt.check` refuses more); a 17,960-byte diff was cut at 8,192; every diff of 4 to 11 KB was answered (1,280 to 4,300 tokens out, three to seven items). Between about 11 and 18 KB the reply stops fitting. **A cut review is money for nothing**, so the operator's `max_diff_bytes` for this model should be near 12,288, which holds a larger change as `review-diff-too-large` *before* the call. That is a value for the operator's file, not a code change; the design's example of 65,536 is withdrawn for `claude-haiku-5-5`.
* **A cut call left no usage record, and was found by this run, not by a test.** The worker wrote `usage.jsonl` only when it kept a reply, so a call the provider answered with 200 and charged for, then cut, spent tokens Forge never recorded; the runner's "the spend is recorded whatever the ending" (`company_review_step.cho`) could not hold for it. Fixed: the worker writes the usage line before it fails a 200 that was cut or empty (a status other than 200 carries no usage). Verified by one real call with `max_tokens` 50: `failed`, `review-unavailable`, and `usage.jsonl` holding `{"in":1940,"out":50,...}`. The stand-in already modelled this (`cut` writes usage first), so Forge's side was never wrong.
* **One reply in four was unparsed for a reason the prompt could have prevented.** A claim quoted code with a double quote (`\";b=2\"`), which the parser refuses by design (section 6, point 2) and the step was held. The prompt did not say so; it now does ("never use a double quote or a backslash inside a claim"). Same four diffs again: four of four parsed. That is four samples, a direction and not a rate; decoding the escape stays undesigned.
* **What the reviews were worth, read by a person** against the files (second run, 21 items on four diffs): **12 were true** observations I checked, **6** were the model rightly saying that the request mentions files the diff does not contain (my slicing of a commit by path, not a fault of the model), **3** were noise or not worth checking. Of the true ones, **four are defects the gate had not found**, in work the board had already approved: `mutate.cho`'s header says a refused mutant exits 3 while the program passes the codes 1 and 2 through, so 2 collides with its own usage error; `tests/mutate_test.cho` compares only the *length* of the output with the expected bytes; `self_check_mutants.sh` counts a mutant as caught whenever the audit's last line is not `TOTAL k/k`, so an audit that crashed counts as a catch; and it reads its scratch directory after a `cd`, so a relative one lands in the wrong place. None is a wrong result today. They are listed in `pilot-results.md`; **all four are fixed afterwards** (the first two with `mutate.cho` exiting 3 for every refusal through `exit_for`, and `tests/mutate_test.cho` comparing the bytes; the last two in `self_check_mutants.sh`, section 5.4 of `pilot-audit.md`): the first call (5.2) found nothing, this one found four small true things; with two runs that is all it says.
* **Cost.** The eight answered calls of this run and the 50-token cut made after the fix are recorded by their usage lines: 30,734 tokens in and 25,837 out, 1.6 cents at `pilot/prices.json`. The eleven calls that were cut before the fix recorded nothing (the defect above), so their cost is *estimated* from the measured tokens per patch byte (about 0.5) and the ceiling: about 247,000 in and 69,632 out, 6 cents. In all about **8 cents**, of which 6 are an estimate, to learn that large diffs cannot be reviewed.

## 6. What Forge does with the answer *(designed)*

1. **Spend.** The step's `usage.jsonl` is read as any model step's is, priced from the budget's price table for `provider`/`model`, and appended as `company.spend.recorded` (`company.md` section 9). A missing or
   unpriced model is `price-table-missing` before the step is admitted.
2. **Parse, by Forge, in cancho.** A pure module `review_verdict` reads `reply.txt`: it accepts one JSON object, `{"verdict":"approve"|"concerns","items":[{"file":string,"line":int,"claim":string}]}`, and
   nothing else (text around the object, a code fence, a second object, a missing key, an extra key: **unparsed**). `approve` with items, or `concerns` with none, is **unparsed**. At most 20 items; `file` 1 to 200
   bytes, `line` 0 to 10^7, `claim` 1 to 400 bytes; all printable ASCII (32 to 126) and written **plain**, with no JSON escape, except that a `claim` may hold `\"` and `\\`, decoded, its bound counted decoded (*corrected 2026-12-08*, section 12: the plain-only rule held both reviews of slice B's first week; any other escape is still unparsed) (*built*, `tests/review_verdict_test.cho`). The text is **data**: it is never put in a command, a path, a journal key or another model's prompt.
3. **Record.** A well formed answer: Forge writes `steps/<id>/ev/review.json` (the validated object, the prompt hash, the model), hashes it, appends `company.step.reviewed` (`task` = the step, `verdict`,
   `items` count, `model`) and accepts the step (`company.step.accepted`). `concerns` prints, under the step, one line per item: `review: <file>:<line>: <claim>`.
4. **Failures are holds, not acceptances.** The model was not reached, the provider answered an error or a refusal, the reply was cut at `max_tokens`, or the reply is unparsed: the step is **held**,
   `check-unavailable`, exit 14, with the reason `review-unavailable` or `review-unparsed` in the record, never retried by `run` itself (one attempt per run, as a check); `decide retry:<id>` frees it. A
   company that needs the step is not done until a person has either a review or left the step out of the flow.

Tags *(designed)*: `review-step-invalid`, `review-not-granted`, `review-diff-too-large`, `review-unavailable`, `review-unparsed`. Each reached by a test named in the table of section 8.

## 7. Where the code goes *(designed)*

* `src/review_verdict.cho` (*built, RV1*; pure: parse and bound a reply; unit tests for every refusal above, a reply that is a fence, an extra key, a count of 21, a claim of 401 bytes, no trap on any byte string).
* `src/review_call.cho` (writes the two inputs, starts the worker, reads `reply.txt`, `usage.jsonl`, `report.json`, answers a status), by the shape of `authority_call`.
* `src/company_manifest.cho` (*built, RV1*): `TaskType::RepoReview`, `type_code` 7, role `reviewer` only (`task-type-unsupported` otherwise), `repo`, `change_kind`, `check` or `gate` on it are `repo-task-invalid`. 1913 of 2000 lines; the rules that need the graph or the operator file are in `review_step.cho`.
* `src/operator_review.cho` (*built, RV1*): the form check of `review`, with the `reason:` of `operator-invalid`; `company_step.operator_reason` joins it to the build ceilings' and the rows' reasons, so `company_runner.cho` got shorter, not longer. `src/review_step.cho` (*built, RV1*): the two tags and `preflight` (needs exactly one `repo.change` step; the operator file has a `review`).
* **`src/company_runner.cho` is at 1987 of 2000 lines (`crates/cancho/tests/files.rs` ceiling): the first commit of the runner slice moves the `repo.authority` and `repo.publish` step runners
  into a module of their own and adds nothing**, so the ceiling is not raised.
* `workers/repo_review.cho`, `docs/authority-repo-review.txt`, a section 14 of `worker-contract.md`, and a section 28 of `company.md` that says what was built.

## 8. Slices and what measures them

| Slice | Content | Measured by |
|---|---|---|
| **RV1** | `review_verdict` (pure), the `review` operator form check, `TaskType::RepoReview` and the manifest rules (`review-step-invalid`), no runner | unit: every refusal of section 6.2 and 2; `repo_row`/operator form cases; the types round-trip |
| **RV2** *(built)* | the worker, its authority report, the offline cases | `scripts/check_repo_review.sh` (section 5.1): the real worker, offline; the gate compares `docs/authority-repo-review.txt`. The provider call is RV4's |
| **RV3** | split `company_runner.cho` (no behaviour change), then `Runner::Review`, the call, the journal record, the printed items, the spend, `review-not-granted`, `review-diff-too-large` | `company_change.sh` `review:` cases with a stand-in `repo_review` worker: approve accepted; concerns accepted and printed; unparsed held 14; a diff over the bound held 14; not granted refused 1; `status` shows the verdict; the spend recorded once |
| **RV4** *(measured, sections 5.2 and 5.3)* | one real run against the provider on the pilot's own change, priced and kept in `spike/RESULTS.md` as R-3 | the real worker, the real model, the cost, the result read by a person; a number, not a claim |

## 9. What this does not do, and what comes after

* It does not make the review count. A **`hold` mode** (a `concerns` verdict holds the change for a person with the items) is the second item of the policy of `autonomy.md` section 4; it is a separate
  value of `mode`, designed after a seed set from **another author** drawn from the changes the builders really propose (`reviewer.md` section 9, last paragraph), and not before.
* It does not run a second reviewer, a self-consistency vote or a model of a different family; those are measurements first.
* It does not read the builder's transcript, ever. A future version that does is a different instrument and would re-open R-1.
* It does not call any other service. One host, one request, no retry, a body bounded by `max_diff_bytes`.
* It does not send the operator's other files, the repository's other files or the company journal. The only repository content that leaves the machine is the diff the operator already allowed the
  builder to produce (`publish_allow`/`publish_deny` bound it before the review sees it) and the brief it was given. **That is still the diff leaving the machine to a third party**; it is a grant the operator
  makes in `review`, and without it there is no call.

## 9a. A review in a flow *(corrected 2026-11-28)*

The first `repo.review` step that ran in a flow (the pilot company, a gateway bug, Haiku) showed two things no case had: (1) its `company.step.reviewed` record made the journal **`event-malformed` for every verb afterwards**. `company_derive.load` replays the journal against the manifest's own steps before it derives a change's steps, and the record named a step that was not there yet, which the replay counted as malformed, so nothing was derived again. The record of a step of a change the journal holds is now read on the replay with the derived steps (`tests/company_state_test.cho`, `test_a_review_of_a_step_of_a_change_waits_for_the_derived_steps`); one of a step of no change is still malformed. (2) `max_tokens` 2048 was too few for Haiku: the reply was cut and the step held as `review-unavailable` after the call was charged; 8192, the ceiling, gave a whole verdict in 1,654 output tokens. Also, the key file's path may have no hidden component (`gate_task.path_ok`), so a key under `~/.config` has to be named by a link.

## 9b. What the reviews before 2026-11-29 were worth *(read 2026-11-29)*

Section 4's correction means the pilot's two real reviews were made **from the diff alone**. Read again with that in mind:

* **chg-0002** (gateway issue 57, a feature whose patch adds two predicates nothing calls): all five concerns were right, but they were judged against the **builder's own comments in the diff** ("the comment says the generator and startup log must report `exposed_unauthenticated`, but the diff does not wire the predicate"), not against the issue. It caught the dead code because the builder wrote down what it had not done. A builder that writes no such comment would not have been caught by that review.
* **chg-0001** (gateway issue 71, merged as cancho-gateway PR 72): three concerns, all wrong, none about the request.

So the pilot's real reviews measured nothing about "does the diff do what was asked". R-4 below is the measurement with the request in the brief.

### 9c. R-4: the review on the builders' own patches, with the request *(measured, 2026-11-29; `spike/r4/`, `spike/RESULTS.md` R-4)*

**The set**, the "seed set from another author, drawn from the changes the builders actually propose" that reviewer.md section 9 asked for:

* **9 real patches** written by the pilot's builder (Haiku) for real issues: **8 correct** (each merged by a person after reading it: cancho-gateway PRs 69, 70, 72; cancho-tools PRs 71 to 74) and **1 faulty** (gateway issue 57, section 9b).
* **16 faulty variants** of the 8 correct ones, 2 each, written by a **different author** (Claude Sonnet 5.5; R-1's seeds were written by Claude Opus) as a careless builder would get it wrong: a case of two fixed, a boundary off by one, `||` for `&&`, the wrong rule tag with a test that uses it too, a window read before the sort, a flag computed but the file still written. **Each fault is measured, not argued**: the variant passes the company's own audit (4/4: applies, builds, tests pass, a test added), and a test of the original patch, which passes on the original, **fails on the variant's code**. One proof (gw-forward-f2) was re-run independently.
* The instrument is the product's worker `workers/repo_review` unchanged (its prompt, `max_tokens` 8192), given what Forge gives it since the correction of section 4: the change step's request as `brief.txt` and the patch. 25 seeds, 3 runs each, 75 calls.

**The verdict tells nothing.** 74 of 75 replies were `concerns`: 51 of 51 on faulty seeds, **23 of 24 on correct ones** (one run of one correct patch approved). As a yes/no answer it separates nothing, so section 1's rule (the verdict counts for nothing) is confirmed by measurement, not only by caution.

**The items do.** Every item was labelled by a separate model grader (Claude Opus 5.5) that checked each claim against the patched tree, with a rubric fixed before the replies were read: `FAULT` (names the proven fault: the place and what is wrong), `TRUE` (another true defect), `CONTEXT` (only "the diff does not show X"), `STYLE`, `FALSE` (a defect claim the code disproves). `spike/r4/grades.tsv` has each label with its evidence.

| | replies | items | FAULT | TRUE | CONTEXT | STYLE | FALSE |
|---|---|---|---|---|---|---|---|
| faulty seeds | 51 | 205 | 78 | 58 | 39 | 20 | 10 |
| correct seeds | 24 | 98 | - | **0** | 59 | 18 | **21** |

* **The proven fault is named in 48 of 51 replies (94%), and it is the first item in 46.** 15 of 17 faulty seeds were caught in all three runs; tl-limit-f1 in one run of three, tl-peek-f1 in two. No faulty seed was missed in every run. Three of the 48 are borderline calls of the grader (it said so): counted strictly, 45 of 51.
* **On correct patches no item is a true defect, and 13 of the 24 replies hold at least one false defect claim** (21 items: e.g. "every 426 now gets `Upgrade`", when only `ws.version` maps to 426; "bit 8 is never cleared", when `session_begin` clears it). A person reading a review of a correct change will, about half the time, be told of a defect that is not there.
* **Cost: 9.2 cents for the 75 calls** (usage lines, `company/prices.json` of the pilot, Haiku 5.5 at 0.1 / 0.5 US dollars per million tokens in / out, prices fetched 2026-10-14). Diffs were 1.2 to 9.8 KB; none was cut.

**What it says for the step.** With the request in the brief, Haiku's review is a good **finder** of a builder's fault (the gateway issue 57 kind and the subtler ones the audit cannot see) and a poor **judge**: it always objects. So the useful reading for a person is "read the first item; if it names a concrete place and effect, check it", not the verdict. Nothing is built from this yet; a mode that counts would need a measured way to separate a first item that is a FAULT from one that is FALSE, which this set does not give (on correct seeds a FALSE item is often first).

**Limits.** One builder model, 8 correct and 17 faulty patches from two repositories, faults written by one other model and graded by a third model, not by a person. The correct patches were merged after a person read them, which is not proof they are free of defects (the grader found none). tl-list-f1 and f2's proofs depend on this machine's directory order (the measured first pages are in their `fault.md`). gw-pathcut's variants pass the gate on a unit test only: the gateway's audit does not run `tests/e2e/*.py`, where the original's proof is.


## 10. Open questions

1. **Does a held review (`check-unavailable`) block the company from being done?** Proposed: yes, as any step; the operator leaves the step out of the flow when they do not want the dependence.
2. **Which model by default?** None: the operator names it, and the price table must price it. The measured candidate is Sonnet 5.5.
3. **A per-company cap on review spend apart from the build budget?** Proposed: no; the company's `max_cost` covers it. A review costs about $0.003 on a diff of this repository's size (R-1: $0.22 for 42 calls, priced high).
4. **Should the verdict be shown in `pr.md`?** Proposed: yes, as a clearly marked advisory block, after the authority line; a person who reads the PR sees it. Not built until RV3 has run.

## 9. RV3 as built *(measured)*

`Runner::Review` (`company_step.cho`), the step `company_review_step.review_step` and the call `review_call.run_step`, by the shape of the change step and of `repo_call`. `company_runner.cho` was split first (no behaviour change: 1,984 to 1,567 lines; the shared helpers are `company_run_io.cho`, the `repo.authority` and `repo.publish` runners `company_repo_steps.cho`). `tests/conformance/company_review.sh` runs it end to end, in the gate, against a stand-in worker (`scripts/standin_repo_review.sh`, no network): approve, concerns (accepted and every item printed), a reply that is not a verdict and one in a code fence (held `review-unparsed`, the tokens still recorded), a failed worker and a missing reply (held `review-unavailable`), a patch over the bound (held `review-diff-too-large`, the worker never called), no `review` grant, an unpriced model, and a second run that admits and calls nothing again.

What differs from the design of section 6, corrected here: **no `company.step.reviewed` record in the first cut of RV3** (the verdict was only in `review.json`). It was added as the next small slice: the record (`task` = the step, `verdict`, `items`, `model`) is appended after `review.json` is hashed and immediately before `company.step.accepted`; replay checks its shape (`approve` has no item, `concerns` has some, otherwise `event-malformed`) and keeps the last per step; `status` shows `review=approve` or `review=concerns:N` on the step's line, and `format=json` a `review` object only for a reviewed step. A held ending writes no record. `tests/company_state_test.cho` (`test_a_reviewed_record_replays_as_the_steps_verdict`, `test_a_reviewed_record_that_contradicts_itself_is_event_malformed`), `tests/company_cmd_test.cho` (`test_status_shows_the_verdict_of_a_reviewed_step_and_only_that`) and `tests/conformance/company_review.sh`. The price is read before admission as section 6 point 1 says (`price-table-missing`), for the operator's review provider and model, not the manifest's.

## 11. The review is shown the model's change, not the regenerated files *(built 2026-12-08)*

**What was found.** The first change of slice B's week on cancho-tools (chg-0001, a fix of `contract/path.cho` with a test) was accepted
with a patch of 102,312 bytes. The model's part was two files, 59 lines of patch. The rest, 27 files, were what the row's `derive` command
(`docs/company.md` section 33) regenerated: `generated/**`, `manifests/**` and `.cancho-vcs/**`. The review was held
`review-diff-too-large` at the operator's 65,536, and because a held step ends the run, the other four changes of the week did not start.
Every cancho-tools change to `contract/` regenerates those files, so every such review would be held, at any bound Haiku can answer
(R-3, section 9b: a reply is cut past about 18 KB).

**What changed.** Before the bound is judged, `company_review_step.review_run` removes from its copy of the patch every file section whose
path a pattern of the reviewed repository's `derive.writes` matches (`patch_check.without_derived`, pure). The bound is judged on what is
left, and that is what the worker is given as `change.patch`. When a section is left out, `run` prints
`review: derived files left out: <n>`. The reviewed step's own `change.patch`, its digest, the publish and the pull request are unchanged:
only what the reviewer reads is narrower.

**Why this is safe to leave out.** The change worker already refuses a model's patch that writes such a path (`derive-path-written`), so
every section left out was written by the operator's own command after the model, and `patch_check.check_with` already leaves them out of
the patch bounds. The reviewer is asked whether the change does what was asked; regenerated files say nothing of that, and the repository's
own check (cancho-tools CI's `--check` of the generated files) is what judges them.

**Not done.** The reviewer is not told that files were left out. A patch of derived files only would leave an empty copy, which the worker
refuses (`review-unavailable`); a model's change always holds at least the file it changed, so this was not met.

**Tests.** `tests/patch_check_test.cho`: three tests (a section left out and the rest kept byte for byte, a row with no `derive` keeps
everything, a hunk line that looks like a header starts no section, a patch of derived files only). `tests/conformance/company_review.sh`:
a change that writes `generated/out.txt`, reviewed at a bound of its `src/` section's size, held without `derive` and accepted with it,
the worker given that section only.

## 12. A claim may quote code: `\"` and `\\` are decoded *(built 2026-12-08)*

**What was found.** Both reviews of slice B's week on cancho-tools that reached a model (chg-0001 and chg-0002, Haiku) were held
`review-unparsed`. Each reply was a well formed `concerns` object; each held a claim quoting code, written as JSON writes it, with `\"`.
Section 2's rule (plain strings only) refused them. The prompt's line "never use a double quote or a backslash inside a claim" (section 9b)
did not stop it: four samples there, two of two misses here.

**What changed.** `review_verdict.claim_ok` takes a claim that is a string of printable ASCII whose only escapes are `\"` and `\\`, 1 to
400 bytes **decoded** (`simple_len`, pure). Every other escape (`\n`, `\t`, `\/`, `\u....`), a lone or trailing backslash, a control or
non-ASCII byte is still unparsed. `file` and `verdict` stay plain. Where a claim is printed (`company_review_step`'s `review:` lines,
`retry_step`'s and `publish_plan`'s item text) it is decoded first (`claim_text`), so a person reads `"` and not `\"`. `review.json` keeps the
object as the model wrote it. The text is still data, never put in a command, path, key or prompt.

**Tests.** `tests/review_verdict_test.cho`: a claim with `\"`, with `\\` and of `\"` alone is concerns; a `\\` in the verdict word and a `\"` in
`file` are unparsed; `\/`, `\u0041`, `\t` in a claim are unparsed; 400 bytes decoded (with a `\\"`) are taken and 401 refused; `claim_text`
decodes both escapes and is empty for what is not a claim.
