changed: yes

Q1 (what is a lost picture, when does a picture start): reading (a) is taken. A picture is open from its first payload with data. A FID flip while a picture is open and no EOF has come makes that picture lost (counted), and a new picture starts at the flipped payload. The H7 rules in out/design.1.md now give the steps in order, with counts `lost`, `over room`, `damaged`.

Q2 (ERR on a payload of an open picture): the default holds. The open picture, whatever its FID, is discarded and counted as damaged; the damaged payload itself is counted as damaged.

Step 09 may be written on these answers. Nothing else in the design changes.
