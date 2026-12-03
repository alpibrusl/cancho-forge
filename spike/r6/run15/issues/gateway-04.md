# An unmasked oversized control frame, or an unmasked one-byte Close, is logged as `ws.frame-mask` instead of `ws.frame-control` / `ws.frame-close`

## What happens

`docs/websocket-frames.md` section 3 lists the checks made on a frame header and says they are made "in this order": the control-frame rule is number 3 (a control frame has FIN set and a payload length of at most 125; a Close of length 1 is refused as `ws.frame-close`), and the mask bit is number 4 (`ws.frame-mask`).

The frame parser checks the FIN half of rule 3 first, but then checks the mask bit before the length half of rule 3. So a frame from the client that is both unmasked and a control frame with a 7-bit length above 125, or both unmasked and a Close of length 1, is reported as `ws.frame-mask`. By the documented order it is `ws.frame-control` (or `ws.frame-close`).

The Close code sent is 1002 either way; what is wrong is the rule: the `rule` of the tunnel's access-log line and the violation counter name the later check, not the first one the document says is made.

## How to see it

Feed the client direction of the frame parser, after one valid masked text frame:

- the two bytes `0x89 0x7E` (a Ping, FIN set, mask bit clear, 7-bit length 126): the violation is rule 5 (`ws.frame-mask`); the documented order gives rule 3 (`ws.frame-control`);
- the bytes `0x88 0x01 0x07` (a Close, FIN set, mask bit clear, length 1): the violation is rule 5 (`ws.frame-mask`); the documented order gives rule 4 (`ws.frame-close`).

The same two frames with the mask bit set (and a key) are reported correctly as `ws.frame-control` and `ws.frame-close`, and an unfragmented-FIN violation (`0x09 ...`) is reported as `ws.frame-control` whatever the mask bit, so only the length half of rule 3 is out of order.

## What the documentation says

`docs/websocket-frames.md` section 3, the table introduced by "In this order":

- row 3: "a control frame (8 to 10) has FIN set (not fragmented) and a payload length of at most 125 (5.5); a Close of length 1 is refused too" -> `ws.frame-control` (`ws.frame-close` for the Close of length 1);
- row 4: "mask bit: set on `dir 0`, clear on `dir 1`" -> `ws.frame-mask`.

## Done when

- A control frame whose 7-bit length is above 125 is refused as `ws.frame-control` whether or not its mask bit is right for its direction, in both directions.
- A Close of length 1 is refused as `ws.frame-close` whether or not its mask bit is right, in both directions.
- A frame whose only fault is the mask bit is still `ws.frame-mask`, and the number of bytes forwarded before any of these violations does not change.
- A unit test covers a frame that breaks both the control-frame rule and the mask rule.
