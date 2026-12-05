# The brief

**The sentence.** "cancho-os notices that a device behind a USB hub has gone or come, without a person asking."

**Where it stands.** The round before this one designed what the keyboard's driver does when its keyboard goes and
comes: `in/unplug-design.md` (read it whole; it is not in the checkout). It asks the layer below for a number,
`usb_dev.changes`, that moves whenever a device comes to or goes from any port. For the controller's own ports the
layer has what it needs. For a hub's ports it has nothing: a hub's ports say nothing by themselves, the hub's
interrupt endpoint is not used, and on the Pi 4 the keyboard sits behind a hub. That design's decision D4 was left
to the layer's people, with a recommendation: ask the hubs from time to time.

**Decided for this round (the owner's default, D4 as recommended).** The hubs are asked: while a hub is kept, its
ports are asked for their status in turn, on a period, and what they answer moves `changes`. The hub's interrupt
endpoint is not used in this round.

**In.** Every decision of that asking, in pure functions, in a new pure module (name it for what it is): which
hub and which port is asked next and when, given what is kept and the time; what an answer means against what
that port said before (came, went, nothing, an answer that is no answer); when `changes` moves; what is
forgotten when a hub itself goes. It may use the pure functions the round before built, which are in the seed
of this build and in `in/src/`: `usb_port.hub_says`, `usb_port.fate`, `usb_port.behind` (`in/src/usb_port.cho`)
and `kbd_watch` (`in/src/kbd_watch.cho`). What the layer's machine part must do with these functions, stated as
a seam.

**Out.** Writing the machine part: nothing of `usb_dev.cho`, `usb.cho` or `kernel.cho` is changed; what they
must do is designed and marked machine. A board. Anything about the keyboard's driver itself.

**Done, in this round.** The host steps built, each judged by a held-out test. The machine items listed, each
with what would show it.
