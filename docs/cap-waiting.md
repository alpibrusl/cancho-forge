# A change at its cap waits for a person: the item `cap:<change>`

*Designed 2026-12-08, at the board's word ("yes to both": abandon chg-0004 and chg-0006, and design this). Not built. Found on the first
day of slice B's week on cancho-tools. The other half of the same finding, a cap that holds **inside** one start, is
[`start-cap.md`](https://github.com/alpibrusl/cancho-forge/blob/start-cap/docs/start-cap.md) (branch `start-cap`); this design does not
depend on it.*

## 1. What was found

Two changes of cancho-tools went over their per-change cap of 0.50 USD (`company.md` section 23), and neither said so to anyone:

| change | issue | starts | spent | how each start ended |
|---|---|---|---|---|
| chg-0004 | cancho-tools#84 | 1 | 0.83 USD | `change-stuck`, no patch: the model wrote `toolbox/path.cho`, a path that does not exist (the module is in `contract/`) |
| chg-0006 | cancho-tools#91 | 2 | 0.90 USD | `change-stuck` twice, no patch: a body it was not shown, a type error, a test that ran no test |

From then on every tick ended `refusal: budget-exhausted`, `window: change`, exit 12, in a log. `forge company waiting` listed neither
change, so `notify` sent nothing and the board showed no item. Section 34 says so ("Not built: the rolling and per-change caps as
items"), and section 23 says the only way out is to raise the cap in the manifest, which raises it for every change. A person found
them by reading a tick log. Both were abandoned on 2026-12-08 (`abandon:`, section 32), with the reasons in the journal.

## 2. What changes

1. **An item.** `waiting` lists `cap:<change>` for every admitted change, not abandoned, whose model steps are held by the per-change
   cap: its cost at or over `per_change.max_cost` (`detail` begins `cost`), or its admissions at `per_change.max_attempts` (`detail` begins
   `attempts`). `detail` is one line of facts, never advice:
   `cost spent=<micro> cap=<micro> starts=<n> last=<tag> patch=<bytes>`, where `last` is the rule the change's last model start ended
   with (`change-stuck`, `script-test-failed`, ..., or `accepted`) and `patch` the bytes of the patch it made (0 for none). Both come from
   the step's own records (`steps/<id>/journal.jsonl`, `steps/<id>/ev/report.json`): the company journal does not hold how a start
   ended (it holds `step.admitted` and `spend.recorded` only), so `waiting` reads them, new code; a record missing or torn is `last=unknown`. `change`
   and `title` are the change's. `notify` sends it as it sends any item; the board shows it under "Waiting for a person".
2. **Two answers, both gates in the family of `admit:`, `retry:` and `abandon:`.**
   - `forge company decide <dir> abandon:<change> approved <reason>`: as today (section 32). The item is cleared, because the change is
     no longer admitted.
   - `forge company decide <dir> cap:<change> approved <reason>`: **one more start for this change only**. Replay gives the change one
     allowance: its cost cap becomes `max_cost × (1 + a)` and its attempts cap `max_attempts + a`, where `a` counts the `cap:` approvals
     recorded while the change was at its cap. One approval is one start. The item is cleared and comes back, with new facts, if that
     start also ends at the cap. `rejected` is recorded and changes nothing. A `cap:` gate for a change that is not at its cap is
     `gate-unknown` (exit 1, nothing written), as an `abandon:` of an unknown change is.
3. **The rolling and lifetime caps** stay as they are (`budget:lifetime` already is an item). A `budget:rolling` item is the same shape
   and is left for when a rolling cap is first reached.

## 3. How a person decides (the rule written down, not built)

- The last start ended **`change-stuck` with `patch=0`**: **abandon**. The builder did not make a patch in any attempt; a start costs
  about as much again and is not likely to end differently. Leave the issue for a person.
- The last start **made a patch** that was refused late (`script-test-failed`, `check-failed`, a test or a check, `patch>0`): **one
  more start** (`cap:` approved) is worth its cost once. A second time at the cap, abandon.
- Either way the reason names the facts in the item, so the journal says why.

This is the operator's rule, not Forge's: Forge shows the facts and records the decision. If the rule holds over slice B's weeks it can
become a manifest setting (`per_change.on_stuck: "abandon"`); not before it has been measured.

## 4. Pass rule (fixed before it is built)

1. A change whose recorded cost reaches its cap is listed `cap:<change>` by `waiting`, with `detail` `cost spent=... cap=...
   starts=... last=... patch=...` as the step records hold; a change at `max_attempts` is listed with `detail` beginning `attempts`.
   A change under both caps, rejected or abandoned is not listed.
2. `cap:` approved lets exactly one more model start of that change run (the run starts it; a second start is held again and the item
   returns); no other change's caps move.
3. `abandon:` clears the item; `notify` then records `cleared cap:<change>`.
4. `cap:` on a change not at its cap is `gate-unknown`, exit 1, the journal unchanged.
5. Replay of the cancho-tools journal of 2026-12-08 *before* seq 106 (the two `abandon:` records are 106 and 107) lists exactly `cap:chg-0004` (`starts=1
   last=change-stuck patch=0`) and `cap:chg-0006` (`starts=2 last=change-stuck patch=0`).

## 5. What it touches

`company_state` (the allowance in replay), `company_run.next_action` (the caps read through it), `company_waiting` and `company_waiting_cmd` (the item and the step records),
`company_cmd` and `company_state` (the gate, where `abandon:` is), section 23 and section 34 of `company.md` (their "not built" lines), and the tests: unit tests for replay
and the item, conformance cases in `tests/conformance/company_notify.sh` and `company_change.sh`. No new authority expected: `waiting` already reads files of the
company directory; `cancho authority` will say.
