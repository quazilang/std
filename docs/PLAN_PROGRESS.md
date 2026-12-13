# Standard-library plan checklist — 2026-11-08

Audited base commit: `cb1cf48` plus the existing local working tree.

**Complete: 94.7%. Remaining: 5.3%.**

Scope: the filesystem, os, process, net, math, panic, concurrency, time,
and rest-of-library requirements from the workspace production-readiness
plan (`goal.md`), plus the accepted D-012 serialization contract.
The previous eight-area estimate omitted os and the remaining library
audit. This checklist includes both. Untracked user CLI development is
preserved and receives no implementation credit from this audit.

Percentages are calculated from the explicit requirements below, not assigned
from labels such as "partial". A checked requirement has a concrete implementation
or a documented regression fixture. Unimplemented, incomplete, unproven final
validation, and currently failing requirements remain unchecked. Checked source
features do not claim that every runtime/platform combination passes.

Each plan item has equal weight. Within an item, each listed requirement has equal
weight. Item completion is `checked requirements / listed requirements`; overall
completion is the arithmetic mean of item completion fractions, using unrounded
fractions. Remaining is `100% - completion`. Display rounds to one decimal place.
The checklist breakdown is explicit review judgment; the arithmetic is exact for
this checklist. It measures implementation coverage, not remaining effort or a
release-readiness probability. New requirements change the denominator.

## Summary

| Plan item | Implemented requirements | Complete | Remaining |
| --- | --- | --- | --- |
| Filesystem / I/O | 15/16 | 93.8% | 6.2% |
| Operating-system APIs | 9/10 | 90.0% | 10.0% |
| Processes | 15/16 | 93.8% | 6.2% |
| Networking / TLS | 16/17 | 94.1% | 5.9% |
| Mathematics | 11/11 | 100.0% | 0.0% |
| Panic handling | 9/10 | 90.0% | 10.0% |
| Concurrency | 11/12 | 91.7% | 8.3% |
| Time | 19/19 | 100.0% | 0.0% |
| Serialization | 14/15 | 93.3% | 6.7% |
| Library-wide safety / other modules | 9/9 | 100.0% | 0.0% |

## Requirements

### Filesystem / I/O

Evidence: [src/fs.qz](../src/fs.qz).

- [x] File open/create/read-write/append modes.
- [x] Raw reads and writes.
- [x] Safe length-derived binary writes.
- [x] Owned validated UTF-8 whole-file reads.
- [x] Documented EOF and partial-I/O semantics.
- [x] Owning handles with lexical close and repeat-safe explicit close.
- [x] Seeking and syncing.
- [x] Basic directory enumeration and file/directory mutation.
- [x] Structured portable FsError surface.
- [x] Buffered reader/writer abstractions (`LineReader` with UTF-8-checked lines,
  `BufferedWriter` with flush and flush-on-drop; 64 KiB buffers; 2026-11-10).
- [x] Common streaming reader/writer interfaces (`std.stream`: `Reader`/`Writer`,
  `IoError`, `copy`, `BufReader`/`BufWriter`; `File`, `Stdin`, `Stdout`,
  `Stderr`; D-025 В26А; `tests/streams.qz`, 2026-11-18).
- [x] Structured path abstraction (`std.path.Path`: join, parent, file_name, stem,
  extension, is_absolute, components, lexical normalize; Windows separators and
  drive roots; 2026-11-10).
- [x] Structured metadata API (`metadata`/`symlink_metadata` -> `Metadata`: length,
  `FileType`, read-only, modification time; Linux stat/lstat, Windows
  GetFileAttributesExA; NetBSD libc stat/lstat; 2026-11-10).
- [x] Directory iterator/traversal API (`read_dir` lists a directory, `walk`
  traverses depth first without following links; 2026-11-10).
- [x] Bounded large-file reads.
- [x] Complete target-native large-file/partial-I/O matrix (sparse >4 GiB seek/write,
  metadata length and 3-byte partial reads pass on Linux, on Windows under Wine, on
  NetBSD 11.1 (2026-11-26, `--netbsd-run`) and natively on Windows in the tiny11
  VM (2026-12-13, `--windows-run`) in quazistrap `scripts/check_linker_matrix.py`).

