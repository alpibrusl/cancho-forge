changed: no

1. Directories `spec/` and `stub/src/` are not Cut's to create; Cut has no means to make directories. Nothing in the cut depends on them. Cut's output is unchanged.
2. `set/cut.tsv` could not be written: the run's write tool answers "no such file" for `set/cut.tsv` again (set/ does not exist, and the tool does not create it). The exact content is in out/cut.2.md lines 10 to 20 (nine lines, tab-separated, steps 01 to 09 as in the table). Whoever can create `set/` should save it there. This is the same blocker as before, not a new one.
3. The cut itself stands as in out/cut.2.md: nine steps, the design unchanged, the sizing and risks as stated there.
