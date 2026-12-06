# The brief

**The sentence.** "cancho-os has the pure pieces of isochronous IN on xHCI that the camera's stream needs: the
endpoint's context, the transfer, the ring's geometry, an event read as intervals, the stop command and the input
flags."

**Where it stands.** The design is written and the owner accepted it: `in/usb-isoch.md` (the same file is
`docs/usb-isoch.md` in the checkout). Its section 9 cuts the work into host items H1 to H6, machine items M1 to M8 and
decisions D1 to D4; sections 4, 5 and 6 and the rows of H5 and H6 in section 9 give the host items' rules, with their
refusals in order. The decisions are taken (its section 10). It names its sources: where it says "header", the fact
was read; where it says "from memory", it was not, and a rule built on it stands as written.

**In.** H1 to H6, as the design states them. Change no rule; where the design is silent or allows two readings in a
way that changes what a function answers, that is a question, not a choice.

All six go in ONE new pure module, `src/xhci_iso.cho`, effect row `[]`, edition 12: NOT in `xhci_ctx` or `xhci_trb`
as section 9 says. The compiler that builds and tests here knows edition 12 and nothing later, and the checkout's
`src/xhci_*.cho`, `src/usb*.cho` are edition 14: read them for the bit layout and the style of a TRB as four words
(`o[0]` to `o[3]`) and a context as five, but **import none of them**, and copy none into the stubs. A function of
`xhci_iso` that a design rule describes through one of theirs (`xhci_trb.pointer_of`, `xhci_ctx.index_of`) takes the
number that function would give as its own input instead. Moving the module into `xhci_ctx` and `xhci_trb` is later
work, not this round's.

**Out.** The machine items M1 to M8 and the decisions: not designed again, not cut, not built. Nothing of the
checkout changes. A board, QEMU, a camera.

**Done, in this round.** A request and a stub for every step of the cut, the stubs compiled, and the requests read
against the design.
