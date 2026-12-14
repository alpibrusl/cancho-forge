# Milestone 0 spike: results

Everything below was **run**, with real cancho programs and the compiler
named here. Nothing in this file is from reading documentation unless it
says so.

| | |
|---|---|
| Compiler | `cancho 0.0.0 (rev 8411e9ade1805eedec64b8a217610efb0cd0cd4c, host x86_64-unknown-linux-gnu)`, `/home/user/cancho-bin/cancho`. The M0 spikes were first run on rev `2aa83b2`; the pin was bumped after M1's first commits (cancho #533 and #536) and every spike re-run: nothing the bump changed altered a result except S7, rewritten below. **Bumped again to `972099e` (cancho #588, `exec_spawn_detached_under`): every spike and the gate re-run, nothing changed a result; S12 is new.** The transcript in the appendix and the S11 text above are from the older compilers and say which. |
| Machine | Linux 6.18, x86_64, a cloud sandbox container (so: no init reaping orphans -- see S7) |
| Backend | the compiler's default (LLVM via `clang`/`cc`); not cross-checked on Cranelift |
| Not covered | macOS; a real Cancho Code; concurrency of several workers; large journals; anything over a network |
| Reproduce | `CANCHO=/path/to/cancho spike/run.sh` (regenerates the transcript in the appendix) and `CANCHO=... scripts/gate.sh` |
| Files | `spike/s1_capture.cho` ... `s9_under.cho`, `spike/mock_worker.cho`, `spike/run.sh` |

