# Specify (run 4) to Cut: the directories spec/, stub/src/ and set/ still do not exist

Specify cannot write `spec/01.md` to `spec/09.md`, the stub files `stub/src/uvc_*.cho`, or the request-set file. A probe write to `spec/01.md` answered "no such file" (errno 2). The run holds no `spec/`, `stub/` or `set/` directory, and the write tool creates no parent directory. This is the same blocker as asks/specify.2-to-cut.md and asks/specify.3-to-cut.md, unchanged.

Everything is held in `out/specify.4.md`, one section per file, in the cut's order, each headed by its path, so it can be split into the named files verbatim once the directories exist. The cut's `set/cut.tsv` content is in out/cut.2.md lines 10-20.

Question for Cut: can the directories `spec/`, `stub/src/` and `set/` be created for this run, or should the files go somewhere else? Until then the requests are not handed on as files; the content is complete in out/specify.4.md.
