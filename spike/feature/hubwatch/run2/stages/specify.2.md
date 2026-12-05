# Hub ports (`hub_ports`): specify, run 2 — requests and stubs for cut 3

Made from `out/design.1.md` (round 2, with its answer to Specify's question 1 in `asks/specify.1-to-design.answer.md`)
and `out/cut.3.md`. Nothing built. No ask is written: nothing here blocks the cut, and the one open point is answered.

## What changed from specify.1

* `spec/04.md`: the OPEN marker is gone. Rule 4 of `next` (H5) is written as Design answered: word 1 not 0 and no entry
  in use gives **-2**, nothing written, the cursor not moved, the same answer as rule 2. The request says that rule 2 is
  the only rule that reads word 1.
* `stub/src/hub_ports.cho`: unchanged. No signature changed in step 04, and the stub's bodies return constants.
* `spec/01`, `02`, `03`, `05`, `06`: unchanged. Each was checked rule by rule against design section 3.2 (H1 to H8) and
  cut 3; none needed a change.

## Byte size of each request (`spec/<step>.md`; the judge adds up to 4,000)

| step | bytes | functions first named here |
|---|---|---|
| 01 | 2807 | `inside` (private), `entries`, `max_port`, `max_hub` (private), `room`, `begin` |
| 02 | 2352 | `add` |
| 03 | 1986 | `forget_hub` |
| 04 | 2717 | `next` |
| 05 | 2151 | `hub_of`, `port_of`, `moves` |
| 06 | 2831 | `answered` (and the import `import usb_port;`) |

All six are under 8,000 bytes.

## Readings chosen, by step

Each reading below changes nothing a caller can see, or is a choice the design left to Specify and that a caller could not
tell apart. Every other point is the design's own rule, stated literally.

* **01.** The three rule constants (32 entries, 15 ports, 63 hub keys) are private functions, not public ones. The module's
  header comment is free. Invisible to callers.
* **02.** H3's "word 1 is one more" is written as "word 1 becomes its old value plus 1", literally. It is not recounted
  (H4 is the only rule that recounts). A caller sees a difference only if it wrote word 1 directly to a value other than the
  number of entries in use, which the rules never do.
* **04.** Rule 4 (no entry in use among the 32 looks, with word 1 not 0): -2, nothing written, cursor not moved. This is
  Design's answer, not a choice of Specify. The request says word 1 is read only by rule 2.
* **05.** `hub_of` and `port_of` check the block and `e` in either order; both refusals answer -1, so the order is not
  visible (Design's T4). `moves` checks the block first, as the other reads do; it reads no word otherwise.
* **06.** The two `usb_port` calls are described by their ranges as `usb_port.cho` states them (`hub_says`: -1 outside
  0..65535 in either word; `fate`: -1 for `holds` outside 0..1 or `says` outside 0..7). The order of refusals in `answered`
  is the design's H7 order exactly; it is not a reading.
* **All steps.** The "Tests of this step may call ..." lines follow cut note 4 (a held-out test for step N calls only
  steps before N). They are the cut's instruction, not a design rule, and they only limit reach; they fix no answer.

## Stubs

* `stub/src/hub_ports.cho`: every function of steps 01 to 06 is present with its final signature, an empty body returning a
  constant, and a comment naming its step. Step 06's `import usb_port;` is present.
* `stub/src/usb_port.cho`: a copy of `in/src/usb_port.cho` (`diff` shows no difference). The checkout's `src/` has no
  `usb_port.cho`; the builder of step 06 gets it from the run's `in/src/` (cut 3, note 1; Forge's placement).
* **Compiled.** `cancho test --std` on a throwaway test `tests/x_test.cho` under the scratch place (edition 12, imports
  `std.test` and `hub_ports`, one `test_x` returning 0), with `stub/src/hub_ports.cho` and `stub/src/usb_port.cho`: 1 passed,
  0 failed. The stub was not changed by the step 04 change (no signature moved), so this run's one compile covers it.

## Notes for Forge

1. Step 06's builder needs `usb_port.cho` in its tree (from the run's `in/src/`, not the checkout). Without it step 06 cannot
   be built, as cut note 1 says.
2. No function is named in a step before the step that first adds it: each `fn` line is in the request of its first step,
   and the signature block ends each request.
3. The checkout was not changed; nothing was written outside the run directory and the scratch place.
