# One company per repository: the owners file (D1)

> Designed 2026-12-08, at the owner's word ("do D1 first"), from decision D1 of [`company-board.md`](company-board.md) section 4.
> *(built 2026-12-08)*: `src/company_owners.cho`, `src/company_owners_io.cho`, the check in `company run`, `publish` and `pr`;
> `tests/company_owners_test.cho`, `tests/conformance/company_owners.sh`. Section 6 reads the build against section 4.

## 1. The problem

Nothing stops two companies listing the same repository. Until 2026-12-08 the operator had two: `cancho-maintainers` (repositories
`gateway` and `tools`) and `cancho-tools` (repository `tools`), both over alpibrusl/cancho-tools. Only the timer kept them apart,
because it ticked one of them. Two companies on one repository means two budgets, two journals and two admit rules over the same
code, and two branches with the same fix: every rule of [`company.md`](company.md) assumes one company per repository and none
checks it.

`cancho-maintainers` was retired by hand the same day (the operator's directory was renamed; nothing ticks it). This document is the
other half of D1: the check, so the overlap cannot come back by mistake.

## 2. The owners file

A file of the operator's, outside every company directory, shared by every company of the operator:

```json
{ "repos": { "alpibrusl/cancho-tools": { "company": "cancho-tools" },
             "alpibrusl/cancho-os":    { "company": "cancho-os" } } }
```

* Keyed by **slug** (`owner/name`, `repo_row.slug_ok`), not by a repository id: an id is a name one operator file gives a row, and
  two companies may call one repository by two ids. The slug is what both would push to.
* `company` is the `id` of the one company's manifest that may list the repository.
* Closed: the file has only `repos`, a row has only `company`. It is the start of the registry of
  [`autonomy.md`](autonomy.md) section 3; that registry's other fields (`branch`, `gate`, `pins`, `needs`, `policy`) are added to a
  row when they are built, each with its own check. (`autonomy.md` uses `owner` for a role, `builder`; this file says `company` so
  the two words do not meet.)
* At most 64 KiB and 256 rows; a slug once (a second row with the same slug makes the file invalid: two owners say nothing).

The operator file names it: `"registry": "/abs/path/owners.json"`, an absolute path `gate_task.path_ok` takes. An operator file
without `registry` is not checked at all, as before; this is said, not hidden: the check binds an operator who turns it on.

## 3. The check, and its refusals

Before a command of a company writes anything outside the company directory, Forge reads the owners file and, for every repository
the manifest lists that has a row in the operator file, takes the row's `slug` and looks it up:

| rule | when | what is printed |
|---|---|---|
| `registry-invalid` | the operator names a file that cannot be read, is over 64 KiB, is not JSON, or is not of section 2's shape | `reason:` the first thing wrong |
| `repo-unregistered` | a listed repository's row has no `slug`, or its slug is on no row of the owners file | `repo:` the id |
| `repo-owned` | the slug's row names another company | `repo:` the id, `company:` the owner |

A repository the operator file has no row for is left to `repo-unconfigured`, found when a step of it starts, as today.

The commands that check, because they are the ones that write to a repository or its remote:

* `forge company run`, and so `forge company tick`, whose run publishes and opens pull requests (`auto_publish`, `auto_pr`);
* `forge company publish`;
* `forge company pr`.

`intake`, `notify`, `waiting`, `board`, `status`, `decide` and `authority` do not: they write only the company's own journal and
files, or nothing. A tick's intake may therefore admit a change for a repository another company owns; its run then refuses before
any step starts, and the refusal is in the tick's log.

The check is the same pure function in every command (`src/company_owners.cho`); reading the file is one more function
(`src/company_owners_io.cho`). Nothing is written to the journal: a refusal here is about the operator's files, not the company's
state, and is gone when the operator fixes them.

## 4. Pass rule (fixed before the build)

The build passes when all of these hold, and is not called done otherwise:

1. The three tags are in [`architecture.md`](architecture.md) section 7, each with a test that reaches it.
2. Unit tests (`tests/company_owners_test.cho`) cover: an owned repository is taken; another company's is `repo-owned`; a missing
   slug, and a slug on no row, are `repo-unregistered`; each shape fault (not an object, an unknown key, a row with an unknown key,
   a bad slug, a company that is not 1 to 64 bytes, a slug twice, over 256 rows) is `registry-invalid`; nothing too short or too large traps.
3. A conformance script runs the built `forge` and shows, for `company run`, `company publish` and `company pr`: each of the three
   refusals, with nothing written to the journal; and that an operator file without `registry` runs as before.
4. `operator-invalid` with a reason for a `registry` that is not an absolute path.
5. The gate (`scripts/gate.sh`) passes, and CI passes.
6. On the operator's real files (`cancho-company`): an owners file naming `alpibrusl/cancho-tools` for `cancho-tools` lets the
   company run; pointing the retired `cancho-maintainers` manifest at it is refused `repo-owned` for `tools` (shown on a copy,
   never on the retired directory itself).

## 5. Not in this

* The registry's other fields and the merge policy of `autonomy.md` sections 3 and 4.
* D2 to D4 of `company-board.md` (work across repositories as issues).
* A company that is not run by this operator: the file binds the companies whose operator files name it, and no other.

## 6. As built, read against section 4 *(2026-12-08)*

1. The three tags are in `architecture.md` section 7 and `company.md` (section 39 and its refusal table); the gate's tag check reads
   `src/company_owners.cho` and `src/company_owners_io.cho`. **Holds.**
2. Six unit tests (`tests/company_owners_test.cho`) cover every case listed. Three changed copies of `src/company_owners.cho` (the owner
   comparison dropped, the two-rows check dropped, the row bound moved by one) each fail at least one of them. **Holds.**
3. `tests/conformance/company_owners.sh`, 40 checks: for each of `run`, `publish` and `pr`, `repo-owned` (naming the repository and its
   company), `repo-unregistered` (a slug on no row; a row with no slug), `registry-invalid` (a row with a key more, with its reason; a torn
   file; a file that is not there), the journal unchanged by every refusal, and an owned repository giving the same status and refusal as an
   operator file with no `registry`. **Holds.**
4. A relative `registry` is `operator-invalid` with the reason `registry is not an absolute path`, for all three commands. `publish`
   printed no reason for any `operator-invalid` before; it now prints `company_step.operator_reason`'s, as `run` and `pr` did. **Holds.**
5. See the pull request's CI.
6. On copies of the operator's files (no workers, no reviewer, no fetch: nothing could call a model or the network): `cancho-tools` with
   an owners file giving it alpibrusl/cancho-tools runs as without one (`done: steps accepted 17`, twice each way). The retired
   `cancho-maintainers` is refused before anything is written, but at its first repository: `repo-unregistered` for `gateway`, which
   the owners file does not name. With gateway given to `cancho-maintainers` in a second copy of the file, it is `repo-owned` for `tools`,
   `company: cancho-tools`, and its journal is unchanged. **Holds, with that correction to the wording of section 4 item 6**: the
   first refused repository is reported, so the retired company is refused at `gateway` unless the file names gateway.

Seen while measuring, not a finding of this change: on the copies, `company run` answered `error: cannot take the lock of the
company directory` (exit 3) four times in two shell commands, the copied `lock` file removed or not, and then, with nothing changed,
ran every time; the released `forge` took the same lock in between. Not
reproduced; noted so a second sighting has the first.
