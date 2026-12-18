# A retry re-checks the recorded patch first

Status: built (2026-12-18). Code: `src/company_recheck.cho`, the `r:`/`q:` ledgers of `src/company_state.cho`, `company_run.next_action`.

## 1. Why

A `repo.change` step whose check fails is held (`check-failed`) until a person records `retry:<step>`. Before this, the run then
built the change again from nothing: a new model call, a new patch. When the check was what was wrong, that threw away a patch the
fixed check would have taken. cancho-tools chg-0045 (2026-12-18) is the case: the first build's patch scored 3/4 only because the
operator's check counted Python script tests and not cancho ones. Once the check was fixed it scored 4/4, but the retry rebuilt, spent
$1.10 in 11 calls, wrote a test that did not compile and ended `change-stuck`. The good patch was put on main by hand
(cancho-tools PR 176).

## 2. The rule

The first admission of a `repo.change` step (not a `retry`-kind step) after an approved `retry:<step>` that freed a `check-failed`
hold re-checks the patch the journal recorded for it. It makes no model call:

1. The run writes `company.step.rechecked` (`task` the step, `patch_sha256` the recorded patch), then `company.step.admitted`.
2. It reads `<step>/ev/change.patch`. Not there, unreadable, or whose SHA-256 is not the recorded one: `artifact-invalid`
   (`reason: not the patch the journal recorded` for the last), recorded as `check_unavailable`, and the step is held.
3. It bounds the patch again (`patch_check`, the operator's row as it is now): a patch out of bounds is `change-refused` with its
   `patch-...` tag, as for a build.
4. It runs the step's check on it (`check_and_accept`): 0 is accepted, as a build's patch is; a failure is `check-failed`, held.

A re-check is owed once per recorded patch. After it, held again for any reason, the next approved `retry:<step>` builds again,
as before this change. So a person who wants a new build after a good re-check failed approves the retry a second time.

## 3. Budget

A re-check spends nothing, so `company_run.next_action` does not hold the step back on a spent budget, the rolling cap or its
change's caps while a re-check is owed, and `change_held_by_cap` does not count it (no `cap:` item waits on it). The re-check's
admission is not counted among the change's model admissions (`t:`), so it uses none of `max_attempts`.

## 4. State

Kept in the change ledger (`chginfo`), by step id: `r:<id>` 1 a patch was recorded (`company.step.change`), 2 its check failed
after that (a re-check is owed once the step is freed), 4 a re-check's admission is next, 3 the re-check ran; `q:<id>` where the
patch's SHA-256 is kept in the artifact buffer. `company.step.accepted` and `company.step.check_unavailable` clear `r:`. Only a
`repo.change` step of a kind other than `retry` sets it. A journal written before this change has no `rechecked` record and replays
as before: a step it holds is re-checked at its next approved retry.