### Operating-system APIs

Evidence: [src/os.qz](../src/os.qz).

- [x] Owned environment reads.
- [x] Platform-name query.
- [x] Host/CPU/memory/display metadata queries.
- [x] Process/parent identifiers.
- [x] Sleep and scheduler-yield helpers.
- [x] Portable environment mutation (`os.set_env`/`remove_env`/`env_present`;
  Linux copy-on-write envp in the runtime state block, Windows
  SetEnvironmentVariableA, NetBSD setenv; Windows `Command.env*` via an ANSI
  block; `tests/environment.qz`, `check_windows_process.py`; 2026-11-17).
- [x] Portable owned cwd query and cwd changes.
- [x] Portable standard-library argument access (`os.args()`: Linux
  /proc/self/cmdline, Windows GetCommandLineW/CommandLineToArgvW; 2026-11-10).
- [x] Move Unix-specific responsibilities out of portable os surface (`std.posix`:
  uid/gid, kill, umask, raw cwd, Linux envp; 2026-11-17).
- [x] Complete target-native OS query/error matrix. NetBSD 11.1 runs the whole
  std suite natively (108/108 `qz test --target x86_64-netbsd --no-run`
  runners, 2026-12-13); Windows runs it natively in the tiny11 VM (103/103
  runners of `qz test --target x86_64-windows --no-run`, 2026-12-13; the five
  tests that start Unix programs are Unix-only and their Windows side is
  `scripts/check_windows_process.py`, which passes natively too).

### Processes

Evidence: [src/process.qz](../src/process.qz).

- [x] Shell-free exact-path spawn.
- [x] Argument-vector marshalling.
- [x] Inherited Linux executable environment.
- [x] Inherited standard streams.
- [x] Structured errors and exit/signal status.
- [x] wait and try_wait.
- [x] Explicit termination and close/reap lifecycle.
- [x] Per-child environment overrides (`Command.env/env_remove/env_clear`,
  Linux; D-021, 2026-11-10).
- [x] Per-child working directory (`Command.current_dir`, Linux; also PATH
  lookup; D-021, 2026-11-10).
- [x] Piped standard streams (`Command.output` connects the child's stdout and
  stderr to pipes on Linux and Windows; 2026-11-17).
- [x] Owned binary output capture (`Output { status, stdout: Array[u8],
  stderr: Array[u8] }`).
- [x] Timeout/cancellation API (`Child.wait_timeout` polls with back-off until a
  deadline; `wait_or_terminate` cancels a child that overruns; restored on
  2026-11-15 by maintainer answer В17).
- [x] Windows CreateProcessW runtime (UTF-16 command line quoted for
  CommandLineToArgvW, wait/try_wait/terminate/close, Command PATH lookup and
  current_dir; `scripts/check_windows_process.py` under Wine, 2026-11-16).
- [x] Large-output and simultaneous stdout/stderr regressions (both pipes are
  drained concurrently: 3 MB + 2 MB in `command_output_captures_both_streams_concurrently`;
  Windows capture under Wine in `scripts/check_windows_process.py`).
- [x] Automatic Child scope cleanup (`Child.free` closes an abandoned child:
  terminate and reap; `abandoned_child_is_terminated_and_reaped_at_scope_exit`,
  2026-11-17).
- [x] Complete target-native argv/status/termination/cleanup matrix. NetBSD 11.1 runs (2026-11-25, QEMU VM, `--netbsd-run`):
  `scripts/check_process_targets.py --netbsd-run` (Command, Child
  try_wait/terminate/wait, args, metadata). Native Windows (tiny11 VM,
  2026-12-13): `scripts/check_windows_process.py --vm` passes (exit codes,
  argv quoting, try_wait/terminate/close, PATH lookup, current_dir, output
  capture, environment), and `abandoned_child_is_terminated_and_reaped_at_scope_exit`
  checks through `OpenProcess`/`WaitForSingleObject` that scope cleanup
  terminated the child.

### Networking / TLS

Evidence: [src/net.qz](../src/net.qz), [src/tls.qz](../src/tls.qz),
[scripts/check_tls.py](../scripts/check_tls.py).