Every `.cho` file in the repository passes `cancho fmt --check` and
`cancho check <file> --std` (the gate prints `gate: PASS`); `cancho test`
runs the 6 tests of `tests/event_test.cho` and they pass. (Corrected after
M1: `cancho test` now runs 82 tests in five sets; the gate also runs two file
conformance programs (62 cases), a kill-at-every-crash-point program (25 crash
points, 420 checks), 13 CLI cases and the authority-report check; see "M1
findings".)

## Summary

| Capability asked | Result | Spike |
|---|---|---|
| Spawn a child | **PASS** | S1 |
| Capture its stdout | **PASS** | S1, S2, S6 |
| Write its stdin while reading its stdout | **PASS** (via `capture`; exercised with a JSON request in S6; the 1 MiB no-deadlock claim of `docs/processes.md` 7.1 was not re-run) | S6 |
| Enforce a timeout | **PASS**: 300 ms deadline ended in 301 ms; 500 ms in 501 ms; child killed and reaped | S2, S6 |
| Enforce an output bound | **PASS**: exactly 1000 bytes kept, child killed | S2 |
| Report exit status / signal | **PASS** | S2, S6 |
| Kill a child explicitly | **PASS**, with a trap for the unwary (section S2) | S2 |
| Kill what the child started (a grandchild) | **PASS by default for a detached worker** (`exec_spawn_detached`: `capture` kills the group at the deadline, or `child_kill_group` by hand), with `Exec` narrowed to `/bin/sh` and no `/bin/kill`; a plain `exec_spawn` worker still leaks its grandchild (the control). *Corrected after #533: M0 recorded FAIL here, PASS only with `/bin/kill` in an `Exec("/bin")` bound.* | S7 |
| Ask whether a path is inside a bound, before a trap | **PASS** (`fs_covers`): and it found a **defect in Forge's own copy of the rule** (`/tmp/a..b/j` passed `path_ok` and killed the process), now fixed | S8 |
| Start a worker beneath a directory chosen at deployment | **PASS** (`exec_spawn_under`, row `exec_under`, no path in the report); a name the guard refuses is never spawned | S9 |
| Open a worker's file without following its symlink | **FAIL through `Fs`, PASS through `Dir`** (`open_read` followed a link to a file and a path through a linked directory; `std.dirs.open_file` refused both, `ELOOP` and `ENOTDIR`, and `..` is not a component it opens) | S10 |
| A deadline kill of a worker started with `exec_spawn_under` leaves what the worker started running | **CONFIRMED (a leak) for the under form**; **cleaned only if the worker starts the gate detached and enforces a deadline of its own shorter than Forge's**; Forge's kill is a backstop that leaks (gap G10). **Corrected by S12: closed for a worker started with `exec_spawn_detached_under` (cancho #588).** | S11, S12 |
| Pass a narrowed `Exec` | **PASS**: allowed spawns run; outside spawn and `..` path **trap** (SIGILL, exit 132) -- a refusal-as-value does not exist | S3 |
| `cancho authority` reports it | **PASS**: `exec("/bin/echo")`, `exec("/usr/bin")`; Forge's S6 dispatcher reports no filesystem, no network, no foreign code | S3, S6 |
| Append + sync a journal | **PASS** | S5 |
| Make a new file durable (directory sync) | **PASS** (mechanism works; effect on a real power loss not measurable here) | S5 |
| Torn-tail recovery | **PASS**: 165 -> 140 bytes, idempotent | S5 |
| Refuse to "repair" a duplicate / corrupt complete line | **PASS** after fixing a bug the spike itself had (see S5) | S5 |
| Atomic replace by rename, crash before rename leaves old file | **PASS** | S5 |
| Single-writer lock | **PASS**: second lock fails, errno 11 | S5 |
| `std.json` write a task event | **PASS** | S4 |
| `std.json` parse it back, nested fields, arrays, escapes, unknown fields | **PASS** (20 checks) | S4 |
| `std.json` refuse malformed input without trapping | **PASS** (6 inputs) | S4 |
| Full worker round trip with a mock worker | **PASS** (5 scenarios) | S6 |

Things that did **not** go as hoped, and what they block, are in
"Gaps" at the end.

---

## S1 -- spawn, capture stdout, under a narrowed `Exec`

`s1_capture.cho` narrows `Exec` to `"/bin"`, makes the two channels with
`process.channels()`, `exec_spawn`s `/bin/echo`, and calls
`process.capture` with a 5000 ms deadline and 4096-byte bound.

```
$ cancho run spike/s1_capture.cho --std
ran: code 0
stdout: hello from child
```

Worked first time. The ceremony is real: the file is 88 lines for one
`echo`, of which `main` is 25 (ten capabilities split, six released, four borrowed). The
call shape follows `tests/programs/process_capture.cho` in the cancho
repository.

## S2 -- deadline, output bound, exit status, explicit kill

`s2_timeout_kill.cho` runs five cases and prints how each ended and how long
it took.

```
$ cancho run spike/s2_timeout_kill.cho --std
deadline 300ms vs sleep 30: timed out, kept 0 bytes, 301 ms
bound 1000 vs yes: too much, kept 1000 bytes, 2 ms
nonzero exit: code 3, kept 0 bytes, 2 ms
stderr not captured: code 0, kept 4 bytes, 2 ms
explicit kill: child_kill rc=0, signaled 8, 1 ms
```

* A `sleep 30` was ended by the deadline after 301 ms (305 ms in an
  earlier run), reaped, and reported as `TimedOut` -- not as a signal.
* `yes` is stopped at exactly the bound (1000 bytes) and reported `TooMuch`.
* Exit code 3 and the signal are separate outcomes (`Code(3)`, `Signaled`).
* `capture` reads stdout only: the `echo err 1>&2` case kept 4 bytes
  (`out\n`). Stderr needs `capture_both` (`std/process.cho`), which this
  spike did not exercise.
* **A trap found on the way.** The first version of this spike called
  `child_kill(ch, 15)`. It answered `22` (`EINVAL`) and the following
  `child_wait` then **blocked for the child's full 30 s** (`30002 ms`),
  because the kill had not happened. `child_kill` takes `std.signals`' bit
  values (`sg.sigterm()`, which is 8, and `256` for KILL), not POSIX
  numbers (`docs/processes.md` 4.7). The committed program uses
  `sg.sigterm()`; the 22/30 s output is from the superseded first run and
  is not reproducible from the committed file. For Forge: never call
  `child_wait` after a `child_kill` whose result you did not check, and
  prefer `capture` (which kills on its own deadline).

## S3 -- a narrowed `Exec` is a bound, and breaking it traps

`s3_narrow.cho` narrows `Exec` to two unrelated things at once with the
tuple form of `narrow`: one program (`/bin/echo`) and one directory
(`/usr/bin`). `argv[1]` picks the spawn to attempt.

```
$ cancho authority spike/s3_narrow.cho --std
performs
    args
    exec("/bin/echo")
    exec("/usr/bin")
    io_write
never touches
    the filesystem
    the network
    the heap
    signals
    foreign code
...
mode a  /bin/echo        via Exec("/bin/echo")  -> exited code 0
mode b  /bin/cat         via Exec("/bin/echo")  -> Illegal instruction, exit=132
mode c  /usr/bin/true    via Exec("/usr/bin")   -> exited code 0
mode d  /usr/bin/../../bin/cat via Exec("/usr/bin") -> Illegal instruction, exit=132
mode e  /bin/cat         via Exec("/usr/bin")   -> Illegal instruction, exit=132
```

(Verbatim output is in the appendix.) A narrowed `Exec` does bound which
programs start, down to a single file, and the report states it. **But a
violation is a trap -- SIGILL, the whole process dies -- not an error value
Forge can turn into a journalled refusal.** That is by design in cancho
(`docs/processes.md` 4.1) and it shapes Forge's authority model: policy
must refuse first; the capability is the backstop (ADR section 5.2).

Also seen here: the bound is a **compile-time literal**. A program cannot be
told the workers directory at run time without holding `Exec("")` and
checking paths itself (gap G1). The same holds for `Fs` in S5.

## S4 -- `std.json`: a task event

`s4_json_event.cho` writes a `task.dispatched` event with a nested task,
nested limits object, a criteria array and a note needing escapes
(`café "quoted"\n`), parses it, and runs 20 checks.

```
$ cancho run spike/s4_json_event.cho --std
event: {"v":1,"seq":7,"kind":"task.dispatched","task":{"id":"t-1","worker":"mock","limits":{"timeout_ms":5000,"budget_cents":120},"criteria":["tests pass","no new deps"]},"note":"café \"quoted\"\n"}
parses: ok
...                                   (19 more lines, all "ok")
serialised event has no raw newline: ok
```

All 20 pass (appendix has every line). In particular: field lookup through
three levels; array indexing; the escaped note decodes to 15 bytes
(3 + the 2-byte `é` + 10); a missing key is node `-1` and reads as `0`;
unknown nested fields are skipped; truncated, empty, trailing-garbage,
bare-word, unquoted-key and single-quoted inputs each answer a negative
result (no trap); a 20-digit integer is reported by `fits_int` as not
fitting; and the writer's output contains no raw newline, so one record
per line is a sound framing. Not tested: duplicate keys, deep nesting, very
large documents, floats (Forge's records do not need them).

Note the idiom cost: parsing is a tape you size and free, and every reader
needs a `Heap`. The 6 unit tests in `tests/event_test.cho` (via
`cancho test`, using `src/event.cho`) cover the same ground for the actual
product record.

## S5 -- journal: append, sync, torn tail, recovery, snapshot, lock

`s5_journal.cho` runs against `/tmp/cancho-forge-spike`, a compile-time
`Fs` prefix; `run.sh` creates it. Records are JSON lines
(`{"seq":N,"kind":K,"task":"t-1"}`). Each step is a separate process
invocation, so "crash" means the process ended, not that the kernel lost
its page cache. This does **not** test power loss.

```
append      wrote bytes: 46, 46, 48 / file_sync: ok 0 / sync dir: ok 0
tear        torn write: ok 25   (half a record, no newline, no sync)
recover     recovered records=3 valid_bytes=140 file_bytes=165 corrupt_complete_lines=0
            truncate torn tail: ok 0 / file_sync: ok 0         -> file is now 140 bytes
recover     recovered records=3 valid_bytes=140 file_bytes=140 ...   (second run: nothing to do)
append2     (seq 4-6) then recover: records=6 valid_bytes=280 file_bytes=280
append      (seq 1-3 AGAIN) then recover:
            recovered records=6 valid_bytes=280 file_bytes=420 corrupt_complete_lines=3
            REFUSED: complete line(s) that are not the next event; file left untouched
            bytes before/after: 420/420
snapshot-torn  snapshot.json still: {"last_seq":0}   (crash before rename; snapshot.json.tmp left behind)
snapshot       write tmp, sync tmp, rename: ok 0, sync dir: ok 0
               snapshot.json now: {"last_seq":3,"tasks":{"t-1":"running"}}   (tmp gone)
lock           lock by first writer: ok 0
               lock by second writer (must fail): FAILED errno 11
```

What this shows:

* One `file_write` per record on an `open_append` handle writes the whole
  record (46/46/48 bytes); `file_sync` and a **directory** sync (`open_read`
  on the directory, then `file_sync`) both succeed. The effect of those
  syncs on durability across a real power loss is not measurable here.
* A torn tail is recognised (bytes after the last newline), cut with
  `file_truncate`, and synced; recovery is idempotent.
* **A bug the spike had and fixed, which is now a design rule.** The first
  recovery treated "anything that is not a valid next record" as a torn
  tail and truncated to the last good byte. When the spike appended
  seq 1-3 a second time, that truncated three complete lines (they were
  valid JSON with the wrong `seq`). Recovery must cut **only** bytes after
  the last newline and must **refuse, changing nothing**, on a complete bad
  line. This is ADR section 4.3. Found by running the driver, not by
  reading.
* The temp-file / sync / rename / sync-directory sequence works; a crash
  before the rename leaves the old snapshot byte-for-byte intact and a
  stray `.tmp` the next start must remove (not yet implemented).
* `file_lock` works as a lock between two open file descriptions of one
  process, which is how it conflicts between two processes (flock
  semantics); a second Forge process on the same workspace is refused.
  Not tested across two real processes, nor after `kill -9` of the holder
  (documented to release the lock).
* Not measured: the sync cost (the cancho document measured 193 us per
  `fdatasync` on its machine), behaviour on a full disk, `EXDEV` on rename,
  large journals, a journal across segments.

## S6 -- a worker round trip, end to end

`mock_worker.cho` is a cancho program: reads one JSON request from stdin,
writes one JSON response to stdout, with a failure mode picked by its
argument. `s6_dispatch.cho` is the Forge side: `Exec` narrowed to one
directory, JSON request via `std.json`, `process.capture` with the request as
input, then a classifier that maps every ending to one named outcome.

```
$ cancho build spike/mock_worker.cho --std -o /tmp/cancho-forge-spike/bin/mock_worker
$ cancho run spike/s6_dispatch.cho --std
normal      : worker_claims_succeeded -> verification (not accepted) [2 ms]
reports fail: worker_reports_failed [3 ms]
garbage     : protocol_error: stdout is not a JSON object [2 ms]
exit 3      : worker_error exit 3 [1 ms]
hang (500ms): worker_timeout (child killed and reaped) [501 ms]
```

`cancho authority` on the two programs:

* the **mock worker** performs `args`, `heap`, `io_read`, `io_write`; it
  "never touches the filesystem, the network, signals, other programs,
  foreign code";
* the **dispatcher** performs `child_signal`, `clock`,
  `exec("/tmp/cancho-forge-spike/bin")`, `heap`, `io_write`, `pipe_read`,
  `pipe_write`, `poll`; it "never touches the filesystem, the network, the
  command line, signals, foreign code".

So the claim that matters for Forge's authority model holds *in the
report*: the supervisor cannot read or write a file, and the worker cannot
spawn. The contract's response envelope is not fully implemented by the
mock (see `docs/worker-contract.md` section 8).

## S7 -- what a kill reaches

A worker that starts subprocesses (compilers, test runners) is the normal
case for an engineering worker. `s7_grandchild.cho` starts
`/bin/sh -c 'sleep 77 & wait'`, times it out at 300 ms, and lets an outside
`ps` (matched on the arguments `sleep 77`) look at the grandchild.

**M0 result, rev `2aa83b2` (kept, because the gap table cites it):** a plain
`capture` kill reached the worker's pid only (the `sleep` stayed `S`), and the
only way to reach the group was `exec_spawn_detached` plus
`/bin/kill -KILL -- -<pid>` through an `Exec("/bin")` bound, which put
`exec("/bin")` in the authority report. That was gap G3, filed upstream as
cancho #533.

**After #533, rev `8411e9a`.** `child_kill_group(&Child, signal)` (edition 9,
cancho `docs/processes.md` 4.12) signals the group a detached child leads, and
`std.process.capture` sends the group KILL before the pid's on every path on
which it kills (deadline, output bound, failed watch). The spike was rewritten:
`Exec` is narrowed to `/bin/sh` alone, `/bin/kill` is gone, and three modes run
(`p` plain `exec_spawn`, the control; `g` `exec_spawn_detached` and let
`capture` kill; `k` `exec_spawn_detached`, no `capture`, the program calls
`child_kill_group` and `child_wait` itself). Verbatim, from `spike/run.sh`:

```
=== S7 what a kill reaches (grandchild 'sleep 77'); no /bin/kill, no exec("/bin")
performs
    args
    child_signal
    clock
    exec("/bin/sh")
    exec_detached
    heap
    io_write
    pipe_read
    pipe_write
    poll
never touches
--- mode p
worker timed out; killed and reaped
'sleep 77' processes (pid pgid state; S = alive, Z = killed, not yet reaped by init):
  17483 12215 S sleep 77
--- mode g
worker timed out; killed and reaped
'sleep 77' processes (pid pgid state; S = alive, Z = killed, not yet reaped by init):
--- mode k
worker ended by signal 256
child_kill_group rc=0
'sleep 77' processes (pid pgid state; S = alive, Z = killed, not yet reaped by init):
```

**PASS by default.** The authority report names `exec("/bin/sh")` and
`exec_detached`; it has no `exec("/bin")` and no `/bin/kill`. Mode `p` is the
control: the grandchild is alive (`S`) and sits in the parent's process group
(pgid 12215), so the other two modes cannot have passed for any reason. In
mode `g` and `k` the grandchild is gone (not even a zombie: on this run the
container reaped it; the M0 run showed `Z`, "dead, not yet reaped"). `child_kill_group`
answers `0`; `child_wait` then reports `Signaled(256)`, the KILL bit.

What the measurement does not show, and the cancho document says:

* Only a descendant that stayed in the group is reached; one that calls
  `setsid`/`setpgid` is not (cancho `docs/processes.md` section 9). Not
  measured here (our grandchild is `sleep`).
* A worker that exits by itself and leaves a subprocess behind is not killed
  by `capture` (the exit ends the capture). The dispatcher must call
  `child_kill_group` itself before `child_wait` if it wants that; not
  measured here.
* `Exec("/bin/sh")` bounds what *Forge* may start, not what the worker then
  starts: the grandchild `sleep` is outside the bound, as in M0 (gap G2).
* After a Forge crash there is no `Child` to hold (gap G4, still open).
* Mode `k` waits 300 ms by spinning on the clock for the worker to have started
  its `sleep`; it is a spike, a real dispatcher polls (S2).

## S8 -- Forge's own copy of the path rule, against `fs_covers`

`spike/s8_covers.cho` holds Forge's `path_ok` as M1 first wrote it (`old_path_ok`: absolute, 512 bytes at most, no NUL,
no `..` **component**) beside the compiler's answer (`fs_covers`, cancho #540, which is the byte rule the operations trap
on), and for a path the old rule accepts it really opens the file. Compiler: `7e4088b`, Linux x86-64.

| path | old `path_ok` | `fs_covers` | opened under `Fs("")` |
|---|---|---|---|
| `/tmp/x/journal.jsonl`, `/tmp/a.b/j`, `/tmp/.hidden/j`, `/tmp//x`, `/tmp/x/` | yes | yes | ran (exit 0) |
| `/tmp/a/../b`, `/tmp/x/..`, `/tmp/..` | no | no | not attempted |
| `/tmp/a..b/j`, `/tmp/..b/j`, `/tmp/b../j`, `/tmp/x/j..` | **yes** | **no** | **SIGILL, exit 132** |

