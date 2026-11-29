# Standard-library FFI

The root `src/mod.qz` gateway exposes modules with `pub import`. Quazi paths use
`.`; the removed `pub reexport` spelling must not be reintroduced.

`src/ffi.qz` owns the public low-level C interoperability vocabulary.

- C aliases describe the x86-64 SysV and Win64 data models while fixed-width
  Quazi types retain their usual meanings. `c_long`/`c_ulong` use `@cfg` because
  Windows is LLP64 and Linux/NetBSD are LP64.
- `c_float` and `c_double`, including aliases in `@repr(C)` fields and by-value
  aggregates, are lowered by portable QZI ABI metadata and classified separately
  by the SysV and Win64 backends.
- `nullptr[T]()` returns a typed raw null pointer and is unsafe.
- `CStr` is a borrowed raw pointer and never frees it. `from_ptr` and `as_ptr`
  are unsafe because lifetime, validity, and termination remain foreign contracts.
- `CString` owns an explicitly allocated NUL-terminated buffer. Construction is
  explicit and fallible; consuming `free(self)` participates in the compiler's
  existing local scope cleanup through `std.core`, while `clear(&CString!)`
  releases storage and retains an empty reusable owner.
- `CString.try_from(bytes)` rejects embedded NUL with its byte position and
  reports allocation failure. `unsafe CString.from_unchecked(str)` remains for
  legacy `str`, whose NUL-terminated representation cannot expose bytes after
  an embedded NUL.
- Planned work: borrowed UTF-8 validation, C-string literal ergonomics,
  ownership adapters, and safe wrappers around specific foreign APIs.

# Safety and API contracts

- Public APIs must not accept a safe raw pointer plus a caller-controlled byte
  count. Raw buffer operations are `unsafe`; safe byte operations derive their
  length from `bytes`, and safe text operations derive it from `strlen`.
- Low-level `std.linux` calls with caller-provided buffer lengths are explicitly
  `unsafe`; the declaration must match the module's documented syscall contract.
- `std.io.read`, `readln`, and `readkey` return `Result[String, ReadError]`.
  They own and free temporary allocations on every error, validate UTF-8, and
  return an owned `String`. `read` and `readln` report end of input as
  `Err(ReadError.EndOfInput)`; `readkey` returns an empty string.
- `std.io.read(delimiter: str)` accepts a non-empty UTF-8 delimiter, uses
  immediate terminal mode for custom delimiters, and returns as soon as the
  delimiter is complete. `readkey`
  likewise returns after one complete UTF-8 scalar without requiring Enter.
  Both restore the exact console/termios mode on every exit; redirected input
  remains buffered, `readln` retains normal line editing, and Windows CRLF/CR
  input is normalized so Enter becomes `\n` instead of moving the cursor back.
- `std.io` writes valid UTF-8 bytes on Linux and to redirected Windows handles.
  A real Windows console is detected with `GetConsoleMode`, converted with
  `MultiByteToWideChar(CP_UTF8)`, and written through `WriteConsoleW`; do not
  depend on or mutate the process console code page.
- `String.from_raw(data, len, cap)` is the unsafe ownership-transfer boundary:
  the allocation must be writable, NUL-terminated at `len`, and exclusively
  owned by the resulting `String`.
- Collections report allocation and capacity failures with `Result`; absence is
  represented with `Option`, never by terminating the process. `Map` and `Set`
  use exclusive `clear()` for reusable storage release and consuming `free(self)`
  for lexical destruction.
- `Map` and `Set` retain their `usize` API. `HashMap` and `HashSet` own generic
  entries in drop-aware arrays and require `Hash + Eq` for keys.
- `std.fs.File` owns an operating-system handle. Its idempotent `free(self)`
  destructor closes the handle automatically at lexical scope exit, including
  early returns; callers should use `close()` only when they need an earlier,
  explicit release. Linux operations use syscalls and Windows operations use
  the pointer-correct internal `std.win32_core` bindings.
- `std.fs.read_to_string(path)` returns an owned `String`, closes its temporary
  `File` automatically, and reports open/read/allocation failures through
  `Result`. Cross-platform application code should prefer `std.fs` and
  `std.os` over importing `std.linux`, `std.windows`, or `std.win32_core`.
- `std.os.env`, `hostname`, `name`, `memory_total`, and `memory_available`
  provide owned or value-based cross-platform system information. Their Linux
  implementations use kernel state/syscalls; their Windows implementations use
  Win32 APIs. Neither contract requires libc or a shell.
  Linux `memory_available` parses `MemAvailable` from `/proc/meminfo`, including
  reclaimable memory; unreadable or invalid snapshots fall back to the core
  free-RAM counter. The private `os_memory.qz` helper returns only scalar bytes.