- [x] IPv4 addresses and DNS resolution.
- [x] TCP streams/listeners.
- [x] UDP datagrams.
- [x] Partial-send handling.
- [x] Bounded receive operations.
- [x] Exclusive socket shutdown/close lifecycle.
- [x] Structured NetError surface.
- [x] Deterministic transport/receiver regression fixtures.
- [x] Timeout/deadline API.
- [x] Common streaming-I/O integration (`TcpStream` implements
  `stream.Reader`/`stream.Writer`, 2026-11-18; no loopback test yet because
  `TcpStream.connect` needs the system linker for `getaddrinfo`).
- [x] Maintained TLS transport backend (`std.tls` over the system OpenSSL 3
  on Linux, 2026-11-19; Windows Schannel 2026-11-26, checked under Wine by
  `check_tls.py --wine`; NetBSD base OpenSSL 2026-11-26, `--netbsd-run`).
- [x] Certificate-chain verification (always on; `check_tls.py` rejects a
  private CA under the system store).
- [x] Hostname verification (always on, `SSL_set1_host`; `check_tls.py`
  rejects an address the certificate does not name).
- [x] Trust-store/protocol/update policy (D-008/В30А: system trust store or an
  explicit CA file, TLS 1.2 minimum, updates come with the system library).
- [x] Ownership-safe fully compiling HTTP Headers/request/response path.
- [x] Defined concurrent socket-sharing policy (single owner, exclusive I/O,
  move into the qoroutine that uses it; `docs/NETWORK.md`, regression in
  `tests/net_receivers.qz`, 2026-11-19; split halves asked in В31).
- [x] Target-native TCP/UDP/HTTP/TLS integration matrix. NetBSD 11.1 runs (2026-11-25, QEMU VM, `--netbsd-run`):
  `scripts/check_net_receivers.py --netbsd-run` and the net tests of the std
  suite; TLS passes `check_tls.py` on Linux, Windows under Wine and NetBSD
  11.1. Native Windows (tiny11 VM, 2026-12-13): `check_net_receivers.py
  --windows-run`, `check_tls.py --windows-run/--windows-put` and the net
  tests of the std suite pass.

### Mathematics

Evidence: [src/math.qz](../src/math.qz).

- [x] Integer GCD/LCM and combinatorics.
- [x] Basic scalar arithmetic helpers.
- [x] Rounding operations.
- [x] Angular conversions.
- [x] Roots and scaled hypot.
- [x] Trigonometric functions.
- [x] Exponential/logarithmic/power functions.
- [x] Checked overflow policy across integer operations (factorial, permutations,
  combinations, gcd and lcm panic instead of wrapping, like integer `**`; 2026-11-10).
- [x] Complete NaN/infinity/domain behavior audit.
- [x] Quantified precision/error bounds ([MATH_ACCURACY.md](MATH_ACCURACY.md),
  `scripts/check_math_accuracy.py`, 2026-11-10).
- [x] Comprehensive numeric edge-case regression suite (special values in
  `scripts/check_math_accuracy.py` and the `special_values_and_reductions_hold` test).

### Panic handling

Evidence: companion compiler `quazistrap/prelude/src/panic.qz` and its panic-handler semantic tests.

- [x] Current termination-only behavior.
- [x] PanicInfo source/message payload.
- [x] Validated custom panic-handler signature.
- [x] Default source-location diagnostics.
- [x] Default exit status 101.
- [x] Final custom-handler lifecycle/safety contract (В28: runs once for a
  fatal panic, no unwinding, no destructor guarantee, default 101; a
  qoroutine panic reaches `join` even with a custom handler — companion
  compiler `docs/language/panic.md`, regression in
  `scripts/check_stack_overflow.py`, 2026-11-19).
- [x] Nested/recursive panic behavior (a panic while a panic is handled
  aborts with status 101; companion compiler `5f03491`, regression in
  `scripts/check_stack_overflow.py`; maintainer answer В16А).
- [x] Thread/task panic interaction (a panic on a `thread.spawn` thread is
  reported and returned by `join()` as `Err(ThreadError.Panicked)`; custom
  handlers run only for fatal panics; `scripts/check_thread_isolation.py`,
  2026-11-19, D-007/В29А).