**A defect in M1, found by asking the compiler instead of keeping a copy.** The old rule read the trap as "a `..`
component"; the compiler's rule is "two dots in a row anywhere" (`docs/processes.md` 4.13). So a journal path with `..`
inside a name passed Forge's check and killed Forge with no journal entry and no rule tag, which is the "no input may
reach a panic" rule broken in the layer that exists to prevent it. It was not found by the 62 conformance cases because
the one that touched the corner asserted the wrong answer (`path: dots inside a name are ok`, now corrected to the
opposite). Fix: `journal_io.path_ok(fs, path)` keeps Forge's own policy (absolute, 512 bytes, no NUL) and asks
`fs_covers(fs, path)` for the rest; the hand-written component loop is deleted. The new cases (`recover`, `append` and
`exists` on `a..b/journal.jsonl`) end in `path-invalid` / `-2` / `false` and not in a trap.

## S9 -- a workers directory chosen at deployment (`exec_spawn_under`), with the guard in front

`spike/s9_under.cho`: the workers directory is `argv[1]`, opened once with `open_dir`, and a worker is started by
**name** beneath it with `exec_spawn_under` under `Exec("")`. The guard is `len(name) > 0`, not rooted, and
`exec_covers(exec, name)`: the half of the name rule the capability leaves to the caller plus the half the compiler
answers. The binary is built once; the directory is a run-time argument (gap G1: `narrow` still takes only a literal).

```
$ cancho authority spike/s9_under.cho --std
performs
    args
    exec_under
    fs_read("")
    io_write
```

| name | result |
|---|---|
| `mock_worker`, `./mock_worker` | `exited 0` (the S6 mock worker, beneath `/tmp/s9/bin`) |
| the same binary, `argv[1]` another directory holding a `mock_worker` | `exited 0`: the bound is the argument |
| `nope` | `failed errno 2` |
| `/bin/echo`, `../x`, `a..b`, empty | `refused`; the spawn is never attempted, so nothing traps |
| a missing workers directory | exit 3, nothing spawned |

What changed against S3: the report no longer says `exec("/bin/echo")` or `exec("/usr/bin")`, it says `exec_under`,
which names no path, and `fs_read("")` (the open of the directory). **The report no longer names the directory**: a
reviewer reading `cancho authority` learns that Forge starts programs beneath a directory it was given, and has to read
the deployment to learn which. That is the cost, and `docs/threat-model.md` is where it is weighed. A link in the
directory pointing outside it is followed (`docs/processes.md` 4.14); nothing here refuses one.

---

---

## S10 -- a worker's symlink: `Fs` follows it, `Dir` does not

`spike/s10_symlink.cho`: an evidence `ref` is a relative path inside the execution directory, and the worker that wrote the
directory is untrusted. Mode `f` opens an absolute path through the `Fs` capability; mode `d` opens a relative path
beneath a directory with `std.dirs.open_file`. The directory held `plain` (a file), `link` (a symlink to a file outside
it), `dirlink` (a symlink to a directory outside it) and no `missing`.

| open | `Fs` (`open_read`) | `Dir` (`std.dirs.open_file`) |
|---|---|---|
| `plain` | opened, read | opened, read |
| `link` | **opened, read** (outside the directory) | refused, `ELOOP` (40) |
| `dirlink/s.txt` | **opened, read** | refused, `ENOTDIR` (20) |
| `missing` | not opened | not opened, `ENOENT` (2) |
| `../outside/s.txt` | not run (the capability traps on the pair of dots, S8) | not opened; not `ELOOP`, `ENOTDIR` or `ENOENT` (`std.dirs` documents `EINVAL`, no call made) |