- `std.fs.read_dir` owns and automatically destroys its scan buffer and
  enumeration handle. It returns `Array[DirEntry]` without `.` and `..`, uses
  `getdents64` on Linux, `opendir`/`readdir` on NetBSD and
  `FindFirstFileA`/`FindNextFile` on Windows, and returns errors instead of
  conflating an unreadable directory with an empty one.
- `std.os.cpu_name`, `version`, `shell`, and `terminal` expose display-ready
  system metadata. CPU branding comes from CPUID, Windows releases use the
  unmanifested shared build number plus `GetProductInfo`, and shell/terminal
  detection uses environment hints and Toolhelp process ancestry.
- `std.math` is pure Quazi and dependency-free. It includes integer GCD/LCM and
  combinatorics plus lightweight floating-point roots, trig, hyperbolic,
  interpolation, exponent, logarithm, and power helpers. Angles use radians;
  approximations must document their accuracy goal and must not add an implicit
  libc/libm dependency.
- `std.random` provides OS-CSPRNG-backed secure random integers, floats,
  probabilities, unbiased integer ranges, collection choice/shuffling, and
  random bytes. It uses the compiler's system-random intrinsic and returns
  `RandomError.Unavailable` when secure system entropy is unavailable.
- `std.random.choose` currently consumes its `Array[T]`. Shared aggregate
  references cannot be materialized safely until Quazi has immutable aggregate
  receivers or lifetime-aware views; do not restore the former `*items` shallow
  alias workaround.
- `std.net` owns cross-platform Linux/Winsock socket handles and exposes IPv4
  TCP streams/listeners, UDP datagrams, DNS resolution, structured HTTP/1.1
  request/response/header parsing, chunked responses, response limits, and
  local-server primitives. Socket I/O, accept, shutdown, and close use
  exclusive receivers; handle access is shared and `free(self)` is consuming.
  HTTPS goes through `std.tls`; `HttpRequest.send_url` never downgrades it.
- `std.tls` (D-008) binds the system OpenSSL 3 with `@api` on Linux; programs
  that call it link `libc` and `ssl`/`crypto`. Certificate and host-name
  verification are always on (no opt-out API), TLS 1.2 is the minimum, and
  trust comes from the system store or an explicit CA file. `receive_all`
  requires the peer's close_notify, so truncation is an error. Keep OpenSSL
  calls out of code reachable without a connection: a `free` hook only runs
  where reachable code can hold its type. Windows uses Schannel (secur32)
  with manual verification through crypt32 (Wine's Schannel does not verify;
  it also decrypts close_notify to an empty alert record, which counts as the
  peer closing). NetBSD shares the OpenSSL code (`@cfg(target_family =
  "unix")`) and sets SO_NOSIGPIPE instead of the Linux signal guard.
  `python3 scripts/check_tls.py --qz <qz> [--wine <wine>] [--netbsd-run CMD
  --netbsd-put CMD]` is the end-to-end check.
- `std.dylib` wraps `LoadLibrary`/`GetProcAddress` and `dlopen`/`dlsym` with
  typed errors and owned handles. Symbols require an explicit unsafe cast to an
  exact `@repr(C)` callback.
- `std.thread.Thread.spawn` accepts the `ThreadCallback` `@repr(C)` alias
  `fn(*u8) *u8`, identical on every target (Windows uses the low 32 bits of
  the result as the exit code), so a QZI can share the same caller code across
  targets. Callbacks must be compatible exported functions. Ordinary
  Quazi closures and arbitrary values cannot cross the native thread ABI. The
  low-level spawn contract returns zero on allocation or OS thread-creation
  failure; joining a zero handle is a no-op.
- `std.process` is a runtime-backed, shell-free child-process API. `program`
  is an exact executable path and `args` excludes `argv[0]`; children inherit
  standard streams. A `Child` is consumed by `wait` or `close`; `try_wait`
  takes an exclusive receiver and clears an exited handle while keeping its
  local valid for harmless later no-op operations. Closing a live Linux child
  kills and reaps it. Linux uses fork/execve; Windows uses `CreateProcessW`
  with a UTF-16 command line quoted for `CommandLineToArgvW` (checked under
  Wine by `scripts/check_windows_process.py`).
- Safe `std.net` operations return `NetError`; safe fallible `std.fs` operations
  return `FsError`. Stable variants normalize Linux/Windows errors, `message()`
  provides display text, and `Native(code)` preserves unknown platform failures.
- Network API details and limitations are maintained in `docs/NETWORK.md`.
