# The brief

**The sentence.** "cancho-os has every pure piece between the camera's wire and a checked picture, apart from the
isochronous transfers themselves."

**Where it stands.** The robot's camera (one, now: `in/camera-descriptors.md` was read with two; the bench has one of
them) is a USB Video Class device. Its streaming interface sends only on isochronous endpoints. cancho-os's USB layer
(`docs/usb.md`) moves bytes on control, bulk and interrupt endpoints, not isochronous.

Already built and tested, in pure modules in the checkout (the requests they were built from are `in/built/<step>.md`;
the code is `src/usb_desc.cho`, `src/uvc_desc.cho`, `src/uvc_budget.cho`, `src/uvc_probe.cho`, `src/uvc_frame.cho`):
reading the descriptors (the video alternates, formats and frames); a picture's bytes a microframe and the choice of
an alternate for one camera (`uvc_budget.one_camera`); the probe block written (`uvc_probe.probe_write`) and the
camera's answer judged (`uvc_probe.probe_read`); the order of the negotiation (`uvc_probe.next_step`); a payload's
header read (`uvc_frame.header`); a payload put into the picture, with a five-word state block that ends every picture
exactly once, delivered or dropped with a reason (`uvc_frame.append`, `whole`, `decide`). Use them; do not build them
again, and do not change them.

**In.** Three pieces, each in pure modules named for the class (`uvc_*`), effect row `[]`:
- **A. The control requests, as the words the layer sends.** For each request the camera needs before and while it
  streams (the probe set and read, the commit, choosing the streaming interface's alternate setting, and going back to
  alternate 0 to stop): the eight bytes of the setup (request type, request, value, index, length) from what the caller
  knows (which interface, which selector, the block's length), and what an answer of the layer means (its length
  short, a stall). The numbers are in `in/uvc-tables.md`; what that file marks as the session's memory, mark so too.
- **B. A transfer's results, payload by payload, into the picture.** The machine part will hand up, for each serviced
  interval of the isochronous endpoint, the bytes that came in, how many, and whether the controller said the interval
  was in error or missed. Each serviced interval that carries bytes is one payload. Read each payload's header with
  `header`, refuse what it refuses, and give the rest to `decide`; say what is answered and counted for an interval
  that is empty, missed, in error, or has a header that does not read. The seam (what the machine part hands up, in
  which slices and words) is yours to state, so the layer's people can agree or object.
- **C. The picture checked.** A delivered picture of format MJPEG starts with the two bytes FF D8 and ends with FF D9
  *(the session's memory of JPEG; not checked against a document)*; anything else is refused by name. Its size, and a
  checksum of its bytes that the board and the owner's machine can both compute (name the checksum and its rule
  exactly; no table over 80 bytes), so a picture fetched from the board can be compared with what the kernel said.

**Out.** The isochronous transfers themselves: the controller's transfer entries, the endpoint's context, which
frame a transfer goes in, reading a completion's event: these wait for a design of their own (cancho-os issue 195)
and are not designed here; B starts where a completion has been read into bytes, a length and a status. Nothing of
`xhci*.cho`, `usb*.cho` or `kernel.cho` changes. Decoding a picture into pixels. Two cameras. A board.

**Done, in this round.** The design document, with every item host, machine or decision, the host items stated
precisely enough to build and test without a camera.