- [x] Target-native custom-handler lifecycle regressions (the handler runs
  only for the fatal main-thread panic: `scripts/check_thread_isolation.py`
  on Linux, Windows under Wine, NetBSD 11.1 `--netbsd-run` and natively on
  Windows in the tiny11 VM `--windows-run`, 2026-12-13).
- [x] Resolve the remaining D-006 panic policy (maintainer answer В28,
  2026-11-18; OS-thread panics stay with D-007 under Concurrency).

### Concurrency

Evidence: [src/thread.qz](../src/thread.qz),
[scripts/check_thread_isolation.py](../scripts/check_thread_isolation.py).

- [x] Linux/Windows native thread creation paths.
- [x] Explicit consuming join.
- [x] Result[Thread, ThreadError] creation failure.
- [x] Target-specific exported C callback ABI.
- [x] Cancellation policy/API (cooperative: `JoinHandle.cancel` and
  `thread.cancel_requested()`, В29А, 2026-11-19).
- [x] Synchronization primitives.
- [x] Defined communication surface (the prelude `Channel[T]` between OS
  threads as between qoroutines: clones moved into thread closures, owned
  values, close/None; channel case in `scripts/check_thread_isolation.py`,
  2026-11-19).
- [x] Typed thread result propagation (`spawn` -> `JoinHandle[T]`, `join` -> `Result[T, ThreadError]`, 2026-11-09).
- [x] Panic propagation (isolated thread panics join as
  `Err(ThreadError.Panicked)` after the block, closure and stack are
  released, 2026-11-19; Linux and Windows under Wine,
  `scripts/check_thread_isolation.py --wine`).
- [x] Structured automatic joining/cleanup (a dropped `JoinHandle` joins its
  thread and drops a finished result, 2026-11-19).
- [x] Target-native lifetime/failure/synchronization matrix. NetBSD 11.1 runs (2026-11-25, QEMU VM, `--netbsd-run`):
  `scripts/check_thread_isolation.py --netbsd-run` (lifecycle, handler, 1200
  concurrent panics, channels); native Windows passes the same programs
  (`--windows-run`, tiny11 VM, 2026-12-13).
