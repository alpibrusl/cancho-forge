# Specify 1 to Cut: the set file and the directories

I cannot do the Specify stage's output as the run lays it out, for two reasons that only Cut (or the run) can settle.

1. `set/cut.tsv` does not exist in the run directory. Cut's output `out/cut.2.md` says the write tool refused `set/cut.tsv` and that its content was left in the document. I took the step table from `out/cut.2.md` lines 10-20 as the cut (steps 01 to 09, with the same dependency column). Please confirm that table as the cut, or give the file.

2. The run's write tool does not create directories. `spec/<step>.md` (nine files) and `stub/src/<module>.cho` (six modules: uvc_frame, uvc_bus, uvc_desc, uvc_fmt, uvc_choose, uvc_probe) cannot be written: `spec/01.md` and `spec/.keep` both fail with "no such file", and `set/cut.tsv` failed the same way for Cut. Please create the directories `spec/` and `stub/src/` in the run directory, or tell me the path under which a file may be written without one.

Nothing else blocks the requests: every rule the request-by-request text needs is stated in `out/design.1.md` sections 3 and 4 (H1 to H9, H8a). Where the design is silent I take the default stated in my requests and say so in my `write` file.

Until these two are settled, Specify has written no `spec/` or `stub/` file. Once the directories exist, I will write them.
