# Opening the pull request: `forge company pr`, through the operator's `fetch`

**Status: slice P1 built (the verb, `docs/company.md` section 31), tested against a stand-in for `fetch` that keeps a real git
repository as the remote; never run against GitHub (no token existed when it was written). Slice P2 (the flow step `repo.pr`, section 7)
built the same way (`docs/company.md` section 31a). Slice P3, the text from the change (section 10), designed 2026-11-30. The cancho-vcs adapter (section 9) is design.** Written before the code; where the code differs, this text is corrected in place.

## 1. The gap

`forge company publish` and the `repo.publish` step (`auto-publish.md`) end at a **local** branch and commit and a `steps/<id>/pr.md`.
Pushing that branch and opening the pull request was left as a person's act, for two reasons: Forge had no network, and the only way to
push was `git push` with a credential in Forge's reach. Section 4 of `autonomy.md` designed the way out: a credential that can open
pull requests and push branches and nothing else, used by a program whose reach is checked. This document builds the first half.

## 2. The rule: every network byte through one checked binary

* Forge **does not gain a network row.** Its `cancho authority` is unchanged: the verb runs a worker the way every company verb does
  (`worker.run`, `exec_under` the operator's workers directory).
* The worker, `workers/repo_pr.cho`, has `Exec` narrowed to `/bin/sh` and no network either. It starts two programs: `git`, on the
  checkout, **read-only** (`cat-file`, `rev-parse`, `diff-tree`, `remote get-url`), and the operator's **`fetch`** (cancho-fetch).
* `fetch` is built by the operator for **`https://api.github.com` only**, with the token as a credential file baked into the build
  (`fetch_build.py --host https://api.github.com --credential api.github.com=<path>`). Its authority row names that host and that file and
  nothing else. Forge and the worker never read the token, never name its file, and pass no flag that could select another host or
  credential: there is none.
* **No `git push`.** The commit is rebuilt on GitHub with the Git Data API (section 3). Git's own transport, whose reach no authority
  report shows, is not used.

The token the operator makes is a **fine-grained token** for the company's repositories with *Contents: read and write* and *Pull requests:
read and write*. What keeps it off `main` is the host, not Forge: a ruleset on each repository that requires a pull request for `main`
and forbids force pushes and deletion (`autonomy.md` section 4). Without that ruleset the token can write `main`; Forge's code never
asks it to, but that is good behaviour, not a control. *(The ruleset is the operator's one-time setup; on 2026-11-28 neither pilot
repository had one.)*

## 3. What the worker does, in order

The request names the checkout, the repository's `owner/name`, the published branch and commit (from the journal's
`company.step.published`), the base branch, the author, the title and body of the pull request, and the `fetch` binary.

1. **The checkout** (git, local): the toplevel of a git repository whose `origin` is `github.com/<owner>/<name>` (as the publish worker
   holds it), holding the commit (`pr-checkout-invalid`, `pr-commit-missing`). The commit must have **exactly one parent** and change only
   blobs (modes `100644`, `100755`, `120000`): a merge, a root commit, a submodule entry or more than 64 changed paths is
   `pr-commit-unsupported`. From git: the parent `P`, its tree, the commit's tree `T`, the changed paths (`diff-tree -r --no-renames`), the
   message.
2. **Is it there already?** `GET /repos/O/N/git/ref/heads/<branch>`. 404: go on. 200: the commit it names must have tree `T` and parent
   `P` (`GET .../git/commits/<sha>`), else `pr-branch-exists`; when it does, skip to step 6 (a rerun after a partial run).
3. **The base has not moved:** `GET .../git/ref/heads/<base>` must name `P`, else `pr-base-moved` (the change was made against a `main`
   that is no longer the head; a person or a later slice re-derives it, nothing is merged blind).