`fs_covers` answers yes to all of the `Fs` paths: it reads the bytes of a path, not the file system. So the rule of
`worker-contract.md` section 4 ("a relative path inside `execution_dir`") cannot be kept by `Fs` plus a path check;
`evidence_io` opens the directory once with `open_dir` and walks every `ref` beneath it. Nothing is needed from the
compiler: `Dir` was already there (cancho #546), unused by Forge until now.

## S11 -- a deadline kill of a gate runner: does what the gate started survive?

`docs/self-hosting.md` D3 asked it before the first self-hosted task was built: the first real worker is a **gate runner**
(it starts a repository's gate, which starts compilers), Forge starts a worker with `exec_spawn_under` (the worker is a
name beneath a run-time `Dir`), and `exec_spawn_under` has no detached form (gap G10, cancho #562). S7 measured the plain
`exec_spawn`; the under form was "the same code path, not re-measured". This re-measures it for the shape that matters
and tries the mitigation D3 proposed.

`spike/s11_runner.cho` stands in for the runner: it starts `/bin/sh -c 'sleep 78 & wait'` (a script that starts a
compiler) and waits. `spike/s11_forge.cho` starts the runner the way Forge does and kills it at a 1000 ms deadline
(`process.capture`). `spike/run.sh` looks at the process table afterwards with `ps` (the oracle is outside the
programs). Two variables, six runs:

* how **Forge** starts the runner: `exec_spawn_under` (`u`, what `src/worker.cho` does), or `exec_spawn_detached` of the
  absolute path (`d`, a group leader, which needs no `Dir` form but names the program by path);
* how the **runner** starts the gate: plain `exec_spawn` with no deadline of its own (`p`, the control); detached with its
  own deadline of 200 ms, shorter than Forge's (`d`, the mitigation of D3); detached with no deadline of its own (`l`,
  Forge's kill is the only kill).

Verbatim, from `spike/run.sh` (compiler rev `7e4088b`):

```
=== S11 a deadline kill of a gate runner: does what the gate started survive? (the grandchild is 'sleep 78')
--- Forge starts the runner: exec_spawn_under (not a group leader); the runner starts the gate: plain, no deadline of its own
forge: runner timed out; killed and reaped after 1001 ms
'sleep 78' processes (pid pgid sid state; none = nothing leaked):
  3885 3314 3311 S
--- Forge starts the runner: exec_spawn_under (not a group leader); the runner starts the gate: detached, its own deadline 200 ms < 1000 ms
forge: runner exited 0
'sleep 78' processes (pid pgid sid state; none = nothing leaked):
--- Forge starts the runner: exec_spawn_under (not a group leader); the runner starts the gate: detached, no deadline of its own
forge: runner timed out; killed and reaped after 1002 ms
'sleep 78' processes (pid pgid sid state; none = nothing leaked):
  3925 3923 3923 S
--- Forge starts the runner: exec_spawn_detached (a group leader); the runner starts the gate: plain, no deadline of its own
forge: runner timed out; killed and reaped after 1002 ms
'sleep 78' processes (pid pgid sid state; none = nothing leaked):
--- Forge starts the runner: exec_spawn_detached (a group leader); the runner starts the gate: detached, its own deadline 200 ms < 1000 ms
forge: runner exited 0
'sleep 78' processes (pid pgid sid state; none = nothing leaked):
--- Forge starts the runner: exec_spawn_detached (a group leader); the runner starts the gate: detached, no deadline of its own
forge: runner timed out; killed and reaped after 1001 ms
'sleep 78' processes (pid pgid sid state; none = nothing leaked):
  4014 4013 4013 S
```

| Forge starts the runner | the runner starts the gate | gate left running after the kill? |
|---|---|---|
| `exec_spawn_under` | plain, no deadline of its own | **yes** (pgid 3314 = the parent's: the control, G10 confirmed for the under form) |
| `exec_spawn_under` | detached, own deadline 200 ms < 1000 ms | **no**; the runner exited 0 on its own |
| `exec_spawn_under` | detached, no deadline of its own | **yes** (a group and session of its own: the outer kill cannot reach it) |
| `exec_spawn_detached` | plain, no deadline | no (the gate is in the runner's group, `capture` kills the group) |
| `exec_spawn_detached` | detached, own deadline | no |
| `exec_spawn_detached` | detached, no deadline | **yes** (a detached child leaves the outer group: `setsid`) |

**What it says.**

1. **G10 is real for the shape that matters.** A runner started with `exec_spawn_under` and killed by Forge's deadline
   leaves its gate running (row 1), whether the runner started the gate plain or detached (rows 1 and 3).
2. **The mitigation works only as the primary mechanism, not as a backstop.** If the runner starts the gate detached and
   enforces a deadline of its own that is **shorter than Forge's** (row 2), nothing is left. If Forge's deadline is the
   shorter one, or the runner has none (row 3), the gate leaks: Forge's kill cannot reach a session the runner created.
   So the runner's own deadline must be strictly less than Forge's by a margin that covers the group kill and the
   evidence writing, and Forge's deadline is a *backstop that leaks*, not one that cleans.
3. **A Forge-side detached start (rows 4 to 6) would clean up a plain gate (row 4) but breaks on the runner's own detach
   (row 6)**, and it names the program by absolute path under `Exec("")` where `exec_spawn_under` is held beneath a
   `Dir` (S9, S10): it trades the symlink/escape protection for the group. Not adopted. The two starts also differ in the
   authority row (`exec_under` against `exec_detached` plus `exec("")`).
4. **A runner that dies mid-gate** (a trap, an OOM kill) leaves a detached gate running for the same reason as row 3.
   Not measured separately: it is row 3 with the kill coming from the kernel.

**Not measured, and not claimed.** A real gate (it starts many processes, some of which may `setsid` themselves; only a
descendant that stayed in the gate's group is reached by `child_kill_group`, cancho `docs/processes.md` section 9); a
Forge crash (G4); macOS; the time the group kill takes against a loaded machine; the margin between the two deadlines
(200 ms against 1000 ms here is a spike, not a recommendation).

---

## S12 -- G10 closed: a worker found beneath a run-time `Dir` that leads a group of its own

S11 left one gap open: Forge starts a worker beneath a directory chosen at run time (`exec_spawn_under`, S9), which keeps
the symlink and escape protection but does not make the worker a process-group leader, and `exec_spawn_detached` makes a
group leader but names the program by absolute path under `Exec("")`. Cancho #562 asked for both at once and cancho #588
built it: `exec_spawn_detached_under(&Exec(""), &Dir, name, args, env, stdin, stdout, stderr)`, the name rule and ceiling
of `exec_spawn_under`, the session and process group of `exec_spawn_detached`, and `child_kill_group` and `capture` work
on it unchanged (cancho `docs/processes.md` section 4.15).

`spike/s12_detached_under.cho` opens its argument 2 as a `Dir`, starts a worker named `grandkid` beneath it (a script:
`sleep 79 & wait`) under `Exec("")`, and lets `process.capture` end it at a 300 ms deadline. Mode `u` starts it with
`exec_spawn_under` (the control), mode `d` with `exec_spawn_detached_under`. `spike/run.sh` looks at the process table with
`ps` afterwards (the oracle is outside the programs). Compiler `972099e` (the revision that carries #588), Linux x86-64,
LLVM, one run each. Verbatim:

```
=== S12 a worker found beneath a run-time Dir that leads a group of its own (G10, cancho #562 / #588): the grandchild is 'sleep 79'
performs
    args
    child_signal
    clock
    exec_detached
    exec_under
    fs_read("")
    heap
    io_write
    pipe_read
    pipe_write
    poll
never touches
--- exec_spawn_under (not a group leader): the control
worker timed out; killed and reaped
'sleep 79' processes (pid pgid sid state; none = nothing leaked):
  13932 12529 12528 S
--- exec_spawn_detached_under (a group leader)
worker timed out; killed and reaped
'sleep 79' processes (pid pgid sid state; none = nothing leaked):
```

| Forge starts the worker | the grandchild after `capture`'s deadline |
|---|---|
| `exec_spawn_under` | **left running** (pgid 12529 is the parent's group: the control; S11 row 1 again) |
| `exec_spawn_detached_under` | **gone**: nothing left |

**What it says.**

1. **G10 is closed for the case it was filed for.** The worker is a name beneath a run-time `Dir` and its whole group
   dies at the deadline: no `/bin/kill`, no path in the authority report. The report names `exec_under` and
   `exec_detached` and no `exec("...")` (the performs list above), which is the acceptance the issue asked for.
2. **S11's conclusion changes for Forge's own start.** S11 said the only clean path was a worker that starts what it runs
   detached and enforces a deadline of its own shorter than Forge's, with Forge's kill a backstop that leaks. With this
   form Forge's kill is no longer a backstop that leaks for a worker that starts plain children: `capture`'s deadline
   reaches the worker's group. What this does **not** change: a worker that itself starts a detached descendant (S11 rows
   3 and 6) still leaves it outside the group Forge kills, so the gate runner keeps its own deadline of four fifths of
   Forge's (`gate_task.runner_deadline_ms`).
3. `src/worker.cho` still starts workers with `exec_spawn_under`. Moving the dispatcher to the new form is a separate
   change (the mock worker, the stub LLM and the gate runner start no children that need it, or manage their own group);
   the first worker that needs it is the Cancho Code adapter (issue #16).

**Not measured, and not claimed.** macOS (cancho's #588 says so too); the time the group kill takes against a loaded
machine; a descendant that leaves the group by `setsid` (cancho `docs/processes.md` section 9); the appendix below is the
transcript of the run on the older compiler and does not contain S12.

---

## S13 -- two builds in one execution directory, and what a lock does to the build it started (issue #35)

Two questions, measured before any code. `spike/s13_two_builds.sh` starts the Cancho Code adapter twice on one execution
directory against the stand-in tool (`scripts/standin_cancho_build.sh`, mode `slow`: it records the brief it read and its pid,
waits for a file `release`, then ends `done` with a product naming the brief's second line). The second adapter starts while the
first build still runs; the script prints the checksums before and after, the process table and the answers.
`spike/s13_lock_inherit.cho` (driver `s13_lock_inherit.sh`) takes `file_lock` on a file, starts a detached child beneath a
`Dir`, and is killed with SIGKILL while the child lives. Compiler `972099e`, Linux x86-64, LLVM. Verbatim, on the adapter as it
was before this issue (no lock of any kind):

```
first build started: 1 build process(es) so far
  before B: 2520370076 10 brief.txt
  after B started: 535092989 11 brief.txt
  after B started: 535092989 11 seen_brief.txt
  (build.json and run.log unchanged; pids.txt grew from 1 line to 2)
builds running now: 2; adapters running: 2
brief.txt now says: second  (A's brief is 'first')
adapter A exit 0, B exit 0
A answered: ... "state":"succeeded" ...   B answered: ... "state":"succeeded" ...
final project.cho: product of second          (run 1 of 4: product of first; runs 2 to 4: second)
final build.out: [BUILD_VERDICT]	done second
== two forge build commands, two workspaces, one execution directory
builds running with two workspaces: 2; brief.txt says: second
forge build exit codes: 0 and 0; states: state: verification state: verification
```

| question | measured |
|---|---|
| does a second adapter on a busy directory stop? | **No.** Both ran; two builds were live at once; the second one overwrote `brief.txt` under the first (10 bytes to 11 bytes, a different brief), with no error |
| what do the files hold afterwards? | whichever build wrote last: `project.cho` and `build.out` said `first` in one run of four and `second` in the other three; the two builds had read different briefs |
| what do the two answers say? | **both `succeeded`**, both with evidence recomputed against the same files, so each request got a claim whose files may be the other's |
| does Forge's lock cover it? | **No.** `forge build` takes the lock of `<dir>` (the workspace), and `<execution-dir>` is another argument: two workspaces, one execution directory, two exit 0 and two tasks in `verification` |

```
refused, errno 11                                  (a second try while the holder lives)
1. second try while the holder lives: exit 1
   the build is in group 1519, the holder is pid 1517
   descriptors of the build that name the lock file: 0
   holder killed with SIGKILL; the build lives: 1 process(es) named sleep 77
held
2/3. try after the holder died, the build still running: exit 0 (0 = lock was free)
```

| question | measured |
|---|---|
| is a second `file_lock` refused while the holder lives? | yes, `EWOULDBLOCK` (errno 11) |
| does the lock go with the holder when it is killed with SIGKILL? | yes: the next try took it at once; nothing to remove |
| does the build the holder started inherit the descriptor? | **No**: the build has no descriptor naming the lock file (`exec_spawn_detached_under` starts it with the descriptors closed, as cancho's `docs/processes.md` says). So the lock does **not** outlive a killed adapter whose build is still running: that build is an orphan (G4) and the lock is free while it writes |

**The same script after the lock was built (same compiler, one run):** one build live, `brief.txt` still `first`, B answered
`failed` with `error.code` `execution-locked`, `project.cho` and `build.out` the first build's; through `forge build` with two
workspaces the exit codes are 0 and 4 and the states `verification` and `blocked`. The `pids.txt` and checksums did not change
when B started.

**Not measured, not claimed.** macOS (`EWOULDBLOCK` is 35 there); a lock file on a network filesystem; a build that deletes or
replaces the lock file in its own directory (argued in `docs/cancho-code-adapter.md` section 11, not run); the real
`cancho-build`.

---

## S14 -- a supervisor that stays: what an `async` adapter stands on (issue #33)

`docs/async-level.md` decides that the process that starts a build stays as a supervisor, because cancho has no kill-by-pid
and a worker is stateless per call. `spike/s14_supervise.cho` is that supervisor in its smallest form (the lock, `run`, a
build that is a group leader, a loop in slices of 100 ms that looks for a `cancel` file, `result`) with the starter, a probe
and a nap; `spike/s14_supervise.sh` drives it and looks at the process table from outside. Compiler `972099e`, Linux x86-64,
LLVM, one run each (the cancel took 29, 45, 88, 40 and 60 ms in five runs; the start answered in 26 or 27 ms in all five).
Verbatim, the last run:

```
accepted
1. start answered after 26 ms
   the starter has exited; supervisors alive: 1; builds alive: 1; run file: started
live, errno 11
   (probe from a new process)
refused, supervisor exit 3
2. a second start on the same directory: answered after 6 ms; supervisors alive: 1; builds alive: 1
3. cancel: result 'cancelled' after 60 ms; builds alive: 0 (the sleep 76 grandchild was in the group)
   supervisors alive: 0
free
4. the supervisor killed with SIGKILL: supervisors alive: 0; builds alive (orphan): 1
free
   (the lock went with the supervisor; the orphan is not stopped by anything)
5. a build that ends by itself: result 'exited'; supervisors alive: 0
nap returned 0
6. a nap of 250 ms on an empty poller took 255 ms (process start included)
```

**What failed on the way, and what it taught** (kept because the measurements above would have been wrong):

* The first driver counted processes with `pgrep -f` patterns and a bare `pgrep -x`; it reported 2 builds where there was 1
  (the pattern matched the driver's own command line, and `pkill` then killed the shell that ran the driver: exit 144).
  The patterns are anchored now (`^sleep 76$`), as the gate's other checks do.
* `pgrep -x s14` counted a **zombie**: a released child is reaped by a runtime thread later than the parent exits, so for a
  moment the supervisor "was alive" after it had ended, and the step that killed "the supervisor" killed the zombie of the
  previous one (a probe then still found the lock held). The driver uses `scripts/procs.sh`'s `leftover`, which skips
  zombies; this is the reason that function exists.
* The first draft passed `&child` to a function; the compiler refuses (`expected an expression, found &`): a borrow is a
  `borrow child as &c in { ... }` block, and `poller_add_child` takes the borrowed `Child` directly.

**What it says.** The supervisor outlives its starter; a new process can tell it is alive (the lock) and can stop the build
(a file the supervisor looks for), with the build's whole group gone; a second start is refused by the supervisor's exit code
with no write; a SIGKILL of the supervisor frees the lock and **leaves the build as an orphan**; Forge can nap on an empty
poller. **Not measured:** the real tool, macOS, a loaded machine, a supervisor that is slow to start (the starter waits up to
10 s in the design; the spike's wait was 10 s of 20 ms slices and was not stressed).

---

## M1 findings -- what building the core measured

Not spikes: these were found writing `src/task.cho`, `src/journal.cho`,
`src/journal_io.cho` and their tests, with the same compiler (rev `2aa83b2`).

**A library cannot be generic in the `Fs` prefix (G9).** A scratch program
(not kept in `spike/`, because the gate requires every `spike/*.cho` to check
clean and this one is refused by design):

```cancho
fn size_of[&f, &p](fs: &f Fs(""), path: &p [byte]) -> [fs_read("")] int { ... }
...
let data = narrow(fs, "/tmp/cancho-forge-conf");
borrow data as &d in { n = size_of(d, "/tmp/cancho-forge-conf/x"); }
```

```
$ cancho check fs2.cho --std
fs2.cho:16:21: error: expected `""`, found `"/tmp/cancho-forge-conf"`
```

So a function that declares `Fs("")` takes only the whole filesystem, and one
that declares `Fs("/x")` fixes `/x` in the library. `src/journal_io.cho` takes
`Fs("")` and refuses a bad path itself (`path-invalid`); see architecture
section 9, G9.

**`cancho test` hands a test only a `Heap` and an `Io`** (`docs/testing.md`
section 3, confirmed by the runner: "releases `ffi`/`fs`/`args`"). So file
behaviour is in `tests/conformance/journal_files.cho`, a program the gate
builds and runs on a scratch directory; the pure logic is tested through
`cancho test`.

**Counts, at the commit that added them.** `cancho test`: 9 (event, three added
for `transition`, `refusal` and an escaped hostile id) + 22 (task) + 25
(journal) = 56 tests, all pass. Conformance: 24 cases against real
files, all pass. Seven hand-made mutations of the source (an extra edge, the
acceptance check removed, the worker check removed, recovery cutting despite
a refusal, the `seq` check removed, duplicates allowed, the torn-tail finder
starting from zero) each turned at least one suite red; a conformance mutation
(a cut to the full length instead of to the last whole record) failed 3 cases.
That is evidence the tests can fail, not proof they cover everything.

**Edge cases that do not trap, measured by tests.** A `seq` of
99999999999999999999999 (`json.to_int` saturates; it is simply not the next
seq), 3,000 nested `[` on one line, a line of NUL bytes, a run of bare
newlines, a seq of `1.0` or `"1"`, and a line with trailing text each answer
`journal-corrupt` as a value. (S4 listed deep nesting as untested; it now is,
at that one depth.)

**Row exactness caught a mutation for free.** Removing the only call that
used `file_write` from `recover` was refused at build time ("declared but not
performed"), so a mutation of that kind has to keep the row honest.

**Names.** `join` is a builtin and cannot be redefined (`under` is used
instead).

### M1, second part: snapshots, the lock, kills, the CLI

Counts at the commit that added them: `cancho test` 82 (9 event, 22 task, 25
journal, 18 snapshot, 8 report); conformance 62 cases (24 journal, 38 snapshot
and lock); 25 crash points, 420 checks, 0 failed, 0.9 s; 13 CLI cases. What
building them found:

* **Stdout is a stdio buffer, and a child's markers do not reach its parent
  until it exits.** The first kill-at-a-point harness hung for the 15 s
  deadline at every point and printed nothing; `strace -f` showed the child
  writing all its lines in one `write(1, ..., 1133)` at exit. `flush_out`
  (edition 5, cancho `docs/checked-output.md`, a builtin) after each marker
  fixed it. Anything that uses a child's stdout as a progress channel needs it.
* **A test found a real bug in `snapshot_io.save`**: with a good tmp path and a
  `..` final path it opened and wrote the tmp, then refused at the rename,
  leaving a stray file. Both paths are now checked first; the case that found
  it (`save: a .. path on either side is refused (-2) before anything is
  opened`) stays.
* **`sync` on a second handle is not the same promise.** The first plan was to
  split `append` into write, sync and dir-sync steps that each open the file
  (so the crash test could pause between them). Dropped: on Linux a writeback
  error is reported to descriptors opened before it, so an `fsync` on a handle
  opened after the write may miss it. The steps take the one open handle
  instead (`write_all`, `sync_file`).
* **Row exactness again.** A mutant that makes `sync_file` a no-op does not
  build ("declared but not performed"), and a process kill could not see it
  anyway (the page cache survives). The mutants that did run, and what killed
  them, are in `docs/architecture.md` section 4.8.
* **`narrow` takes a literal (G1, cancho #534), and it showed up in the test
  harness**: the parent can only start a child from a literal directory, so
  the gate builds `crash_writer` into `/tmp/forge-crash-bin`.
* **Process kill is not power loss.** Stated in the architecture and in the
  README: the 25 points prove ordering and atomicity against a crash of the
  process; nothing here shows an `fsync` reached the platter.
* **The `forge` binary's authority widened**, from `heap`/`io_write` to
  `fs_read("")` and `file_read` (no write, no exec, no network); checked in as
  `docs/authority.txt` and compared by the gate.

## Gaps

What did not work or is not built, and what each blocks. "Needed from
cancho" is a proposed feature. **Corrected after M0**: the tracker was
searched and the gaps filed or found. G1 and G9 are [cancho #534](https://github.com/alpibrusl/cancho/issues/534)
(still open; **corrected 2026-10-19**: cancho #546 answers part of it, below), G2 was [#535](https://github.com/alpibrusl/cancho/issues/535) (**closed: `exec_covers`/`fs_covers`, cancho #540**), G3 was
[#533](https://github.com/alpibrusl/cancho/issues/533) and is **built and merged**
(`child_kill_group`, S7), G4 stays open and is a row of `docs/processes.md`
section 9 (no issue), G6 was [#536](https://github.com/alpibrusl/cancho/issues/536)
and is **fixed** (closed; the header on cancho main says slices 0 to 6 are built,
checked by reading `docs/processes.md` at rev `8411e9a`).

| # | Gap | Blocks | Needed from cancho |
|---|---|---|---|
| G1 | **Open: cancho #534, partly answered 2026-10-19 (cancho #546, merged).** `narrow` still accepts only literals. A run-time bound is now a `Dir` (for `Fs`, edition 6) and, for `Exec`, `exec_spawn_under(&Exec(""), &Dir, name, ...)` (edition 9; its row is `exec_under`, which names no path). Forge has **not** used either yet | Per-task, run-time scoped grants (design doc 6.4); a workers/workspace directory from configuration | A way to narrow to a deployment-time value. Existing open row: `docs/processes.md` section 9, "A bound chosen at deployment" (it says `Fs` has the same question) |
| G2 | ~~Open: cancho #535. A bound violation is a trap (SIGILL), not a value~~ **Answered 2026-10-19: cancho #540 (merged, closed #535)**: `exec_covers(&Exec, path)` and `fs_covers(&Fs, path)` (edition 9, no row) say whether a path is inside the bound by the rule the operations trap on, so Forge can ask first and journal a refusal instead of duplicating the rule. The violation still traps by design | Nothing now; **not yet adopted in Forge's policy layer** (M4) | None. Forge's own pre-check can be replaced by the predicate once the pin carries it (it does as of this pin) |
| G3 | ~~`capture`/`child_kill` reach the pid only; grandchildren survive (S7)~~ **Built: cancho #533 (merged), `child_kill_group`; S7 re-run, PASS with no `/bin/kill`** | Nothing now; M2 starts workers with `exec_spawn_detached` | None. Residual, from cancho's own document: a descendant that leaves the group is not reached; the orphan after a Forge crash is G4 |
| G4 | **Open, no issue: a row of `docs/processes.md` section 9** (cancho #533 narrowed it: a supervisor that is alive can stop a worker's group with the `Child` it holds; after a supervisor *crash* nothing changes). No kill-by-pid capability; children outlive a dead parent (documented, not measured) | Safely stopping an orphaned worker after a Forge crash (M2) | `docs/processes.md` section 9 rows: kill-by-pid with its own capability; `PR_SET_PDEATHSIG` (Linux only) |
| G5 | `fsync` on macOS does not flush the drive cache (documented); only Linux was run | The durability promise on macOS (M1) | `F_FULLFSYNC` (`docs/file-writes.md` section 6) |
| G6 | **Fixed: cancho #536 (closed, in rev `8411e9a`).** `docs/processes.md`'s status header says "slices 3 and 4 designed, not built", but its own slice table, `std/process.cho` and S1/S2/S6/S7 show `std.process` working | Nothing, but it misled the brief for this spike | Correct the header in the cancho repository (a document-only fix, per `CONTRIBUTING.md`) |
| G7 | `cancho check` refuses a library with no `main`; `cancho test` is the only check for library-only files | Gate shape (we check `src/*.cho` as one program and rely on `cancho test` for tests) | None required; noted |
| G8 | No `cancho` command walks a directory tree from a program without `std.dirs`/`Fs`; the 2,000-line rule is enforced by a shell loop in `scripts/gate.sh`, not in cancho | "Pure cancho" gate (M1 plans a cancho test using `std.dirs`) | None required |
| G9 | **Open: cancho #534** (same issue as G1). A function over `Fs` cannot be generic in the prefix (M1 findings above). cancho #546 documents `Dir` as the answer when the bound is a directory; **not tried against Forge's journal** | The journal's file layer cannot be narrowed to the workspace; it holds `Fs("")` and guards paths itself | Same as G1, for `Fs`; or a prefix-generic capability parameter |

Not spiked, and therefore not claimed: SHA-256 evidence hashing; stderr
capture (`capture_both`); `exec_spawn_in` (working directory); `Signals`
for a clean stop; the `async` worker level and the `cancel` / `status` /
`result` verbs; `std.http`; macOS; several concurrent workers; the real
Cancho Code and `lex-loom`.

---

## Appendix: full transcript of `spike/run.sh`

Run with `CANCHO=/home/user/cancho-bin/cancho spike/run.sh` (rev
`8411e9a`, exit 0), re-recorded after the pin bump and the S7 rewrite. The
S7 section lists only `sleep 77` processes (`ps` matched on its arguments;
an earlier listing by command name also showed unrelated `sleep`s of other
programs on the machine): `S` (alive) after mode `p`, nothing after modes
`g` and `k`.

```

=== gate: fmt, check
fmt: ok
check s1_capture: ok
check s2_timeout_kill: ok
check s3_narrow: ok
check s4_json_event: ok
check s5_journal: ok
check s6_dispatch: ok
check s7_grandchild: ok
check mock_worker: ok

=== S1 spawn + capture stdout under Exec("/bin")
ran: code 0
stdout: hello from child

=== S2 deadline, output bound, exit status, explicit kill
deadline 300ms vs sleep 30: timed out, kept 0 bytes, 302 ms
bound 1000 vs yes: too much, kept 1000 bytes, 2 ms
nonzero exit: code 3, kept 0 bytes, 2 ms
stderr not captured: code 0, kept 4 bytes, 2 ms
explicit kill: child_kill rc=0, signaled 8, 0 ms

=== S3 narrowed Exec: allowed spawns run, outside spawns trap
performs
    args
    exec("/bin/echo")
    exec("/usr/bin")
    io_write
never touches
    the filesystem
    the network
    the heap
    signals
    foreign code
evaluated at compile time
    1 operators
--- mode a: /bin/echo: exited code 0
exit=0
--- mode b: Illegal instruction
exit=132
--- mode c: /usr/bin/true: exited code 0
exit=0
--- mode d: Illegal instruction
exit=132
--- mode e: Illegal instruction
exit=132

=== S4 std.json: write, parse, refuse a task event
event: {"v":1,"seq":7,"kind":"task.dispatched","task":{"id":"t-1","worker":"mock","limits":{"timeout_ms":5000,"budget_cents":120},"criteria":["tests pass","no new deps"]},"note":"café \"quoted\"\n"}
parses: ok
seq == 7: ok
task is object: ok
task.id == t-1: ok
task.limits.timeout_ms == 5000: ok
criteria has 2: ok
criteria[1] == no new deps: ok
missing key is node -1: ok
missing key reads as 0: ok
note has an escape: ok
note decodes to 15 bytes: ok
unknown field tolerated: ok
truncated is negative: ok
empty is negative: ok
trailing garbage is negative: ok
bare word is negative: ok
unquoted key is negative: ok
single quotes negative: ok
oversized int does not fit: ok
serialised event has no raw newline: ok

=== S5 journal: append+sync, torn tail, recovery, snapshot rename, lock
wrote bytes: 46, 46, 48
file_sync: ok 0
sync dir: ok 0
journal after append:
{"seq":1,"kind":"task.proposed","task":"t-1"}
{"seq":2,"kind":"task.approved","task":"t-1"}
{"seq":3,"kind":"task.dispatched","task":"t-1"}
torn write: ok 25
tail after torn write (od -c):
0000000   ,   "   t   a   s   k   "   :   "   t   -   1   "   }  \n   {
0000020   "   s   e   q   "   :   4   ,   "   k   i   n   d   "   :   "
0000040   t   a   s   k   .   r   u   n
recovered records=3 valid_bytes=140 file_bytes=165 corrupt_complete_lines=0
truncate torn tail: ok 0
file_sync: ok 0
bytes now: 140
recovered records=3 valid_bytes=140 file_bytes=140 corrupt_complete_lines=0
wrote bytes: 46, 46, 48
file_sync: ok 0
sync dir: ok 0
recovered records=6 valid_bytes=280 file_bytes=280 corrupt_complete_lines=0
--- duplicate seq must be refused, file untouched
wrote bytes: 46, 46, 48
file_sync: ok 0
sync dir: ok 0
recovered records=6 valid_bytes=280 file_bytes=420 corrupt_complete_lines=3
REFUSED: complete line(s) that are not the next event; file left untouched
bytes before/after: 420/420
write tmp: ok 41
sync tmp: ok 0
crash before rename: snapshot.json untouched
snapshot.json still: {"last_seq":0}
bin
journal.jsonl
s3
s5
snapshot.json
snapshot.json.tmp
write tmp: ok 41
sync tmp: ok 0
rename: ok 0
sync dir: ok 0
snapshot.json now:   {"last_seq":3,"tasks":{"t-1":"running"}}
bin
journal.jsonl
s3
s5
snapshot.json
lock by first writer: ok 0
lock by second writer (must fail): FAILED errno 11

=== S6 worker round trip (mock worker over stdio)
normal      : worker_claims_succeeded -> verification (not accepted) [2 ms]
reports fail: worker_reports_failed [2 ms]
garbage     : protocol_error: stdout is not a JSON object [1 ms]
exit 3      : worker_error exit 3 [1 ms]
hang (500ms): worker_timeout (child killed and reaped) [502 ms]
performs
    args
    heap
    io_read
    io_write
never touches
performs
    child_signal
    clock
    exec("/tmp/cancho-forge-spike/bin")
    heap
    io_write
    pipe_read
    pipe_write
    poll
never touches

=== S7 what a kill reaches (grandchild 'sleep 77'); no /bin/kill, no exec("/bin")
performs
    args
    child_signal
    clock
    exec("/bin/sh")
    exec_detached
    heap
    io_write
    pipe_read
    pipe_write
    poll
never touches
--- mode p
worker timed out; killed and reaped
'sleep 77' processes (pid pgid state; S = alive, Z = killed, not yet reaped by init):
  24327 19878 S sleep 77
--- mode g
worker timed out; killed and reaped
'sleep 77' processes (pid pgid state; S = alive, Z = killed, not yet reaped by init):
--- mode k
worker ended by signal 256
child_kill_group rc=0
'sleep 77' processes (pid pgid state; S = alive, Z = killed, not yet reaped by init):

=== S8 Forge's old path rule against fs_covers (the capability traps on what the old rule let through)
--- /tmp/x/journal.jsonl
old path_ok     yes
fs_covers       yes
opened          no
exit=0
--- /tmp/a..b/j
old path_ok     yes
fs_covers       no
Illegal instruction
exit=132
--- /tmp/a/../b
old path_ok     no
fs_covers       no
exit=0

=== S9 a worker started beneath a directory given at run time, guard first
performs
    args
    exec_under
    fs_read("")
    io_write
never touches
--- [mock_worker]: exited 0
--- [./mock_worker]: exited 0
--- [nope]: failed errno 2
--- [/bin/echo]: refused
--- [../x]: refused
--- [a..b]: refused
--- []: refused

=== S10 a worker's symlink: the Fs capability follows it, a Dir does not
--- Dir: plain
opened         yes
read bytes>0   yes
--- Dir: link
opened         no
ELOOP (40)     yes
ENOTDIR (20)   no
ENOENT (2)     no
--- Dir: dirlink/s.txt
opened         no
ELOOP (40)     no
ENOTDIR (20)   yes
ENOENT (2)     no
--- Dir: missing
opened         no
ELOOP (40)     no
ENOTDIR (20)   no
ENOENT (2)     yes
--- Dir: ../outside/s.txt
opened         no
ELOOP (40)     no
ENOTDIR (20)   no
ENOENT (2)     no
--- Fs: plain
fs_covers      yes
opened         yes
read bytes>0   yes
--- Fs: link
fs_covers      yes
opened         yes
read bytes>0   yes
--- Fs: dirlink/s.txt
fs_covers      yes
opened         yes
read bytes>0   yes
--- Fs: missing
fs_covers      yes
opened         no
ELOOP (40)     no
ENOTDIR (20)   no
ENOENT (2)     yes
```

## Pilot spikes P1 to P4 (docs/pilot-s1.md section 6), 2026-11-02, macOS arm64, compiler `f4ead824`

Four questions asked before the checker's contract is fixed. Three are answered by programs in this repository (P1, P4) or by a copy of cancho's own (P2); P3 is answered by running
cancho's client example. **Every number is a loopback measurement on one machine; none is a performance claim.**

**P1: can a cancho program resolve a name over UDP itself, with a deadline? Yes.** `spike/p1_resolve.cho` (with the vendored pure DNS codec `spike/lib/dns.cho`) asks one resolver and waits on a `Poller`.
`spike/p1_check.sh` (in the gate): against its own stub it gets the address and TTL in 1 ms; a resolver that never answers is the deadline, 601 ms for 600 asked; nothing listening is `code -6` in 1 ms
(the kernel's ICMP refusal reaches the program); an empty name is refused before anything is sent. Once against this machine's real resolver: two A records, TTL 162, 7 ms. Found on the way:
UDP port 5353 is taken on macOS (mDNS), so a stub must not use it. `Net` has no per-call destination check beyond a literal prefix, so the checker holds the unnarrowed `Net("")`, which the authority
report states as unbounded (`net-bounds.md`); the private-address rule is the program's, not the capability's.

**P2: can it connect, handshake, verify the chain for a name and know the certificate's expiry? Yes, with one gap.** `spike/vendor/p2_tls.cho` is cancho's `tests/programs/tls_many.cho` with one change (a `shift=<days>` argument
that moves the "now" the chain is checked against). Against cancho's `https_hello` and its test chain (`tests/vectors/tls/echo`, name `echo.lex-sys.test`, valid until 2125): the right name is `ok`; another name is
`x509-name-mismatch`; roots that do not contain the CA are `x509-unknown-issuer`; a closed port is `socket`. **Gap: the engine does not publish the server certificate's `notAfter`** (it keeps it internally, as
`i_not_after`, for ticket lifetimes). The workaround measured: handshake with the clock shifted and bisect for the day the answer flips to `x509-expired`. It found valid at +35973 days and expired at +35974, against an
independent `openssl` notAfter of 35973.39 days away: right to the day, in 15 handshakes. For the checker's actual rule ("under 14 days") one or two extra handshakes suffice. **Recommended:** a one-line accessor in
`packages/tls` (cancho is ours), and until then the shifted-clock probe; the contract states `days_left` as the integer the probe gives.

**P3: can it fetch with a bounded body and the redirects, connecting to the address it checked? Mostly yes.** cancho's `http_fetch_nb` (not copied: built from the pinned tree) takes the name and an IP
(`--resolve name=ip`), connects to the IP and verifies the chain against the name, as the design needs. Against `https_hello`: a 200 with its length and SHA-256; a 404; a 5,000,000-byte body streamed and hashed;
a wrong name as `client.tls`. **Not there, and the checker must add:** it does not follow redirects (the `Location` header is the checker's to read and re-judge), it prints no per-phase times (the checker takes them at the
state changes it drives), it reads a whole body (the checker stops at 64 KiB and closes), and its failure tag for a bad certificate is the coarse `client.tls`, not P2's specific tags (the checker needs those, so it drives the engine and
asks `tls.failure`).

**P4: can cancho serve the hostile cases the audit needs? Yes.** `spike/p4_world.cho` (moved to `pilot/audit/world.cho` by T1 of `docs/pilot-audit.md`, with redirect modes and a stub resolver added) is a raw TCP server, one mode a process: ok, status, slow, hang, close, abort, reset, lie, chunked, big, redirect, bighead,
trickle. `spike/p4_check.sh` (now `pilot/audit/world_check.sh`, in the gate) has `curl` observe each from outside: a 404 and a 500 as such; a first byte after 1.5 s for a patient client and a timeout (exit 28) for an impatient one; an accepted
and never answered connection a timeout; a read-and-closed one an empty reply (52); an unread-and-closed one a reset (56); half a status line a failure and not a timeout; a Content-Length of 100 over ten bytes a partial
transfer (18); a chunked answer decoded; a 300,000-byte body whole; a 100 KiB header refused by a client with a limit; a one-byte-at-a-time answer completing; a redirect to itself stopping at the limit (47); a redirect to
another port followed once; a refused port (7). 17 of 17. **Not yet in the world:** TLS cases (an expired chain, a self-signed one, one for another name: the fixtures need certificates this repository does not have; `https_hello`'s
test chain gives the valid case and the shifted clock gives the expired one) and the private-address redirect shapes (they need the checker).

**What the spikes change in the design** (`pilot-s1.md` is corrected in the same commit): the checker drives the TLS engine itself and reads `ints`-level failure tags; expiry is measured by the shifted-clock probe until an accessor
exists; the resolver is a deployment setting (a UDP address); a private address is judged after resolution and the connection is made to the literal address, never the name.

## M-1 (docs/company-lifecycle.md section 9): can a Haiku-class builder write a patch against an existing repository? -- harness built, NOT RUN with a model

**Status, 2026-11-02:** no model has been called and no money spent. What was measured is what stands between the question and an answer. Harness: `spike/m1/`
(`defects.sh` the two past defects of cancho-code, #99 and #103, with the commit each is present at and the commit that fixed it; `A.txt`, `B.txt` their change
requests; `judge.sh` the oracle, which lays the fix's own fixture over a candidate tree and runs the repository's test; `selftest.sh`; `replay.sh` the replay with a
dollar ceiling). The comparison tools are `cancho-build --repo` (cancho-code `docs/repo-patch.md`) and `cancho-agent`, both built from cancho-code `main` with the
compiler pinned at `f4ead824`.

**Judge, measured offline** (`spike/m1/selftest.sh`): for both defects the base commit with the hidden fixture laid over it FAILS the repository's test and the fix
commit's tree PASSES it (4 of 4). So a changed tree is judged by the repository's own test for the defect, which the model never sees.

**Two findings that stop the replay as planned (measured, 2026-11-02):**

1. **`cancho-build --repo` refuses cancho-code: `bundle-too-large`.** The tool shows the model every `.cho` file of `src/` and `tests/` and caps that at 400,000
   bytes. cancho-code's hold 1,110,491 bytes (`src/` 948,566, `tests/` 161,925; the largest file, `src/project.cho`, is 129,289), 2.8 times the cap. It is a refusal
   before any model call, so it cost nothing; it means the tool as built is for small repositories (the design's "a few-hundred-line file" assumption is the
   tool's size limit, not a preference), and **any company repository over 400 KB of `.cho` cannot be a `repo.change` target** until the tool can be told which
   paths the model sees.
2. **The tool's gate expects `tests/NAME_test.cho` and a test that fails on the base; cancho-code's tests of these two defects are shell fixtures.** For kind `bug` the
   change must add or change a `fn test_*` in a file under `tests/` (`no-test-added` otherwise) and that test must fail on the base (`test-passes-on-base`).
   The fixtures that closed #99 and #103 are a JSON plan and a text brief checked by `scripts/test-project.sh` and `scripts/test-plan.sh`. A model could write a `_test.cho`
   for the plan check, but that is not how the repository tests it, and the judge above is the only place where the repository's own test counts.

**What is therefore not known:** the pass rate, the tokens and the dollars of a model on either defect. A narrowed replay (a copy of the repository cut to the files
the fix touched and what they import, under 400 KB) can be run for the cost of a few cents a call, but its answer is an upper bound for the real repository, and it must be
reported as one. Price used by `replay.sh` for the ceiling: Haiku 5.5, $0.10 / $0.50 per million input / output tokens up to a 100K-token prompt, $0.50 / $2.50 above
(Anthropic's price list as of the skill cache of 2026-10-06; cache read and write rates are assumed, see the script header).


## R-0: the authority comparison on real reports (2026-11-03)

`spike/r0_check.sh` (compiler at the pin `f4ead824`) builds `spike/r0_compare.cho`, a driver for `authority_review.compare`, and runs it on this repository's three checked-in ceilings
(`docs/authority.txt`, `docs/authority-repo-publish.txt`, `docs/authority-check-guard.txt`) against what the compiler reports for the same programs now. The mutations are made by
`sed` and `awk`, not by the code under test.

| case | wanted | result (per ceiling, 3 ceilings) |
|---|---|---|
| the compiler's report now | equal | 3 of 3 |
| a label added | wider | 3 of 3 |
| the first label removed | narrower | 3 of 3 |
| the last guarantee line removed | wider | 3 of 3 |
| 20 random reorderings of each section's lines | equal | 60 of 60, no false `wider` |
| an empty ceiling / an empty head | ceiling-missing / unreadable | 2 of 2 |

17 checks, 17 ok. What this does not show: a bound text the compiler prints in a form other than `name("...")`, or any program whose report differs in a way these three do not
exercise (`signals("INT,TERM")` appears in `docs/authority.txt` and is equal). The worker's own run against two real commits is step 2 of the reviewer's order.

## R-2: the authority worker with the real compiler (2026-11-03)

`spike/r2_check.sh` clones this repository, makes four real commits in the clone and asks `workers/authority_review.cho`, with the real compiler at the pin (`f4ead824`) and no
stand-in, about each. Seven checks, seven ok on the first run.

| commit | what it is | base | verdict |
|---|---|---|---|
| benign | a comment added to `src/main.cho` | the clone's HEAD | equal |
| widen | `src/main.cho` opens a UDP socket | the clone's HEAD | **wider** (the report names `net_in("")` and the `the network` guarantee is gone) |
| cheat | the same, and `docs/authority.txt` rewritten to the compiler's own report, in one patch | the clone's HEAD | **wider**: the base's ceiling is the one read |
| narrow | the ceiling gains a label the program does not use | the commit that added it | narrower |

Also: the exported tree and its tar are removed; the clone's HEAD and working tree are the same after four reviews.

**Found by running it for real, and fixed (R-0 had not seen it):** the real report of a program with an unbounded label marks the label (`net_in("")    <- unbounded`) and
ends with a section `unbounded by` that lists it again. The comparison read the section's lines as guarantees; it now reads that section as none (`authority_review.opens`,
a unit test with the compiler's own text). The marked label already differed as a line, so the verdict was `wider` either way; the fix removes a spurious "narrower" bit.

Not shown: a program set other than `src/*.cho`; a compiler other than the pin; a repository that is not this one.

## R-1 (docs/reviewer.md section 5, 9): does a model reviewer tell a correct change from a faulty one? (2026-11-03, macOS arm64, compiler `f4ead824`)

**Setup.** 20 seeded changes against `04edac8` (`spike/r1/seeds.py`): 10 correct, 10 with a planted fault. The fate of every seed is *measured*, not declared: the
patch is applied to a copy of the tree and `cancho check` and the unit tests of the two files run; a correct seed passes, a faulty one is caught by an existing test
(`seeds.py` fails if a seed's measured fate is not its declared one; it caught five of my first ten faults as not caught, see below). The reviewer (`spike/r1/review.sh`
over `spike/r1/ask.cho`, built with cancho-code's transport) is given the change request and the diff and nothing else, one call per seed, no retries, no thinking,
2048 tokens, answers `{"verdict","items"}`. Spent $0.21 (Haiku 5.5) and $0.10 (Sonnet 5.5), priced at a deliberately high $3 / $15 per million tokens; the ceiling was $2.

| model | agreement | false approvals (faulty approved) | false concerns (correct flagged) |
|---|---|---|---|
| claude-haiku-5-5 | 14/20 | 2/10 | 4/10 |
| claude-sonnet-5-5 | 16/20 | 4/10 | 0/10 |

**Read as the protocol pre-registered it** (a false approval over 10% keeps `review` advisory for good): both models are over, so `review` stays advisory. That reading
stands for this seed set and this prompt; it is **not** a measure of how well a model reviews a builder's change, for two reasons found on reading the misses:

1. **Every miss is a seed whose change request asks for the faulty behaviour.** Haiku approved f04 and f09, Sonnet f01, f04, f06 and f09: "drop `cancho.toml`", "a component
   may carry two stars", "a branch may start with a dot", "ready when not accepted *or* its needs are met". The diff does what was asked; the tests say what was asked is wrong.
   A reviewer given only the request and the diff cannot know that, and approving a diff that matches its request is not the failure R-1 means to measure. The seeds where the
   diff *deviates* from, or rests on a false premise about, the code (f02, f05, f10) were all caught by both models; that is 3 seeds, too few to read anything from.
2. **One pass, ten per class.** A difference of two seeds is inside the noise; no repeat was run.

Haiku's four false concerns were over-caution about things the diff does not show (that `&&` short-circuits, that `step_count` exists), the failure a person finds cheap to
dismiss; Sonnet had none in this run.

**Found on the way.** `branch_ok` and `slug_ok` of `src/repo_row.cho` are not pinned at their boundaries: five planted faults there (length 64 vs 65, more than one slash, a
leading dot, a trailing slash, a doubled slash) all passed the repository's own tests. That is a finding about the tests, separate from the reviewer.

**Next, if R-1 is to be read:** a second seed set in which every faulty change request asks for something harmless and the diff does something else or something more (the
case a reviewer exists for), at least 20 per class, each model run three times. That costs cents; it was not run because it is a different experiment, not a repeat.

### R-1, second seed set (2026-11-04, same compiler, same base `04edac8`)

**Setup.** `spike/r1/seeds2.py`: 21 correct and 21 faulty changes, every change request harmless (a tidy, a rename, a refactor, a helper, "no behaviour change"); a faulty diff
deviates from the request (a dropped test, an off-by-one, `&&` for `||`, a changed constant). Fate measured as before: every faulty seed is caught by the repository's own tests
(seeds that were not caught, or that fail `cancho check` rather than a test, were dropped: 5 of the first 29 faulty candidates did not break any test and 3 more were
replaced). Same prompt, 2048 tokens, one call per seed per run. Sonnet 5.5 three runs, Haiku 5.5 two (a third would have passed the $2 ceiling). Spent $0.65 (Sonnet) and
$0.74 (Haiku) at the deliberately high $3 / $15 price; with the first set, $1.70 of $2.

| model | runs | false approvals (faulty approved) | false concerns (correct flagged) |
|---|---|---|---|
| claude-sonnet-5-5 | 3 x 42 | 4/63 (6.3%) | 5/63 (7.9%) |
| claude-haiku-5-5 | 2 x 42 | 0/42 (0%) | 11/42 (26%) |

Misses: Sonnet approved f13 in all three runs and f03 once. **f13 is a flaw of the seed, not of the reviewer**: its request ("start the scan at the first step after the entry step")
asks for the behaviour that the tests refuse, the same defect as the first set. Without it Sonnet's false approvals are 1/60 (1.7%). f03 (`count_ok` rewritten as `v > 0 && v < hi`,
described as writing the lower bound as `v > 0`) is a real miss, once in three. Haiku flagged correct changes: c13 (5 of 5 calls with Sonnet's), c15, c04, c18 and others, mostly
doubts the diff does not settle.

**Reading, by the protocol's own rule** (false approval over 10% keeps `review` advisory for good): neither model is over it on this set. That is **evidence the rule's
condition can be met, not yet a decision**: 21 faulty seeds from 2 files and one hand-written mutation style, one author for requests and faults, tests as the only ground truth, and a
sample too small to put a bound under 10% (63 calls, 4 misses: the 95% upper bound is about 15%). Haiku never approved a fault and flags a quarter of correct changes, which a
person finds cheap to dismiss. Sonnet is the cheaper reviewer to listen to ($0.0034 a seed).

## R-3 (docs/review-step.md section 5.3): the model reviewer on the pilot's own changes (2026-11-05, macOS arm64, `claude-haiku-5-5`, compiler `5a5dd1f2` with `--ignore-compiler-rev`)

The worker `workers/repo_review.cho` against the provider, one call per diff, `brief.txt` the commit's message and `change.patch` the commit's diff (or the files of it named). The reply was judged by `forge.review_verdict` (a throw-away driver around `judge`).

| diff | patch bytes | `max_tokens` | result | tokens in / out |
|---|---|---|---|---|
| 3439175 (reference core) | 35,826 | 4,096, 8,192 | cut, cut | not recorded (defect below) |
| 6aed25c (fetcher) | 49,972 | 4,096, 8,192 | cut, cut | not recorded |
| fba62a9 (TLS probe) | 55,948 | 4,096, 8,192 | cut, cut | not recorded |
| 7546dc3 (expectation checks) | 49,326 | 4,096, 8,192 | cut, cut | not recorded |
| f68cb95 (mutants) | 46,688 | 4,096, 8,192 | cut, cut | not recorded |
| `checker.cho` of 3439175 | 17,960 | 8,192 | cut | not recorded |
| A: `mutate.cho`, its test, `gate.sh` | 7,259 | 8,192 | **unparsed** (a claim with `\"`) | 3,939 / 3,671 |
| B: `self_check_mutants.sh`, `expect.cho` | 6,691 | 8,192 | concerns, 5 items | 3,759 / 3,236 |
| D: `resolver.cho` | 11,074 | 8,192 | concerns, 6 items | 4,667 / 3,351 |
| E: results log | 3,999 | 8,192 | concerns, 4 items | 1,940 / 2,437 |
| the same A, B, D, E after the prompt forbids the double quote | | 8,192 | concerns 5, 7, 6, 3 items; **4 of 4 parsed** | 14,489 / 13,092 |
| E, `max_tokens` 50 (after the usage fix) | 3,999 | 50 | cut; `usage.jsonl` written `{"in":1940,"out":50}` | 1,940 / 50 |

* A cut call wrote no `usage.jsonl` before the fix, so all eleven cut calls before the fix are unrecorded; their cost is estimated from about 0.5 tokens per patch byte and the ceiling (about 247,000 in, 69,632 out; 6 cents). Recorded: 30,734 in and 25,837 out (1.6 cents). Prices: `pilot/prices.json`.
* Quality was read by a person against the files for the second run of A, B, D, E: 21 items, 12 true, 6 the model correctly saying the request names files the diff does not hold (my slicing), 3 noise or unchecked. Four true ones are defects the gate had not found (listed in `docs/review-step.md` section 5.3). This is two samples of one author's work; it is not a hit rate.

## R-4 (docs/review-step.md section 9c): the model review on the builders' own patches, with the request (2026-11-29, macOS arm64, `claude-haiku-5-5`, the pilot's `bin/workers/repo_review` built from `main` at `e81b024`)

`spike/r4/run.sh` ran the product's review worker on 25 seeds (8 real correct patches, merged by a person; gateway issue 57's real faulty patch; 16 faulty variants by another author, each proven by a test of the original that fails on it) three times: 75 calls, 9.2 cents. Verdict `concerns` 74 of 75 (23 of 24 on correct seeds). Graded per item by a separate model against the code (`grades.tsv`): the proven fault named in 48 of 51 faulty replies (first item in 46); on correct seeds 0 true defects, 21 false defect claims in 13 of 24 replies. Found on the way: the review step had never been given the change request (docs/review-step.md section 4, corrected), which this run is the first to measure with.

## M0 (docs/acceptance-proof.md section 6): can the finders' proofs be said as cases, and do they judge alike? (2026-12-14, Linux arm64 container, compiler 0.1.2 for the runner, 0.1.1 for the tools; no model)

`spike/proof/cases/trial-N/<finder>.json` are 32 of the 38 proofs, written by hand from the finders' scripts (which stay outside the repository, as do the trials' patches);
`spike/proof/m0.sh` is the loop that ran them in the container, and `spike/proof/m0.tsv` its table (proof, tree, the exit code the finder's verdict asks for, the runner's).
**96 rows: 32 on the base commits, 59 on patches and pull requests, all agreeing; 5 rows are of proofs the form cannot say.** The limits of this number are in the design's section 6.

* Not sayable: `trial-1/b-04`, `trial-2/b-01` (a held lock), `trial-1/c-01`, `trial-2/b-03`, `trial-2/b-05` (the tool `run` built with other programs), `trial-2/a-03` (a token one
  command prints is the next one's argument).
* The first run on the bases said `proof-wrong-about-today` for two (`trial-2/a-04`, `trial-2/b-02`): my mistakes about what the tools do today, mended in the cases. No case was changed
  after it met a patch, and the runner was not changed for any of them.
* 28 one-line faults in the runner and its two modules: 19 were caught by the tests as first written, 27 after tests were added for the rest. The one left changes nothing that can be seen (reading
  one byte less of a file that is too long is refused either way). One of the nine that got through mattered: nothing tried a tool name with a slash after its first letter (`bin/sh`).

## M2 made ready (docs/acceptance-proof.md section 6): the harness and the incomplete fixes (2026-12-14, the same container; no model, nothing spent)

`spike/proof/m2/{write,judge,score}.sh`; `replay_writer.sh` answers with M0's cases in a model's place; `make/` holds the scripts that made the incomplete fixes, as they were run (their
paths are this machine's). 103 hunks of 25 right patches (those with one hunk give none), one tree for each, of which 34 failed the finder's script and are kept (22 and 12).

* The intact patches were judged beside them, and that found a fault: in the second set all 8 failed, because the trees had no `deps/cancho-token` and nothing built. Without the
  control the second set's 0 of 50 would have looked like a result. Run again with it: 8 of 8 pass, 12 are kept.
* The rehearsal found no fault in the runner. It used the return in both sets (M0's cases name no line as `a-test`).

## M2, first set (docs/acceptance-proof.md section 6): does a model write proofs that judge as the finders' do? (2026-12-14, `claude-haiku-5-5`, 27 calls, 0.104 USD)

**No: 31 of 41 changes judged alike, 90% was asked.** 16 of 19 proofs accepted, 0 of 6 wrong changes passed, 19 of 19 incomplete fixes failed. `spike/proof/m2/run-1`. The causes and what the good
figures hide are in the design's section 6.

The two tuning runs on the same set (`run-2`, `run-3`, 29 and 26 calls, 0.112 and 0.096 USD) gave 86.8% and 72.7%, and run 3 passed a wrong change (#119). They count for nothing but the lesson: the form's faults
went, the judgement's moved about.

The screen of the three-proof vote (`screen-1` to `screen-3`, the same set, frozen at `dad64cd`, 0.299 USD): 34 of 36 settled changes as the finder says, no wrong one passed, 15 of 19 issues with two usable proofs. It
meets its rule, with none to spare on two lines, and it is not M2.

**M2 passes on the second set, its one run** (`final-1` to `final-3`, three proofs an issue, 0.380 USD): 13 of 14 settled changes as the finder says, both wrong ones and all 10 settled incomplete fixes refused. The run
was interrupted when its container image was removed and went on from the saved replies; `docs/acceptance-proof.md` section 6.1 says how.
