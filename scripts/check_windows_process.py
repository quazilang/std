#!/usr/bin/env python3
r"""Check std.process on Windows (CreateProcessW) under Wine: exit codes,
argv quoting that CommandLineToArgvW reads back exactly, try_wait /
terminate / close, Command PATH lookup and current_dir, process and Command
environment changes, and spawn errors.
Usage: check_windows_process.py QZ WINE
       check_windows_process.py QZ --vm VM_PY   (real Windows: the workspace's
       tiny11 VM driver win-vm/vm.py runs the programs from C:\qz)"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS_PRINTER = """import std.io.println;
import std.os;
fn main() i32 {
    var args: Array[String] = os.args().unwrap();
    const program: String = args.remove(0);
    for (args.len() > 0) {
        const arg: String = args.remove(0);
        println("[{}]", arg);
    }
    ret 0;
}
"""

PARENT = """import std.io.println;
import std.os;
import std.process;
import std.process.ExitStatus;
fn code_of(status: Option[ExitStatus]) i32 {
    ret match status { Some(ExitStatus.Code(code)): code, _: -100 };
}
fn main() i32 {
    var exit_args: Array[str] = Array.new();
    exit_args.push("/c");
    exit_args.push("exit 7");
    const exiting = process.spawn("C:\\\\windows\\\\system32\\\\cmd.exe", exit_args).unwrap();
    println("exit {}", code_of(exiting.wait().unwrap()));
    var args: Array[str] = Array.new();
    args.push("plain");
    args.push("with space");
    args.push("quote\\"inside");
    args.push("trail\\\\");
    args.push("back\\\\\\"slash");
    args.push("");
    const printer = process.spawn("PRINTER", args).unwrap();
    println("printer {}", code_of(printer.wait().unwrap()));
    var slow_args: Array[str] = Array.new();
    slow_args.push("/c");
    slow_args.push("ping -n 5 127.0.0.1 >nul");
    var slow = process.spawn("C:\\\\windows\\\\system32\\\\cmd.exe", slow_args).unwrap();
    println("running {}", slow.try_wait().unwrap().is_none());
    println("terminated {}", slow.terminate().unwrap());
    println("closed {}", slow.close().unwrap());
    const status = process.Command.new("cmd.exe").arg("/c").arg("cd").current_dir("C:\\\\windows").status().unwrap();
    println("command {}", match status { ExitStatus.Code(code): code, ExitStatus.Signal(_): -1 });
    println("missing {}", process.spawn("C:\\\\definitely\\\\missing.exe", Array.new()).is_err());
    os.set_env("QZ_PARENT", "inherited").unwrap();
    println("env read {}", os.env("QZ_PARENT", "missing"));
    const inherited = process.Command.new("cmd.exe").arg("/c").arg("echo %QZ_PARENT%").output().unwrap();
    const added = process.Command.new("cmd.exe").arg("/c").arg("echo %QZ_CHILD%").env("QZ_CHILD", "set").output().unwrap();
    const removed = process.Command.new("cmd.exe").arg("/c").arg("echo %QZ_PARENT%").env_remove("qz_parent").output().unwrap();
    const replaced = process.Command.new("cmd.exe").arg("/c").arg("echo %QZ_PARENT%").env("Qz_Parent", "replaced").output().unwrap();
    println("env child {} {} {} {}", inherited.stdout.len(), added.stdout.len(), removed.stdout.len(), replaced.stdout.len());
    println("env removed {} {}", os.remove_env("QZ_PARENT").unwrap(), os.env_present("QZ_PARENT"));
    const captured = process.Command.new("cmd.exe").arg("/c").arg("echo hello& echo oops 1>&2& exit 3").output().unwrap();
    println("output {} {} {}", match captured.status { ExitStatus.Code(code): code, ExitStatus.Signal(_): -1 }, captured.stdout.len(), captured.stderr.len());
    ret 0;
}
"""

EXPECTED = """exit 7
[plain]
[with space]
[quote"inside]
[trail\\]
[back\\"slash]
[]
printer 0
running true
terminated true
closed true
C:\\windows
command 0
missing true
env read inherited
env child 11 5 13 10
env removed true false
output 3 7 7
"""


def build(qz, root, name, source, output):
    path = root / name
    (path / "src").mkdir(parents=True)
    (path / "quazi.toml").write_text(f'[package]\nname="{name}"\n[build]\nentry="src/main.qz"\n')
    (path / "src/main.qz").write_text(source)
    result = subprocess.run([qz, "build", "--target", "x86_64-windows", "--silent",
                             "--no-incremental", "-o", str(output)], cwd=path, text=True,
                            capture_output=True, timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr


def main():
    if len(sys.argv) == 4 and sys.argv[2] == "--vm":
        vm = sys.argv[3]
    elif len(sys.argv) == 3:
        vm = None
    else:
        sys.exit(__doc__)
    qz = str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory(prefix="quazi-winprocess-") as directory:
        root = Path(directory)
        printer = root / "printer.exe"
        build(qz, root, "printer", ARGS_PRINTER, printer)
        if vm:
            windows_printer = "C:\\\\qz\\\\printer.exe"
        else:
            windows_printer = "Z:" + str(printer).replace("/", "\\\\")
        build(qz, root, "parent", PARENT.replace("PRINTER", windows_printer), root / "parent.exe")
        if vm:
            assert subprocess.run([sys.executable, vm, "put", str(printer), "C:/qz/printer.exe"]).returncode == 0
            command, env = [sys.executable, vm, "exec", str(root / "parent.exe")], None
        else:
            command, env = [sys.argv[2], str(root / "parent.exe")], dict(os.environ, WINEDEBUG="-all")
        result = subprocess.run(command, text=True, capture_output=True, timeout=300, env=env)
        output = result.stdout.replace("\r\n", "\n")
        # `cd` prints the directory as stored on disk: Windows reports
        # `C:\Windows`, Wine keeps the spelling it was given.
        output = output.replace("C:\\Windows\n", "C:\\windows\n")
        assert result.returncode == 0, result.stdout + result.stderr
        assert output == EXPECTED, output
    where = "native Windows" if vm else "Wine"
    print("PASS windows process: CreateProcessW exit codes, exact argv quoting, try_wait/terminate/close, "
          f"Command PATH lookup, current_dir and output capture, environment changes, spawn errors ({where})")


if __name__ == "__main__":
    main()
