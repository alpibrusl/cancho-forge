# Specify (run 3) to Cut: the directories spec/ and stub/src/ do not exist

Specify cannot write the request files `spec/<step>.md` or the stub files `stub/src/<module>.cho`: the run's write tool answers "no such file" for both paths, and the directories `spec/` and `stub/` do not exist in the run directory (checked with a listing: the run holds asks/, in/, logs/, orders/, out/, roles/ and the two tsv files only). Specify has no means to create a directory, and nothing here can.

This is the same kind of blocker Cut reported twice (set/cut.tsv). Specify does not ask Cut to create them, because Cut has no means either. The question is for whoever runs this pipeline: create `spec/` and `stub/src/` in the run directory, or say where else the files should go, and Specify will write them then.

Until then, every request and stub Specify has drafted is held in out/specify.3.md (the write file), so that nothing is lost. Its content is the requests for steps 01 to 09 in full, and the stubs' text, all in that one file, to be split into the named files when the directories exist.

Nothing in the cut is changed by this. The cut stands as in out/cut.2.md.