- [x] Finalize D-007 model and terminology (2026-11-30,
  [D-036](https://github.com/quazilang/quazistrap/blob/main/docs/decisions/thread-transfer.md)
  implemented: inferred `Transfer`, `spawn[T: Transfer]`, `JoinHandle[T: Transfer]`,
  `Channel[T: Transfer]`, checked `spawn` closure captures and `qo` arguments,
  `@thread_local`, library ownership contracts, no core `Arc`; quazistrap
  `scripts/check_thread_transfer.py`, `scripts/check_thread_isolation.py`).

### Time

Evidence: [src/time.qz](../src/time.qz).

- [x] Normalized ns/us/ms/s Duration constructors.
- [x] Checked duration addition/subtraction.
- [x] Linux/Windows monotonic Instant backends.
- [x] Elapsed/duration_since with backwards-clock errors.
- [x] Deterministic duration/instant arithmetic regressions.
- [x] Unit-safe minute/hour constructors.
- [x] Wall-clock instants.
- [x] Civil dates and times.
- [x] Time zones (`std.timezone.TimeZone`: TZif v1-4 with POSIX footer rules,
  `load`/`local`/`from_posix`; `tests/timezone.qz`; 2026-11-17; system
  database discovery confirmed by maintainer answer В25А).
- [x] UTC offsets.
- [x] Unix timestamps.
- [x] Parsing.
- [x] Formatting.
- [x] General temporal comparison surface.
- [x] Duration-based sleeping.
- [x] Timers (`Interval`: drift-free periodic ticks that count missed ticks;
  deterministic `advance_at`/`until`; 2026-11-10).
- [x] Deadline abstraction.
- [x] Leap-second/range/calendar policy.
- [x] Time serialization.

### Serialization

Evidence: [src/codec.qz](../src/codec.qz).

- [x] Scalar Serialize trait implementations.
- [x] Compiler-generated Serialize metadata and initial field matrix.
- [x] Bounded JSON syntax validation.
- [x] Escaped Unicode JSON-string encoding/decoding.
- [x] Bounded bool/i64/String scalar decoding.
- [x] Bounded top-level object-field extraction.
- [x] Ownership-safe JSON object composition under the current compiler.
- [x] Derived Deserialize (`@derive(Deserialize)` generates
  `Type.from_json`; `object_fields`, `field_*`, `optional_*`; 2026-11-16).
- [x] Option field support (`optional_json`, `optional_raw`; 2026-11-17).
- [x] Collection field support (`Array` fields: `array_json`, `array_items`;
  2026-11-17).
- [x] Nested struct support (`to_json` / `from_json` of the field type;
  2026-11-17).
- [x] Enum support (externally tagged JSON, optional `@serde` keys per
  variant, maintainer answers В27 and В27Б; `enum_input`/`enum_payload` helpers;
  quazistrap `scripts/check_enum_codec.py`, including a library QZI consumer;
  2026-11-18).
- [x] Wider numeric field matrix (every integer width, `f32`, `f64`;
  `decode_<type>`; quazistrap `scripts/check_deserialize.py`; 2026-11-17).
- [x] Finalize missing/unknown/duplicate/default decode policy (maintainer
  answer В19В: unknown, duplicate and missing keys are errors; `Option`
  fields default to `None`; `object_fields_reject_unknown_and_duplicate_keys`).
- [x] Complete source/QZI/target-native codec regression matrix (source, QZI
  without sources, COFF and Windows under Wine pass in quazistrap
  `scripts/check_deserialize.py --wine`; NetBSD 11.1 runs with `--netbsd-run`
  (2026-11-25, after a codegen use-after-free fix); real Windows passes with
  `--windows-run` in the tiny11 VM, 2026-12-13).

### Library-wide safety / other modules

Evidence: [AGENTS.md](../AGENTS.md).

- [x] Fallible concrete usize Map/Set.
- [x] Owning checked CString and explicit unsafe CStr.
- [x] Explicit unsafe raw pointer/count operations.
- [x] OS-backed secure random primitives.
- [x] Owned dynamic-library handles with unsafe symbol casts.
- [x] Owned text and local view migration.
- [x] Fallible, drop-aware generic `HashMap` and `HashSet` with `Hash + Eq` keys.
  [Regression tests](../tests/hash_collections.qz) cover owned keys and values,
  replacement, capacity growth, collisions, removal, and reuse.
- [x] Passing full standard-library suite including HTTP/JSON.
- [x] Final public API/documentation/target consistency audit. The audit ran
  on 2026-11-20 (b2cc3e9, 77806eb: code and documentation contradictions
  fixed); the API-design inconsistencies it found were decided in asks В35
  (В35А) and implemented: 83726e3 (unified conventions, migration note) and
  3573e3f (`stream.BufWriter` flushes on drop, after compiler D-028);
  `scripts/check_reference.py` keeps docs/reference in sync (2026-11-27).

## Verification boundary

The source checklist is backed by current module declarations, tracked tests,
`AGENTS.md`, the companion compiler API reference, D-006/D-007/D-008/D-009,
D-012, and the 2026-10-13 compiler checkpoint. Current source has
`Result[Thread, ThreadError]`; older resume prose describing a zero-handle
high-level return is not used for the count.

Since 2026-11-08 every module, including HTTP Headers/codecs and JSON object
composition, passes ownership analysis, and `qz test` from the repository root
passes all 97 `@test` functions (2026-11-18). The procfs parser fixtures live
inside `src/os_memory.qz`. An abandoned
`Child` is closed by scope cleanup (since 2026-11-17). Windows process creation
exists since 2026-11-16 (checked under Wine, not on real Windows); environment
mutation exists since 2026-11-17; named time zones exist since 2026-11-17; TLS is absent; UTC civil time
and RFC 3339 exist since 2026-11-08.

The bounded receiver fixture excludes Headers/codec operations. The full HTTP
round trip is exercised by the compiler repository's
`examples/26-http-client-server`. See `docs/NETWORK.md`.

Current check: `python3 std/scripts/check_net_receivers.py quazistrap/target/debug/qz`
(from the workspace root) passed **10 native tests**, rejected **3 negative
lifetime probes with S10**, and passed QZI native execution plus Windows
COFF emission. The first sandboxed run could not create four local sockets;
the authorized run outside the sandbox passed. No Windows host execution
or full HTTP round trip is claimed.
