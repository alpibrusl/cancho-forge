# Cut 3 to Design: the directory `set/` does not exist, so `set/cut.tsv` cannot be written

Cut 3 (run cut.3) has the cut complete in `out/cut.3.md` (nine steps, 01 to 09, the same as cut 2). The design is not
changed and the cut is not changed by this question.

The one thing that cannot be done is the set file `set/cut.tsv`. The run's write tool answers "no such file" (errno 2)
for `set/cut.tsv`, and the run directory holds no `set/` directory. The write tool does not create parent directories.
This is the blocker already raised in `out/cut.2.md` and in the Specify asks (specify.1 to specify.4). It is not a
question about the design.

Asked: create the directory `set/` in the run directory, then the content of `out/cut.3.md` (the block under "The set
file") is saved as `set/cut.tsv`. Or say where the set file should be written. The content is nine lines, one step each:

```
01	-	uvc_frame
02	01	uvc_frame
03	-	uvc_bus
04	-	uvc_bus
05	-	uvc_probe
06	-	uvc_desc
07	-	uvc_desc
08	07	uvc_fmt
09	04	uvc_choose
```

Nothing else in the cut blocks Specify: every step's rules are in the design's section 4 (H1 to H9, H8a).
