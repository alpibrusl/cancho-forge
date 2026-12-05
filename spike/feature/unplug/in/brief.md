# The brief

**The sentence.** "A USB keyboard that is unplugged while cancho-os reads it stops cleanly, and one plugged in
again types again without a command."

**Where it stands.** cancho-os (a kernel written in the language cancho) has a USB keyboard driver that types at
the console in QEMU: `docs/keyboard.md` of the checkout, section 9 (the driver: a pure module `src/kbd_drive.cho`
that decides everything, and a thin machine part `src/usb_kbd.cho` and `src/console.cho` that only calls the layer
below, `src/usb_dev.cho`). Section 9.6 lists what is open: the layer has no word for "gone", so an unplugged
keyboard is not noticed, and one plugged in again is found only when a person types `usb` and `usb keyboard on`.

**In.** What the driver decides when its keyboard goes and when a keyboard comes: every decision of it in pure
functions (in `kbd_drive.cho`, or a new pure module if the design needs one, for example to read what the
controller reports about its ports). What the layer below must hand up for this, stated as a seam its people can
agree to or object to.

**Out.** Writing the machine part: nothing of `usb_dev.cho`, `usb.cho`, `usb_kbd.cho`, `console.cho` or
`kernel.cho` is changed in this round; what they must do is designed and marked machine. A board. A screen.
Anything that is not about a keyboard going or coming.

**Done, in this round.** The host steps built, each judged by a held-out test. The machine items listed, each
with what would show it.

**Already decided (the owner's, from the keyboard's own rounds).** The keyboard is on only after
`usb keyboard on`; that stays: "without a command" means without a second command after it was turned on. US
layout by default. The driver is named for what it is (a USB keyboard), not for a board or a chip.
