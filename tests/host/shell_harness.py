# SPDX-License-Identifier: MIT
# Host harness for examples/shell on the unix port (tests/host only).
#
# setup() imports shell.py, makes a temporary directory the working directory and puts
# stand-ins where the unix port differs from a board: os.uname(), machine.reset() and the
# file systems that df sees. run(line) feeds one line to shell.run_line() and returns what
# would have reached the terminal: the output of the last command of the line and every
# print() of the shell and of the programs, in the order they came. Nothing is written
# outside the temporary directory, which teardown() removes.
#
# The unix port has no machine.reset() and no os.uname(); the rest of shell.py runs as is.
import os
import sys
import time

sys.path.insert(0, "../../examples/shell")
import shell  # noqa: E402

UNAME = ("mpy-host", "host", "1.29.0", "test build", "host with the unix port")
STATVFS = (4096, 4096, 100, 25, 25, 0, 0, 0, 0, 255)  # 400K, 300K used, 100K free


class Uname:
    def __init__(self, fields):
        self.sysname, self.nodename, self.release, self.version, self.machine = fields


class FakeOs:
    """The real os, with uname(), and a "/" whose statvfs and mounts are fixed."""

    def __getattr__(self, name):
        return getattr(os, name)

    def uname(self):
        return Uname(UNAME)

    def statvfs(self, path):
        return STATVFS

    def listdir(self, path="."):
        if path == "/":
            return []  # df: no other mount than "/"
        return os.listdir(path)


class FakeMachine:
    def __init__(self):
        self.resets = 0

    def reset(self):
        self.resets += 1


class Recorder:
    """The terminal: collects text, decoding the bytes that cat and grep write."""

    def __init__(self):
        self.parts = []

    def write(self, s):
        self.parts.append(s.decode() if isinstance(s, (bytes, bytearray)) else s)

    def take(self):
        text = "".join(self.parts)
        self.parts = []
        return text


screen = Recorder()
machine = FakeMachine()
tmp = None


def fake_print(*args, sep=" ", end="\n", **kw):
    screen.write(sep.join(str(a) for a in args) + end)


def setup():
    """The temporary directory, already the working directory, as an absolute path."""
    global tmp
    base = os.getenv("TMPDIR") or "/tmp"
    tmp = "%s/shell-test-%d" % (base.rstrip("/"), time.time_ns())
    os.mkdir(tmp)
    os.chdir(tmp)
    shell.os = FakeOs()
    shell.machine = machine
    shell.print = fake_print  # the module's print, also the one checked_print() calls
    shell.TERMINAL = screen
    shell.out = screen
    shell.PATH = (tmp + "/bin",)
    shell.history = []
    return tmp


def teardown():
    os.chdir("/")
    if tmp:
        shell.remove_tree(tmp)


def run(line):
    shell.run_line(line)
    return screen.take()


def write(path, data):
    with open(path, "wb") as f:
        f.write(data.encode() if isinstance(data, str) else data)


def read(path):
    with open(path, "rb") as f:
        return f.read().decode()


def exists(path):
    try:
        os.stat(path)
        return True
    except OSError:
        return False


def check(line, expected):
    got = run(line)
    assert got == expected, "%r\n  expected %r\n  got      %r" % (line, expected, got)
