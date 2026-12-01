A script test of this repository is a Python unittest module in tests/conformance/, named test_*.py. It is run from the root of a built copy
as `python3 -m unittest discover -s tests/conformance -p NAME`, inside a sandbox: no network, no writing outside the copy and the
temporary directory. It passes when every test in it passes.

What the script may assume:
* `cancho build` has already run in the copy, so every tool is a binary build/<tool> (seek, write, replace, peek, jsonq, tally, hash,
  list, move, archive, run). `cancho` is NOT on PATH: never build or start anything by the compiler's name.
* The repository's helper tests/conformance/harness.py finds and runs the tools for you. Import it as the existing tests do
  (`from harness import ...` or `import harness`): harness.run(tool, *args, stdin=b"", cwd=None) runs build/<tool> and returns a Result
  (.status, .stdout, .stderr, .lines(), .doc(), .errors(), .first_rule()); harness.Fixture() makes a scratch directory of files (its
  .path(name); .cleanup() in tearDown); harness.validate(result) checks an answer against the tool's schema. Read harness.py and an
  existing test of the same tool for the rest.
* Python 3 with the standard library and jsonschema.

What the script may NOT assume:
* Linux. The sandbox is macOS's (sandbox-exec): there is no /proc (no /proc/net/tcp, no /proc/self), and no ss, netstat or ip.
