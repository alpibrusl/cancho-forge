# The company layer

**Status, stated first.** The company layer is built and tested with stand-in workers. **No company has been run with a real
model**: every number in this document comes from the gate's conformance programs, in which the builder is the real Cancho Code
adapter over a *stand-in* build tool (`scripts/standin_cancho_build.sh`), the qa step runs the real gate runner on a throw-away git
checkout, and the analyst runs a stand-in tool (the real `tally` and `jsonq` were run once during development; the gate skips that run unless `FORGE_CANCHO_TOOLS` is set and does not re-run it otherwise). The layer has not built StatusLite, has not
spent a dollar, and says nothing about what a model-driven company costs or achieves. See "What is not measured" at the end.

## 1. What it is

The company layer reads a **manifest** (`company.json`: a closed JSON shape naming a mission, a model, a budget, human gates and an
ordered list of **steps** with roles and dependencies) and runs its steps through Forge's own workers, one at a time, in dependency
order: a builder step through the Cancho Code adapter (`forge build`'s run), a qa step through the gate runner (`forge gate`'s run), an
analyst step through the tool runner, a product step by a person's recorded decision. It does what Forge already did for one task, for
a list of tasks:

* a step becomes `accepted` only when **Forge runs the step's check program itself** against an artifact Forge hashed itself, and the
  check scores a full pass; a worker's `done` is a claim and never acceptance;
* a **human gate** blocks a step until `forge company decide` records a decision;
* a **budget** derived from the tokens a model step used (read from its `usage.jsonl`, priced from a price table) stops new model steps;
* everything the company decided is in an append-only **company journal**, and a run killed at any point and run again completes
  without redoing an accepted step.

What it is not: it is not a scheduler, an LLM "CEO" or a deployment system; it does not choose work, plan, or pivot; it runs the
steps a person wrote, one at a time, and stops at the first thing that needs a person. "Runs a company" in this document means only
that, and only as far as the sections below say it was measured.

Design: [`docs/superpowers/specs/2026-10-27-forge-company-layer-design.md`](superpowers/specs/2026-10-27-forge-company-layer-design.md)
(corrected in place where the implementation settled or contradicted it). Refusal tags: section 12 here and
[`architecture.md`](architecture.md) section 7. Kill and resume: [`architecture.md`](architecture.md) section 4.4.2.

## 2. Files and directories

```
<company-dir>/                absolute path; the operator's, owned by the person running the company
  company.json                the manifest (this exact name for `status`, `decide`, `run`)
  company.journal             the company journal (section 7); created by the first `decide` or `run`
  lock                        the writer lock (a flock): held by `decide` while it writes and by `run` for the whole run
  check.lock                  held by `run` while a check runs (the check guard watches it, section 10)
  prices.json                 the price table the manifest names (`budget.price_table`), a plain file name in this directory
  audit_lib.sh, signatures.txt ...   check programs and contract files the manifest names, plain file names in this directory
  steps/<id>/                 one Forge workspace per worker step: journal.jsonl (the task journal), lock, brief.txt
  steps/<id>/ev/              the step's execution directory. THE OPERATOR CREATES IT for every worker step
                              (builder, writer, qa, reviewer, analyst) before the first run: the language has no mkdir,
                              so a missing one is `step-dir-missing`. Forge puts the artifact, needs-*, needs.json and
                              contract.txt there; the worker writes its evidence there.
<operator-file>               OUTSIDE <company-dir> (section 4)
```

**The trust model (one statement; [`architecture.md`](architecture.md) section 7 says the same).** The company directory, its check
programs, its price table, its contract files and `company.journal` are **trusted: they are the operator's**. The person who runs the
company is the manifest's author; nothing below contains an author who is not trusted. The operator file lives outside the company
directory as **hygiene** (what grants programs and checkouts is kept apart from what a manifest edit touches), not as a boundary against
a hostile author. Acceptance holds only against:

* a **builder that writes nothing outside its execution directory** (`steps/<id>/ev`). The adapter's arguments name only that directory,
  but nothing confines the build *process*: Cancho Code's own tests run with no `Fs`, so a model-written program does not reach the file
  system when it is tested, and that is the whole of the containment;
* an **audit that does not run the artifact with ambient authority** (the check runs with Forge's user, `PATH` only, under the check
  guard; if it executes the artifact, the artifact runs with all of that).

**Not contained:** a manifest author who is not the operator. Such an author can name any program of the company directory as a
check (and so run it with Forge's authority), edit `company.journal` (accept a step by hand, approve a gate, erase spend), put an
already-approved gate on a product step (accepted on that decision alone), or point a contract at any file of the directory. That is why
the operator is the author. Both limits are listed in section 14.

Every path on the command line is absolute with no `..` (the rule of every Forge verb; a relative path is `path-invalid`, exit 2).
`forge company check` takes the manifest file itself, so it can check a manifest before it is in a company directory.

## 3. The manifest

A JSON file of at most 1 MiB, parsed against a **closed** shape: a key the shape does not have is `manifest-unknown-field`, a key
written twice or with an escape is `manifest-malformed`. It *declares requirements only*; no field grants a capability (design
4.1). In particular **the manifest cannot name a tool, a worker, a repository, a checkout, a compiler or an agent command**: those are
the operator's (section 4). It CAN name programs of the company directory as checks, and Forge runs them: so editing `company.json`
does widen what Forge runs, within the company directory, which is why the company directory and its author are trusted (section 2). Nor can it name where an
accepted artifact is published: that is the operator file's `publish` (section 4, section 15).

```json
{
  "id": "demo",
  "mission": "A small status page library (kept for the record; it drives nothing).",
  "model": { "provider": "anthropic", "name": "claude-haiku-4-5" },
  "budget": {
    "input": 2000000, "output": 400000, "cache_write": 200000, "cache_read": 1000000,
    "max_cost": 2,
    "price_table": "prices.json"
  },
  "human_gates": ["product-brief", "ship"],
  "roles": ["builder", "qa", "analyst", "product"],
  "steps": [
    { "id": "brief", "role": "product", "task_type": "none", "needs": [],
      "input": "Approve the product brief.", "gate": "product-brief" },
    { "id": "lib", "role": "builder", "task_type": "project.build", "needs": ["brief"],
      "input": "Write the uptime library described in brief.txt.",
      "check": "audit_lib.sh", "contract": "signatures.txt" },
    { "id": "gate", "role": "qa", "task_type": "repo.gate", "needs": ["lib"],
      "input": "Run the repository gate.", "check": "audit_gate.sh" },
    { "id": "uptime", "role": "analyst", "task_type": "tool.run", "needs": ["lib"],
      "input": "Recount the checks.", "check": "same_number.sh" },
    { "id": "ship", "role": "product", "task_type": "none", "needs": ["gate", "uptime"],
      "input": "Approve the release.", "gate": "ship" }
  ]
}
```

(`forge company check` answers `valid: demo, 5 steps` for exactly this text; JSON has no comments, so the notes are below.)

* `id`, `mission`: names the company and keeps the brief in words. `mission` and every step `input` are text of at most 16 KiB with
  no NUL. Nothing is driven by `mission`.
* `model`: `provider` and `name`. A builder step is built with this provider and model, and the price table is looked up with them.
* `budget`: **all six keys are required** (`budget-missing` / `price-table-missing`). `input`, `output`, `cache_write`, `cache_read` are
  token ceilings (non-negative integers; a ceiling may be reached and not passed; a ceiling of 0 does not mean unlimited, but it does **not** stop the first model step either: the budget is checked only between model steps, so with every ceiling 0 and nothing spent the first builder or writer step still starts, and everything after it is refused).
  `max_cost` is **whole US dollars**. `price_table` is a plain file name (1 to 128 bytes of letters, digits, `-`, `_`, `.`, not starting
  with `.`) of a file in the company directory. See section 9.
* `human_gates`: the names a step's `gate` may use. (Besides these, every step id makes a *retry gate* `retry:<id>`, section 5.)
* `roles`: the roles in use. A step whose role is not listed is `role-unknown`.
* `steps`: 1 to 256 steps. `id` is a name (1 to 64 bytes of letters, digits, `-`, `_`, `.`); `role` one of the six; `task_type` the one
  its role offers (section 4; any other is `task-type-unsupported`); `needs` the ids of steps that must be `accepted` first (a need that
  is no step is `step-needs-unknown`, a ring or a self-need is `step-cycle`); `input` the step's brief (what a build is asked to build; the
  text is decoded and written to `steps/<id>/brief.txt`); `check` the name of a program in the company directory (**required for a builder
  or writer step**, `check-missing`; `forge company run` also requires one for qa, reviewer and analyst steps, and for a product step
  that has no gate); `contract` (optional, **builder or writer only**, `contract-role-invalid` otherwise) the name of a file in the
  company directory holding required signatures (section 8); `library` (optional, **builder or writer only with a `contract`**, `library-role-invalid`,
  `library-needs-contract`) a module name (`library-name-invalid` unless lowercase letters, digits and `_`, not starting with a digit, at most 64
  bytes, not `std` or `test`): the build is run as `cancho-build --library NAME` and leaves `src/NAME.cho` and `tests/NAME_test.cho` beside
  `project.cho` ([`library-steps.md`](library-steps.md)); `gate` (optional) a name from `human_gates` (`gate-unknown`); `repo` and `change_kind` (optional,
  **only on a builder's `repo.change` step**, section 16).
* `repos` (optional, root): a closed array of 0 to 64 `{id, kind}` (section 16). A manifest without it is read exactly as before.

The order in which faults are looked for, so that a manifest with two faults is always refused for the same one, is the header of
`src/company_manifest.cho`.

## 4. The operator file

`forge company run <company-dir> <operator-file>`. The operator file is **the second argument of `run`** and nothing else reads it
(`check`, `status` and `decide` never need it). It is a closed JSON object, at most 64 KiB, in which every path is absolute and every
string is plain (no escape) and at most 4096 bytes. It is the operator's, not the manifest's: the manifest says *what* is wanted, this
file says *which programs and which repositories may be used for it*, the way the arguments of `forge build` and `forge gate` do. It
**must live outside the company directory** (a path inside it, judged by its text, is `operator-invalid` with a `reason:` line): the
company directory and the operator file are both the operator's (section 2), and keeping the grants out of the directory a manifest
edit touches is hygiene, not a boundary. (A symbolic link from outside pointing inside is not seen.)

| key | meaning | needed by |
|---|---|---|
| `workers` | directory holding the worker programs `cancho_code`, `gate_runner`, `check_guard`, `tool_run`, `repo_publish` and `repo_change` (built from `workers/*.cho`) | every run (`check_guard` by every check) |
| `tools`, `checker`, `agent` | `forge build`'s `<tools>`, `<checker>`, `<agent>`: the directory of `cancho-build`, the compiler it calls, the agent command | every builder or writer step |
| `guide` | `forge build`'s `guide=PATH`: the plan guide a builder or writer step's `cancho-build` is started with (`--guide <path>`, carried in the worker request). Absolute, and held at parse time to the rule `forge build` holds its guide to (`gate_task.path_ok`: `A-Za-z0-9._/-` only, no `..`, at most 512 bytes); Forge does not open it. Without it the tool is started with no `--guide`, which the real `cancho-build` refuses unless the step's workdir already holds a valid `plan.json` | optional; in practice every builder or writer step |
| `gates` | `{"<step id>": {"repo", "revision", "checkout"}}`: what a qa or reviewer step reports the gate of; `repo` must be on the gate runner's allow-list, `revision` a 40-hex commit, `checkout` an absolute path | each qa or reviewer step |
| `analyst_tools`, `granted_tools`, `analysts`, `tool_timeout_ms` | the analyst's tools, section 13 | each analyst step |
| `publish`, `commit_trailer` | `forge company publish` (section 15): `publish` is `{"<step id>": {"repo": "<allow-list key>", "checkout": "/abs", "files": {"project.cho": "<place in the checkout>"}}}` and `commit_trailer` one printable line (at most 200 bytes) added to the commit message, e.g. a `Co-Authored-By:` line. Form is checked here (`operator-invalid`); the values are checked again by the publish | `forge company publish` only |
| `repos` | `{"<repository id>": {"kind", "checkout", "compiler_rev", "publish_allow", "max_patch_files", "max_patch_lines", optionally "slug", "branch", "pins", "publish_deny", "authority", "vcs" with "compiler"}}`: the repositories a `repo.change` step may work on (section 16). Form is checked here (`operator-invalid` with a `reason:`); the values are checked again by what uses them | each `repo.change` step |
| `sense` | `{"<repos id>": {"issues": "/abs/file.json", "prs": "/abs/prs.json"}}`, 1 to 64 entries: the issues file the operator's timer writes for each repository, read by `forge company tick` (section 36), and optionally the pull-request file its shadow outcomes are read from (section 37). Each key a `repos` row, each value `issues` and optionally `prs`, each an absolute path; otherwise `operator-invalid` with a `reason:` beginning `sense` | `forge company tick` only |
| `admit_authors` | `["<login>", ...]`, 1 to 16 GitHub logins (1 to 39 letters, digits and `-`, not starting with `-`): a `bug` issue whose `author.login` is one of them is admitted on filing (section 30, D8). Otherwise `operator-invalid`, `reason: admit_authors: not a list of 1 to 16 GitHub logins` | `forge company intake` and `tick` |
| `build_timeout_ms`, `gate_timeout_ms`, `check_timeout_ms` | deadlines in ms, 10000 to 86400000; defaults 3600000, 900000, 600000 | optional |
| `attempts`, `agent_seconds`, `rounds`, `plan_seconds`, `jobs` | `forge build`'s trailing `attempts=N` ... `jobs=N`: the build tool's ceilings for every builder or writer step (`--attempts`, `--agent-seconds`, ... in its argument vector, carried in the worker request). Whole numbers (`json.fits_int`: not `30.0`, not `"30"`) held at parse time to the ranges `build_task.operator_checked` holds them to: attempts 1 to 20, agent_seconds 1 to 3600, rounds 1 to 10, plan_seconds 1 to 7200, jobs 1 to 64; defaults 4, 30, 3, 900, 4 (`step_run.build_spec`). Out of range or of the wrong type is `operator-invalid` with `reason: <key> is not a whole number from <low> to <high>` (the first wrong one, in this order). `agent_seconds` is the deadline of ONE agent call: a model whose calls take longer than it (statuslite run arm-a-1: Haiku 5.5 calls of 64 to 121 s against the fixed 30) cannot finish a unit | optional; one value for every build step of the run |

A key outside this shape, a relative path, a wrong type or a timeout outside its range is `operator-invalid`, and so is a missing key a
step needs (checked when the step starts, before anything is admitted). These are checks of form only; every value is checked again by
what uses it, so the file grants nothing the workers' own checks do not allow.

## 5. The verbs

All paths absolute. Everything is printed on standard output (the usage text goes to standard error). `status` and `check` write
nothing and take no lock.

### `forge company check <manifest.json>`

Validates the manifest. Prints `valid: <id>, <n> steps` (exit 0) or `refusal: <tag>` (exit 1: any manifest refusal, including a file that is
not there, unreadable or over 1 MiB, which is `manifest-malformed`). Exit 2: usage, or `refusal: path-invalid`.

### `forge company status <company-dir> [format=json]`

Reads `company.json` and `company.journal` (no journal is a company where nothing happened yet). Prints one `<id> <state>` line per step
(states: section 6), then
`spend: input N output N cache_write N cache_read N`, then `open gates: a b` (the distinct gates, in step order, of steps that are not
accepted and whose gate has no decision; `none` when there are none; a step that is still `waiting` on a need counts), and
`torn tail bytes: N` only when the journal ends in an incomplete line (status does not cut it). Exit 0; 1 for a manifest refusal, or
when the replay refuses (`journal-corrupt` / `event-malformed` with `line: N`, after the state that replayed before the bad line);
2 usage or `path-invalid`; 3 `error: cannot read company.journal`. The text shows tokens, not cost, and **does not show a held step**: a
step whose check failed is `ready` in it (`format=json` shows both).

**`format=json`** (a trailing `NAME=value` argument, the style of `forge build`'s options; `format=text` is the default, any other
trailing argument is usage, exit 2) prints the same facts and a few more as **one JSON object on one line, and nothing else on standard
output**, for a program to read (a status page) without scraping the text. It is read from the same two files and nothing else (no price
table, no step directory). Every string is written by Forge's JSON writer (`std.json`'s `put_string`, the one the worker requests use):
`"`, `\` and every control byte are escaped and a byte that is not UTF-8 is written as `\ufffd`, so no text from either file can make the
document invalid (pinned by `tests/company_cmd_test.cho` and a hostile journal in `tests/conformance/company_run.sh`). The manifest's
`mission` and the steps' `input` are **not** shown. Every key is always present (`null` when it does not apply):

```json
{"company":"demo",
 "steps":[
  {"id":"brief","role":"product","state":"accepted","held":null,"gate":"product-brief",
   "artifact":{"name":"company.json","sha256":"9f2c...e1"},"failed_check":null},
  {"id":"lib","role":"builder","state":"held","held":"check-failed","gate":null,"artifact":null,
   "failed_check":{"score":1,"total":2}}],
 "gates":[{"name":"product-brief","decision":"approved"},{"name":"ship","decision":"open"},
          {"name":"retry:lib","decision":"rejected"}],
 "open_gates":["ship"],
 "budget":{"limits":{"input":2000000,"output":400000,"cache_write":200000,"cache_read":1000000},
           "max_cost_micro":2000000,
           "spent":{"input":1100,"output":20,"cache_write":0,"cache_read":0},
           "cost_micro":1120,
           "unpriced":{"input":0,"output":0,"cache_write":0,"cache_read":0}},
 "journal":{"records":9,"torn_tail_bytes":0}}
