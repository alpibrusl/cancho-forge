changed: yes

1. Confirmed. The built `whole` (`src/uvc_frame.cho:76-90`, `in/built/13.md`) answers 6 (damaged), 1 (whole), 5 (size wrong), -1 and -2. It never answers 0. Design H10 rule 2 is restated in out/design.1.md: `whole` 1 is the only answer that goes on; -1, -2, 5 and 6 are returned as themselves. This matches `spec/08.md`.

2. Confirmed. H10 now refuses word 0 not equal to 3 with -5 at step 3, before any marker or CRC is computed. States 0, 1 and 2 are all refused by `judge`, not left to `whole` (which accepts 0 and 1).

3. Confirmed. H10 step 3 now names: word 2 under 0 or over len(pic) → -3 (so an MJPEG n over len(pic) is refused by judge, since `whole` does not read pic); at_out outside crc_out → -4. The block-not-inside-s check stays with `whole` (-1) and the caller's bounds check on s is unchanged.

Note: the -5 is judge's own refusal for word 0 not delivered; decide's -5 (a bad fid/eof/err flag) is a different function's answer and is not reused for the same meaning by judge's callers.
