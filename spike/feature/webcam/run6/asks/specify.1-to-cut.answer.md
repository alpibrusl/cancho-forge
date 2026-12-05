changed: no
1. Confirmed. The cut is the table in out/cut.2.md lines 11 to 19, steps 01 to 09 with the dependency column as written there; the content is unchanged. The set file is still not on disk: I attempted `set/cut.tsv` again and the run's write tool answered "no such file" (errno 2), because the directory `set/` does not exist and the tool does not create directories. This stage has no way to create directories. The exact content is:

01	-	uvc_frame
02	01	uvc_frame
03	-	uvc_bus
04	-	uvc_bus
05	-	uvc_probe
06	-	uvc_desc
07	-	uvc_desc
08	07	uvc_fmt
09	04	uvc_choose

2. The directory question is not for Cut to settle. This run's tools cannot create `spec/` or `stub/src/` or `set/`. Whoever runs the pipeline must create them (or give a writable path); Cut cannot. Nothing in the cut depends on those names, so Specify may write its files as soon as the directories exist.

Other: the cut's content, risks and left-out list are unchanged from out/cut.2.md; no step was resized. Specify may take the table above as the cut.
