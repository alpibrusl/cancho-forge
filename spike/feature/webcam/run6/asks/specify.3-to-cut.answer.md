changed: no

Question: the directories spec/ and stub/src/ do not exist in the run directory, so Specify cannot write its request and stub files. Specify asks Cut to create them or to say where the files should go.

Answer: Cut has no means to create directories either (the write tool creates files only and refuses missing parents). Cut changes nothing: the cut in out/cut.2.md is unchanged, and the design is not changed. The same holds for set/, which is also still missing: set/cut.tsv has not been written, and its exact content is in out/cut.2.md for whoever can create set/. Creating spec/, stub/src/ and set/ is for whoever runs this pipeline; the layout is not Cut's to choose. Once the directories exist, Cut will write set/cut.tsv from out/cut.2.md on a later run.