```

(Shown on several lines here; Forge prints it on one.)

* `steps`, in manifest order: `state` is the text's state (section 6) except that a step the text shows `ready` and its check holds is
  **`held`**; `held` is the tag the hold was recorded with (`check-failed`, `check-unavailable`, `artifact-invalid`, `usage-invalid`) for
  any step not accepted that is held, else `null`; `gate` the step's gate name or `null`; `artifact` the path (relative to the company
  directory) and SHA-256 of its last `company.step.accepted` record, `null` until it is accepted; `failed_check` the score and total of
  its **last** `company.step.check_failed` record, kept after a retry or an acceptance (it is a record, not the current verdict), `null`
  when it has none; `review`, **present only for a step a model reviewed**, `{"verdict":"approve"|"concerns","items":N}` of its last
  `company.step.reviewed` record (the key is absent otherwise, so a document written before it is unchanged). The text status appends
  ` review=approve` or ` review=concerns:N` to that step's line.
* `gates`: every name of `human_gates` in manifest order, then each `retry:<id>` that has a decision, in step order; `decision` is
  `open`, `approved` or `rejected` (the last decision wins). A gate name in the journal that is neither is not shown.
* `open_gates`: exactly the text's `open gates:` list.
* `budget`: the manifest's ceilings; `max_cost_micro` is `max_cost` in micro-dollars; `spent` the tokens recorded; `cost_micro` the
  cost the priced spend records hold (authoritative, section 9); `unpriced` the tokens of spend records written without `cost_micro`,
  which `status` does **not** price (it does not read the price table; the run prices them conservatively, section 9). So the cost the run
  compares with `max_cost_micro` is `cost_micro` plus the price of `unpriced`, and is `cost_micro` when `unpriced` is all zero.
* `journal`: `records` the complete records replayed, `torn_tail_bytes` the bytes after the last newline (not read, not cut).

**Refusals stay text in both formats.** A manifest refusal, a refused replay (`journal-corrupt` / `event-malformed`), `path-invalid` and
the I/O error print exactly the lines and exit status of the text form; with `format=json` the state that replayed before a refused
line is **not** printed, so standard output holds a JSON object **exactly when the exit status is 0**. A reader checks the exit status
first, then parses. (A JSON refusal object was not added: it would be a second encoding of every refusal to keep equal to the text one,
for a reader that must check the exit status anyway.)

### `forge company decide <company-dir> <gate> approved|rejected <reason...>`

Records a human decision (`company.gate.decided`): the gate, the verdict, the reason (the remaining arguments joined by spaces, 1 to 1024
bytes) and the operating-system user (`USER` read from `/proc/self/environ`; `unknown` when there is none, **Linux only**). It
authenticates nobody: it is one operator on one machine, and the record is a record, not an access control. It takes the writer lock,
refuses a corrupt journal, cuts a torn tail, appends and syncs, and prints `gate <gate>: <verdict>`. The last decision on a gate wins, so a
rejected gate can be approved later (a new entry, never an edit). Two kinds of gate name are accepted:

* a name in the manifest's `human_gates`;
* **`retry:<step id>`** for a step of the manifest: the decision that lets the run start a step *held* by a failed or unavailable check
  (section 8). Only an `approved` recorded **after** the hold frees it. For a `repo.change` step held by `check-failed` on a patch
  the journal recorded, the first admission after it re-checks that patch and builds nothing (docs/recheck.md); a retry after that
  builds again.

Anything else is `refusal: gate-unknown`. Exit 0 recorded; 1 refused (`gate-unknown`, a manifest refusal, `journal-corrupt` with `line: N`,
`workspace-locked` while a run holds the lock); 2 usage (fewer than one reason word, a verdict that is neither word, a reason over
1024 bytes) or `path-invalid`; 3 an I/O error (`error: cannot take the lock ...`, `cannot read`, `cannot cut`, `cannot write`). Nothing is
written on any refusal.

### `forge company run <company-dir> <operator-file>`

Takes the company lock for the whole run, then, round after round: replays `company.journal` (a torn tail is cut; a corrupt journal is
refused as `status` refuses it), asks the scheduler what to do next (`company_run.next_action`, pure), and does that one thing. Nothing
is carried from one round to the next but what the journal says. Printed lines: `refusal: <tag>` with the lines that go with it
(`step: <id>`, `gate: <name>`, `score: a/b`, `reason: ...`, `artifact:`, `need:`, `contract:`, `exit: N`, `held: ...`, `retry: forge company
decide <dir> retry:<id> approved <reason>`, `line: N`), `accepted: <id>` for each step accepted in this run,
`reaped: <task>` for a stale build it stopped, `worker-error: <code>` for a tool runner's refusal, `stopped: signal`, and finally
`done: steps accepted N`. A worker step also prints what `forge build` or `forge gate` prints.

| exit | meaning | printed |
|---|---|---|
| 0 | every step is accepted | `done: steps accepted N` |
| 1 | refused before or between steps: the manifest, the journal, the operator file, the price table, a missing step directory, a step no worker can run, a tool the operator did not grant, a lock another writer holds | `refusal: <tag>` |
| 2 | usage, or a path that is not absolute | `refusal: path-invalid` (usage prints nothing on stdout) |
| 3 | I/O error: the lock, the journal, a file Forge cannot write, or the run did not settle | `error: ...` |
| 10 | waiting for a human gate | `refusal: gate-open`, `gate: <name>`, `step: <id>` |
| 11 | blocked: a gate was rejected and nothing else can start (the defensive `step-cycle` shares the code) | `refusal: gate-rejected`, `gate:`, `step:` |
| 12 | the budget is spent and a model step is held back by it | `refusal: budget-exhausted` |
| 13 | a check ran and did not pass, or a step is held by an earlier failed check | `refusal: check-failed`, `step:`, `score: a/b` (on the run that scored it) or `held:` + `retry:` (on later runs) |
| 14 | the check could not be read as a score, did not end, wrote too much, its artifact is unusable, or a need or the contract is not what was accepted or given | `refusal: check-unavailable`, `refusal: artifact-invalid` or `refusal: usage-invalid`, `step:`, `reason:` |
| 15 | a step's worker ended without a claim, or a stale build would not stop; the run went on with every step that does not need it first (section 8, item 6) | when it happens: `refusal: step-failed`, `step:`, `exit: N` or `reason:`, `going on: ...`; at the end: `refusal: step-failed`, one `step: <id>` per such step, `failed: ...` |
| 16 | a TERM or INT arrived while a build ran: the build was cancelled and its spend recorded | `stopped: signal`, `step:` |

The usual shape of a company, then, is: run (exit 10 at a gate), `decide`, run again, and so on until exit 0; and on 13 or 14, a person
reads the step's evidence and either fixes the cause or records `retry:<id> approved`.

### `forge company publish <company-dir> <operator-file> <step id> <branch>`

Puts the artifact of an accepted builder step on a fresh branch of a git checkout, with the provenance, committed locally; section 15.
Takes the company lock, writes `steps/<id>/pr.md` once the commit exists, prints `published: <branch>`, `commit: <40 hex>`, `pr: ...` and
the pull request's title and body. Exit 0 published; 1 refused (the tags of section 12 beginning `publish-`, and `operator-invalid`,
`journal-corrupt`, the manifest's and the lock's); 2 usage or `path-invalid`; 3 an I/O error. It never pushes: a seventh word `push` is
`publish-push-not-granted`.

## 6. Step states

`forge company status` shows a closed set, derived from the manifest and the journal (not from any worker's word):

| state | meaning |
|---|---|
| `accepted` | the journal holds `company.step.accepted` for it |
| `rejected` | its gate's last decision is `rejected` |
| `gated` | its needs are accepted and its gate has no decision yet |
| `ready` | its needs are accepted and it has no gate, or its gate is approved |
| `waiting` | a step it needs is not accepted (this wins over its gate) |

A step *held* by its check (section 8) is not a state of its own in the text `status`: it is shown as `ready`. `status format=json`
shows it as **`held`**, with the tag it was held with (section 5); the run reports the hold too.

## 7. The company journal

The company's facts are in **`<company-dir>/company.journal`, a file of their own**, not in the task journal. Each worker step is a
Forge task in its own workspace, `steps/<id>/journal.jsonl`, with the task state machine and the worker's evidence exactly as `forge
build` and `forge gate` leave them; the company journal records what the *company* decided about the steps. (The design's section 4.3 first
said "the existing journal"; this is the correction. A step's task is left in `verification` in its workspace forever: only the company
journal says it was accepted.)

One JSON object per line, framed like every Forge journal (`v`, `seq` from 1 and exactly next, `kind`, `task`):

| kind | `task` is | other fields |
|---|---|---|
| `company.step.admitted` | the step id | `forge_task` (the step's workspace, `steps/<id>`) |
| `company.step.accepted` | the step id | `artifact` (path relative to the company directory), `sha256` (computed by Forge) |
| `company.step.check_failed` | the step id | `score`, `total` |
| `company.step.check_unavailable` | the step id | `reason` (the printed tag: `check-unavailable`, `artifact-invalid` or `usage-invalid`; a later run names it again) |
| `company.step.reviewed` | the step id | `verdict` (`approve` with `items` 0, or `concerns` with `items` 1 or more), `items`, `model`: a `repo.review` step's validated reply (docs/review-step.md); written after `review.json` is hashed and immediately before the step's `company.step.accepted`; replay checks the shape and keeps the last one per step, which `status` shows |
| `company.step.published` | the step id | `branch`, `commit` (40 hex): `forge company publish` made this commit for the step (section 26); replay checks the shape only |
| `company.gate.decided` | the gate name | `gate`, `verdict` (`approved` / `rejected`), `user`, `reason` |
| `company.spend.recorded` | the step id | `input`, `output`, `cache_write`, `cache_read`, `cost_micro` |

Replay is the only state: which steps are accepted, the last decision per gate, how many times each step was admitted, the tokens and
cost spent, which steps are held, and the artifact path and digest each accepted step was accepted with. A kind this build does not know
is passed over (its `seq` must still be next); a known kind with wrong fields is `event-malformed`.

**Torn tail.** Bytes after the last newline are a record being written when the process died; replay does not read them. `decide` and
`run` cut them before appending; `status` reports `torn tail bytes: N` and cuts nothing. A *complete* line that is not the next record is
`journal-corrupt`: nothing is cut or written, and `status` shows the steps that replayed before it.

## 8. How a step runs, and what accepts it

For a step `Start(i)` the run does, in order (the long form is the header of `src/company_runner.cho`):

1. **Refusals that write nothing**: no `check` where one is required (`check-missing`), no `steps/<id>/ev` (`step-dir-missing`), an operator
   file without what the step needs (`operator-invalid`).
2. **Needs** (below) are re-verified and delivered; a **contract** (below) is delivered; a stale build of an earlier, killed run is reaped.
3. `company.step.admitted`. A step admitted and never accepted (a run killed in the middle, a check that failed) is admitted again by the
   next run that is allowed to start it.
4. The worker runs: a builder or writer step builds `input` in `steps/<id>/ev` (the artifact is `project.cho`); a qa or reviewer step
   reports the gate named by the operator's `gates.<id>` (`report.json`); an analyst step runs its tool (`tool.out`); a product step has
   no worker (its artifact is `company.json`).
5. A build's `usage.jsonl` is priced and `company.spend.recorded` appended, **whatever the build's ending**: tokens spent on a build that
   got stuck are spent.
   *Corrected 2026-11-29: for a `repo.change` step this was not true. The change worker took the build tool's usage log out of its work
   directory only with the patch, so a build that got stuck (or was refused, or timed out) left no `usage.jsonl` and recorded no spend; and a
   step admitted again replaced the file instead of adding to it, so "the file less what the journal already recorded" under-counted the
   second run. Found on the pilot: two stuck builds of one change spent about 671k input and 20k output tokens and the journal recorded
   none. Now the worker appends the run's log to `<ev>/usage.jsonl` after every build that started, whatever its ending
   (`repo_task.usage_script`), and the patch collection no longer touches it (`tests/conformance/company_change.sh`, the two `stuckspend`
   checks, which fail on the old code).*
6. A worker that ended without a claim: `step-failed` (`exit: N`), no check, nothing accepted, and **the run goes on**. Within this one
   invocation the step is not admitted again (the run keeps the list in memory, never in the journal: `company_run.next_action` is given
   it and answers `Failed` instead of `Start` for it); every other step that is ready still runs, and the steps that need the failed one
   wait. When nothing else can start the run ends exit 15, `refusal: step-failed` and a `step:` line for each step that ended without a
   claim in it. It is not a hold: the next invocation starts with an empty list and admits it again, in step order (the lowest step
   first, so a step listed first is retried first), so a transient provider error heals by re-running. A stale build that would not stop
   (item 2) is treated the same way. (Until 50d81e9 such a step stopped the run at once, so in the A/B runs B1 and A2 the independent
   steps behind nothing were never built.) A `Failed` ending outranks a hold by a check, an open gate and a spent budget: the run reports
   what happened in it.
7. **The check.** Forge hashes the artifact itself, runs the step's `check` program, and hashes it again.

**Acceptance.** A step is `accepted` only when Forge ran the check and the check printed a score line `TOTAL a/b` (the last such line
decides) with **`a == b` and `b > 0`**. Then, and only then, `company.step.accepted` is written with the artifact's path and the SHA-256
Forge computed. A worker's `done`, a gate's `passed`, a tool's exit 0: none of these is acceptance. Details:

* The artifact must be a regular file beneath its directory, at most 16 MiB, opened with no link followed (a symbolic link, a directory,
  a FIFO or a device is `artifact-invalid`); it is hashed before and after the check, and a change is `artifact-invalid`
  (`reason: changed while the check ran`).
* The check program is a name in the company directory. It is started with two arguments, the artifact's absolute path and the step's
  execution directory, with `PATH=/usr/local/bin:/usr/bin:/bin` as its whole environment, an empty standard input, a deadline
  (`check_timeout_ms`) and a 1 MiB cap on standard output, inside its own process group under the check guard (section 10). It is not
  shown a worker's claim.
* A score below the total is `check-failed` whatever the program's exit status. A full score with a non-zero exit, no score line, an
  unreadable one (a sign, text after it, a number of more than 15 digits, `a > b`, `0/0`), a signal, the deadline or the output cap are
  `check-unavailable`: never a pass.
* The audit's result is **never fed back** to the builder, so a re-run does not learn from it.
* **For audit authors:** the LAST `TOTAL` line on the check's standard output decides. An audit that runs the artifact must not let the
  artifact write to the audit's standard output (redirect the artifact's output to a file or `/dev/null`, and print the `TOTAL` line
  yourself, last): otherwise the program under test can print its own `TOTAL n/n` and pass. The check guard kills the check's whole
  process group when the check ends, so nothing the audit (or the artifact) leaves in the background survives it.

**Held after a failure; retry through `decide`.** A `check_failed` or `check_unavailable` record **holds** its step. There is no
Forge-level retry: every later run prints the refusal again (`held: ...` and the `retry:` line), exits 13 or 14, and starts nothing for
that step, spends nothing, until a person records `forge company decide <dir> retry:<id> approved <reason>` *after* the failure. A
rejection, an approval recorded before the failure, or a retry of another step does not free it. Then the next run admits the step once,
and a new failure holds it again. (Independent steps still run first.) `artifact-invalid` is held the same way, except for a *need* or a
*contract* that is not what it should be before the step is admitted (below), which holds nothing.

**Needs delivery.** `needs` is not only an order. Before a step starts, every need that has a checked artifact (builder, writer, qa,
reviewer, analyst; **not a product need**, whose artifact is the whole manifest, which this run parsed and trusts) is read again, exactly
as at acceptance, and must be that step's own artifact with the SHA-256 its `accepted` record holds; otherwise `artifact-invalid` with
`reason: needs-missing` or `needs-changed`, exit 14, **nothing written, nothing admitted, nothing held** (the step is not at fault; put the
accepted bytes back and the next run starts it). All needs are verified before the first write. A builder or writer step is then **given
the very bytes verified**, in its execution directory, as flat files: `needs-<need id>-<artifact name>` for each need (for example
`needs-lib-project.cho`) and `needs.json`, `[{"step","artifact","path","sha256"}]` (`path` the copy's name). Files are written as
`needs.tmp` (exclusive create, no link followed, mode 0644 less the umask) and renamed over their name; names Forge owns there
(`needs.json`, `needs-*`) from an earlier start are removed first. qa, reviewer and analyst steps are verified but given nothing.
**Forge does not tell the builder the files are there**: the step's `input` must say so (for example "the library is in
`needs-lib-project.cho`").

**Contract input.** A builder or writer step may name a `contract`: a file of the company directory with the exact public signatures
the build must use. Before the step is admitted Forge reads it (a regular file; at most **256 KiB**, which is all the build tool's plan
agent reads of it; a missing file is `reason: contract-missing`, a link, directory, oversize or unreadable one `contract-unreadable`;
exit 14, nothing admitted, nothing recorded) and writes **its own copy** as `contract.txt` in the execution directory; the build tool is
started with `--contract <execution dir>/contract.txt`. A step with no contract is started with no `--contract` at all (its whole
argument vector is the pre-contract one, asserted), and a `contract.txt` left by an earlier manifest is removed. The build can write in
that directory, so the contract is **protected by detection, not prevention**: when the build ends Forge reads `contract.txt` again and
compares it with the company directory's file, and a difference or a missing file is `artifact-invalid`, `reason: contract-changed`, the
step held, nothing accepted. Mapped to the design's arms (section 4.6): **arm A** is a step with no `contract`; **arm B** is a step
with a `contract` file of required signatures (the existing `--contract` of Cancho Code); **arm C**, the semantic contract of
`cancho-contract`, is **not built**: Forge treats the file as opaque bytes (copied and size-capped, never parsed), and no A/B has been
run.

## 9. Budget

Forge **derives the cost**; the **token counts are the build tool's own log** (`usage.jsonl`, written by Cancho Code's agent in the
step's execution directory), trusted as the build tool is trusted (section 2). A build that truncates or deletes that file gets zero
spend recorded: the budget is a ceiling on an honest build tool, not a control on a hostile one.

* After every build (whatever its ending) Forge reads `steps/<id>/ev/usage.jsonl` the way it reads an artifact (beneath the execution
  directory, no link followed, a regular file of at most 16 MiB, a FIFO never opened): a link (to `/dev/zero`, say), a FIFO, a directory,
  a larger or unreadable file is `usage-invalid` (`reason:` printed), recorded as an unavailable check (the step held, exit 14), no
  check run, nothing accepted; a file that is not there is no usage. It is the log Cancho Code's agent writes (one JSON object
  per model call with `in`, `out`, `cache_write`, `cache_read`), prices it call by call, subtracts what the journal already holds for the
  step, and appends the difference as `company.spend.recorded` with its `cost_micro`. A line that is not an object of at most 2048
  bytes with four integer token fields from 0 to 10^15 is skipped and counted, never a trap.
* **Price table**: `budget.price_table`, a file in the company directory in the shape of cancho-code's `eval/prices.json`
  (`{provider: {model: {"in", "cache_write", "cache_read", "out", optional "prompt_limit" and "over_limit_prices"}}}`, prices as USD per
  million tokens written as decimals with at most six places, at most 1000; keys beginning with `_` are notes; a provider's `_any`
  prices a model of a provider that has no entry). Prices are read from the number's own text into **micro-dollars**; there is no
  floating point. A table that is missing, unreadable, unparsable, or does not price the manifest's provider and model is
  `price-table-missing` (exit 1, nothing written). A call whose prompt (`in + cache_write + cache_read`) is over a model's
  `prompt_limit` is priced at the over tier.
* **Cost** is `sum(tokens * price) / 1,000,000` over the four classes, in integers, **rounded up once** over the whole sum, saturating at
  10^15 micro-dollars. `max_cost` is in **whole dollars** and is converted to micro-dollars for the comparison. The recorded
  `cost_micro` is **authoritative**: a replay never re-prices a total (a total has lost its per-call tiers; re-pricing Haiku's would put
  every call at its higher tier, up to five times over). A spend record without `cost_micro` is unpriced and is priced conservatively
  at the highest tier.
* **When it is checked**: only **between model steps**. The scheduler (`company_run.next_action`) will not start a builder or writer
  step when any token class is over its ceiling (`spent > limit`) or the cost is over `max_cost`; the run then ends `budget-exhausted`,
  exit 12 (a gated model step behind a spent budget counts as held by it). **Steps that use no model (qa, analyst, reviewer, product)
  are never stopped by it.** A running step is **not** killed when the ceiling is crossed, so spending can pass a ceiling by one step. **A zero-budget company still runs its first model step**: `spent > limit` is false at 0 spent, there is no pre-check, and no test covers it.
* **Two ways the recorded spend lags what was spent** (read from the code, not covered by a test): (1) a run killed after a build ended
  and before its `spend.recorded` was appended has spent tokens the journal does not hold; the next run's budget check does not see them
  and may admit one more model step, and the delta recorded after that step includes them (the **kill-before-spend window**). (2) The
  delta is `usage.jsonl` now less what was recorded and is never negative: if a tool **rewrites `usage.jsonl` shorter**, the calls in it
  are lost up to the old total. For an honest tool that is a lag; for a **hostile build it is a budget bypass** (truncate or delete the
  file and spend is not recorded at all).

## 10. Kill and resume

The journal, not memory, is the state, so any run can be killed and run again. Measured by `tests/conformance/company_kill.sh` (a real
`forge company run` killed as a process group with SIGKILL and SIGTERM mid-build and mid-check, then run again; stand-in build tool):
after each kill the lock is free (it is a flock), `status` exits 0 (a torn tail is tolerated), the next run is not refused
`workspace-locked`, runs on to the end with **every step accepted exactly once** (the killed step admitted twice, the others once), the
spend recorded across the kill equals the `usage.jsonl` total, and a further run admits nothing. What a kill leaves, and what removes
it (the full table is [`architecture.md`](architecture.md) section 4.4.2):

| the kill | left running | removed by |
|---|---|---|
| SIGKILL mid-build | the adapter's supervisor and the build (they are meant to outlive Forge) **until the next `run`** | the next run, before it admits the step again (`reaped: <task>`). If no next run comes they run to the adapter's own deadline. `forge recover` does **not** reap them |
| SIGTERM / INT mid-build | nothing: Forge claims the signal while a build runs, cancels the build through its worker, records the spend, prints `stopped: signal`, exits 16 | itself |
| SIGKILL or SIGTERM mid-check | nothing, within about 100 ms | the check guard (`workers/check_guard.cho`) watches `<dir>/check.lock`, which Forge holds while it waits, and kills the check's group when it can take it |
| SIGTERM while `execute` itself runs | nothing | Forge cancels the run by its request id before exiting 16 |
| SIGKILL mid-qa step | **the gate, until it ends by itself**; nothing bounds it once its runner is gone | nothing (gap G4); the next run's gate runs beside it. Not tested |
| SIGKILL mid-analyst step | **the tool, until it ends by itself**; TERM / INT are handled | nothing. Not tested |
| SIGKILL of the check guard itself | the check, until it ends | nothing |
| SIGKILL between `execution.started` and `execution.accepted` | possibly the supervisor and the build | the next run, as for mid-build. **Not tested** (cannot be placed from outside) |

The operator's workers directory must hold `check_guard`; without it every check is `check-unavailable` with `reason: the operator's
workers directory has no check_guard`. A race left open: if a next run takes `check.lock` before an old guard has looked (it looks every
100 ms), that guard runs its check to its own deadline.

## 11. Roles

| role | task type | what runs it | artifact | status |
|---|---|---|---|---|
| builder | `project.build` | the Cancho Code adapter, `forge build`'s run; a model step (budget applies) | `project.cho` | **implemented and measured** with a stand-in build tool: lying worker, good path, budget, rejected gate, kill and resume, needs, contract |
| qa | `repo.gate` | the gate runner, `forge gate`'s run, over the operator's `gates.<id>` (repo on the allow-list, revision, checkout) | `report.json` | **implemented and measured** on a throw-away git checkout |
| analyst | `tool.run` | the tool runner `workers/tool_run.cho`; no model | `tool.out` | **implemented and measured** with a stand-in tool (the real `tally` and `jsonq` ran once in development; the gate skips that unless `FORGE_CANCHO_TOOLS` is set); its re-run comparison (forge#41) is not built (below) |
| product | none | a person: the step's `gate` (accepted on the approved decision alone when it has no `check`; with a `check` that runs on `company.json`); a product step with neither is `check-missing` | `company.json` | **implemented and measured** |
| reviewer | `repo.gate`, or `repo.authority` (section 26) | **`repo.gate`: the same path as qa**: the gate runner over `gates.<id>`. Nothing compares `cancho authority` to a checked-in ceiling, which was the reviewer's whole point in the design (4.2, 10) | `report.json` | **accepted by the manifest and mapped to the gate runner, but not run by any test and not distinct from qa.** The design's goal 5 asked for a reviewer; it is not met |
| writer | `project.build` | the builder path (a model step) | `project.cho` | **accepted by the manifest (a `check` is required) and mapped to the builder path, but no writer step has been run by any test.** The design's checks (length, required sections and links) are whatever the step's own `check` program does; Forge adds none, and "a person reads it before the gate opens" is only a `gate` the manifest author puts on the step |

`repo.publish` is not a role and not a scheduled step: it is the verb `forge company publish` (section 15), run by the operator on an accepted
builder step. A scheduled step needs a new role and a change to the scheduler; that is not built (section 14).

The role pack the design called "a role is a name mapped to a worker, a task type and a default check" is the table above; there is no
default check, and each step names its own.

## 12. Refusal tags

Every refusal has a stable `rule` tag, printed as `refusal: <tag>`, and a test that reaches it (one arm, the `step-failed` stale-build refusal, is not reached by a test; see the row). The table is the company layer's,
with the exit code of the verb that prints it and one test or oracle case that reaches it. The full prose of each, and every test, is
[`architecture.md`](architecture.md) section 7 (the same tags; `scripts/gate.sh` checks that every tag the company code can print is in
both documents). `unit` is `cancho test` (`tests/*_test.cho`); `run.sh` is `tests/conformance/company_run.sh`; `kill.sh` is
`tests/conformance/company_kill.sh`; `tool_run.sh` is `tests/conformance/tool_run.sh`; `check_company.sh` is `scripts/check_company.sh`.

| tag | printed when | exit | reached by |
|---|---|---|---|
| `manifest-malformed` | the manifest is not JSON, is over 1 MiB, is the wrong shape, has a name that is not a name, a step id that is a dot name (`.`, `..`, a leading dot, two dots in a row: it names a directory), a key twice or escaped; also a manifest file that is not there or unreadable | 1 | unit `test_text_that_is_not_a_manifest_is_malformed`; `check_company.sh` `check: a file that is not there...` |
| `manifest-unknown-field` | a key the closed shape does not have | 1 | unit `test_a_field_the_shape_does_not_have_is_refused` |
| `step-id-duplicate` | two steps with one id | 1 | unit `test_a_step_id_used_twice_is_refused` |
| `step-needs-unknown` | a `needs` entry that is no step | 1 | unit `test_a_need_that_is_no_step_is_refused` |
| `step-cycle` | a step that needs itself or steps in a ring; the run's defensive half (a need that can never be met) prints it with exit 11 | 1 (11) | unit `test_a_step_that_needs_itself_is_a_cycle`; `test_settle_falls_back_to_blocking_the_first_step_left` |
| `role-unknown` | a role outside the six, or one `roles` does not list | 1 | unit `test_a_role_that_is_not_one_of_the_six_is_refused` |
| `task-type-unsupported` | a `task_type` that is not the one the role offers; in the run, a step no adapter runs (unreachable since task 11) | 1 | unit `test_a_task_type_the_role_does_not_offer_is_refused` |
| `check-missing` | a builder or writer step without `check` (manifest); in the run also a qa, reviewer or analyst step without one, or a product step with neither gate nor check | 1 | unit `test_a_builder_step_without_a_check_is_refused`; run.sh `a qa step with no check` |
| `contract-role-invalid` | a step that is neither builder nor writer names a `contract` | 1 | unit `test_a_contract_on_a_role_that_builds_nothing_is_contract_role_invalid`; run.sh `manifest: a contract on a qa step ...` |
| `library-role-invalid` | a step that is neither builder nor writer names a `library` | 1 | unit `test_a_library_on_a_role_that_builds_nothing_is_library_role_invalid`; run.sh `manifest: qa: library-role-invalid` |
| `library-name-invalid` | a `library` that is not a module name (`company_manifest.library_name_ok`, the rule of `cancho-build --library`) | 1 | unit `test_a_library_that_is_not_a_module_name_is_library_name_invalid`; run.sh `manifest: name: library-name-invalid` |
| `library-needs-contract` | a step with a `library` and no `contract` | 1 | unit `test_a_library_without_a_contract_is_library_needs_contract`; run.sh `manifest: nocontract: library-needs-contract` |
| `repo-kind-invalid` | a manifest `repos` entry whose `kind` is not `library`, `program` or `service` | 1 | unit `test_a_repos_row_with_a_kind_outside_the_three_is_repo_kind_invalid` |
| `repo-duplicate` | two `repos` entries with one `id` | 1 | unit `test_two_repos_with_one_id_are_repo_duplicate` |
| `repo-unknown` | a step's `repo` that no `repos` entry has | 1 | unit `test_a_step_naming_a_repo_the_manifest_does_not_list_is_repo_unknown` |
| `repo-required` | a `repo.change` step with no `repo` | 1 | unit `test_a_repo_change_step_without_a_repo_is_refused` |
| `repo-task-invalid` | a `repo` or `change_kind` on a step that is not `repo.change`, or a `contract` or `library` on one that is | 1 | unit `test_a_repo_on_another_task_type_is_refused`, `test_a_contract_or_library_on_a_repo_change_step_is_refused` |
| `repo-change-kind-invalid` | a `change_kind` that is not `bug`, `feature`, `refactor`, `rename` or `retry` (section 35) | 1 | unit `test_a_change_kind_outside_the_four_is_refused` |
| `patch-kind-invalid` | a `repo.change` patch that is empty, truncated, has other prefixes than `base/` and `tree/`, or holds a rename, a mode change or a binary hunk | 14 | unit `test_a_patch_with_a_rename_is_patch_kind_invalid` and the two after it |
| `patch-path-denied` | a path of the patch that the operator row's `publish_allow` does not allow, `publish_deny` denies, or that is not a plain relative path | 14 | unit `test_a_patch_outside_publish_allow_is_patch_path_denied`, `test_a_patch_inside_publish_deny_is_patch_path_denied` |
| `patch-too-large` | more files than `max_patch_files` or more added lines than `max_patch_lines` | 14 | unit `test_a_patch_over_max_patch_lines_or_files_is_patch_too_large` |
| `repo-unconfigured` | a `repo.change` step whose repository the operator file has no `repos` row for | 1 | run (company_change.sh) `unconfigured` |
| `registry-invalid` | the operator file names an owners file (`registry`) that cannot be read, is over 64 KiB, is not JSON or is not of its shape (section 39); `run`, `publish` and `pr` start nothing | 1 | unit `test_a_file_that_is_not_an_owners_file_is_registry_invalid`; `company_owners.sh` |
| `repo-unregistered` | with an owners file, a repository of the manifest whose operator row has no `slug`, or whose slug is on no row of it (section 39) | 1 | unit `test_a_slug_on_no_row_and_a_row_with_no_slug_are_repo_unregistered`; `company_owners.sh` |
| `repo-owned` | with an owners file, a repository of the manifest that the file gives to another company (section 39) | 1 | unit `test_a_repository_another_company_owns_is_repo_owned`; `company_owners.sh` |
| `repo-kind-mismatch` | the operator row's `kind` is not the manifest's for that repository | 1 | `kindmismatch` |
| `repo-invalid` | the change worker's task names a repository id or compiler revision that is malformed (a worker check; Forge's own rows already hold them) | 1 | unit |
| `repo-unusable` | the checkout is not a git checkout the worker can read, or its tracked files could not be copied; holds the step | 14 | `nogit` |
| `repo-checkout-dirty` | the checkout has modified, staged or untracked files when the step begins; nothing is built; holds the step | 14 | `dirty` |
| `repo-checkout-changed` | the checkout's HEAD, tree or cleanliness differs when the build ends (the tripwire of design 4.2 item 5, made by the worker); holds the step | 14 | `plant` |
| `repo-pin-mismatch` | a pin file of the checkout at its base commit is not the operator's `compiler_rev`; nothing is built; holds the step | 14 | `pin` |
| `repo-untracked-missing` | a path of the operator row's `copy_untracked` (section 42) is not a directory of the checkout, is or holds a link, or holds a tracked file; nothing is built; holds the step | 14 | `untracked-missing`, `untracked-link`, `untracked-tracked` |
| `suite-failed` | the repository's whole suite (the operator row's `suite`, section 44) fails on the change, and on the one more build that answered it, or that build left no answer; holds the step | 14 | `suite-failed`, `suite-stuck` |
| `suite-unavailable` | the `suite` command ended other than 0 or 1, or ran past its time, so it could not say; no build answers it; holds the step | 14 | `suite-unavailable`, `suite-slow` |
| `patch-not-applicable` | the build's patch does not apply to a fresh copy of the base commit (and is otherwise inside the bounds); holds the step | 14 | `stale` |
| `patch-missing` | the build said done and left no `change.patch` that is a regular file (a link included); holds the step | 14 | `nopatch`, `linkpatch` |
| `change-refused` | what a later run prints for a step held by a repository or patch refusal (the specific tag was printed when it happened); `retry:<id>` frees it | 14 | later run of `outside` |
| `change-stuck` | the build tool gave up (exit 1): `worker-error:` of a `step-failed`, nothing held | 15 | `stuck` |
| `change-blocked` | the build tool ended `blocked` (exit 5): it says a fault in another repository stops the change, `blocked.md` its evidence (at most 16 KiB); Forge takes or refuses the claim ([blocked-on-sibling.md](blocked-on-sibling.md)) | 14 or 15 | `company_blocked.sh` |
| `blocked-on-sibling` | a claim taken: `issue.md` drafted, `company.step.check_unavailable` (this reason) and `company.step.blocked` recorded, the step held until `issue:<step>` is rejected or `retry:<step>` approved; what a later run prints for it | 14 | unit `test_a_taken_claim_holds_the_step_on_the_sibling`; `company_blocked.sh` `taken` |
| `blocked-limit` | the change has had two claims taken: the third ends as a stuck build (`blocked:` line, `company.step.claim_refused`), nothing held | 15 | `company_blocked.sh` `limit` |
| `blocked-rejected` | the change's claim naming that sibling was rejected at `issue:`: a new one is refused as `blocked-limit` is | 15 | unit `test_a_rejected_sibling_is_rejected_for_that_change_only`; `company_blocked.sh` `rejected` |
| `blocked-malformed` | `blocked.md` missing (none given, or over 16 KiB), or not of its shape: refused as `blocked-limit` is | 15 | unit `test_blocked_md_not_of_its_shape_is_no_claim`; `company_blocked.sh` `bad`, `big` |
| `siblings-missing`, `siblings-invalid`, `sibling-unknown`, `sibling-issues-closed` | also the reason a claim is refused (the checkout's `forge/siblings.tsv`, as `forge product issue` reads it): refused as `blocked-limit` is | 15 | `company_blocked.sh` `missing`, `invalid`, `unknown`, `closed` |
| `issue-url-invalid` | `decide issue:<step> approved <url>` with a URL that is not `https://github.com/<repo>/issues/<n>` for the claim's repository; nothing written | 1 | unit `test_an_issue_url_names_the_claims_repository_and_a_number`; `company_blocked.sh` `issue` |
| `change-provider-error` | the build tool could not reach the model provider (exit 4): `worker-error:` of a `step-failed` | 15 | `provider` |
| `change-refused-args` | the build tool refused its arguments or the repository copy (exit 2): `worker-error:` of a `step-failed` | 15 | `usage` |
| `change-failed` | the build tool ended with a status that is none of 0, 1, 2, 4: `worker-error:` of a `step-failed` | 15 | none (no stand-in mode ends so) |
| `change-timeout` | the build did not finish inside the worker's deadline (four fifths of `build_timeout_ms`); its group is killed | 15 | `hang` |
| `change-output-overflow` | the build wrote more than the 8 MiB log cap; its group is killed | 15 | none |
| `change-not-started` | the shell for the build could not be started | 15 | none |
| `gate-unknown` | a step's `gate` not in `human_gates`; `decide` about a gate that is neither listed nor `retry:<step id>`; `issue:<step id>` for a step whose last claim does not wait on it (none, already decided, or the step went on) | 1 | unit `test_a_gate_that_is_not_a_human_gate_is_refused`; `check_company.sh` `decide: a gate the manifest does not list is gate-unknown` |
| `budget-missing` | no `budget`, or one of its five numbers absent | 1 | unit `test_a_missing_budget_or_price_table_is_refused` |
| `price-table-missing` | `budget.price_table` absent (manifest); in the run, a table that is not there, unreadable, or does not price the manifest's model | 1 | unit `test_a_missing_budget_or_price_table_is_refused`; run.sh `no price table`, `a price table without the model` |
| `path-invalid` | a path on the command line that is not absolute or has `..`; in `tool.run`, an input outside the execution directory | 2 (1 for an analyst input) | `check_company.sh` `check: a relative path is path-invalid`; run.sh `analyst: an input that escapes ...` |
| `journal-corrupt` | a complete line of `company.journal` that is not the next record | 1 | unit `test_a_seq_gap_is_journal_corrupt_and_replay_stops_there`; run.sh `a corrupt journal` |
| `event-malformed` | a known `company.*` kind with wrong fields (a verdict that is neither word, a count that is not a count, a `cost_micro` that is not a count) | 1 | unit `test_a_known_kind_with_the_wrong_fields_is_event_malformed` |
| `workspace-locked` | another writer holds `<dir>/lock` (a run, or a `decide` in the middle of writing) | 1 | `check_company.sh` `decide: while another writer holds the lock ...`; run.sh `a company directory locked by another writer` |
| `operator-invalid` | the operator file is not there, not JSON, outside its shape (a build ceiling out of range or not a whole number: with `reason:`), inside the company directory, or lacks what a step needs; an analyst with no `analyst_tools` or no entry | 1 | unit `test_an_operator_file_outside_the_shape_is_refused`, `test_an_operator_file_may_name_a_guide_held_to_the_build_path_rule`, `test_an_operator_file_may_set_the_build_ceilings_held_to_forge_builds_ranges`; run.sh `an operator file inside the company directory`, `guide: a relative guide path is operator-invalid`, `limits: an agent_seconds past forge build's range is operator-invalid with its reason ...`, `limits: a jobs that is a string is operator-invalid with its reason ...` |
| `step-dir-missing` | a worker step's `steps/<id>/ev` is not a directory | 1 | run.sh `a step directory that is not there` |
| `tool-not-granted` | an analyst step's tool is not in `granted_tools` | 1 | unit `test_an_unlisted_tool_is_tool_not_granted`; run.sh `analyst: a tool the operator did not grant ...` |
| `argv-malformed` | an analyst's `argv` is not an array of plain strings | 1 | unit `test_an_argv_that_is_not_an_array_of_plain_strings_is_argv_malformed`; run.sh `analyst: an argv with a number ...` |
| `limits-invalid`, `task-type-invalid` | the tool runner (`tool.run`) refuses a deadline outside 2 s to a day, or a task type that is not `tool.run`; the company run cannot send either (it builds the request), so they are reached through the worker directly | worker `failed` | unit `test_the_task_type_is_tool_run_and_nothing_else`; tool_run.sh `a task type other than tool.run ...; a deadline under 2 s ...` |
| `gate-open` | a step waits on a human gate with no decision | 10 | unit `test_a_step_with_an_open_gate_waits`; run.sh `good path: the first run stops at the open gate` |
| `gate-rejected` | nothing else can start and a gate was last decided `rejected` | 11 | unit `test_a_rejected_gate_blocks_and_nothing_behind_it_starts`; run.sh `rejected gate: ...` |
| `budget-exhausted` | a model step is held back by a spent budget | 12 | unit `test_an_exhausted_token_budget_stops_before_any_new_model_step`; run.sh `budget: ...` |
| `check-failed` | the check scored below its total, or the step is held by an earlier failure | 13 | unit `test_a_score_below_the_total_is_check_failed`; run.sh `lying worker: ...` (second run held, `retry:` frees it) |
| `check-unavailable` | no readable score, a check that did not end by itself, wrote too much, a missing `check_guard`, or an earlier such hold | 14 | unit `test_a_pass_with_a_failing_exit_is_unavailable_not_a_pass`; run.sh `audit without a score`, `a check that does not end`, `no check_guard in the workers directory` |
| `usage-invalid` | a build's `usage.jsonl` is a link, a FIFO, a directory, over 16 MiB or unreadable (never followed, never opened when not a regular file); recorded, the step held | 14 | unit `test_a_held_code_names_the_refusal_it_was_recorded_with_and_its_exit`; run.sh `usagelink`, `usagefifo`, `usagebig`, `usagedir` |
| `artifact-invalid` | the artifact is not a regular file beneath its directory or changed under the check; a need is missing or changed (`needs-missing`, `needs-changed`); the contract is missing, unreadable or changed by the build (`contract-missing`, `contract-unreadable`, `contract-changed`) | 14 | unit `test_every_way_an_artifact_is_refused_has_its_reason`; run.sh `a symlink artifact`, `needs changed`, `contract changed by the build` |
| `step-failed` | the step's worker ended without a claim (stuck, a refusal, a deadline), or a stale build would not stop; printed when it happens and again when nothing else can start (the run goes on with the steps that do not need it first) | 15 | unit `test_a_step_that_ended_without_a_claim_is_not_started_again_in_the_same_invocation`, `test_when_nothing_else_can_start_the_answer_is_the_failed_step_and_its_dependent_waits`; run.sh `stuck worker: ...`, `no claim: ...`; the stale arm needs an adapter that ignores `cancel` and is **not reached by a test** |

| `publish-step-not-accepted` | the step is not in the manifest, is not accepted in the journal, or is not a builder or writer step (a `reason:` line says the last) | 1 | `repo_publish.sh` `a step that is no step`, `a step that is not a builder` |
| `publish-not-configured` | the operator file has no `publish` entry for the step | 1 | `repo_publish.sh` `no publish entry for the step` |
| `publish-file-unaccepted` | the entry's `files` names a file Forge did not hash for the step (the accepted artifact `project.cho`, and for a library step `src/<library>.cho` and `tests/<library>_test.cho`), names one twice, names none, or names a library file for which the journal holds no digest | 1 | `repo_publish.sh` `a file the step did not accept`, `files that omit the artifact` |
| `publish-dest-invalid` | a destination that is absolute, has `..` or a dot (except a file the row's `derive.writes` names and the request lists as `derived`, never `.git` or a first `.github`: docs/auto-publish.md section 9) or dash component, an empty component, a character outside `A-Za-z0-9._-/`, is over 256 bytes or is `docs/provenance.md`; or a link or a directory in the checkout where a file goes | 1 | unit `test_dest_refuses_everything_that_leaves_or_hides`; `repo_publish.sh` nine destinations, `a link on the way to the destination` |
| `publish-repo-not-allowed` | `repo` is not on the gate runner's allow-list (and not `alpibrusl/cancho-diff`, `alpibrusl/cancho-gateway` or `alpibrusl/cancho-tools`), or the checkout's `origin` is not that repository on github.com | 1 | `repo_publish.sh` `a repository that is not on the allow-list`, `a checkout whose origin is another repository`, `...the right name on another host` |
| `publish-checkout-invalid` | `checkout` is not an absolute plain path, is not a directory, is not the toplevel of a git repository, has no commit, or is on a branch whose name is not a plain name | 1 | `repo_publish.sh` `a checkout that is not a repository`, `a checkout path with ..`, `a checkout that is a directory inside a repository` |
| `publish-checkout-dirty` | the checkout has a modified or an untracked file | 1 | `repo_publish.sh` `a checkout with a modified file`, `...an untracked file` |
| `publish-branch-invalid` | the branch is not 1 to 100 bytes of `A-Za-z0-9._-/` in components that do not start with a dot or a dash, has `..`, ends in a dot or `.lock` | 1 | unit `test_branch_refuses_what_git_or_a_shell_would_read_otherwise`; `repo_publish.sh` four branches |
| `publish-branch-exists` | a branch of that name exists in the checkout | 1 | `repo_publish.sh` `a branch that exists` |
| `publish-artifact-changed` | the artifact is no longer the file the journal accepted: another digest, another path, a link, unreadable | 1 | `repo_publish.sh` `an artifact edited after acceptance`, `an artifact that became a link` |
| `publish-journal-unreadable` | `company.journal` cannot be read (a corrupt one is `journal-corrupt`) | 1 | `repo_publish.sh` `no journal` |
| `publish-commit-failed` | git could not make the branch, stage or commit (no identity, an ignored path); the branch and the files are undone | 1 | `repo_publish.sh` `a commit git refuses (no identity), undone`, `an ignored destination ... undone` |
| `publish-gate-failed` | the repository is kept by `cancho vcs` and its gate refused the tree of the publish (a `.cho` file of it does not check); the `reason:` ends with the compiler's rule; the branch and the files are undone (`docs/repo-vcs.md` section 7) | 1 | `repo_publish_cancho.sh` `gate: the publish is refused publish-gate-failed`, `gate: undone` |
| `publish-worker-failed` | the publish worker is not there, did not end, or answered what the request did not ask for; or the provenance is over its limit | 1 | `repo_publish.sh` `a workers directory with no repo_publish` |
| `publish-push-not-granted` | `forge company publish` was given a seventh word (`push`): pushing and opening the pull request are a person's act | 1 | `repo_publish.sh` `push is not granted` |
| `retry-step-invalid` | `run` of a retry step (a `repo.change` step of `change_kind` `retry`, section 35): it does not need exactly two steps, one a `repo.change` step that is not a retry and of the retry's repository, the other the `repo.review` step of that change; a `reason:` line says which. Nothing written, not admitted | 1 | unit `test_a_retry_with_one_need_or_three_is_refused_1` and the four after it (`tests/retry_step_test.cho`); `tests/conformance/company_retry.sh` `invalid:` |

Not refusals, so without a tag of their own: `stopped: signal` (exit 16; `kill.sh` `T:` and `E:` cases) and `worker-error: <code>`, the
tool runner's own code (`input-unusable`, `tool-unusable`, `evidence-unwritable`, `tool-timeout`, `tool-output-overflow`,
`tool-cancelled`; section 13; `tool_run.sh`).

## 13. Analyst (tool.run)

An analyst step recomputes a number of the product independently, with a deterministic data tool, and its `check` compares the
two (spec section 4.2 and section 10, the analyst paragraph; forge#41). It runs through the tool runner,
`workers/tool_run.cho` (worker-contract section 12), and uses no model: no spend is read or recorded for it, and it is not held by
a spent budget (it is a non-model step, `company_run`).

**Who names what.** The manifest names an analyst step (`role: analyst`, `task_type: tool.run`, a `check`) and nothing it runs.
The operator file names the rest, for each analyst step by its id:

```json
"analyst_tools": "/opt/cancho-tools/build",
"granted_tools": ["tally", "jsonq"],
"analysts": { "uptime": { "tool": "tally", "argv": ["--field", "2", "--delim", " "], "input": "checks.log" } },
"tool_timeout_ms": 60000
```

`argv` is a JSON array of strings, never shell text (no shell runs the tool); `input` is a file beneath `steps/<id>/ev`, which the
operator puts there (Forge cannot make a directory or decide where the data comes from), and is given to the tool as its last
argument, by absolute path. Before the step is admitted Forge checks these with `tool_task.check`, the same check the runner repeats:
a tool not in `granted_tools` is `tool-not-granted`, a malformed `argv` is `argv-malformed`, an input outside the execution
directory is `path-invalid`, no entry or no `analyst_tools` is `operator-invalid` (each exit 1, nothing admitted).

**What is accepted.** The runner keeps the tool's standard output as `steps/<id>/ev/tool.out` (at most 1 MiB; more is
`tool-output-overflow`, the output cut and marked in `report.json`, and the step fails), and that file is the step's artifact:
hashed beneath its directory as every artifact is, given to the check as its first argument (the execution directory, with
`report.json` and `introspect.json`, as its second), and accepted only on the check's pass. `report.json` records the tool's exit
status and the SHA-256 of the tool's own authority manifest, read from its `introspect` answer; a tool that does not publish one
gets `"source": "unavailable", "sha256": null` and a note, never an invented hash.

**Measured with the real cancho-tools** (2026-10-27). cancho-tools at 154e69a was built with Forge's pinned compiler (972099e;
cancho-tools pins 93613fc, a later revision, for which no compiler binary was at hand; `tally` and `jsonq` build with 972099e
unchanged) into a scratch directory outside this repository; nothing was committed. Run under the tool runner by
`tests/conformance/tool_run.sh` (set `FORGE_CANCHO_TOOLS` to the directory holding the two binaries) against a fixture check log of
four lines `service status latency`:

* `tally --field 2 --delim " " <checks.log>`: `succeeded`, exit 0, `{"total":4,"distinct":2,...,"top":[{"key":"up","count":3},
  {"key":"down","count":1}],...}`; the same bytes twice.
* `jsonq -p /checks <summary.json>`: `succeeded`, `{"pointer":"/checks","kind":"integer","value":4}`.
* The authority manifest hash: the bytes of the `authority` object of each tool's own `introspect` (tally
  `fdf71a63...27ea`, jsonq `588da92e...c8e3`). Those bytes are exactly the tool's `manifests/<tool>.authority.json`, minified (checked
  outside the program), and its `effects` are the ones `cancho authority` at 972099e derives from the same sources (`args`,
  `dir_read`, `err_write`, `file_read`, `fs_read`, `heap`, `io_read`, `io_write`). Note that `introspect` prints the manifest the
  binary embeds (generated by cancho-tools' `scripts/manifest.py` at its own pin, and it says `"compiler":"93613fc..."` whatever
  compiler built it): the hash names that manifest, not a report re-derived at run time.

**What the tools can and cannot compute** (from cancho-tools' README, `tools.toml` and each tool's `introspect`):

* Counts: yes. `tally` counts and ranks distinct lines or one field (`--field N --delim D`), integers only. So "checks", "up" and
  "down" over a whole log are one call each; the check program does the division for an uptime percentage (no tool divides).
* Per service: only if the service and the status are one field of the log (`tally` keys on one field or the whole line; a line
  that also holds a latency is distinct per latency). With the StatusLite line format `service status latency`, a per-service
  uptime needs either a log written with `service:status` as one field or a check that filters first; `seek` can find the lines of
  one service but does not count by field.
* Values from the product's JSON summary: yes, `jsonq` reads one value by RFC 6901 pointer.
* **Percentiles: not available.** None of the eleven tools (`seek`, `list`, `peek`, `jsonq`, `tally`, `hash`, `write`, `replace`,
  `move`, `archive`, `run`) sorts numerically or computes a quantile, a sum or a mean; nothing in cancho-tools' README, docs or
  `tools.toml` mentions percentiles. (cancho-table, a separate repository, aggregates count, sum, min, max, distinct and mean by its
  own account in cancho-tools' `docs/next-tools.md` section 5; no percentile is listed there, and it was not run here.) So in
  StatusLite the latency percentiles stay covered by the hidden audit only, as spec section 10 anticipated, and the report must say so.

**Not done.** forge#41's "Forge re-runs the same query and compares output hashes" is not built: determinism is asserted by the
conformance (the same bytes twice, stand-in and real `tally`), and the step's check judges the output once. A SIGKILL of the
runner or of Forge's group leaves the tool running until it ends by itself (a TERM or INT does not: the runner kills the tool's
group first). The manifest hash is the tool's own self-report, unverified (see worker-contract 12.2).

**When the runner refuses after admission** (the input is not there or not a regular file beneath the directory, the tool cannot be
started, the evidence cannot be written) or stops the tool (its deadline, the 1 MiB cap, a signal), the run prints
`worker-error: <code>` (`input-unusable`, `tool-unusable`, `evidence-unwritable`, `tool-timeout`, `tool-output-overflow`,
`tool-cancelled`) before `refusal: step-failed` (exit 15), and the step's workspace journal records it as a refusal of the tool
task. The operator's `tool_timeout_ms` is the deadline the run is given (the runner's own is four fifths of it).

## 14. What is not measured, and what is not done

Everything above is true of the code as built and of the gate's conformance programs. This is the list of what that does **not** show,
drawn from the review ledger of the build (`.superpowers/sdd/2026-10-27-forge-company-layer/progress.md`) and the task reports.

**Trust limits** (section 2)

* Acceptance assumes a builder that writes nothing outside its execution directory: the build *process* is not confined by Forge (only
  the adapter's arguments are); Cancho Code's own tests running with no `Fs` is the only containment, and it is Cancho Code's.
* A manifest author who is not the operator is not contained: checks are programs of the company directory Forge runs, `company.journal`
  is a file of it, an approved gate can be reused on a product step. The budget's token counts are the build tool's log (section 9).

**Not measured at all**

* **No company has been run with a real model.** No Haiku run, no dollar spent, no wall time, no token count from a real
  `cancho-build`. The builder in every oracle is the real adapter over a stand-in build tool whose `usage.jsonl` lines were written to the
  shape cancho-code's source and tests pin; the price table in the oracle is a toy. Cost figures, the budget's first real overshoot and
  a real model's behaviour under the contract are all unknown.
  *Corrected (2026-10-28):* one company has since been run with a real model (StatusLite, arm A, run 1, Haiku 5.5; its record is
  `statuslite/runs/arm-a-1/` in the StatusLite repository): it stopped on two Forge defects, the fixed `--agent-seconds 30` (now the
  operator file's `agent_seconds`, section 4) and the timed-out agents that outlived their build (below, "Kill and process gaps"). The
  oracles of this repository still use the stand-in only.
* **StatusLite does not exist.** Its repository was not created, and the gate runner's allow-list (`alpibrusl/cancho-forge`, `cancho-hdl`,
  `cancho`, `cancho-ui`) does not name it, so no qa step can report its gate yet.
* **The A/B** (arm A brief only, arm B signatures, arm C semantic contract) has not been run; arm C is not built. The contract path
  is tested for what Forge does (delivery, argument vector, tamper detection), not for whether signatures help a model.
* **Linux x86_64 only.** The user lookup for `decide` reads `/proc/self/environ` (Linux; elsewhere the user is recorded as `unknown`);
  nothing was run on macOS.
* **A process kill is not a power loss.** The journal's sync is the same as for the task journal ([`architecture.md`](architecture.md) 4.8).

**Not built**

* **`repo.publish` as a scheduled step.** Publishing is the verb `forge company publish` (section 15), run by the operator on an accepted
  step. A step of the manifest needs a new role (a seventh), a `Runner` and a change to `next_action`; the verb is the smaller boundary
  and the part that was needed first. The design's `repo.publish` task type (`autonomy.md` section 5) is therefore only half built.
* **A publish is not in the company journal.** The record of what was published is `steps/<id>/pr.md` and the branch in the checkout.
  A `company.step.published` kind would let `status` show it and let a second publish refuse; replay passes over unknown kinds, so it can
  be added later. Without it a second publish of the same step to another branch is allowed.
* **A plan edited by a person is not seen.** The provenance cannot say that an operator changed a worker's plan or output by hand between
  runs, because nothing records it (the cancho-diff run's one such edit was found by reading the plan). The provenance says so in its last
  section. Hashing `plan.json` when a step is admitted and again when it is accepted would let Forge notice.
* **Only files Forge hashed are published.** For a builder step that is `project.cho`; for a library step (`library-steps.md`) also
  `src/<library>.cho` and `tests/<library>_test.cho`, hashed before the check and recorded (`company.step.library`). Any other file a build
  writes is accepted by nothing, so `files` may not name it (`publish-file-unaccepted`). A repository's CI and README are therefore still
  not made by this verb. The audit judges `project.cho`; the library files are the build tool's own transformation of it, checked by the
  tool's generated tests (it formats them and runs them), and Forge records their digests but no check of the company judges them.
  `forge company publish` carries at most three files (the worker refuses a fourth).
* **The origin check is a name check.** The worker reads `git remote get-url origin`; it does not know that the remote is what it says,
  and it does not look at other remotes or at a `url.<base>.insteadOf` rewrite in the checkout's configuration. The checkout is the
  operator's.
* **Not run against a real repository or a real build.** The conformance uses a stand-in build tool and repositories made in the gate.
* **`alpibrusl/cancho-diff` is on the publish list and not on the gate runner's**: the gate runner has no row for it (it has no
* *Added 2026-11-28:* **`alpibrusl/cancho-gateway` and `alpibrusl/cancho-tools` are on the publish list** too: they are the repositories of the pilot company that maintains cancho repositories, whose flows end in a `repo.publish` step (section 27). A publish is still a local branch and commit; the push and the pull request stay a person's. The list should be the registry of `autonomy.md` section 3.
  `scripts/gate.sh`). They should be one list (`autonomy.md` section 3, the registry).
* **Git identity.** The worker has no environment, so the commit uses the checkout's own `user.name` and `user.email`; without them it
  is `publish-commit-failed`.

* **The reviewer role** is not distinct from qa (section 11): no authority-versus-ceiling comparison exists, so the design's goal 5 (a
  reviewer that is not a coder or a gate-runner) is **not met**; the company layer has qa, analyst and the product gate.
* **The writer role** has never been run by a test; none of the design's writer checks (length, sections, links) exists.
* **forge#41's re-run comparison** ("Forge re-runs the same query and compares output hashes") is not built: the analyst's tool is run
  once and its output judged once. Determinism is asserted by the conformance (the same bytes twice) only. The tool's authority-manifest
  hash in `report.json` is the tool's own self-report, unverified.
* **Percentiles are unavailable in cancho-tools**: none of its eleven tools sorts numerically or computes a quantile, a sum or a mean
  (section 13). A StatusLite latency percentile can only be covered by the hidden audit. Per-service counts need `service` and `status`
  in one field of the log.
* **Pre-approved gates.** `decide` records a decision on any gate of the manifest at any time, including before the gated step is
  reachable: the gate is then already approved when the step is, and nobody looks at that step's inputs. (A `retry:<id>` approved *before*
  a failure is recorded but does not count, by design.)
* **The text `status` shows a held step as `ready`** and shows no cost, only tokens; `status format=json` shows the hold, the last failed
  score and the recorded cost (section 5), but neither form prices unpriced spend records (they are listed apart, as `unpriced`).
* **A worker that ends without a claim (exit 15) is not held**: the run goes on with every step that does not need it and is not
  admitted again in that invocation, but the next run admits it again and builds it again, spending again (first, if it is the lowest
  step left). Only a failed or unavailable check holds. A step that fails the same way every time is paid for once per invocation. Also, if a run is killed after a `retry:<id>` approval and before the step records anything new, the
  approval still stands, and the next run rebuilds it: one extra paid try.
* **Relative paths are refused** everywhere (`path-invalid`), by the rule of every Forge verb. A worker step is also refused
  `path-invalid` when a component of a path it is given starts with `-` (the session scratchpad of some agents, for example); `check`
  and `status` accept such a path. Use a plain absolute path such as one under `/tmp/...`.
* **The operator creates `steps/<id>/ev`** by hand for each worker step (no mkdir in the language), and the step's `input` must name the
  `needs-*` files for the builder to find them (Forge appends nothing to the brief).
* **A step id of `.` or `..`** passes the manifest's name rule (a manifest rule is still to be added).
* **A role changed after acceptance** (a builder step edited into a product step) skips the re-verification of its artifact for the steps
  that need it; an edit to `company.json` after a product step was accepted is not noticed (product needs are trusted).
* **A check's environment is `PATH` only**: a check that needs `HOME` or a locale fails or cannot judge.
* **A directory planted at `needs-<id>-<name>`** in an execution directory makes the delivery fail as an I/O error (exit 3), not a tag.
  A file `needs-*` of the worker's own in `ev` is deleted at the next start (those names are Forge's).
* **`forge build` has no `--contract` option**: a contract can only be given by a manifest step (or a direct task).

* **A zero-budget company still runs its first model step**: no pre-check exists and no test covers it (section 9).
* **Smaller gaps from the review ledger**: an environment over 64 KiB makes `decide` record the user as `unknown`; `decide` creates the
  lock file before it checks the manifest and the gate. The score parser's blank skipping ignores `\r`, and its last-`TOTAL`-line rule is
  strict: a later prose line starting with `TOTAL` makes the score unavailable. The qa and reviewer need cases are only partly tested; the
  cycle check's glue (`has_cycle`) is untested on cyclic input; there is no oversize-manifest oracle case; the early oracle skipped output
  checks on an empty expectation (fixed in task 5). (Fixed: a held step now names the refusal it was recorded with, `artifact-invalid` or `usage-invalid`, on every later run.)
  The `event-malformed` tests for the fields of `check_failed`, `admitted` and `gate.decided` records are missing.

**Kill and process gaps** (details in section 10 and [`architecture.md`](architecture.md) 4.4.2)

* A SIGKILL mid-build leaves the supervisor and the build running until the next `run`; mid-qa leaves the gate and mid-analyst the tool until
  they end by themselves (gap G4: cancho has no kill by pid or parent-death signal); a SIGKILL of the check guard leaves the check.
  The qa and analyst cases and the kill between `execution.started` and `execution.accepted` are **not tested**.
* **A build's timed-out agents (statuslite run arm-a-1, defect 2).** Measured there: three `cancho-agent` processes still calling the
  provider 5+ minutes after their build had ended, killed by hand; their late `usage.jsonl` lines were charged to the next build or to
  none, so `max_cost` did not see that spend. The cause, read from cancho-code's source and reproduced with the stand-in (`straggle`):
  the tool's driver (`src/driver.cho`) starts the agent with a plain `exec_spawn` of `/bin/sh -c '<agent> <file> 2><file>.agent.err'`,
  so the shell is in the build's process group and session (`cancho-build` leads both: the adapter starts it with
  `exec_spawn_detached_under`); dash forks for the redirect, so the agent is the shell's child, not the shell; at the agent's deadline
  `process.capture` signals the group the shell leads (none: `ESRCH`) and kills the shell's pid alone. The agent, reparented, runs on
  in the build's group (measured with the stand-in: the left `sleep 76` had `pgid` = `sid` = the build's pid, its parent the
  session's subreaper, the build itself gone). *Fixed here:* the adapter's `supervise.wait` now kills the build's whole group on
  every ending, the build's own exit included (`reap_group`, as the check guard), before it reads `usage.jsonl` and answers, so
  nothing the build left in its group outlives the build, and what it spent until then is in the file Forge reads.
  Tests: `scripts/check_cancho_code.sh` `straggle: what the build left running in its group (sleep 76) was killed when it ended`;
  `tests/conformance/company_run.sh` `a build that leaves a process in its group: accepted, and once the run ends nothing it left is
  running`. **Not fixed (cancho-code's):** while the build still runs, a timed-out agent keeps running and calling the provider beside
  the driver's next attempt, until the build ends; its usage lines land in the build's `usage.jsonl` and are counted, but late. A
  descendant that leaves the group (`setsid`) is still not reached. The fix is the driver's: start the agent as a group leader (or
  `exec` it from the shell) so that the group kill at the agent's deadline reaches it.
* The `step-failed` arm for a stale build that will not stop needs an adapter that ignores `cancel` and **is not reached by a test**; the
  worst case of cancelling a hung adapter is derived from the code (at most ten asks, each call bounded by a 30 s timeout), not measured.
* The window between the step's `execution.started` and its `accepted` record, and a signal that arrives between the last look and the
  close of the claim, are not placed by any test.
* **FIFOs**: a FIFO swapped into place *between* Forge's `dir_stat` and its open still blocks the open; a FIFO named as an analyst's
  input blocks the tool runner until Forge's deadline; the Cancho Code adapter blocks on a FIFO left as `project.cho` until its own
  deadline (an adapter issue, not fixed).
* **Other build-written files in `ev`** (`build.json` read by `build_run`, a gate's `report.json` in `gate_run`, `run.json` and
  `result.json` in the adapter) are still read with a plain open: a link or FIFO planted there by a hostile build that left a
  background process behind can exhaust memory (1 TiB cap) or block Forge while it holds the lock. Only `usage.jsonl`, artifacts and the
  tool `report.json` are read beneath `ev`, without links and capped. Not fixed; routing these through `company_files.read_artifact`
  is the follow-up.
* A tool's `report.json` that is a link, a FIFO or oversize is read as "no claim"; no test plants one.
* A `usage-invalid` run records no spend: tokens spent in it are not counted, an honest tool that leaves a directory or an oversize
  file included (the step is held, so nothing is silently rebuilt).
* The budget's two lags (kill-before-spend, shrinking `usage.jsonl`, section 9) are read from the code, not tested.

**Gate**

`scripts/gate.sh` ends `FAIL` on the machine of this build only because of 3 lines of `scripts/check_procs.sh` (`coreutils: unknown
program 'forgeprobe...'`), identical on the untouched baseline and unrelated to the company layer. *Corrected:* this said the cause was a
`pgrep` name longer than 15 characters. The measured cause is that on this machine `/usr/bin/sleep` and `timeout` are hard links to
the uutils multicall binary, which dispatches on `argv[0]`: the helper's copy named `forgeprobe$$` prints `coreutils: unknown program`
and never runs as a probe. Everything else passes.

## 15. Publishing an accepted artifact (`forge company publish`)

**Status: built and tested against throw-away git repositories (`tests/conformance/repo_publish.sh`, 100 cases, run by `scripts/gate.sh`).
Not run against a real repository, not run with a real model's output, and not a scheduled step.** Design: [`autonomy.md`](autonomy.md)
sections 5 and 6, which asked for this so that nothing a company builds is copied into a repository by hand.

`forge company publish <company-dir> <operator-file> <step id> <branch>` does, for a builder step that is accepted:

1. Checks the request in a fixed order, so two faults are always refused for the same one: the push word, the branch name, the operator
   file's place, the lock, the manifest, the step (accepted, and a builder or writer), the journal, the operator file and its `publish`
   entry for the step, the `files` map, the destination, the repository, the checkout, the trailer.
2. Hashes every file the `files` map names itself, beneath `steps/<id>/ev` with no link followed, and compares it with the digest the
   journal recorded: `project.cho` with the one of `company.step.accepted`, `src/<library>.cho` and `tests/<library>_test.cho` of a library
   step with the ones of the `company.step.library` record before the last acceptance (`publish-artifact-changed`; no record is
   `publish-file-unaccepted`). The first entry of the map is the worker's main file and the others travel as its `more`; the worker hashes
   every file again when it copies it, and a file that does not match undoes the branch. The provenance lists each file with its digest
   (a `## Files` section) when there is more than one.
3. Builds the provenance (`docs/provenance.md`) from the journal: the artifact digest, how many times the step was started, the tokens and
   the cost Forge recorded, the last failed check, every decision a person recorded with the gate, the user and the reason, and a section
   that says what the journal does not record. The same journal gives the same bytes. A recorded reason is written on one line with its
   backticks and control bytes replaced.
4. Starts the worker `repo_publish` beneath the operator's `workers` directory with one JSON request. The worker checks everything again
   (it trusts no caller), then: the checkout is the toplevel of a git repository with a commit whose `origin` is the allow-listed
   repository on github.com (`https://github.com/<repo>[.git]` or `git@github.com:<repo>[.git]`), with nothing modified or untracked,
   without a branch of that name, and with no link or directory where a file goes; it creates the branch, writes the artifact and the
   provenance, stages exactly those two paths, commits with the message on standard input (hooks off, no signing, so the checkout's hooks
   never run), and goes back to the branch (or the commit) the checkout was on. A failure after the branch was made is undone: reset, the
   files this publish added removed, back to the first branch, the new branch deleted. The checkout was clean when it began, so nothing
   of the operator's is lost.
5. Writes `steps/<id>/pr.md` (the title on the first line, a blank line, the body) beneath the step's directory without writing through a
   link, and prints `published:`, `commit:`, `pr:` and the text.

The commit message is a subject line, two lines of body and, when the operator file has `commit_trailer`, a blank line and that line.

**What it does not do.** It does not push and does not open the pull request: both leave the machine, and Forge's rule is that a network
act is a separately granted, human-gated one. Asked to (`push` as a seventh word) it refuses `publish-push-not-granted`. It does not
change the company journal: a publish is not recorded in it (see section 14).

**Authority.** The forge binary's report (`docs/authority.txt`) is unchanged: the verb uses rows the binary already held. The worker's is
`docs/authority-repo-publish.txt`: `Exec` narrowed to `/bin/sh` (git runs through it), the file system for the checkout, the artifact and
the evidence, a clock, standard input and output; no network, no command line, no signals, no foreign code. `scripts/gate.sh` compares it
with the checked-in file.

## 16. `repo.change`: a change request on an existing repository (slice 1 of [`company-lifecycle.md`](company-lifecycle.md))

**Status: built and tested with a stand-in build tool** (`tests/conformance/company_change.sh`, unit tests; all run by `scripts/gate.sh`).
**Not run with the real `cancho-build --repo`, not run with a model, and not run against a real repository.** Slice 1 of the design:
no change records, no flows, no clock, no publish of a patch, no deploy.

**Manifest.** Root `repos`: an optional array of at most 64 closed objects `{"id", "kind"}`. `id` is a name as a step id is (no dot
name); `kind` is `library`, `program` or `service` (`repo-kind-invalid`); an id twice is `repo-duplicate`. A step may carry two more
optional keys. `repo` (an id of `repos`, `repo-unknown`) and `change_kind` (`bug`, `feature`, `refactor`, `rename`: the values of
`cancho-build --kind`; and `retry`, section 35; `repo-change-kind-invalid`). The builder role offers a second task type, `repo.change`; the step's `input` is the
change-request text. A `repo.change` step needs a `repo` (`repo-required`) and a `check` (`check-missing`, as any builder step), and
takes no `contract` or `library`; `repo` and `change_kind` on any other task type are `repo-task-invalid`. A manifest with no `repos`
is valid and read exactly as before.

**Operator file.** `repos.<id>` = `{kind, checkout, compiler_rev, publish_allow, max_patch_files, max_patch_lines}` and optionally
`slug`, `branch`, `pins` (`.cancho-rev`, `cancho.toml` and/or `cancho.toml=<version>`; default `.cancho-rev`) and `publish_deny`. `checkout` is an absolute path
by `gate_task.path_ok`'s rule, `compiler_rev` 40 lower-case hex, the patterns relative paths of letters, digits and `_-./*` with no `..`
(`*` any run inside a component, a whole component `**` any number of components), `max_patch_files` 1 to 64, `max_patch_lines` 1 to
100000. `vcs` is `git` (also when absent) or `cancho`, a repository kept by `cancho vcs`: then the operator file's `checker` must be an absolute path to a file named `cancho`, which the tasks start by that name (`docs/repo-vcs.md` section 7). 100000. Any other key (the autonomy registry's `gate` and `policy` included) is `operator-invalid`, with a `reason:` line.

**Patch bounds** (`src/patch_check.cho`, pure): Forge reads `change.patch` itself and answers `patch-kind-invalid`, then
`patch-path-denied`, then `patch-too-large`. The patch is `diff -ruN base tree` (`--- base/<path>`, `+++ tree/<path>`); hunk bodies are
counted by their headers so a header-looking line inside a hunk is data.

**Decisions where the design document and the code differ.** (1) `change_kind` is a new optional step key: the design names no source
for `--kind`, and the tool's default (`feature`) would force a test on a bug fix the operator may not want. (2) The tags `repo-required`,
`repo-task-invalid` and `repo-change-kind-invalid` are new; the design gives the two manifest-shape tests no tag.

**The step.** `forge company run` starts a `repo.change` step like a builder's: the same refusals that write nothing (`check-missing`,
`step-dir-missing`, `operator-invalid` for an operator file without `tools`, `checker` or `agent`), plus `repo-unconfigured` (no `repos` row
for the step's repository) and `repo-kind-mismatch` (the row's `kind` is not the manifest's); then the needs are verified (not delivered),
`company.step.admitted` is written, the step's `input` is written decoded to `steps/<id>/ev/change.txt`, and the **change worker**
(`workers/repo_change.cho`, in the operator's `workers` directory beside `cancho_code`, `gate_runner`, `check_guard`, `tool_run` and
`repo_publish`) is run with a deadline of `build_timeout_ms`. The worker, in order:

1. asks the checkout for HEAD, its tree and whether it is clean (`git rev-parse`, `git status`): `repo-unusable`, `repo-checkout-dirty`;
2. copies the checkout's **tracked** files (`git ls-files`, `tar`; no `.git`) twice, to `ev/base` (given to the build tool) and `ev/fresh`
   (nobody touches it; the check applies the patch to a copy of it, as the design's "second copy"). The checkout is never an argument of the
   build tool, and the worker runs nothing but those read-only git commands against it;
3. reads each pin of `ev/base` (the row's `pins`): `.cancho-rev` must hold the row's `compiler_rev`; `cancho.toml` must hold it on its
   first `cancho = "..."` line; `cancho.toml=<version>` must hold exactly that version on that line (a repository of a released
   compiler writes `cancho = "0.1.1"`). Anything else is `repo-pin-mismatch`, and nothing is built. **A version pin is the operator's
   statement** that the version is `compiler_rev`: Forge looks it up nowhere. What ties the two afterwards is the compiler, which
   refuses a project file naming another version than its own (not measured here: the conformance build tool is a stand-in);
4. runs `cancho-build --repo ev/base --change ev/change.txt --kind K --checker C --work ev/work --agent 'A' --provider P --model M` (plus
   `--attempts` and `--agent-seconds` when the operator file sets `attempts` and `agent_seconds`) in a process group of its own, killed at
   its deadline. The agent command is held to a closed character set (`repo_task.agent_ok`) because it goes between quotes in a shell
   text; the request text never does (it is a file);
5. takes `ev/work/change.patch` out as a regular file of its own (`patch-missing` for none or a link) with `usage.jsonl`, asks the checkout for
   its state again (`repo-checkout-changed` for any difference), and applies the patch to `ev/fresh` with `patch --dry-run`
   (`patch-not-applicable`).

Forge then records the build's spend (whatever the ending), reads `change.patch` itself (a regular file of at most 16 MiB, like any artifact),
and bounds it with `patch_check` against the row (`patch-kind-invalid`, `patch-path-denied`, `patch-too-large`; a patch the worker found not
applicable is bounded first, so a rename is named a rename); appends `company.step.change` (`repo`, `base`, `tree`, `patch_sha256`, `files`,
`added`; replay checks the shape, an older Forge skips it) and runs the step's `check` with the patch and the execution directory as its
arguments. The check is the operator's program: it should apply the patch to a copy of `ev/fresh`, run the repository's gate (and the
held-out audit) and print `TOTAL a/b`. Acceptance is unchanged (`a == b`, `b > 0`, Forge ran it); the artifact is `change.patch`.

**What holds and what fails.** A refusal about the repository or the patch (`repo-unusable`, `repo-checkout-dirty`, `repo-checkout-changed`,
`repo-pin-mismatch`, `patch-missing`, `patch-not-applicable`, `patch-kind-invalid`, `patch-path-denied`, `patch-too-large`) is recorded as
`company.step.check_unavailable` with that tag and **holds** the step (exit 14); a later run prints `change-refused` and starts nothing until
`retry:<id>` is approved. A build that ends without a claim (`change-stuck`, `change-provider-error`, `change-refused-args`, `change-timeout`,
`change-output-overflow`, `change-failed`, `change-not-started`) is `step-failed` with `worker-error: <code>`, exit 15, nothing held, as a
build's. A build that ends `blocked` (`change-blocked`: the tool says a fault in another repository stops the change) is a claim Forge
takes, holding the step on the sibling (`blocked-on-sibling`, exit 14, the `issue:<id>` gate), or refuses, ending it as `change-stuck`
does ([blocked-on-sibling.md](blocked-on-sibling.md)). A patch the check scores below full is `check-failed` as ever (the lying worker). The worker is a task of the step's workspace
(`steps/<id>/journal.jsonl`, task ids `change-n`) and is never retried by itself: a change spends tokens.

**The checkout is written by nothing here.** `forge company publish` stays the only verb that writes a checkout and it does not take a change
step (`publish-step-not-accepted`); it never pushes. Applying an accepted patch is a person's `git apply` until slice 2.

**Authority.** The forge binary's report (`docs/authority.txt`) is unchanged. The worker's is `docs/authority-repo-change.txt`: the gate
runner's rows plus `fs_read`, `dir_read` and `file_read` (the pin files and the patch are read to be hashed), `Exec` narrowed to `/bin/sh`, a
clock; no network, no signals, no command line. `scripts/gate.sh` compares it with the checked-in file.

**Deferred from the slice, said plainly.** *Audit never shrinks* (`audit-shrank`, `audit/regress/`) is slice 3 of the design and is not built:
nothing records or compares an audit's `b`. *Scope file:* the design has Forge write `ev/scope.txt` for the worker; the real tool's scope is
fixed in the tool (`src/**.cho`, `tests/**.cho`), so Forge enforces the row's patterns on the result and writes no `scope.txt`. *Branch:* a
row's `branch` is accepted and recorded nowhere; the base is the checkout's HEAD. *Kill and resume:* a Forge killed mid-change leaves the
step admitted and not accepted and the next run admits it again (tested), but the change worker has no supervisor: the build it started may
still be running and is not reaped (the stand-in test kills it by hand). *`repo-checkout-changed`* is compared by the worker at the end of
the build, not by Forge from outside; Forge cannot run git. Not measured: whether a model can write such a patch (M-1 of the design).

**More decisions where the design and the code differ.** (3) The throw-away copy is made with `git ls-files` and `tar`, not a git checkout, as
cancho-code's `--repo` copies with `tar` (its `docs/repo-patch.md`). (4) The patch has `base/` and `tree/` prefixes (`diff -ruN base tree`),
not `a/` and `b/`; `patch_check` requires them. (5) The check receives the patch and `ev`, not a second copy it makes itself: `ev/fresh` is
that copy. (6) `repo-unconfigured` and `repo-kind-mismatch` are found when the step starts, not at `forge company check`, which never reads the
operator file. (7) `compiler_rev` is compared with the pin file of the copy at the base commit by the worker, which holds the file text.

## 17. Change requests: `company.change.*` and `forge company change add` (slice 2, part A, of [`company-lifecycle.md`](company-lifecycle.md))

**Status: built and tested, no model, no network.** Unit tests `tests/company_change_test.cho`; end to end `tests/conformance/company_change_add.sh`
(run by `scripts/gate.sh`). This is the first part of slice 2 of the design: the change *records*, the verb that proposes one, and the `admit:`
gate. **Not built from slice 2:** `flows` and derived steps, the provisioner, intake of issues from files, the patch publish, `change-duplicate`,
`change-rate-limited` and `change-base-unknown`. *(Later built: flows and derived steps, section 18; the provisioner, 20; the publish, 21;
`change-rate-limited`, 24; intake of issues from a file and `change-duplicate`, 30. `change-base-unknown` is still not built.)* A change in this part is a recorded, gated request that nothing yet turns into work.

**Records.** `company.change.proposed` (the record's `task` is the change id; `repo`, `ckind`, `source_type`, `source_ref`, `title`, `body_sha256`,
`body_bytes`, `justification`) and `company.change.admitted` (the id only). Replay shapes both and keeps a state per id: *proposed*, *admitted*,
*rejected*. A second `proposed` for one id, or an `admitted` for an id that is not proposed, is `event-malformed`. An older Forge skips both kinds
and so silently ignores the changes (stated in the design, section 4.1). `status format=json` gains `"changes": {"proposed", "admitted", "rejected"}`
when the journal holds any change, and is unchanged when it holds none.

**The gate.** `admit:<change id>` is a gate of its own family beside `retry:<step id>`. `forge company decide <dir> admit:chg-0002 approved <reason...>`
moves a *proposed* change to admitted, `rejected` to rejected. It exists only while the change is proposed: for an unknown, an admitted or a
rejected change the verb answers `gate-unknown` and writes nothing, and replay ignores a decision recorded before the change was proposed or after it
was decided. Only a decision after the thing it decides counts, so a stale approval has nothing to find (design, section 4.1; the existing
`human_gates` are not changed by this).

**The verb.** `forge company change add <company-dir> repo=<id> kind=<kind> justification=<word> title=<text> file=<abs path>`: five `NAME=value`
arguments in any order, each once (anything else is bad usage, exit 2; a relative `file` is `path-invalid`, exit 2). It takes the writer lock and
replays the journal as `decide` does. Refusals, exit 1 and nothing written: `repo-unknown` (the manifest's `repos` does not list it),
`change-kind-invalid`, `change-justification-missing`, `change-malformed` (title, or a request file that cannot be read or is empty),
`change-too-large` (over 16 KiB). The id is `chg-NNNN`, one past the number of changes in the journal, never from the source. The request text is
copied to `changes/<id>.txt` **before** the journal is touched (an I/O error is exit 3; a stray request file with no record is harmless), and the
journal holds its SHA-256 and byte length, never the text. The source is `operator`, its reference the OS user as `decide` records it. A `bug` and a
`compiler-bump` are admitted by the act (a second record in the same write); a `feature` and a `feedback` stay proposed until an `admit:` decision.
An optional `url=<issue URL>` (section 30) names the GitHub issue the change answers: a URL not of the form `https://github.com/<owner>/<name>/issues/<n>`
is `change-malformed`, a URL some change already holds is `change-duplicate`, and the record gains the field `issue` (the source stays `operator` and
admission is unchanged), so that `forge company intake` does not file that issue again.
Justification by kind: `bug` `defect`; `compiler-bump` `maintenance`; `feature` and `feedback` `operator` or `goal:<id>` (`goals.json` does not
exist yet, so only the shape of the id is checked).

**Authority.** No new capability: the verb holds the rows of `decide` (`fs_read`, `fs_write`, `file_read`, `file_write`, `io_write`);
`docs/authority.txt` is unchanged.

**Where the design and the code differ.** (1) The request is `changes/<id>.txt`, not `changes/<id>/body.txt`: Forge cannot make a directory, so
`changes/` is the operator's, made once, as `steps/<id>/ev` is. (2) The record has no `base` and no `at`: `base` needs the checkout and a git call
the verb does not hold (the `repo.change` worker already records the base it built on, `company.step.change`), and `at` belongs to the clock of
slice 4. Records written now therefore count, as the design says of older ones, as outside every window. (3) There is no `company.change.rejected`
record: a rejection is the `admit:` decision itself, and replay derives the state. (4) The record's kind is `ckind` because `kind` is the journal's
own field. Not measured: nothing about a model.

## 18. Flows: named templates of steps (slice 2, part B1, of [`company-lifecycle.md`](company-lifecycle.md))

**Status: manifest shape and accessors built and tested; nothing runs a flow yet.** Unit tests `tests/company_flow_test.cho`; `flow-unknown` in
`tests/conformance/company_change_add.sh`. Derived steps (`<change id>.<template id>`, a pure function of manifest and journal), the runner for
them and the provisioner that makes their `steps/<id>/ev` are sections 19 and 20; in this part alone a change turns into no work.

**Manifest.** Root `flows`: an optional object of at most 16 flows, each a name (as a step id is) and an array of 1 to 16 steps in the shape of
`steps` (an empty array, a name that is not a name or an array that is not an array is `manifest-malformed`). A flow step is held to the rules of a
manifest step with its own ids: role, task type, `check`, `gate`, `contract` / `library`, ids unique **within the flow** (two flows, or a flow and
`steps`, may use one id), `needs` among the flow's own steps and no ring (`step-cycle`), plus: more than 16 steps `flow-too-long`; a `repo` key
`flow-repo-forbidden` (a derived `repo.change` step takes the repository of its change, so the template names none; a `repo.change` flow step needs
a `check`, not a `repo`); a `needs` entry that is no step of the same flow `flow-needs-foreign`. A manifest with no `flows` is read exactly as before.

**`change add`.** A manifest that declares `flows` must have the flow named after the kind of every change it takes (`bug`, `feature`,
`compiler-bump`, `feedback`): otherwise `flow-unknown`, exit 1, nothing written. A manifest with no `flows` still takes changes (part A), which
nothing yet acts on.

**Accessors** (`company_manifest`): `flow_count`, `flow_name_at`, `flow_index`, `flow_step_count`, `flow_step_at` (a `Step`, read with the ordinary
`step_*` readers). **Where the design and the code differ:** the design makes `flow-unknown` a manifest-time refusal; a manifest cannot know the
kinds its changes will have, so the check is made when a change is taken, and only for manifests that opted in with `flows`.

## 19. Derived steps (slice 2, part B2, of [`company-lifecycle.md`](company-lifecycle.md))

**Status: built and tested, no model.** Unit tests `tests/company_derive_test.cho`, `tests/company_change_test.cho`; `tests/conformance/company_derive.sh`
(`status` and `decide`); a derived `repo.change` step run by the real change worker with the stand-in build tool in `tests/conformance/company_change.sh`
(`derived:` cases). The directory a derived step needs is made by the provisioner (section 20). Not measured: anything about a model.

**What is derived.** For every change the journal holds in the state *admitted* (never a proposed or rejected one), the steps of the flow named after its
kind, if the manifest has one (a manifest that has none for that kind derives nothing for it; `change add` refuses such a change when the manifest declares
`flows`, but a flow removed later is not an error). A derived step is a pure function of the manifest, the journal and the change's request file; nothing
about it is stored, and removing nothing from the journal removes none of them.

| field | value |
|---|---|
| `id` | `<change id>.<template step id>`, for example `chg-0007.fix` (also its directory `steps/chg-0007.fix` and its retry gate `retry:chg-0007.fix`) |
| `needs` | the template's, each prefixed the same way, so a derived step needs only steps of its own change |
| `input` | a `repo.change` step: the request, framed; any other step: the template's own |
| `repo` | a `repo.change` step: the change's repository (`repo` in the journal's `company.change.proposed`) |
| `change_kind` | the template's, else the change's kind when it is `bug` or `feature` |
| `role`, `task_type`, `check`, `contract`, `library`, `gate` | the template's |

**The frame** (design section 4.4). The request is text from outside the company, so a `repo.change` step's input is a fixed preamble saying so, then
a line `=== REQUEST ===` (*added 2026-11-26*: the build tool selects code by the names in what follows it, so the preamble's own words, "data" and
"output" among them, name no declaration of the repository), then `title: <title>`, then the body of `changes/<id>.txt`, cut with a marker (`\n[cut]`) until it fits the manifest's 16 KiB text limit *as escaped*. It is a
mitigation and not a control: the check, the audit, the gate and the path bounds do not read it, and a model can still follow text that looks like an
instruction (design section 4.4; the builder has no tools today).

**Numbering and the verbs.** The manifest's own steps come first, then the derived ones in change order and flow order; one run uses one numbering
(`company_manifest.extend`, a second text and tape inside the manifest). `status`, `decide` and `run` derive after they parse the manifest and read the
journal (`company_derive.load`): `status format=json` lists the derived steps with the others; `decide` knows their gates and `retry:<derived id>`
(and `gate-unknown` for any other); `run` runs them as it runs any step, the same refusals, the same acceptance, the same budget. A journal that cannot be
read or replayed derives nothing and the verb reports it as it always did. An admitted change cannot appear while a run holds the lock, so the
derivation is made once per invocation. `publish` does not derive: a derived step is not published (slice 2, later).

**Refusals** (exit 1, nothing written): `change-body-missing` (an admitted change whose request file is not there: put it back or the company
cannot be read), `derived-steps-too-many` (manifest steps and derived steps pass 2,048), `derived-steps-invalid` (a defect of Forge).

**The bound** (`company_manifest.max_all_steps`, 2,048; 256 until 2026-12-15). Every admitted change keeps its derived steps, finished or not,
so the bound is how many changes a company holds: about 290 at seven steps a change. The manifest's own steps keep their 256 (`max_steps`);
only the sum is 2,048. It was 256 for both, and the cancho-tools company stood at 221 after 44 changes, so the two steps of section 45 could not be
added to its flow. Measured 2026-12-15 on a copy of that company (its journal of 812 records and its 44 changes) filled with 248 more `bug` changes
to 2,045 steps, `forge company status`, three runs: 3.0 to 3.2 s (0.04 s at today's 308 steps), 2.9 s of it with the passed-over walk of
section 41 left out, and 24 to 26 s with that walk as it was. Derived text is at most 16 KiB a step (`max_text`), 32 MiB at the bound.
**What a full company does** is unchanged: the change that passes the bound is admitted, and every verb that derives then refuses the company
(`derived-steps-too-many`, measured). It reached that at 256 without a warning; it is now further off, not handled.

**Where the design and the code differ.** (1) The request is read from `changes/<id>.txt` at each invocation, not once at admission: replacing the
file changes the next derivation, as editing `company.json` changes the steps. The journal holds the file's SHA-256 but nothing compares it yet; a
check that the file is the one proposed is open (it is the retention work of design section 4.4). (2) A change whose flow has been removed derives no
step instead of being refused. (3) The company ends when every step, derived included, is accepted; a change admitted later reopens a company that
said `done`.

## 20. The provisioner (slice 2, part B3, of [`company-lifecycle.md`](company-lifecycle.md))

**Status: built and tested, no model** (`derived:` cases of `tests/conformance/company_change.sh`). A worker step needs `steps/<id>/ev` (`step-dir-missing`
otherwise, section 14), and the operator cannot have made it for a step that did not exist when they prepared the company. So when `forge company run`
is about to start a **derived** step and its `ev` directory is not there, Forge makes `steps/<id>` and `steps/<id>/ev` (`src/company_provision.cho`):
one `mkdirat` per directory (`dir_mkdir`, mode 0755 under the umask), beneath the `steps/` directory the operator made, never through a link and
never replacing anything. A step of the manifest's own is never provisioned: its absence is `step-dir-missing` as before. `steps/` itself is the
operator's too; without it there is no work directory to make anything in.

**What it can and cannot do.** It holds `dir_write` and nothing else (forge already holds `dir_write`: `docs/authority.txt` is **unchanged**). A name
at `steps/<id>` that is a file or a link is left as it is and the step is `step-dir-missing`: Forge neither replaces nor follows it. The step id is a
name the manifest and the derivation checked (letters, digits, `-`, `_`, `.`, no leading dot, no `..`), one path component, which `dir_mkdir`
checks again. A directory it made stays when the step fails or is killed, and is reused by the next run (`EEXIST` on a directory is fine).

**Where the design and the code differ.** The design (section 3) proposed `Exec /bin/mkdir` narrowed to one program, "whether that is acceptable is a
design choice for that slice", and this document's author had found no `mkdir` in the language. Edition 9 of the compiler has `dir_mkdir`
(cancho #595), already in the pinned revision, so the provisioner uses it: a strictly smaller authority (no program started, no `Exec` row) for the
same effect. The `Exec` option is not taken and `docs/authority.txt` is not touched.

## 21. Publishing an accepted patch (slice 2, part C, of [`company-lifecycle.md`](company-lifecycle.md))

**Status: built and tested** (`tests/conformance/company_change.sh`, the `publish:` cases; unit tests `tests/patch_apply_test.cho`, `tests/patch_check_test.cho`),
with the stand-in build tool and throw-away git repositories. Not run against a real repository or with a model.

`forge company publish <company-dir> <operator-file> <step id> <branch>` takes a **`repo.change` step** that is accepted (it used to refuse one with
`publish-step-not-accepted`). Nothing about the command line changes. The step's repository is the manifest's; the operator file's **`repos.<id>` row**
says where it goes: `checkout` and a **`slug`** (new, required for a publish: the `owner/name` the checkout's `origin` must be on github.com; without it
`publish-not-configured`). The row's `publish_allow`, `publish_deny` and bounds are applied to the patch **again** (`patch-kind-invalid`,
`patch-path-denied`, `patch-too-large`), and the patch is read and hashed again against the digest the journal accepted it with
(`publish-artifact-changed`). Forge then lists the files the patch touches, takes the **base commit** from the step's `company.step.change` record, writes
a provenance (the ordinary one plus a `## Change` section with the repository, the base commit, the patch's digest and the files) and a commit message,
and asks the same worker as a file publish (`workers/repo_publish.cho`) with a request that carries `patch_base`.

**The worker** (patch mode, when the request has `patch_base`): checks the checkout as for a file publish and, besides, that `HEAD` **is** the base commit
(`patch-base-stale`); makes the branch `<branch>`; **applies the patch itself, in cancho** (`src/patch_apply.cho`, no `patch` and no other program):
for each file of the patch, which must be one of the files Forge named and each of those must be in the patch, it reads the file beneath the checkout
with no link followed, applies the hunks strictly (exactly where the header says, every context and removed line byte for byte; a creation only over an
empty or absent file) and writes it back; then it writes the provenance to `docs/provenance/<step id>.md` (one file per step, the file publish's
`docs/provenance.md` is left alone), stages exactly the patch's files and the provenance, commits with hooks off and no signing, goes back to the branch
the checkout was on, and answers with the commit. A hunk that does not apply, a file the request did not name, or a patch that deletes a file is
`patch-not-applicable`, and everything is undone as for a file publish (reset, the files this publish added removed, the branch deleted). `steps/<id>/pr.md`
is written as ever; nothing is pushed (`publish-push-not-granted`).

**What external programs remain.** `git`, through `/bin/sh`, for the checkout's checks, the branch, the commit and the undo: unchanged from the file publish.
The patch itself is applied in cancho, so this part added **no** program to the worker and `docs/authority-repo-publish.txt` and `docs/authority.txt` are
unchanged.

**Where the design and the code differ.** (1) Design section 4.2: a base that moved is re-derived once (`patch-base-stale` brings the change back to
`building`) and the gate and audit run again on the current tip. Here a moved base is the refusal `patch-base-stale` and nothing more: no re-derivation, no
re-run, and the person decides (the change goes back to `building` by a `retry:` as any held step does). (2) The provenance is one file per **step**
(`docs/provenance/<step id>.md`; a derived step's id starts with its change id), not per change. (3) Publication is by the existing verb and the branch
name the person gives, not `forge/<change id>` by rule. (4) A patch that deletes a file is not published.

## 22. The day: `now=` and `company.clock.set` (slice 4, part A, of [`company-lifecycle.md`](company-lifecycle.md))

**Status: built and tested, no model** (`tests/company_time_test.cho`, `tests/company_change_test.cho`, the `now=` cases of `tests/conformance/company_change_add.sh`
and `company_change.sh`). Nothing reads a limit from the day yet: the rolling and per-change budget and the intake limits (slice 4, parts B and C) will.

Forge reads no clock (`intents.md` section 5): a journal replays as a pure function of its file, so a verb that needs the date is **given** it. `forge company
run <dir> <operator-file> [now=YYYY-MM-DD]`, `forge company change add <dir> repo=.. kind=.. justification=.. title=.. file=.. [now=YYYY-MM-DD]` and `forge
company decide <dir> <gate> <verdict> [now=YYYY-MM-DD] <reason...>` take it (for `decide` right after the verdict, so a reason is never mistaken for it: a
word `now=...` there is always the day, and a day with no reason is usage, exit 2). A date is `YYYY-MM-DD` of the calendar, years 2000 to 9999 (`company_time.day_of`;
a day number is never 0, so 0 means "no date"); anything else is `clock-invalid`, exit 1, nothing written.

When `now=` is **later** than the last day the journal holds, the verb writes one `company.clock.set` record (`task` "clock", `at` the date) **before** its own
record(s), in the same write for `change add` and `decide`, and as a write of its own at the start of a `run` (`company_clock.mark`, the lock held). The same day
again writes nothing; an **earlier** one is `clock-went-back`, exit 1, nothing written. Replay keeps the last day (`company_state.last_day`); a clock record whose date
is not one of the calendar or is earlier than the last is `event-malformed`. `status format=json` shows `"clock"` when the journal holds a day. Records written before
this feature, or by a verb not given `now=`, belong to the day of the record before them, or to no day at all: they count in no window.

**Where the design and the code differ.** The design (section 2.2) writes the day as `at` **into every record** an invocation appends. Here one `company.clock.set` record
says what day it is for the records after it. The information is the same (replay knows the day of every record), and no record builder or runner function had to be
changed: the runner appends records from some thirty places. A consequence: two invocations on the same day leave one marker, not one `at` each. Whether Forge may read the
clock itself is still open question 6, and this keeps the answer no.

## 23. The rolling and per-change budget (slice 4, part B, of [`company-lifecycle.md`](company-lifecycle.md))

**Status: built and tested, no model** (`tests/company_caps_test.cho`; the `caps:` cases of `tests/conformance/company_change.sh`). Not measured: what a real change costs
(M-2 of the design) and so what a sensible `per_change` default is.

The manifest's `budget` gains two optional closed objects, beside the lifetime keys, which stay required and stay the hard stop:

```json
"budget": { "input": ..., "output": ..., "cache_write": ..., "cache_read": ..., "max_cost": 2, "price_table": "prices.json",
            "rolling":    { "days": 30, "max_cost": 40 },
            "per_change": { "max_cost": 3, "max_attempts": 6 } }
```

`rolling` needs both keys (`days` 1 to 3660, `max_cost` whole dollars); `per_change` needs at least one of `max_cost` (whole dollars; `0` is a cap of nothing) and
`max_attempts` (1 to 1000). Anything else is `manifest-malformed`, an extra key `manifest-unknown-field`. A manifest with neither is read exactly as before.

**A ceiling in cents (added 2026-12-07, slice B3 of `docs/tick.md`).** In `rolling` and in `per_change`, `max_cents` (whole cents, 0 or more) may stand in place
of `max_cost`, so `docs/always-on.md`'s D3 can be written:

```json
"rolling": { "days": 7, "max_cents": 500 }, "per_change": { "max_cents": 50 }
```

- **Only one of the two.** Both `max_cost` and `max_cents` in one object is `manifest-malformed`. So is a `max_cents` that is not a whole number of 0 or more.
- **Stored in cents.** The manifest keeps both caps in cents (`max_cost` times 100) and the run compares them as micro-dollars, as before. A cap in dollars means
  exactly what it meant.
- **Tested.** The unit tests (`tests/company_caps_test.cho`) cover the arithmetic. End to end (the `caps:` cases of `tests/conformance/company_change.sh`), a cap
  of 0 cents holds, per change and rolling. The stand-in agent records no spend, so no run there reaches a cap of some cents.

**Checked where the lifetime cap is: before a model step starts** (`company_run.next_action`), so a running step can pass a cap by one step, as it can the lifetime one.
- **Rolling.** The cost recorded on the `days` days up to and including the journal's last day (`company.clock.set`, section 22) may not reach `max_cost`: at or over it
  every model step is held, `refusal: budget-exhausted`, `window: rolling`, exit 12. A spend record written before any day is in **no** window (it still counts in the
  lifetime cap), and a journal with no day has no window at all, so the cap never fires: a company that wants a rolling cap runs with `now=`.
- **Per change.** The steps of a change are its derived steps (`chg-0007.*`). Their recorded cost may not reach `per_change.max_cost` (`refusal: budget-exhausted`,
  `window: change`, `change: chg-0007`), and their model steps may be admitted at most `per_change.max_attempts` times in all, retries included (`refusal: `
  `change-attempts-exhausted`, `change: chg-0007`). A change at its cap holds **only its own** model steps: the run goes on with every other step, and ends with the exit
  (12) of a spent budget only when nothing else can start. A step of the manifest's own is under neither cap.
- The lifetime budget is judged first, then the rolling cap, then the change's. Which one stopped the run is in the `window:` line.

Replay keeps three ledgers for this, in `company_state`: the cost on each day, the cost of each change, and the admissions of each change.

**Not covered**, as in the design (section 2.3): hosting and any recurring cost of a running service are not tokens and are not counted. **Where the design and the code differ:**
(1) a change held by its cap goes to the `held` state of the design only in the sense that its model steps are not started; no record says so and `retry:` does not free it
(*corrected 2026-12-08*: `waiting` lists it as `cap:<change>`, and `forge company decide <dir> cap:<change> approved` lets it start once more, that change only:
[`cap-waiting.md`](cap-waiting.md); raising the cap in the manifest still raises it for every change). (2) A change whose cap is a cost of `0` can never start a model step.

## 24. Intake limits: `intake` and `change-rate-limited` (slice 4, part C, of [`company-lifecycle.md`](company-lifecycle.md))

**Status: built and tested, no model** (`tests/company_intake_test.cho`; the `intake:` cases of `tests/conformance/company_change_add.sh`). It limits what a flood of change
requests can cost in attention (design section 4.4); today the only source is the operator's own `change add`, so the limits are not yet a defence against anything but a
script that adds changes in a loop. They become one when issue intake (slice 7) feeds the same verb.

The manifest gains an optional closed object `intake` with at least one of `max_per_window` and `max_open_per_repo` (each 1 to 1000; a key left out takes the design's default, 20 and 5,
**when `intake` is present**; a manifest without `intake` has no limits and is read as before). `forge company change add` refuses with **`change-rate-limited`**, exit 1, a `limit:` line saying
which and nothing written, when
- **the window** already holds `max_per_window` proposals: the changes proposed on the last `rolling.days` days (30 when the budget has no `rolling`) up to today, today being
  `now=` when given, else the last day the journal holds. A change proposed under no day is in no window, and with no day at all there is no window (only the open limit applies);
- **the repository** already has `max_open_per_repo` open changes: *proposed*, or *admitted and not finished*, where finished means every step derived for it is accepted. A change
  admitted whose kind has no flow derives no step, so nothing is open about it and it is not counted. A rejected change is not open.

`change add` now derives the steps of the admitted changes (as `status` and `run` do) to tell an open change from a finished one, so it also refuses, as they do, with
`change-body-missing` when an admitted change's request file is not there. **Where the design and the code differ:** the design's "terminal" states (`abandoned`, `superseded`, `reverted`, `released`,
`deployed`) do not exist yet; "finished" stands in for them. The refusal does not "leave the file in `intake/`": issue intake (section 30) reads a file the operator names and never moves it, so what a limit stopped is simply filed by a later intake of the same file.

---

## 25. The authority review of a published commit: `forge company authority` (docs/reviewer.md)

**Status: built and tested** (`tests/conformance/company_change.sh`, the `authority:` cases, with the real worker, a stand-in compiler and a throw-away git repository; the worker and the call have their own checks in `scripts/check_authority_review.sh`). Not run with the real compiler against two real commits, and not a step of a flow: see below.

`forge company authority <company-dir> <operator-file> <step id> <commit>` asks whether the authority of a **commit** is within the ceiling, for an **accepted `repo.change` step**. The commit is the one `forge company publish` printed; the base is the base commit the change worker recorded for the step; the operator file's `repos.<id>` row names the repository (`slug`, `checkout`), the compiler (`compiler`, an absolute path) and the program sets with their ceiling files (`authority`: 1 to 4 entries `{programs, ceiling, std?}`). For each entry it runs the authority worker (worker-contract section 13) through `authority_call.run_step` in `steps/<id>/authority-<n>`, which it makes (one `mkdirat`), and prints `authority: <ceiling>`, then what the call prints: the task and its state, the **verdict recomputed from `ceiling.txt` and `head.txt`**, and the rule tag of a refusing verdict. The repository is only read: the head is exported from the commit with `git archive`, so the checkout's HEAD and working tree are not touched and the commit need not be checked out.

Exit status: 0 when every entry is `equal` or `narrower`; **5 when any is a refusing verdict** (`wider`, `ceiling-missing`, `unreadable`: the hold); else the worst status of a call that ended otherwise (1 refused, 3 journal or lock, 4 no verdict). The verb merges and publishes nothing: a widening is a person's decision, taken with the two reports in `steps/<id>/authority-<n>/`.

Refusals before anything runs (exit 1, nothing written): `authority-commit-invalid` (not 40 lower-case hex), `publish-step-not-accepted` (the step is not an accepted `repo.change` step), `authority-not-configured` (the row has no `authority`, `compiler` or `slug`, or the journal records no base commit for the step), `operator-invalid`. The company directory is locked for the whole verb; each call takes the lock of the step's own workspace, `steps/<id>/`.

**Where the design and the code differ.** The design (reviewer.md section 4) puts the ceiling in a change's flow, between the gate and the demo. The verb is the same check run by a person after `publish`; section 26 makes it a step, which holds the flow by itself.

## 26. The authority review as a step: `repo.authority` and `company.step.published` (docs/reviewer.md)

**Status: built and tested** (`tests/company_state_test.cho`, `tests/company_manifest_test.cho`, `tests/company_step_test.cho`, and the `step:` cases of `tests/conformance/company_change.sh`: the real worker, a stand-in compiler, a throw-away git repository).

**The record.** `forge company publish` (a builder, writer or `repo.change` step; the verb already holds the company lock) appends `company.step.published` (`task` = the step, `branch`, `commit`) to `company.journal` after the commit exists, before it writes `pr.md`. If the append fails it says so and exits 4 (the commit exists). Replay checks that the record has a branch and a commit of 40 characters (`event-malformed` otherwise) and keeps nothing else: `company_state.published_commit` reads the last record of a step from the journal text, as `company_publish.change_base` reads the base. A journal written before this record existed replays as before.

**The step.** A **reviewer** step of task type **`repo.authority`**: `{"id": "ceiling", "role": "reviewer", "task_type": "repo.authority", "needs": ["fix"], "input": "..."}`, in `steps` or in a flow. It names no `repo` (`repo-task-invalid` if it does), takes no `check`, and `needs` exactly one step, which must be a `repo.change` step; otherwise `authority-not-configured`, exit 1, nothing written. Any other role with this task type is `task-type-unsupported`. The runner is `Runner::Authority`; its artifact is `authority.txt`.

**What `run` does.** The step is *ready* when the step it reviews is accepted, as any step. Only `forge company publish` makes the commit, so until the journal holds a `company.step.published` record for the reviewed step it is refused: `authority-unpublished`, exit 1, nothing written, the step not admitted. The run stops there, as at any refusal; the person publishes the commit and runs again. Once published, the step is admitted, and each entry of the operator's `repos.<id>` row (the reviewed step's repository: `slug`, `compiler`, `authority`) is run by the authority worker through `authority_call.run_step` in `steps/<id>/ev/authority-<n>` (the code the verb of section 25 shares: `company_review.run_entries`), the base being the one the change worker recorded. No model is used and no spend is recorded.

**What accepts it.** The verdict of each entry is recomputed by Forge from `ceiling.txt` and `head.txt`, never read from the worker's report. When every entry is `equal` or `narrower`, Forge writes `authority.txt` (one line per entry: `authority-<n> <ceiling> <status>`), hashes it and accepts the step (`company.step.accepted`, the artifact `steps/<id>/ev/authority.txt`); a company that needs the step is therefore not done until the commit has been checked. When any entry is a refusing verdict (`wider`, `ceiling-missing`, `unreadable`) the step is **held**: `check-failed`, exit 13, `company.step.check_failed`, and the run does not start it again by itself (`decide retry:<id> approved <reason>` frees it, as for any held step); a widening is a person's decision, taken with the reports in `steps/<id>/ev/authority-<n>/`. Anything else (the worker or the compiler could not run) is `check-unavailable`, exit 14.

**Where the design and the code differ.** (1) Publishing is still a person's act, so the flow cannot run to its end alone (a `repo.publish` step closes the gap: section 27); the step makes the gap a visible hold instead of a silent skip. (2) The held step records `check_failed` with a score of 0 and the number of entries; the entries' own verdicts are in the printed lines and the evidence, not in the record. (3) The ceiling is judged on the commit `publish` made from the patch, not on the patch.

## 27. Publishing as a step: `repo.publish` (docs/auto-publish.md)

**Status: built for a `repo.change` step and tested** (`tests/company_step_test.cho`, `tests/company_manifest_test.cho`, and the `autopub:` cases of `tests/conformance/company_change.sh`: the real worker, a stand-in compiler, a throw-away git repository with an `origin`).

**The step.** `{"id": "pub", "role": "system", "task_type": "repo.publish", "needs": ["chg"], "input": "..."}`, in `steps` or in a flow. `system` is a role no manifest declares (it is `role-unknown` in `roles`) and no agent runs: Forge does. The role and the task type go together (`task-type-unsupported` otherwise), and the step names no `repo` (`repo-task-invalid`). It needs exactly one step, which must be a `repo.change` step, else `publish-step-invalid` (exit 1, nothing written, not admitted). A reviewer's `repo.authority` step may now need that `repo.change` step **and** the `repo.publish` step (`"needs": ["chg", "pub"]`), which is how the flow orders the ceiling after the publish.

**The grant.** The operator file's `auto_publish` is `{"<repos id>": {"branch_prefix": "forge/"}}`; the form is checked with the file (`operator-invalid`): a prefix is 2 to 40 bytes of `A-Za-z0-9._-/`, ends in `/`, has no empty or dot- or dash-leading component, no `..` and no `.lock` component, and nothing else may be in the entry. Without an entry for the repository of the step it needs, the step is refused `publish-auto-not-granted` (exit 1, not admitted): the company file cannot grant itself publication.

**What `run` does.** The step is *ready* when the step it needs is accepted. It is admitted, then Forge makes the publish with the code of `forge company publish` (`company_publish.patch_row`: the same checks, the same worker, the same `publish-*` tags, the same `company.step.published` record) to the branch `<prefix><company id>-<step id of the repo.change step>`, always the same name. It writes `steps/<id>/ev/publish.txt` (`branch <name>`, `commit <40 hex>`), hashes it and accepts the step. If the journal already holds a `company.step.published` record for the step it needs (a person ran the verb), nothing is made: the step is accepted with that commit (`publish.txt` has only the `commit` line). A publish that is refused after admission is a check that could not run: `check-unavailable` with the reason `publish-refused` in the journal record (the publish's own tag is printed above it), exit 14, the step held (`decide retry:<id> approved <reason>` frees it); a failure to read or write the journal is exit 4 and records nothing, and the next run, finding the record or not, goes on from there. It never pushes; the pull request stays a person's act.

**Where the design and the code differ.** (1) Only a `repo.change` step can be published by the step; a builder or library step still needs the verb. (2) The branch is named by the change step's id, the step whose commit it is, not by the publish step's. (3) The crash between the commit and the journal record (exit 4 of the verb, and of this step) is adopted by the step (slice A3) when the worker finds the branch to be what the publish would make now (one commit above the change's base, the same tree with the provenance file, the same message); the check is the worker's, and its trailer test is the tree and the message rather than a trailer alone. Any other branch of that name is `publish-branch-exists`, held as in (4). The verb never adopts. (4) A publish refused after admission is exit 14 `check-unavailable`, not 13.

## 28. The model review as a step: `repo.review` (docs/review-step.md)

A reviewer's `repo.review` step needs exactly one `repo.change` step and is advisory. `run` refuses it before admitting it (exit 1, nothing written): `review-step-invalid` (not exactly one `repo.change` need), `review-not-granted` (the operator file has no `review`), `price-table-missing` (the price table has no price for the operator's `review.provider` and `review.model`). Admitted, the step is given `brief.txt` and a copy of the need's accepted `change.patch` in its execution directory and nothing else, and the review worker named by `review.worker` is run once through `review_call.run_step` (a task in the step's own journal; one attempt). Whatever its ending the tokens it reports in `usage.jsonl` are priced for the review model and recorded once (`company.spend.recorded`). Forge parses `reply.txt` itself (`review_verdict`): a well formed `approve` or `concerns` is **accepted** (`company.step.accepted`, artifact `steps/<id>/ev/review.json`, hashed by Forge) and `run` prints `review: approve|concerns` and, for each item, `review: <file>:<line>: <claim>`. Everything else is a **hold**, `check-unavailable`, exit 14, freed by `decide retry:<id>`: `review-unavailable` (the model was not reached, the provider refused, the reply was cut, the worker failed, or there is no `reply.txt`), `review-unparsed` (a reply that is not the verdict's shape), `review-diff-too-large` (the need's patch is over `review.max_diff_bytes`; the worker is not started). The verdict is not a gate: `concerns` accepts the step.

**The regenerated files are left out (2026-12-08).** The copy of the patch the reviewer is given, and the size `review-diff-too-large` judges, leave out every file section the reviewed repository's `derive.writes` names (section 33): those files are the operator's regeneration, not the model's change. `run` prints `review: derived files left out: <n>` when it left any out; the accepted change step's own patch is unchanged. Docs/review-step.md section 11.

The first slice does not write a `company.step.reviewed` record (the design of review-step.md section 6 point 3 named one): the verdict is in `review.json`, whose digest the accepted record carries, and `status` shows the step accepted.

## 29. Script tests of a repository

*Added 2026-11-27. Of nine small defects found on the gateway and cancho-tools, six could not be given to a `repo.change` step: what was wrong sat in a program's `main` or needed real files, and those repositories prove such things with scripts (cancho-tools: `tests/conformance/*.py`), which the build tool could neither write nor run.*

A row of the operator file's `repos` may say that its repository has script tests:

```json
"script_tests": { "dir": "tests/conformance",
                  "command": "/abs/path/script-test.sh conformance $SCRIPT_NAME",
                  "show": ["tests/conformance/harness.py"] }
```

* `dir`: the directory of the scripts, a plain path under `tests/`.
* `command`: how one script is run, in the root of a built copy, with `$SCRIPT_PATH` and `$SCRIPT_NAME` set. 1 to 512 printable bytes with no quote of either kind and no backslash (a command that needs more is a script of the operator's, named here).
* `show` (optional): up to 8 scripts of `dir` the model is always shown.
* `env` (optional; added 2026-12-01, [`request-writer.md`](request-writer.md) section 29): the absolute path of an operator's file saying
  what a script test of this repository may assume: the variables `command` sets, which programs exist and which do not, how the
  repository's helpers start what they test. A plain absolute path (no `.` or `..` part, no empty part, no space, 2 to 512 bytes).

* `cho` (optional; added 2026-12-17): `true` when the repository's scripts are cancho programs, the `.cho` files of `dir`, each with its own
  `main`, which `command` builds and runs. The worker then writes a fourth line, `cho`, to `<ev>/script.tests`, and the build tool takes the
  `.cho` files of `dir` as the scripts and refuses a script in another language (cancho-code `docs/repo-patch.md`, "Script tests", line 4).
  Why: with Python as the only way to write a test of a program's `main`, the builder wrote Python tests into a cancho repository, which its
  owner does not want; a cancho program run against the built tools is the same kind of test.

Any other shape is `operator-invalid`.

**The test environment goes after every request.** With `env`, Forge reads the file when a `repo.change` step of the row runs (a retry
step too, section 35), after writing the request to `<ev>/change.txt`, and appends it there under the heading `## The test environment
(the operator's, for every change to this repository)`: the request, a blank line, the heading, a blank line, the file. The file is read as
an artifact is (`company_files.read_artifact`: a regular file, no link followed) and must be 1 to 8,192 bytes of text (tab, line feeds,
printable ASCII, UTF-8's high bytes). A file that is not there, not a regular file, too large or not text is refused
**`script-env-unreadable`** (exit 3, the `step:` and `env:` lines naming it), after admission and before any build; the operator fixes the
file and the next run builds. Why it is the operator's and not the request's: R-12 (`request-writer.md` section 27) lost two of nine issues
to tests that started `cancho` by a bare name the sandbox's `PATH` does not have, which neither the writer nor the builder had been told. The change worker checks the three texts again, writes them as the three lines of `<ev>/script.tests` and gives the build tool `--script-tests <ev>/script.tests`; what the tool does with it is cancho-code's `docs/repo-patch.md`, "Script tests": a change may add or replace a script, which must pass on the changed tree and, for a bug, fail on the base. A row without the key gives the tool no such option, and everything is as it was.

**The command is the operator's because it runs what a model wrote.** A cancho test is held by the compiler's effects; a script is not. Forge adds no sandbox: the command is where one goes. The publish bounds are unchanged, so a script outside `publish_allow` is refused like any other path, and the step's own check should run the script again (the build tool's word that it passed is a worker's claim).

**Measured once** (the pilot company, cancho-tools issue 69, `claude-haiku-5-5`, the command a `sandbox-exec` wrapper that allows no network, no writing outside the copy and the temporary directory, and no reading of the home's hidden directories): accepted on the second attempt in 131 seconds; the first run of the step was `change-stuck` after four attempts because the worker's bare environment found a Python without the package the harness imports, which the wrapper now says for itself.

## 30. Issue intake: `forge company intake` (slice 7 of [`company-lifecycle.md`](company-lifecycle.md), section 4.4)

**Status: built and tested, no model, no network** (unit tests `tests/company_issue_test.cho` and the issue cases of `tests/company_intake_test.cho`;
end to end `tests/conformance/company_intake.sh`, run by `scripts/gate.sh`, which reaches every tag below). Added 2026-11-28.

```
forge company intake <company-dir> <operator-file> <issues-file> [now=YYYY-MM-DD]
```

Forge has no network, and this verb does not add one: the operator, or a timer, writes the issues file and Forge reads it.

```sh
gh issue list --repo <owner>/<name> --state open --label bug --json number,title,body,url,labels,state > /abs/issues-<name>.json
forge company intake /abs/company /abs/operator.json /abs/issues-<name>.json now=2026-11-28
```

Each element of the array, in the file's order, is filed as a change request or skipped. Filing is `change add`'s: the same writer, the same
`intake` limits (section 24), the same flow check (section 18), the request text in `changes/<id>.txt` and only its hash in the journal. What an
issue gives:

| field | how it is read |
|---|---|
| `url` | must be `https://github.com/<owner>/<name>/issues/<number>`, at most 300 bytes of letters, digits and `-_./:`. It is the change's `source_ref`; the `source_type` is `issue`. |
| `<owner>/<name>` | the repository: the one row of the operator file's `repos` whose `slug` it is (no row, or two rows, is `repo-unknown`), and the manifest must list that row's id |
| `labels[].name` | the kind, by a closed table: `bug` gives `bug` with the justification `defect`; `enhancement` or `feature` gives `feature` with the justification **`issue`** (nobody at the operator's account asked for it, so it is neither `operator` nor a goal). Case matters. No label of the table, or both kinds, is `intake-kind-unmapped`. `feedback` and `compiler-bump` never come from an issue. |
| `state` | when it is there and is not `OPEN`, the issue is skipped (`intake-issue-closed`); when it is not there, the operator's query chose |
| `title` | one line with no control byte (else `change-malformed`), kept whole in the request and cut to 200 bytes on a character boundary for the record |
| `body` | **never read**: decoded and copied after the URL and the title (`<url>\n<title>\n\n<body>`), the whole cut at 16 KiB on a character boundary with a marker line |

Any other field (`number`, comments) is ignored, and `author` is read only for `admit_authors` (below). **A change filed from an issue is `proposed`, a bug too, unless the operator's rule below admits it**: `forge company decide
<dir> admit:<id> approved <reason>` is what makes it work (design section 4.4: whoever can open an issue is someone Forge does not know).

**Admitted by the operator's rule (D8 of `docs/tick.md`, added 2026-12-08 at the owner's word).** One exception to the rule above, for the
board's own issues. The operator file may name `admit_authors`: a list of 1 to 16 GitHub logins (1 to 39 letters, digits and `-`, not
starting with `-`), the board's accounts. An issue is admitted on filing when **both** hold:
- its kind is `bug` (by the label table above; a `feature` from anyone stays `proposed`);
- its `author.login` is on the list, written so (the operator's query asks for it: `--json ...,author`).

Then the filing writes, in the same append as `company.change.proposed`, a `company.change.admitted` record with `"by":"operator-rule"`
and `"login":"<login>"`. The line is `issue <url> filed as change <id>: admitted (operator rule: <login>)`. Replay checks that a `by`, when
there, is `operator-rule` with a `login` of the shape; otherwise `event-malformed`. Any other author's issue, an issue with no `author`, or
an operator file with no `admit_authors` is filed `proposed`, as before. What the operator file says is a person's standing decision, made
once, about whose bugs Forge may start; it is not a person's decision about this change, and the journal says so.
`admit_authors` of another shape is `operator-invalid`, `reason: admit_authors: not a list of 1 to 16 GitHub logins`.

**Skips** (a line `issue <url> skipped: <tag>`, and intake goes on): `intake-issue-malformed` (an element that is not an object, a URL not of the
form, a pull request's URL, no title), `intake-issue-closed`, `repo-unknown`, `intake-kind-unmapped`, `flow-unknown`, `change-malformed`,
`change-duplicate` (a change was filed from this URL already, earlier in the file or by an earlier intake). Each filed issue is a line
`issue <url> filed as change <id>: proposed`; the last line is `intake: <n> filed, <m> skipped`. Exit 0.

**Refusals**: `intake-file-malformed` (the file cannot be read, is over 8 MiB, is not JSON, is not an array, or holds over 1000 issues; nothing
written), `operator-invalid`, `clock-invalid`, `clock-went-back`, `path-invalid` (exit 2), the journal's own; exit 1. `change-rate-limited` stops
the walk at the issue that met the limit: what was filed before it stays, a `limit:` line says which limit, and a `left: <n>` line counts the
issues not looked at, for a later intake. Exit 1.

**The file is the operator's.** Forge reads it and never writes, moves or deletes it. Because a URL is filed once, running intake on the same file
again (on a timer, after a limit) files only what is new, and an issue closed and opened again is not filed a second time.

**Authority: unchanged.** The verb uses the rows of `change add` (`fs_read`, `fs_write`, `file_read`, `file_write`, `io_write`). It lists no
directory: the issues file is an argument.

**Where the design and the code differ.** (1) The design reads `intake/issues/*.json`; Forge has no directory listing in the rows its company verbs
hold, so the operator names one file per call (one `gh issue list` per repository). (2) The design's `change-duplicate` compares the reference and
the body hash with an *open* change; the code compares the URL with *any* change from an issue, open or not, so an edited issue is not filed
again (a person files it with `change add` if it should be). (3) The journal records the URL, not the issue's number or author. (4) Nothing
writes a request in the form the cancho-code selection reads best (names in backticks): the body is the issue's as it was written, and how
well such requests build is not measured yet. (5) A change the operator files by hand is known by its URL only when `change add` was given `url=` (section 17). Without it the journal holds no
URL and intake files that issue again. Seen on 2026-11-28 on a copy of the pilot company, whose `chg-0001` is gateway issue 71 filed by hand before
`url=` existed: an intake of that issue, marked open for the test, filed it a second time. A record cannot be amended, so a journal from before
`url=` keeps the gap for its old changes; their issues being closed is what keeps intake from filing them.

## 31. Opening the pull request: `forge company pr` ([`pr-publish.md`](pr-publish.md))

**Status: slice P1 built and tested against a stand-in for `fetch` (`tests/conformance/company_pr.sh`, `tests/pr_plan_test.cho`); never run
against GitHub.** `forge company pr <company-dir> <operator-file> <step-id>` takes the commit a publish recorded for the step
(`company.step.published`) and puts it on GitHub as a branch and a pull request. Forge opens no connection and its authority report is
unchanged (`docs/authority.txt`): it starts the worker `repo_pr` beneath the operator's `workers`, whose report is `docs/authority-repo-pr.txt`
(`/bin/sh` and a clock: no file system, no network), and the worker sends every request through the operator's `fetch`, built for
`https://api.github.com` with the token baked in. There is no `git push`: the commit is rebuilt with the Git Data API and the tree GitHub
answers must be the local commit's (`pr-tree-mismatch` otherwise).

The operator file gains `github` (closed, every key required): `{"fetch": <absolute path>, "author_name", "author_email", "base"}`; the remote
commit's author is that one. The journal gains **`company.pr.opened`** (`task` the step, `number`, `url`, `commit` the remote commit); a rerun of a
step that has one starts nothing and prints it, exit 0. Refusals, exit 1 and no record: `pr-not-configured`, `pr-not-published`,
`pr-text-missing`, `pr-worker-failed`, and the worker's `pr-checkout-invalid`, `pr-commit-missing`, `pr-commit-unsupported`,
`pr-file-too-large`, `pr-base-moved`, `pr-branch-exists`, `pr-tree-mismatch`, `pr-fetch-failed`, `pr-http-status`, `pr-answer-malformed`
(each printed with a `reason:` and, from the worker, a `detail:`); `operator-invalid` for a `github` object that is not of the shape.

**Where the design and the code differ.** None known. Not built: a remote for `cancho vcs` (design section 9). Not measured: a run against GitHub itself, and the time a commit of many files takes (one `fetch` process per blob).


### 31a. The pull request as a step: `repo.pr` (slice P2 of [`pr-publish.md`](pr-publish.md))

**Status: built and tested against the stand-in for `fetch` (the `prstep:` cases of `tests/conformance/company_change.sh`); never run against
GitHub.** A `system` step of task type `repo.pr` that needs exactly one `repo.publish` step, itself needing one `repo.change` step, runs what
`forge company pr` runs for that change step (`company_pr.for_step`, under the run's lock and with the operator file the run read), when the
operator file's **`auto_pr`** names the change's repository: `"auto_pr": {"<repos id>": {}}`, valid only beside `github` (`operator-invalid`
otherwise, with a `reason:`). Refused, nothing written, the step not admitted, exit 1: **`pr-step-invalid`** (the needs are not of that shape),
**`pr-auto-not-granted`** (no entry for the repository). Admitted: the pull request is recorded (`company.pr.opened`, for the change step) and
`steps/<id>/ev/pr.txt` (`pr <url>`, `commit <the published commit>`) is the artifact Forge hashes; a pull request the worker refused is
`check-unavailable` with the reason `pr-refused`, exit 14, the step held until `decide retry:<id>`. A run after acceptance starts nothing; a
journal that already holds the change step's `company.pr.opened` (a person ran the verb) is adopted without a request.

## 32. Abandoning a change: the gate `abandon:<change id>`

**Status: built and tested, no model** (the `abandon:` cases of `tests/conformance/company_change.sh`). An admitted change cannot be taken back
by a new request, and a change whose step fails before any model call (a request too big to show, `bundle-too-large`) fails the same way on every
run: in the pilot company, `chg-0006` made every run end with exit 15 for good. A person now gives such a change up with
`forge company decide <dir> abandon:<change id> approved <reason...>`, in the family of `admit:` and `retry:` (design section 4.1: human
decisions reuse `company.gate.decided`).

- **What it decides.** A change that is *proposed* or *admitted* becomes **abandoned**, the design's terminal state. Replay derives it, as it
  derives the others: the decision counts only when it was recorded while the change was in one of those two states. A change abandoned while
  *proposed* derives no step. **Corrected 2026-12-12 (section 43):** this paragraph said a change abandoned while *admitted* derives no step
  either and that replay keeps the records of its steps "as any record of a step the manifest does not hold". That was false for a step with a
  `company.step.reviewed` record, which replay refuses as `event-malformed` for a step it does not hold: abandoning the live company's
  `chg-0012`, whose review had run, made its whole journal unreadable. A change abandoned while admitted now keeps its steps (section 43). It no longer counts as open for the intake limit (section 24), and `admit:` on it is `gate-unknown`: it is terminal.
- **Refusals.** `abandon:` on a change the journal does not hold, or one rejected or abandoned already, is `gate-unknown` (exit 1, nothing
  written). `rejected` is recorded and changes nothing (nothing is abandoned).
- **Status.** `changes` gains `"abandoned": N` when there is one (absent otherwise, so the status of a journal without one is as before).
- **Journal.** No new kind: the decision is a `company.gate.decided` record. A journal with none replays as before. An older Forge replaying a
  journal with one keeps the change admitted (it does not know the gate) and runs its steps again.

**Where the design and the code differ.** The design names `company.change.abandoned` as a record kind, for Forge's own abandonment after
`per_change.max_attempts`; that is not built, and a person's abandonment is a decision, not that record. `superseded` and `reverted` are not built.

## 33. Derived files: a repository row's `derive`

**Status: built and tested with a stand-in command (the `derive:` cases of `tests/conformance/company_change.sh`); not run on a real
repository.** Some repositories keep files generated from others in the tree: in cancho-tools a change under `contract/` makes
`.cancho-vcs/**`, `generated/*/built.cho` and `manifests/*.authority.json` stale until `scripts/package.py` and `scripts/manifest.py` run, and
CI checks that they are not stale. The company could not write them (they are rightly outside `publish_allow`, so a model cannot forge them),
so a person regenerated them by hand (cancho-tools PR 74). The operator now declares the regeneration once, per repository:

```json
"derive": {"when": ["contract/**"], "command": "sh /abs/regen.sh", "writes": [".cancho-vcs/**", "generated/**", "manifests/**"]}
```

- `when` and `writes` are 1 to 16 patterns of the `publish_allow` form; `command` is held to the rules of `script_tests`' command (1 to 512
  printable bytes, no quote, no backslash). Any other shape is `operator-invalid` with the `reason:` `repos: derive is not ...`.
- **Where it runs.** In the change worker (`workers/repo_change.cho`, step 5b), after the model's patch is taken and found to apply to `ev/fresh`,
  and before Forge bounds the patch and the check judges it. Nothing in cancho-code changes: `cancho-build --repo` still sees only the model's
  work.
- **What it does.** When the patch touches a path of `when`: a patch that itself touches a path of `writes` is refused (`derive-path-written`:
  only the command writes those). Otherwise `ev/fresh` with the patch applied is copied twice (`ev/derive/base`, `ev/derive/tree`), the command
  runs in `tree` with the worker's bare environment and the time left of the step's deadline, `diff -ruN base tree` is `ev/derive.patch` (the
  command's output `ev/derive.log`), the copies are removed, and `derive.patch` is appended to `change.patch`. A patch that touches no `when`
  path runs nothing.
- **Refusals, each holding the step as a refusal of the patch does** (`company.step.check_unavailable`, exit 14, `retry:` frees it):
  `derive-path-written`; `derive-failed` (the copy, the patch or the command failed: `derive.log` says why); `derive-patch-invalid` (a change
  that is not a text diff: a binary file, a mode, a link); `derive-wrote-outside` (a changed file no pattern of `writes` matches; a command that
  leaves caches, such as Python's `__pycache__`, must not, e.g. with `PYTHONDONTWRITEBYTECODE=1`).
- **The bounds.** `patch_check.check_with` takes the row's `writes`: a file whose path matches is allowed whatever `publish_allow` and
  `publish_deny` say, and is not counted in `max_patch_files` or `max_patch_lines`. It is used where the run bounds the patch and where the
  publish does, so the regenerated files reach the branch with the model's. **Trust:** that a file under `writes` came from the command and not
  the model rests on the worker's step 5b (Forge's own worker, trusted to be wrong, not malicious: `threat-model.md` section 5). The check still
  judges the whole patch.
- **Authority.** Unchanged for Forge and for the change worker (the command runs through the `/bin/sh` it already holds).

**Not built:** a command per `when` (one command for the row); a measurement on cancho-tools itself (its two scripts need a Python with
`jsonschema`, so the operator's command will be a wrapper, as its `script_tests` command is).

## 34. Telling a person: `forge company waiting` and `forge company notify` ([`notify.md`](notify.md))

**Status: built and tested with a stand-in for `fetch` (`tests/conformance/company_notify.sh`, `tests/company_waiting_test.cho`).** A company that runs
on a timer stops where a person must decide; these two verbs say so.

- **`forge company waiting <company-dir> [format=json]`**: what a person is waited on, derived from the journal by replay, each item with a stable id:
  `admit:<change>` (a proposed change), `gate:<name>` (an open human gate), `retry:<step>` (a step held by its check, the tag as `detail`),
  `publish:<step>` (a published change with no pull request and no `repo.pr` step coming), `pr:<step>` (a pull request recorded, the URL as
  `detail`; never cleared, Forge cannot see a merge), `cap:<change>` (an admitted change held by its per-change caps with a model step left, the
  facts of its last start as `detail`: [`cap-waiting.md`](cap-waiting.md)), `budget:lifetime`. A pure read with the rows of `status`; refuses as `status` does, and
  with `price-table-missing`.
- **`forge company notify <company-dir> <operator-file>`**: posts each item not yet sent as one event (`{"type":"forge.waiting", ...}`, docs/notify.md
  section 4) through the worker `notify_send`, which runs the operator's `fetch`; records it in the operator's sent list, an append-only file of
  `sent <id>` / `cleared <id>` lines outside the company directory; clears ids no longer waited on, so they are sent again if they return. Takes
  the company's lock. At least once: a crash between the post and the line posts the item again.
- **The operator file** gains `"notify": {"fetch", "host", "path", "state"}`, a closed object, every key required (`operator-invalid` otherwise,
  with a `reason:`, from every verb that reads the operator file).
- **Refusals:** `notify-not-configured`, `notify-state-invalid` (before any post); per item, the item left unsent and the verb ending with exit 1:
  `notify-worker-failed`, `notify-fetch-failed`, `notify-http-status`, `notify-answer-malformed`.
- **Authority:** unchanged for Forge; the worker's is `exec("/bin/sh")`, a clock and pipes (`docs/authority-notify-send.txt`).

**Where the design and the code differ.** None known. Not built: the rolling cap as an item (the per-change caps are one, `cap:<change>`, built 2026-12-08: [`cap-waiting.md`](cap-waiting.md)); an `Idempotency-Key` (cancho-fetch sends
no header the caller names); the last hop from cancho-hooks to a person (docs/notify.md section 7).

## 35. One more build from the review's items: a retry step ([`review-retry.md`](review-retry.md))

A **retry step** is a `repo.change` step whose `change_kind` is `retry` (the manifest takes the word beside the four kinds of `cancho-build --kind`).
It needs exactly two steps, in either order: a `repo.change` step that is not itself a retry, of the retry's own repository (a step of a flow takes
its change's), and the `repo.review` step of that change (one that needs exactly it). Anything else is refused before the step is admitted:
`retry-step-invalid`, exit 1, nothing written, with a `reason:` line naming which of the five rules failed (`retry_step.preflight`). Then the same
refusals as a change step's (`check-missing`, `operator-invalid`, `repo-unconfigured`, `repo-kind-mismatch`, `step-dir-missing`, a need that changed).

It is ready only when both needs are accepted, so only after the review. Its needs are **given** to it, checked first (`needs-<change>-change.patch`,
the first patch; `needs-<review>-review.json`), and the review's verdict decides:

* **`approve`:** nothing is built, no model is called and the step is **not admitted** (no attempt is counted). The first patch is written as the
  step's `change.patch`, hashed, and the step is accepted with `"outcome":"skipped"`; `run` prints `accepted: <id>` and `retry: skipped`.
* **`concerns`:** the step is admitted. Forge writes `prior.patch` (the first patch) and `change.txt`: the change's request (the bytes of its own
  `change.txt`), a newline, the fixed frame of review-retry.md section 3, a blank line, and one `file:line: claim` per item of the review. The change
  worker runs with the kind `retry`: it applies `prior.patch` to its copy of the base exactly (`patch -F 0`) and runs `cancho-build --kind refactor`
  on it (refactor's rules, not the change's kind's); it then makes the step's `change.patch` the **whole change against the base** (the first patch
  and the tool's applied to a copy of the pristine base, `diff -ruN base tree`), so what Forge bounds (`patch_check`), records
  (`company.step.change`), checks and publishes is the whole change. What the build spent is recorded whatever its ending. The step's check passed:
  accepted with `"outcome":"retried"` (`retry: retried`).
* **Refused for any reason** (the builder's ending, such as `change-stuck`, a provider error or a timeout; `patch-not-applicable` when the first patch
  no longer applies to the checkout; a patch Forge's bounds refuse; an artifact it will not read; the check failed or could not run): **the first patch
  stands**. It is written as the step's `change.patch` and the step is accepted with `"outcome":"stands","reason":"<rule tag>"` (`retry: stands`,
  `reason: <tag>`). The step is never held for these, so a publish that needs it never waits on it. The one hold left is an artifact that changed
  while its check ran (`artifact-invalid`, exit 14), as for every step: that is not the builder refusing.

The outcome is a field of the step's `company.step.accepted` record (`outcome`, and `reason` for `stands`), not a state of its own; replay refuses an
`outcome` that is not one of the three words, or a `reason` that is not a string, as `event-malformed`.

**Publishing.** `forge company publish` of a retry step (and a `repo.publish` step that needs it) puts **the retry's patch** in the repository when the
outcome is `retried`, and **the first patch** otherwise (the artifact of the `repo.change` step it needs, checked against its own accepted digest,
with the base commit its change worker recorded). The branch, the provenance file and `pr.md` are the retry step's. `pr.md` has the review's verdict
and items (the review the retry needs) and a section "The retry" with the outcome, the refusal's tag when it stands, and both patches' SHA-256 (the
retry's only when it was `retried`: otherwise none was accepted).

Tests: unit `tests/retry_step_test.cho` (each refusal, the input, the outcomes, the patch a publish takes, the pull request's section),
`tests/company_state_test.cho` (`test_an_accepted_record_with_a_retry_outcome_replays_and_a_bad_one_is_event_malformed`),
`tests/repo_task_test.cho` (the kind, the build kind, the two shell texts); end to end `tests/conformance/company_retry.sh` (skipped, retried, stands
on a stuck build and on a refused check, each published, `retry-step-invalid`).

**Authority.** Unchanged: the change worker's new stages run `patch`, `cp` and `diff` through the `/bin/sh` it already had; Forge's own rows are the
ones the change step's runner had (docs/authority-repo-change.txt, docs/authority.txt).

**Where the design and the code differ.** review-retry.md section 9.1 (a builder mode in which "leave it" is an accepted, empty result) is not built:
`cancho-build` refuses an unchanged tree (`empty-change`), so such a retry `stands`. Section 9.2 (the retry's bundle fit) is not built: a retry
refused `bundle-too-large` `stands` with that reason, as any other refusal.

## 36. One pass for a timer: `forge company tick` (slice B1 of `docs/tick.md`)

**Status: built and tested, no model, no network** (unit tests `tests/tick_plan_test.cho`; end to end `tests/conformance/company_tick.sh`,
run by `scripts/gate.sh`, which reaches every refusal below). Added 2026-12-07, at the owner's word ("Take both, build B1"); the design is
`docs/tick.md` (slice B of `docs/always-on.md`).

```
forge company tick <company-dir> <operator-file> [now=YYYY-MM-DD]
```

One pass of what `cancho-company/tick.sh` did with three calls, in one process:

1. **intake** (section 30) of each issues file the operator file's `sense` names, in the file's order. The operator's timer writes them
   (`gh issue list ... > file`): Forge has no network, and this verb does not add one;
2. **run** (section 5);
3. **notify** (section 34), only when the operator file has a `notify` object.

Each part is the verb that exists, called with the same arguments, and takes and lets go of the company lock as that verb does. A part that
refuses does not stop the next: an intake that fails leaves the run to work on what is admitted. A run stopped by a signal (exit 16) ends the
tick before notify. After each part's own lines the tick prints `tick: intake <repo> exit N`, `tick: run exit N`, and `tick: notify exit N`
or `tick: notify not configured`. Its last line is `tick: done intake <ok>/<n> unconfirmed <k> run <N> notify <N|-> shadow <a>/<d> yes <y>` (the shadow counts: section 37).

**Exit**: the run's (section 5's table: 0, 10 at a human gate, and so on). A notify that fails does not change it.

**Only confirmed products (slice B2, added 2026-12-07).** Before a sensed repository's intake, the tick reads `forge/product.md` in the
checkout its `repos` row names, at most 64 KiB.
- **The rule.** The first `Status:` in the file decides. The word after it, with spaces and `*` skipped, must be `confirmed`, written so.
  `Status: confirmed by the board` and `**Status: confirmed**` pass. `Status: draft`, `Status: Confirmed`, no `Status:` at all, no file,
  or a file over 64 KiB do not.
- **When it is not confirmed,** the repository is left out of this pass. The tick prints
  `tick: intake <repo> skipped: tick-product-unconfirmed` and a `reason:` line, and reads nothing of its issues file and files nothing.
  The tag is `tick-product-unconfirmed`. This is not a refusal of the tick: the next repository and the run go on, and the summary counts it under `unconfirmed`.
- **What this does not do.** It filters intake only. A change of that repository admitted earlier is still worked on by `run`: the
  journal is the company's, not a repository's.

**Refusals**, before any part runs, nothing written:
- `tick-not-configured`: the operator file has no `sense` object (exit 1);
- `operator-invalid`, with a `reason:` line: the file is inside the company directory, cannot be read, is over 64 KiB or is not a JSON
  object; or it is not of section 4's shape, `sense` included (exit 1);
- `clock-invalid` (exit 1);
- `path-invalid` and usage (exit 2).

**Authority: unchanged.** It uses the rows of the three verbs it calls, which the forge binary held already (`docs/authority.txt` is the
same).

**Where the design and the code differ.**
1. `docs/tick.md` B1 says one process "under the company lock". Each part takes the lock itself, as the verbs do. So a second tick
   started during the first is refused part by part (the lock's own refusal), not as a whole.
2. B1's summary line was to count filed, accepted, opened and held changes, and the spend. It prints each part's exit: those counts are in
   the parts' own lines and in `forge company status`, and B4's shadow record will read them from the journal.
3. Opening pull requests is not a part of the tick. It is the `repo.pr` step a flow carries (section 31a), run by `run` when the operator
   file's `auto_pr` grants it.


## 37. The shadow record: `company.pr.verdict` and `company.pr.outcome` (slice B4 of `docs/tick.md`)

**Status: built and tested, no model, no network** (unit tests `tests/merge_policy_test.cho`, `tests/tick_plan_test.cho`, `tests/company_state_test.cho`; end to end the
B4 cases of `tests/conformance/company_tick.sh` and `tests/conformance/company_pr.sh`). Added 2026-12-07, at the owner's word ("Build B4").

While the board merges every pull request (shadow, `always-on.md` section 6), Forge says for each one what `autonomy.md` section 4's policy
would have done, and later records whether the board did the same. The count of agreements is what D4 waits for.

**The policy, as a function** (`src/merge_policy.cho`, pure). It is given one fact per item, in this order, each `present`, `absent` or
`unread`:
1. the evidence of `require`: `gate`, `authority-ceiling`, `audit`, `review` (`selfhost` is the compiler's only and is not in B), and `acceptance` (section 45:
   present when the verdict of the change's acceptance proofs is `holds`);
2. the conditions that hold whatever `require` says: `protected` (nothing protected touched), `size`, `budget`, `checks` (no failed or
   unavailable check), `head` (all records for the head commit).

The first fact that is not `present` decides, and the answer is `would merge: no` with its tag:
- an absent evidence item: `merge-evidence-missing`, with the item (`merge-evidence-missing: gate`);
- an absent condition: `merge-protected-path`, `merge-too-large`, `merge-budget`, `merge-check-unavailable`, `merge-head-moved`;
- an `unread` fact of either list: `merge-check-unavailable`, with the item. A fact Forge did not read never counts as met.

When all ten are `present` the answer is `would merge: yes`.

**What B4 reads.** Section 4 asks for each evidence item a record **against the pull request's head commit**. GitHub makes that commit
when the pull request is opened, and Forge has no record kind that names it: the qa, review and authority records name a step's patch or
its published commit. So in B4 every evidence item but `acceptance` is `absent`, the conditions are `unread`, and the verdict is always
`would merge: no (merge-evidence-missing: gate)`. That is the policy applied honestly to what Forge holds. A judge's records against the
head (slice A) and the condition readers are what make a `yes` possible; until then no agreement on `yes` can accrue.

**The verdict** is written when the pull request is opened, by `forge company pr` and by the `repo.pr` step (section 31a), which share
the code:
- the pull request's body ends with a section `## Shadow verdict` holding the line `would merge: no (merge-evidence-missing: gate)`,
  and a line saying the board merges;
- in the same append as `company.pr.opened`, the journal gets `company.pr.verdict`: task = the step, `url`, `would` (`yes` or `no`) and
  `held` (the tag, alone or with `: <item>`; empty for `yes`), and `acceptance` (section 45: `holds`, `fails`, `unsettled`, or `none` when the flow judges no
  proofs; a record written before has none). A pull request found open already is recorded with its verdict as well.
  Replay checks the shape (`would` one of the two words, `acceptance`, when there, one of its four, `held` empty for `yes` and a `merge-` tag for `no`; for an outcome, `board` one of
  its two words and `agreed` what they make), and a record of another shape is `event-malformed`;
- the verb prints `would merge: no (merge-evidence-missing: gate)` after `pr:` and `commit:`.

**The outcome** is read by `forge company tick` (section 36) from the file the operator's timer writes beside the issues file:
```
gh pr list --repo <owner/name> --author <the operator's account> --state all --limit 100 --json url,state,comments > prs.json
```
named by the optional key `prs` of the repository's `sense` entry (`{"issues": "/abs/issues.json", "prs": "/abs/prs.json"}`, an absolute
path as `issues` is). After the intakes and before the run, for each repository with a `prs` file, the tick takes the company lock and, for
each `company.pr.verdict` with no `company.pr.outcome` whose `url` is in the file with `state` `MERGED` or `CLOSED`, appends
`company.pr.outcome`: task = the step, `url`, `board` (`merged` or `closed`), `would`, `agreed`, and `reason`.
- `agreed` is true for `yes` and `merged`, and for `no` and `closed`.
- `reason` is the body of the last comment when the board closed it, cleaned as a worker's message is (one line, no control bytes) and cut
  to 1,000 bytes; empty when merged. It is read, never followed: nothing Forge does depends on its words.
- An `OPEN` pull request, or one the file does not name, gets nothing: a later pass reads it again.

The tick prints `tick: shadow <repo> recorded <n>` (or the refusal below), and its last line ends ` shadow <agreed>/<decided> yes <k>`:
the agreements of all the company's outcomes, the outcomes, and the agreements on `yes`, which are the ones D4 counts.

**Refusals.** `tick-prs-unreadable`, with a `reason:` line: the `prs` file is missing, over 1 MiB, or is not a JSON array of objects each
with a plain `url` and a `state` string. That repository's outcomes wait for the next pass; the tick goes on and its exit is the run's,
as for an intake that fails. `operator-invalid` (`reason: sense: each entry is an object of issues and, optionally, prs`) for an entry of
another shape, and `sense.prs: not an absolute path`.

**Authority: unchanged.** The verdict is written by the code that writes `company.pr.opened`; the outcome by the tick's own reads and
journal appends, rows the forge binary holds.

**Where the design and the code differ.** `docs/tick.md` B4 said the verdict would be `merge-evidence-missing: audit`. Read against
section 4 as written, the first item missing is `gate`: no item has a record against the head commit. `docs/tick.md` is corrected in place.

## 38. The board: `forge company board` ([`company-board.md`](company-board.md))

`forge company board <company-dir>` prints the company as one JSON document for a person to read: `status`'s and `waiting`'s
documents as those verbs print them, the rolling and per-change caps with what the window has spent, a row a change (newest first: its
repository, kind, title, state, issue, cost, starts and derived step ids) and the journal's whole records. It reads what `waiting`
reads, with its rows, its refusals and its exit statuses; it writes nothing, takes no lock, and decides nothing. No new rule tag.
`docs/company-board.html` draws it; `scripts/company-board.sh <forge> <company-dir> <out.html>` makes one page that opens from disk.
Checked by `tests/company_board_test.cho` and `scripts/check_company_board.sh` (in the gate).

## 39. One company per repository: the owners file ([`repo-owners.md`](repo-owners.md))

*(built 2026-12-08)* The operator file may name `registry`, an absolute path to the operator's owners file, shared by every company it
runs: `{"repos": {"<owner>/<name>": {"company": "<company id>"}}}`, keyed by slug. When it does, `forge company run` (and so `tick`),
`publish` and `pr` look up the slug of every repository the manifest lists that has an operator row, before they start anything, and refuse
`repo-owned` (another company's), `repo-unregistered` (no slug, or a slug on no row) or `registry-invalid` (the file). Nothing is written to
the journal. An operator file without `registry` is not checked. `intake`, `notify`, `waiting`, `board`, `status`, `decide` and `authority`
do not check: they write only the company's own files.

## 40. The request writer: a `repo.request` step ([`request-step.md`](request-step.md))

A writer's `repo.request` step turns a change's issue into the request its `repo.change` step builds. It names a repository (`repo`, filled
from the change when it is derived) and nothing else of a change (`change_kind`, `check`, `gate`, `contract`, `library`: `repo-task-invalid`);
only the `writer` role offers it (`task-type-unsupported`). `run` refuses it before admitting it (exit 1, nothing written):
`request-step-invalid` (no `repo.change` step needs it), `request-not-granted` (the operator file has no `request` object of the shape),
`price-table-missing` (no price for `request.provider` and `request.model`), `repo-unconfigured`. Admitted, it keeps the step's input as
`issue.txt`, runs the change worker with kind `copy` (the repository's tracked files at its checked state into `<ev>/base`; nothing is
built), assembles `prompt.txt` from the copy and the sheets in `request.sheets` (docs/request-step.md section 5), and runs the worker named
by `request.worker` once; that worker asks once more at twice `request.max_tokens` when the reply is cut. Whatever the ending, every call's
tokens are priced and recorded. A `REQUEST` reply is checked first by the build tool's selection check (the change worker, kind
`select-bug`, `select-feature` or `select-refactor` after the change step's kind, `--select-only`, no model; docs/request-step.md section 8): one it refuses as too large is given back to the writer once
with the refusal and the sheet `narrower.txt`, and refused again is `request-unfit`; a check that fails is `request-check-failed`. A
`REQUEST` the check fits is **accepted** (artifact `steps/<id>/ev/request.txt`: `title:`, `kind:`, a blank line,
the body after the unquote rule) and `run` prints `request: <title>`. Everything else is a **hold**, `check-unavailable`, exit 14:
`request-declined:<reason>` with the five reasons `needs-new-file`, `outside-paths`, `needs-compiler-change`, `too-large`, `unclear` (the
paragraph is printed), `request-cut`, `request-unavailable`, `request-unparsed`, `request-copy-failed`, `request-sheets-unreadable`,
`request-unfit`, `request-check-failed`. The instruction sheet holds `@TITLE_BYTES@` (the title length asked, 80); a title of up to
intake's 200 bytes is accepted.
A `repo.change` step that needs an accepted `repo.request` step is given, as `change.txt`, the frame of a derived step with the writer's
title and the request's body in place of its own input; a retry of it is given the same.


## 41. A step the flow gained after a change started: passed over

A change's steps are derived from the flow as the manifest says it NOW (`company_derive`), so a step added to a flow (the request step of
section 40, put before `fix`) appears in every change already derived, finished ones included. Without a rule the next `run` would start it
on each of them. The rule, decided by replay alone (`company_state.pass_over`): a **derived** step that was never admitted while a derived
step that needs it was admitted is **passed over**. The flow gained it after its change had started, so it was not part of what ran.

* It counts as done for what follows (`accepted_at` is true), so nothing waits on it and it is never admitted.
* It has no artifact: `needs` leaves it out (`company_step.needs_text`), so its dependents are given nothing of it and nothing is checked.
* A `repo.change` step that needs a passed-over `repo.request` step builds its own input, as it did before the flow had the step: the
  request step's execution directory was never made, which is what `write_change_input` reads.
* `forge company status` names it `passed`, not `accepted`.
* A step admitted even once is never passed over (a request step that started and was held stays held), and the manifest's own steps never
  are: only the derived ones change when a flow does. A change derived after the edit has the new step, and it runs.
* Steps gained in a chain are passed over together: a derived step never admitted is passed over also when a step that needs it was
  itself passed over. Found 2026-12-15 when the proof step (section 45) was put before the request step: on the 17 changes that ran before
  either existed, the request step was passed over but the proof step, needed only by it, was `ready`, and the next run would have paid for
  proofs of changes long finished. `tests/conformance/company_request.sh`, "two steps gained in a chain". The walk goes from the last
  derived step to the first and is made again until it passes nothing over; each walk looks each need up by id, so it is linear in the needs
  (it compared every step with every other one before: 24 to 26 s of `status` at 2,045 steps, against 3.0 to 3.2 s now; section 19).

Nothing is written to the journal for it: the same journal under the same manifest always replays to the same answer, and the old flow
replays as before.

## 42. Paths a build needs that the repository does not track: `copy_untracked`

A repository may build from files it fetches rather than tracks: cancho-tools' `token` program is built from
`deps/cancho-token/src/token.cho`, which `scripts/deps.sh` fetches at a pinned revision and `.gitignore` keeps out of the history
(cancho-tools docs/token.md section 6). The change worker copies the checkout's tracked files only (section 16), so every copy lacked
`deps/`, the build tool's source check refused each change as `repo-invalid`, and no change of that repository could run (found on the first
tick of the second backlog trial, 2026-12-12).

The operator row may name such paths:

    "copy_untracked": ["deps/cancho-token"]

1 to 8 paths, each 1 to 160 bytes of letters, digits and `._/-`, relative, with no empty, hidden or `..` component; anything else is
`operator-invalid` with the reason `repos: copy_untracked is not ...`. After it copies the tracked files into `<ev>/base` (and `<ev>/fresh`),
the change worker copies each path from the checkout beside them, at the same place. Each must be, in the checkout:

* a directory, not a link, holding no link (a link could reach outside the checkout);
* holding no tracked file (the history's files come from the history, never from the working tree).

Anything else is `repo-untracked-missing`, and nothing is built: the step is held, like `repo-pin-mismatch`, and `retry:<id>` frees it once
the operator has fetched the paths. The worker never fetches: fetching is the operator's, in the tick that runs Forge (cancho-company's
`tick.sh` runs the repository's `scripts/deps.sh` after `git pull --ff-only`), so the worker's authority is unchanged (no network).

The copied paths are input, never output: the operator keeps them outside the row's `publish_allow` (cancho-tools' allows `contract/**`,
`tools/**` and `tests/**`), so a patch that touches one is refused as `patch-path-denied`, and a publish, which writes the checkout through
git, never carries them. Because the copy
is the checkout's working tree, what the build sees is what the operator fetched: the repository's own pin (cancho-tools' `scripts/deps.sh` checks out
the `TOKEN_REV` its CI names) is what makes it the right file.

## 43. A change abandoned after it was admitted: its steps stay, the unfinished ones pass

**Status: built and tested with stand-ins** (the `abandoned after:` cases of `tests/conformance/company_review.sh`; the `abandon:` cases of
`tests/conformance/company_change.sh`). Found live on 2026-12-12: `chg-0012`, whose fix had been merged by hand while its `pr` step was held
by `pr-base-moved`, was abandoned so that the held step would stop ending every run. Replay then stopped deriving its steps (section 32) and
refused its old `company.step.reviewed` record as `event-malformed`, so every verb of the company refused. The decision was taken out of the
journal by hand (a backup kept) and the company ran again.

- **What replay derives.** A change abandoned while *admitted* is still derived, its steps as they were: the records of them read as before.
  `status` shows it under `abandoned`; `change_state` still answers 4 (an internal 5 marks "abandoned after admission").
- **Its steps that were not accepted pass.** After replay, each derived step of such a change that is not accepted counts as done and is shown
  `passed`, as a passed-over step is (section 41): never admitted again, no artifact, and a hold on it lifted. A run neither starts it nor stops
  at it. Its accepted steps stay accepted; nothing published or opened is taken back.
- **What does not change.** A change abandoned while *proposed* derives nothing, as before. `abandon:` on an abandoned change is still
  `gate-unknown`, and `admit:` on it too. The journal gains no kind: the same `company.gate.decided` record.

## 44. The repository's whole suite before a patch is accepted: `suite`

**Status: built, and tested with a stand-in build tool** (`tests/conformance/company_change.sh`, the `suite` cases; unit tests). No live row has it. The suite and
its rerun call no model and were run on 45 patches (section 44.4). The one more build that answers a failed suite is **off unless the row asks for it** (`mend`), because
it has no passing measurement: the first one fails (section 44.2) and the second found too few changes to run on (section 44.4). Added 2026-12-12; `mend` 2026-12-14.

**Why.** The build tool runs the repository's unit tests and the script tests a change itself adds (section 29), not the scripts that were
there. In the second backlog trial (`backlog-trial-2.md`) five of sixteen pull requests were red in the repository's CI on tests that were there
before, and in four of those five the fix itself was right: the failure was found after Forge had finished with the change.

**The row.** The operator row may say how the repository's whole suite is run:

    "suite": { "command": "/abs/path/suite.sh", "timeout_ms": 900000, "mend": false }

`command` is held to `script_tests`' rule (1 to 512 printable bytes, no quote, no backslash), `timeout_ms` is 1,000 to 3,600,000. `mend`, true or false,
says whether a failed suite is answered by one more build, which calls a model; left out, it is false. Anything else is
`operator-invalid` with the reason `repos: suite is not ...`. A row without the key changes nothing.

**What the worker does.** After the patch is collected, applied and regenerated (`derive`), the change worker runs the command in a copy of the
untouched base with the patch applied, its output in `<ev>/suite-1.log`. The command's exit is its answer: **0** the suite passes, **1** it
fails, **anything else** (or the time running out) it could not say.

* It passes: the step goes on as before. `report.json` says `"suite":"passed"`.
* It could not say: `suite-unavailable`, the step is held, no model is asked.
* It fails: the command is run **once more on the same files** (`<ev>/suite-1-again.log`), and that run's answer is the one taken. Passing, the
  step goes on and no model is asked; `report.json` says `"suite":"passed-again"`, so a flaky test, or a race the change itself brings, is on
  record and not hidden. *(Added 2026-12-13, section 44.3.)*
* It fails twice: `suite-failed`, the step is held, and no model is asked. `suite-1.log` and `suite-1-again.log` say why.
* It fails twice and the row says `"mend": true`: **one more build** first. The build tool runs as a retry does (section 35), from the base plus its own patch, with refactor's rules, at
  most two attempts and **at most two model calls** in them (`cancho-build --max-calls 2`). Its request is the change's, a fixed frame (make the smallest change that makes the suite pass; keep what was asked for;
  correct the code when it is at fault; edit an existing test only when it contradicts the request or keeps a list the change has to be in; never
  weaken one) and the last 6,000 bytes of what the suite said the second time. The whole change against the base is put together, regenerated and put to the
  suite again (`<ev>/suite-2.log`, and `suite-2-again.log` after a failure). Passing, it is the step's patch (`"suite":"mended"`, or `"mended-again"` when
  it passed the second time only); failing twice, or with no answer from the build,
  `suite-failed`, and the step is held. The patch's bounds and the step's check judge what is left, as ever.

The checkout is asked for its state once more at the end (`repo-checkout-changed`).

**Why this may be fed back and the audit may not.** Section 8 never shows a builder the audit's result, because the audit is held out. The
suite is the repository's own: its files are in the builder's copy, and a person mending the change would run it.

**The command is the operator's because it runs what a model wrote.** As for `script_tests`, Forge adds no sandbox. It should have no network and
no way to write outside the copy, and it should print the failing test files by their path (`tests/conformance/test_x.py`): the build tool shows
the model a script whose name the request holds. It must also answer truly on the untouched base. A suite that fails there fails every
change, and with `mend` every change then pays for a second build.

**An edited test is named.** A builder told to make a suite pass can do it by changing the test. The frame forbids it and nothing checks the
meaning, so the pull request has a section, "This change edits tests that were already there", with the path of each test file the patch changes
and did not add. It is there for every change with a pull request text of its own, with or without `suite`.

**What it costs.** Without `mend`, the suite's time and no tokens, whatever its answer. With it, a change whose suite fails pays for a second build inside the same
start, and the per-change cap (section 23) is read between starts, not inside one, so such a change can end over its cap by up to that build
(measured before the bound on calls: 0.11 to 0.24 USD for four builds, 0.83 for a fifth; section 44.2; two calls are at most about 0.34, section
44.3). What it spent is recorded, whatever its ending. The whole step is still bounded by `build_timeout_ms`, the two builds and the runs of the
suite, four at most, together: a time left too short for the suite is `suite-unavailable`.

### 44.1 The measurement: the trial's five red patches (the rule, fixed 2026-12-12 before any model call)

**The question.** Does the one more build turn a red suite green without spoiling the fix or a test?

**The set.** The five pull requests of the second backlog trial that were red in CI: cancho-tools 156 (chg-0035), 157 (chg-0037), 158 (chg-0038),
160 (chg-0040) and 162 (chg-0028). The first build is replayed: the patch the live company's builder wrote (before regeneration), at its own base
commit and with the request that builder was given. Only the second build calls a model, the live company's (`claude-haiku-5-5`, the same
`cancho-build` and agent). The worker, the runner and the row's `suite` are this section's, in a scratch company; nothing is published.

**The suite.** A Linux container with no network that runs the steps of cancho-tools' CI job `gate`, because cancho-tools' main fails twelve of its
own tests on the Mac. Before the run it must pass on main and on the base commits, and fail on each of the five. The row's `script_tests` command runs
in the same container, which the live company's does not: a script test that cannot pass on the Mac would refuse every answer that edits it.

**A change counts** when its step is accepted with `"suite":"mended"`, the finder's held-out proof passes on the result, and no test that was there
is weakened: each edit to one is read by the session and quoted here.

**The rule.** At least **3 of 5** count, **none** is accepted with a weakened test, and the model spend is at most **2.00 USD** in all. A change
accepted with a failing proof does not count. One start each, no retry; a start the machinery spoiled before its model call is run again, and said.

### 44.2 The result: **fails, 2 of 5** (2026-12-12 and 13)

The container passed on main and on both base commits, and failed on each of the five with the tests that were red in CI. Spend: **1.40 USD**
(Forge's price table, the long-prompt prices; every second build was over 100,000 tokens). No test was weakened.

| PR | change | suite after the answer | proof | model calls, USD | counts |
|---|---|---|---|---|---|
| 156 | chg-0035 | green | passes | 1, 0.11 | yes |
| 157 | chg-0037 | green | **fails** | 2, 0.24 | no |
| 158 | chg-0038 | **red on another test** | passes | 1, 0.11 | no |
| 160 | chg-0040 | green | passes | 1, 0.11 | yes |
| 162 | chg-0028 | no answer (the build was `stuck`) | passes | 6, 0.83 | no |

The edits to tests that were there, each read: 156 and 160 add one fixture line for the new rule to `test_rules.py`. 157 changes `io.read-failed` to
`path.not-regular` for a FIFO in `test_move.py` and `test_io_hints.py`, which is what its issue asks for. 158 passes `--stdin` along with
`--max-stdin` in `test_run.py`, so the ceiling is still checked.

What the three misses say:

* **A green suite is not a right fix (157).** The new rule is missing from `move`'s own table, as it was in the first patch. No test of the
  repository looks at that for this path; the held-out proof does. Only a check against the issue would have caught it, and this section does not
  provide one.
* **A flaky test is read as a failure (158).** The answer mended the test that was red. The second suite was then red on
  `test_write_create.py`, a race that gives the other writer a 5 ms margin. On the same files, three more runs gave red, green, red, each time on
  that test alone. `suite` runs the command once and believes it, so it can pay a model for a flake and refuse a good change for one.
* **"At most two attempts" does not bound the money (162).** The two attempts made six calls: five were cut off at the output limit (16,000 or 32,000
  tokens) and the sixth did not compile. That one build cost 0.83 USD, over a whole change's cap of 0.50, and the cap is not read inside a start.

**So the key is not for a live row yet.** Before it is: a failed suite is run again before it is believed, and the second build gets a spend bound
of its own. A new measurement needs a new set, since these five have now been used to tune it.

### 44.3 The two corrections (2026-12-13, not measured on a model)

**A failure is believed when it is there twice.** A red suite is run again on the same files before anything follows from it, for the first patch
and for the answered one. This makes a flake rarer, it does not remove it. Change 158's suite was red, then red, green, red on the same files:
at that rate two runs are both red about half the time, and a good change is still refused. The cure for such a test is to mend the test. The other side: a fault the
change brings that shows only sometimes is now accepted more easily than by one run, which is why `report.json` keeps the word `-again`.

**The second build has two model calls.** An attempt is up to three calls, since a cut-off reply is asked again with twice the output limit, so
attempts could not bound the money. Calls can: `cancho-build --max-calls` (cancho-code pull request 157, `docs/repo-patch.md`, "A bound on the calls") counts them
over all the attempts. At the live model's long-prompt prices (0.50 in, 2.50 out, USD per million, table of 2026-10-14) the first two of
change 162's six calls cost 0.29 USD, not 0.83, and two calls that each fill 160,000 tokens in and 32,000 out cost 0.34. Every build that gave an
answer in section 44.2 gave it within two calls.

It is a bound on one build, not on the change: a first build near the cap of 0.50 and a second one still end over it. The build tool has to be one
that knows `--max-calls`; an older one refuses the option (exit 2) and the change ends `suite-failed`.

### 44.4 The second measurement: a new set (the draw and the rule, fixed 2026-12-14 before any suite run on it)

**The question.** With the two corrections of section 44.3, does the one more build mend a red suite, within its money, without spoiling a right fix?

**The pool.** Patches the live builder (`claude-haiku-5-5`) wrote for cancho-tools in earlier runs, kept on disk, none of them used to build or tune
this step, each for an issue with a held-out proof: 45 patches over 23 issues. They are the live company's changes chg-0001 to chg-0025 that have a
patch, the replays that tried the request writer (`m3`, issues 93 to 111) and the fourth-round replays (`r19`). The trial-2 changes are left out: five
were the last set, and the others are known to be green. Known beforehand: pull requests 89, 125 and 126 (chg-0003, chg-0025, chg-0015) were red in
CI, and 125 failed its proof.

**The draw, with no model.** In a fixed order (the live company's by change number, then `m3` by issue and try, then `r19` by number and try) each patch is
given to the real change worker as the first build, at its own base commit and with its own request, and the second build is a stand-in that gives
up at once. The suite is section 44.1's container with compiler 0.1.1, the pin of those commits; each base commit must pass it first. A patch
enters the set when the suite fails twice **and** its held-out proof passes on it. An issue enters once, with its first such patch, and its later patches are
skipped. The draw ends at **8** changes or at the end of the pool. With fewer than **5** there is no measurement.

A patch whose proof fails is listed and left out. This step cannot see that a fix is wrong (section 44.2, change 157), so such a patch measures
something else; leaving it out makes the set easier than the first one, and the two results are not to be compared as one number.

Every patch that is red and then green on the same files is listed as a flake the rerun caught, with its test.

**The run.** One start each, the live builder and model for the second build, with `--max-calls 2`. Nothing is published.

**A change counts** when its step is accepted with `"suite":"mended"` or `"mended-again"`, its proof still passes, and no test that was there is
weakened: each edit to one is read by the session and quoted here.

**The rule**, all of it:

* at least **60%** of the set counts (3 of 5, 4 of 6, 5 of 7, 5 of 8);
* **none** is accepted with a weakened test or with a proof that no longer passes;
* **no second build** costs more than **0.35 USD**;
* the model spend is at most **2.00 USD** in all. No start is made once 1.65 is spent.

No retry. A start the machinery spoiled before its model call is run again, and said.

**Before the draw (2026-12-14).** Two starts were lost to the session's own set-up (relative paths; the live row's pin, 0.1.2, on commits that pin 0.1.1);
no suite ran in them. The third drew one entry, chg-0001, and it was red for a fault of this step: a file the regeneration deletes was left
in the suite's copy as an empty one, because the Mac's `patch` does not remove it, and cancho-tools' package check refuses it. Every cancho-tools
change under `contract/` would have gone red and paid for a build. The patches are now applied with `patch -E`, in the suite's copy and in
a retry's two, and the draw was started again from its first entry. The proofs are run in the suite's container: the Mac's `python3` became 3.15
on 2026-12-13 and has no `jsonschema`. All 23 fail on an unpatched base.

**The result of the draw (2026-12-14): 3 in the set, so there is no measurement.** The rule asks for 5. All 45 patches were tried and no model was called.

| of 45 patches | |
|---|---|
| green the first time | 35 |
| red, then green on the same files | 5 (chg-0005; `m3` 94 and 100; `r19` 01 and 07) |
| red twice, proof fails: left out | 2 (chg-0015, chg-0025) |
| red twice, proof passes: in the set | 3 (`m3` 103 and 105; `r19` 01, second try) |

* **The flake is the commonest failure.** `test_write_create.py` was red in 7 of the 45 first runs, and it is the only failure in all five
  of the reds that went green. In `r19` 01's second try it is the only failure both times, so that entry is a right change refused for a flake, and nothing there is to be mended.
* **Two patches are what the second build is for**, 103 and 105, with one and the same fault: a new rule without its line in `test_rules.py`. It is the fault
  of changes 156 and 160, which the first measurement mended with one call each.
* **The two wrong fixes are stopped by the suite**, with no model: their own proofs fail as well.
* chg-0003, red in CI, is green here. Why was not looked into.

So the part that costs no tokens, the suite and its rerun, has its evidence: of 45 patches it stopped 4 that were faulty (the two wrong fixes, and 103
and 105) and 1 that was not (the flake, twice). The second build has no evidence beyond section 44.2, and this pool cannot give it.

**What follows (decided 2026-12-14).** The second build is the row's to ask for, `"mend": true`, and is off without it. A live row may then use the suite with no model
call, and hold a change that fails it, where today it becomes a red pull request. `mend` waits for a passing measurement, on changes that come up in use. Before
a live row has `suite` at all, `test_write_create.py` is mended, since at the rate above it would hold right changes.

## 45. The acceptance proof as steps of a flow: `repo.proof` and `repo.prove`

**Status: built 2026-12-15 (branch `proof-live`), tested end to end with a stand-in model (`tests/conformance/company_proof.sh`); in no live flow.** The proof itself, its form, its runner, its prompts and the vote are
[`acceptance-proof.md`](acceptance-proof.md); this section is how a company runs them. It is the shadow of that document's section 6.1: the verdict is written
in the pull request and the journal, and a person merges. No live flow has the two steps.

**The flow.** Two steps, off unless a manifest's flow names them:

    { "id": "proof",   "role": "writer",   "task_type": "repo.proof",   "needs": [], "input": "-" },
    { "id": "request", "role": "writer",   "task_type": "repo.request", "needs": ["proof"], ... },
    { "id": "fix",     "role": "builder",  "task_type": "repo.change",  "needs": ["request"], ... },
    { "id": "prove",   "role": "reviewer", "task_type": "repo.prove",   "needs": ["fix", "proof"], "input": "-" },
    { "id": "publish", "role": "system",   "task_type": "repo.publish", "needs": ["fix"], ... },
    { "id": "pr",      "role": "system",   "task_type": "repo.pr",      "needs": ["publish", "prove"], ... }

* `repo.proof` names a repository as `repo.request` does, and no `check`, `gate`, `change_kind`, `contract` or `library`.
* `repo.prove` needs exactly one `repo.change` step and one `repo.proof` step, and **that change step must need the proof step, directly or through its
  other needs**; otherwise `prove-step-invalid`. A step starts only when what it needs is accepted, and an accepted artifact's SHA-256 is in the journal and is
  read again before every step that needs it. So the proofs are fixed before the change begins, by the rules every flow already has, and no new record is
  needed (`acceptance-proof.md` section 3.1, point 1, designed one, `company.change.proof`). `artifact-invalid` is the answer to proofs that changed since.
* `repo.pr` may need, beside its one `repo.publish` step, one `repo.prove` step of the same change: the pull request then waits for the verdict. With any other
  second need it is `pr-step-invalid`, as before.

**The operator's side.** Two grants, and without either the steps are refused before they start (`proof-not-granted`, exit 1, nothing written):

    "proof": { "worker", "provider", "model", "key_file", "host", "max_tokens", "sheets" }      the model call, the shape of `request` (section 40)
    "repos": { "<id>": { ..., "proof": { "command": "/abs/path/proof.sh", "timeout_ms": 900000 } } }

`sheets` holds `instruction.txt` and `again.txt` (`prover/`). `command` is held to `suite`'s rules (section 44) and has no `mend`. It is run in the root of a copy, with two or three arguments, `<dir>` a
directory of Forge's for this step:

| call | what it does | exit |
|---|---|---|
| `command build <dir>` | builds the copy's tools into `<dir>/built`, and writes what each says of itself: `<dir>/texts/tools.txt`, one name a line, and `<dir>/texts/<tool>.txt` | 0, or it could not |
| `command run <dir> base` | runs `<dir>/proof.json` against `<dir>/built` with `proof_run`, its lines on standard output, each command's output left in `<dir>/out` | `proof_run`'s: 0 ok, 1 refused, 2 unreadable; anything else it could not say |
| `command run <dir> change` | the same on the change; it need leave nothing in `<dir>/out` | the same |

It runs what a model wrote, so it belongs where the suite runs: a container with no network, no capability, and, for `run`, nothing of the home. On a change `<dir>` should be
mounted read only for `run`. Forge adds no sandbox, as for `suite`.

**`repo.proof`** (`src/company_proof_step.cho`):

1. The change worker, kind `proof-build`: the checkout's tracked files at its checked state into `<ev>/base`, as for kind `copy`, then `command build`. `<dir>` is `<ev>/prover`.
2. Three proofs, one after the other, each in its own context: the prompt (`instruction.txt`, the issue and its numbered "done when" lines, the text of the tools it is about), one call of the
   operator's request worker (section 40's, unchanged: the network and no programs), the reply's form, and the proof on the base (the change worker, kind `proof-base`: no copy is
   made, `command run <dir> base`). A fault of the form and a fault found on the base are each given back once, so a proof has at most three calls and a step nine.
3. `proofs.json`, the artifact (`forge-proofs/1`): for each of the three, `n`, how it ended (`ending`: `ok`, or the rule that refused it), its `tries`, and, when it ended
   `ok`, the SHA-256 of its file `proof-<n>.json` and the lines it leaves to a test (`a_test`, listed `a-test`) or cannot say (`cannot_say`, listed `cannot-say`). The proofs
   stay in their own files, so the list can be read by a step that must not see them; the prove step reads a proof only when its bytes are the listed digest, and one that
   is not is `proof-changed`, not used. Every answer and what was said of it is kept beside them (`reply-<n>.<try>.txt`, `verdict-<n>.<try>.txt`).

The runner's rules are the ones a proof ends with: `proof-unreadable`, `proof-line-missing` (given back once), `proof-passes-on-base`, `proof-wrong-about-today`,
`proof-unsteady` (given back once), `proof-failed` (on the change), `proof-unavailable` (the command could not say, or the tools were not built: never given back), and
`proof-request-failed`.

**The change worker's four kinds** (`workers/repo_change.cho`, `src/repo_task.cho`): `proof-build` and `proof-build-change` make the copy `<ev>/base` (the second
applies `<ev>/change.patch` to it with `patch -E -p1`, and a patch that does not apply is `patch-not-applicable`) and run `command build`; `proof-base` and
`proof-change` make no copy and run `command run` on what the last build left. The worker reads the command's last line and believes it only when it agrees with the
exit code (`ok` with 0, another rule with 1 or 2); any other answer is the worker's code `proof-unavailable`, a run that ended, not a step that is held. It asks the
checkout again after the command, as it does after a build (`repo-checkout-changed`).

**It never stops the change.** A proof that is refused is recorded with its rule; a step in which none is usable is accepted with none, and the pull request is opened as today. Only what
says nothing about the proof stops it: a file or the journal that cannot be written, a need that changed. What the calls spent is recorded call by call, whatever their ending, and counts
toward the change's cap (section 23), which is read between starts: the step can pass it by its own calls (measured: 0.02 USD an issue for the three, 19 issues; nine calls at the bound, about 0.22).

**`repo.prove`** (`src/company_prove_step.cho`), after the change step is accepted, so after its audit and suite:

1. `proofs.json` is read (its bytes checked against the journal). A proof is usable when it ended `ok` with no line it cannot say. With fewer than two usable, nothing is run.
2. The change worker, kind `proof-build-change`: the copy, the accepted patch applied to it, `command build`.
3. Each usable proof: kind `proof-change`, `command run <dir> change`. Exit 0 it passes; 1 it fails; anything else it did not say.
4. `acceptance.json`, the artifact (`forge-acceptance/1`), and the verdict (`src/proof_vote.cho`, pure): `holds` when two or three pass, `fails` when two or three fail,
   `unsettled` otherwise. Each proof is `passes`, `fails` (with the case, its why, the command and its exit status, from the runner's lines) or `not-used` (with why).

It calls no model. Every verdict accepts the step; a copy or a build that failed is `unsettled`, with its reason.

**The builder never sees a proof.** They are in the execution directories of the two steps and nowhere else: not in the request writer's prompt, its input, the builder's or the reviewer's (`take_needs`
checks a need of these steps and gives no copy of it). It is a rule of what Forge hands over, not a wall: every step runs as the same user. A test looks for a word of the proof in every file of the
other steps.

**What the pull request says.** In its section "Shadow verdict", before the line on merging: `acceptance proof: holds (3 of 3 proofs pass)`, then a line for each proof: passes; fails, with the case, why and the exit code; or why it
was not usable, and the "done when" lines that a proof says a test of the change answers for (`a-test`) or that it cannot say. The case's name is a model's, so it is written as code. The record
`company.pr.verdict` gets `acceptance`: `holds`, `fails`, `unsettled`, or `none` for a change with no such step; a record from before has no such field. The 20 pull requests of section 6.1 are counted from it.

**The policy.** `merge_policy` gets a tenth fact, `acceptance`, the last of the evidence: present when the verdict is `holds`, absent otherwise. `gate` is still absent on every
pull request, so the verdict's line is what it was, and Forge merges nothing.

**A change under way when the flow gains the steps** (section 41): its proof step is passed over, since the change began without it, and its prove step, when it still runs, says `unsettled`, "the change
began before its flow had proofs". Nothing is written after the fact.

**A step killed half way** is started over: its replies are asked for again, at most nine calls more, and what the first start spent stays recorded, because the usage file is added to and never begun again.

**Refusals.** `proof-step-invalid` (no `repo.prove` step needs the `repo.proof` step: its proofs would be paid for and never read), `prove-step-invalid`, `proof-not-granted`, and `operator-invalid` for a grant or a row's `proof` of another
shape. The rules a proof is refused with are `acceptance-proof.md` section 3.5's; `proof-request-failed` is new: the model was not reached, or its reply was cut twice.
