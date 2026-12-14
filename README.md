# Quazi Standard Library (`std`)

The standard library of the [Quazi](https://github.com/quazilang/quazistrap)
programming language: files and paths, console and stream I/O, processes,
threads, networking and TLS, time and time zones, collections, mathematics,
serialization and C interoperability. It is written in Quazi itself and is
compiled together with your program by `qz`.

It targets x86-64 Linux, Windows and NetBSD with one portable API. On Linux
it talks to the kernel through direct system calls and on Windows through
Win32, so programs need neither libc nor a C toolchain (NetBSD goes through
its libc, and TLS through the system TLS library). The same rules hold
across all modules:

- **Failures are values.** Operations that can fail return `Result` or
  `Option`, allocation failure included; end of input is `Err(EndOfInput)`.
- **Resources clean up themselves.** Files, sockets, child processes and
  owned strings are released when their scope ends, also on early return.
- **Untrusted input is bounded.** Parsers and decoders have `_with_limits`
  forms with explicit size and nesting limits.
- **Unsafe is explicit.** Raw pointers and foreign calls need `unsafe`; safe
  byte APIs take lengths from the values they are given.

## Getting started

Install the compiler from [quazistrap](https://github.com/quazilang/quazistrap).
`qz` finds the standard library on its own, checking in this order:

1. the directory named by the `QZ_STD_PATH` environment variable;
2. a `std` directory next to the compiler's sources (a development checkout);
3. `~/.quazi/std` (`%USERPROFILE%\.quazi\std` on Windows).

Clone this repository to `~/.quazi/std` or point `QZ_STD_PATH` at it, then
import modules with `import std.<module>;`:

```quazi
import std.io;
import std.fs;
import std.os;

fn main() i32 {
    io.println("Hello from {}!", os.hostname().as_str());
    match fs.read_to_string("notes.txt") {
        Ok(text): io.println("notes.txt has {} bytes", text.len()),
        Err(error): io.println("cannot read notes.txt: {}", error.message()),
    };
    ret 0;
}
```

Build and run it with `qz run`. `Option`, `Result`, `String`, `Array`, `Box`,
string formatting, `panic` and the core traits are not part of `std`: they
come from the compiler's prelude and need no import.

## Modules

Each module page lists every public type and function with its signature,
documentation and examples; the index is the
[API reference](docs/reference/README.md).

- [`core`](docs/reference/core.md): Platform-neutral intrinsics (I/O, memory, process, and system information).
- [`collections`](docs/reference/collections/mod.md): Fallible, non-panicking `usize` `Map`/`Set` and generic `HashMap`/`HashSet` (`K: Hash + Eq`).
- [`fs`](docs/reference/fs.md): Cross-platform owned files, whole-file reads, directory listing (`read_dir` returns `Array[DirEntry]`), `Path` methods (`is_dir`, `read_dir`, ...), and metadata operations.
- [`io`](docs/reference/io.md): Standard input, output, and error streams handling.
- [`stream`](docs/reference/stream.md): `Reader`/`Writer` byte streams with `IoError`, `copy`, and `BufReader`/`BufWriter` adapters.
- [`path`](docs/reference/path.md): Lexical `Path` manipulation (join, parent, names, extensions, normalize).
- [`json`](docs/reference/json.md): Bounded JSON syntax validation and safe JSON string-token encoding.
- [`math`](docs/reference/math.md): Lightweight dependency-free `f64` roots, trigonometry, logarithms, and powers.
- [`random`](docs/reference/random.md): Secure values, integer ranges, collection choice/shuffling, and random bytes.
- [`net`](docs/reference/net.md): Networking and sockets.
- [`tls`](docs/reference/tls.md): TLS client streams and HTTPS over the system TLS library (OpenSSL on Linux and NetBSD, Schannel on Windows).
- [`os`](docs/reference/os.md): Cross-platform host, memory, process, and environment information and changes.
- [`posix`](docs/reference/posix.md): Unix-specific identities, signals, umask, and raw cwd (Linux, NetBSD).
- [`process`](docs/reference/process.md): Child processes; `Command` builder with PATH lookup, working directory, environment, and captured output (Linux, NetBSD, Windows).
- [`thread`](docs/reference/thread.md): Threading and concurrency primitives.
- [`time`](docs/reference/time.md) / [`timezone`](docs/reference/timezone.md): Durations, clocks, civil time, RFC 3339, and named IANA time zones (TZif, POSIX TZ rules).
- [`ffi`](docs/reference/ffi.md): C interop types (`c_int`, `c_char`, `va_list`, ...), borrowed `CStr` and owned NUL-terminated `CString`.
- [`dylib`](docs/reference/dylib.md): Loading shared libraries (DLL/SO) at run time; symbol casts are unsafe.
- [`codec`](docs/reference/codec.md): `@derive(Serialize, Deserialize)` support and bounded JSON value decoding.
- [`ini`](docs/reference/ini.md): INI documents: parsing, typed reads and writing (`@serde("ini")`).
- [`linux`](docs/reference/linux.md) / [`netbsd`](docs/reference/netbsd.md) / [`windows`](docs/reference/windows.md): OS-specific platform bindings (`posix` is the shared Unix layer).

Application code normally uses the portable modules; `linux`, `netbsd`,
`windows` and `posix` are low-level bindings for what the portable surface
does not expose.

## Platform support

| Target | Notes |
| --- | --- |
| x86-64 Linux | direct system calls, no libc |
| x86-64 Windows | Win32 only; console output written as UTF-16 |
| x86-64 NetBSD | through the system libc |

TLS uses OpenSSL on Linux and NetBSD and Schannel on Windows.

## Contributing

- **Tests.** Run `qz test` in this directory (every `@test` in `src/` and
  `tests/`). The scripts in `scripts/` cover what unit tests cannot:
  `check_valgrind.py` (memory errors and leaks), `check_tls.py`,
  `check_thread_isolation.py`, `check_process_targets.py` and other
  per-area matrices; several also run other targets (`--wine`,
  `--windows-run`, `--netbsd-run`).
- **Documentation.** Every public declaration needs a doc comment, and a
  module's opening comment becomes its page description. Regenerate the
  reference with `qz doc -o docs/reference`; `scripts/check_reference.py`
  fails when it is stale or a public item is undocumented.
- **Portability.** A new public API should work on Linux, Windows and
  NetBSD, or be guarded with `@cfg` and documented as platform-specific.
- **Compiler coupling.** `core.qz` declares the compiler intrinsics the
  library relies on. A new intrinsic or system-call binding lands together
  with its implementation in the compiler backend.
- **Contracts.** Detailed API and safety rules are in [AGENTS.md](AGENTS.md);
  the requirement checklist is [docs/PLAN_PROGRESS.md](docs/PLAN_PROGRESS.md).

## License

[BSD Zero Clause License](LICENSE).
