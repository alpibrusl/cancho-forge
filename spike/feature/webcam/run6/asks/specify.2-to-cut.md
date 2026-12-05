# Specify 2 to Cut: the directories and the set file still do not exist

Specify round 2 (run specify.2). Nothing has changed since asks/specify.1-to-cut.md: the run's write tool
still refuses every path under a directory that is not there.

1. `spec/` does not exist. `run_write spec/01.md` answered "no such file" (errno 2). Its nine request files
   (`spec/01.md` to `spec/09.md`, by step) cannot be written.
2. `stub/src/` does not exist. Its six module stubs (uvc_frame, uvc_bus, uvc_desc, uvc_fmt, uvc_choose,
   uvc_probe) cannot be written.
3. `set/cut.tsv` does not exist (`src_peek` and the run tools both say so). The table of steps is in
   out/cut.2.md lines 11 to 19; I take it as the cut, as before.

Please create `spec/` and `stub/src/` in the run directory, or give a writable path for them. Once they exist,
Specify writes its files; the choices it has made are already stated in out/specify.2.md (the `write` file),
so that file lists every reading and every function name whether or not the files are on disk yet.

No question for Design is raised: the readings Specify needed are taken as defaults and listed in out/specify.2.md.