4. **The objects:** for each added or modified path, `POST .../git/blobs` with the content in base64; the answer's `sha` must be the
   local blob id (`pr-tree-mismatch`). A request body over 1,048,576 bytes is `pr-file-too-large` before anything is sent; over 65,536
   the worker passes `--max-request-bytes` (cancho-fetch's ceiling flag). Then `POST .../git/trees` with `base_tree` = `P`'s tree and one
   entry per changed path (a deleted path has `"sha": null`). **The answer's `sha` must equal `T`**, else `pr-tree-mismatch`: git's tree id
   is a hash of the content, so equality proves the remote tree is byte for byte the one Forge published.
5. **The commit and the branch:** `POST .../git/commits` with the message Forge wrote, the tree `T`, the parent `P` and the operator's
   author (`github.author_name`, `github.author_email`): this is also what replaces the author built from the host name that Forge's local
   commits carry. Then `POST .../git/refs` for `refs/heads/<branch>`. A 422 there (the branch appeared since step 2) is checked as in
   step 2.
6. **The pull request:** `GET .../pulls?head=O:<branch>&state=all`; one found is the answer (`"found": true`); none, `POST .../pulls`
   with the title, the body, `head` the branch and `base` the base branch.

The answer is `{"ok":true,"number":N,"url":"https://github.com/O/N/pull/N","commit":"<remote sha>","found":bool}`, or
`{"ok":false,"rule":"<tag>","message":"...","detail":"..."}`.

**Reading `fetch`.** One process per request: `fetch --host api.github.com --accept application/vnd.github+json --timeout-ms 30000
--max-bytes 4194304 [--body-stdin --content-type application/json] METHOD PATH`, through `/bin/sh -c 'exec "$0" ...' <fetch> <method>
<path>`, so no value is ever spliced into the shell's text. Its stdout is the envelope `fetch.v1`: `{"ok":true,...,"data":{"status":N,
"body":"..."}}` or `{"ok":false,...,"error":{"rule":"fetch.<x>",...}}`. A refusal of `fetch` is `pr-fetch-failed` with fetch's rule as
the detail; a status the step does not expect is `pr-http-status` with the method, the path and the status; an answer that is not an
envelope, a body `fetch` gives in base64 (`body_encoding`: the GitHub API answers UTF-8 JSON, so this is not one of its answers), or a
body that is not the JSON the step reads is `pr-answer-malformed`. The detail is built from those fields only: no text of a response reaches a command line, the journal or the
terminal unfiltered (`publish_plan.put_clean`).

## 4. What Forge does around it

`forge company pr <company-dir> <operator-file> <step-id>`, under the company's lock:

* the manifest with its derived steps (as `change add` loads it), the journal replayed, the operator file (`operator-invalid` as ever);
* **`pr-not-configured`**: the operator file has no `github` object, or the step's repository has no `repos` row with a `slug` and a
  `checkout`, or the slug is not on the publish allow-list (`publish_plan.repo_ok`);
* **`pr-not-published`**: the journal holds no `company.step.published` for the step;
* **`pr-text-missing`**: `steps/<id>/pr.md` is not there or is not a title line, a blank line and a body;
* when the journal already holds a **`company.pr.opened`** for the step, nothing is started: the verb prints it and exits 0;
* otherwise the worker; on `ok`, the record `company.pr.opened` (`task`, `number`, `url`, `commit`) is appended and printed.
  A worker that ends without a reply, or with one that is not the shape above, is `pr-worker-failed`.

The pull request's body is `pr.md` without its title, with the paragraph that says *"Not done: the branch was not pushed..."* replaced
by one that says the branch was put on GitHub by `forge company pr` and that the remote tree was checked equal to the local one.

The operator file's new object (closed, every key required, `operator-invalid` with a `reason:` otherwise):

```json
"github": {"fetch": "/abs/path/to/fetch", "author_name": "A Name", "author_email": "a@example.org", "base": "main"}
```

`fetch` an absolute path that `gate_task.path_ok` takes; `author_name` 1 to 100 bytes with no control byte and none of `<>"\`;
`author_email` 3 to 254 bytes of one `@` and no blank, control byte or `<>"\`; `base` a branch name `publish_plan.branch_ok` takes.

## 5. Failure and rerun

Nothing the worker does can be undone by Forge, so it is built to be **run again**: blobs and trees are content-addressed (sending them
twice is harmless), a branch that exists with Forge's tree and parent is Forge's, and a pull request that exists for the branch is
recorded rather than opened twice. A run stopped anywhere (a timeout, a 5xx, a killed worker) leaves nothing a second run trips on,
**except** a branch that a person moved, which is `pr-branch-exists` and waits for a person.

A commit object made by a run that died before the branch existed stays on GitHub unreferenced and is collected by GitHub; it is not
reachable from any branch.

## 6. Tests (stated before the code)

* `tests/pr_plan_test.cho`: base64 against RFC 4648's vectors; the `diff-tree` line reader (added, modified, deleted, a submodule, a
  rename that `--no-renames` would not give); the request bodies (blob, tree with a deletion, commit, ref, pull) as exact JSON; the
  envelope reader (a 200, a 404, a fetch refusal, a body in base64, garbage); the PR text (the *Not done* paragraph replaced, a text with
  no title); the `github` object of the operator file.
* `tests/conformance/company_pr.sh`, with **a stand-in for `fetch`** (`tests/conformance/stub_fetch.py`, a test double): it answers the
  Git Data and pulls endpoints by keeping a **real bare git repository** as GitHub's side, so blob and tree ids are git's own and the
  tree check is a real one. Cases: the good path (the remote branch's tree equals the local commit's, the author is the operator's, the
  pull request is opened with the title and the rewritten body, the record is in the journal); a second run starts nothing (the stand-in's
  log is empty); a run that failed on `POST /pulls` (a 500) then succeeds on the rerun, reusing the branch; a pull request that exists is
  found; and one case per tag.

## 7. Slice P2: `repo.pr` as a step *(built; see the note at the end of the section)*

As `repo.publish` (`auto-publish.md`): a task type `repo.pr`, role `system`, `needs` exactly the `repo.publish` step; ready when that is
accepted; allowed only when the operator file has an **`auto_pr`** row for the repository (`{"<repos id>": {}}`), else
`pr-auto-not-granted`. It runs the same code as the verb and its evidence is the record. A refusal is `check-unavailable` with the reason
`pr-refused`, as a publish refused after admission is. Not built in P1 because the verb has not yet opened one real pull request; the
step waits for that measurement.

*Built 2026-11-28, before that measurement* (the operator asked for it while the token did not exist). As designed, with these details: the
step must need exactly one `repo.publish` step that needs one `repo.change` step (`pr-step-invalid` otherwise, exit 1, not admitted); the record
`company.pr.opened` is the change step's, as the verb's is, so a pull request a person opened with the verb is adopted; `auto_pr` is valid only
beside `github`, and each entry is an empty object. The measurement against GitHub is still owed before any company relies on it.

## 8. What this does not grant

No merge, no review, no status, no workflow, no tag, no release, no write to the base branch. No second host. No credential in Forge's
or the worker's hands. The merge policy (`autonomy.md` section 4) stays design.

## 9. cancho vcs as the main remote *(design only)*

The user's direction (2026-11-28): **cancho vcs as the version control of record, git and GitHub as backup and public surface.** What
exists and what does not, read on 2026-11-28:

* **Built, local:** the compiler's `cancho vcs` (`cancho/docs/vcs.md`, `vcs-cli.md`): a content-addressed store, an op log of
  function-level operations, a gate that type-checks a candidate, attestations sealed with Ed25519, `publish`, `sync`, `lock`, `fetch`
  of a locked store into a directory. Forge reads and writes such checkouts: a `repos` row with `"vcs": "cancho"` is accepted, and the
  change and publish workers keep a branch as `cancho vcs branch`/`record` (`repo-vcs.md` sections 2 and 7).
* **Not built:** a transport and a host. `cancho/docs/vcs-publish.md` says so itself: the first publish slice is scoped *before* any
  HTTP push or pull, and there is no server a remote branch or a review could live on. So today there is no "remote" for Forge to open a
  change on except GitHub.

How this verb is shaped so that a cancho-vcs remote is a second adapter and GitHub stays the mirror:

* The worker's request names **what** is published (the commit and its tree, the branch, the base, the text) and **where**, as a
  repository row; the four network steps of section 3 (does the branch exist, has the base moved, put the objects, open the request) are
  the adapter's. A cancho-vcs adapter would answer the same four with its own objects (a change id instead of a commit, an attestation
  instead of a tree id) behind a host the operator builds `fetch` for, and the record `company.pr.opened` would hold its id and URL the
  same way.
* For a row with `"vcs": "cancho"` the verb refuses today (`pr-not-configured`, reason: no remote for cancho vcs).
* When a cancho-vcs host exists, the order is: the change goes to cancho vcs first (the record of truth: its op log and attestations),
  and the git mirror is **derived** from it (a `git` export of the same tree, checked equal as section 3 checks it) and pushed by this
  verb. The tree-equality check is what makes the mirror trustworthy without trusting the mirror.

## 10. Slice P3: the pull request's text, from the change *(designed 2026-11-30)*

**Why.** The first pull request the pilot opened (alpibrusl/cancho-gateway#73, gateway issue 57) was titled *Apply the change of step
chg-0005.build (company cancho-maintainers)*, did not name the issue it answered, and said "this pull request was not opened" in a pull
request that was open **[measured: the PR as opened, 2026-11-30]**. A person reading it had to open the company directory to learn what
it was for. Everything that text lacked, Forge already holds: the change's title (`company.change.proposed`), the issue URL (intake's
`source_ref`, or an operator's `url=`), the request (`changes/<id>.txt`) and, when the flow has one, the review's items (`review.json`).

**What `steps/<id>/pr.md` says, for a step that belongs to a change** (a step of the manifest's own keeps today's text):

1. **The title** is the change's title, cleaned as every title is (no control byte, no backquote).
2. **`Refs <url>`** when the change has an issue URL. `Refs`, not `Closes`: a change is often one slice of an issue (issue 57 was), and
   closing an issue is a person's act.
3. **What this is**: the paragraph of today, without the sentence that goes stale once the pull request is open; instead: the branch
   reaches GitHub only by a person's act (`forge company pr`, a `repo.pr` step the operator granted, or a push). Forge never pushes on its
   own.
4. **The request**, as the builder was given it (`changes/<id>.txt`; when the change step needs a `repo.request` step, that step's
   `request.txt`, and the summary says the request step wrote it: `request-step.md` section 9; at most 6,000 bytes; longer, it is cut and
   the cut said, naming the file), in a
   collapsed block, inside a fence the text cannot close.
5. **The review**, when a `repo.review` step of the same change needs this step and its `review.json` exists: the verdict and each item
   as `file:line: claim`, under a sentence that says the review is advisory and can be wrong (R-4, `review-step.md` section 9c: it named
   the fault in 48 of 51 faulty patches and raised a concern on 23 of 24 correct ones). No review step, or no `review.json` yet: the
   section is left out, not written empty.

**What does not change.** The patch, the branch, the commit and its message, the provenance file, and the rule that the text is
written once, at publish, and hashed with nothing: `forge company pr` sends it as it is. A text over GitHub's limit cannot arise (6,000
bytes of request, a review reply under Forge's own reply cap).

**Kept in the state.** The issue URL of a change becomes readable by change id (`company_state.change_issue`), from the same record
intake already reads to refuse a second filing.

**Tests, stated before the code** (`tests/conformance/company_change.sh`, the derived change): the title line is the change's title; a
change filed with `url=` has `Refs <url>` and one without has no `Refs` line; the request's text is in the body; the stale sentence is
gone; a step of the manifest's own keeps its old title. The review section is tested by unit tests only (`tests/publish_plan_test.cho`: the parsing of `review.json` and the rendering); the stand-in
reviewer reads its mode from a brief that a change step frames, so an end-to-end case would need a second stand-in. Its first end-to-end run is the
pilot's next change.
