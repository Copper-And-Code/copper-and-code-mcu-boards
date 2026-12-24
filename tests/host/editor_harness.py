# SPDX-License-Identifier: MIT
# Host harness for examples/shell/edit.py on the unix port with LVGL (tests/host only).
#
# The screen is a real ansiterm.Terminal on the stand-in display_driver.py, of any size;
# the keyboard is a queue of keys. Each key arrives on its own, as when a person types:
# the editor sees nothing waiting after it, so it redraws and Enter indents. A paste is
# one key made of many characters, as a terminal sends it. When the queue is empty the
# editor stops with Drained, and the test reads the text, the cursor and the screen.
#
#   cd tests/host && micropython-lvgl -X heapsize=16M test_edit.py
import os
import sys
import time

sys.path.insert(0, os.getcwd() + "/../../examples/shell")  # absolute: the tests change folder
import display_driver  # noqa: E402  the stand-in in this folder
import ansiterm  # noqa: E402

UP, DOWN, RIGHT, LEFT = "\x1b[A", "\x1b[B", "\x1b[C", "\x1b[D"
HOME, END, HOME1, END4 = "\x1b[H", "\x1b[F", "\x1b[1~", "\x1b[4~"
DEL, PGUP, PGDN = "\x1b[3~", "\x1b[5~", "\x1b[6~"
ESC, ENTER, BS, TAB = "\x1b", "\r", "\x7f", "\t"


def ctrl(letter):
    return chr(ord(letter.upper()) - 64)


class Drained(Exception):
    pass


class Keyboard:
    """sys.stdin for the editor: one key at a time, each key all its bytes at once. A
    function among the keys is called when the editor reaches it, after it has redrawn the
    screen: a check in the middle of a question, which press() cannot leave open."""

    def __init__(self):
        self.keys = []
        self.now = ""

    def add(self, keys):
        self.keys += keys

    def read(self, n):
        assert n == 1
        while not self.now:
            if not self.keys:
                raise Drained
            k = self.keys.pop(0)
            if callable(k):
                k()
            else:
                self.now = k
        c, self.now = self.now[0], self.now[1:]
        return c

    def waiting(self):
        return bool(self.now)


keyboard = Keyboard()


class Poll:
    def register(self, stream, mask):
        pass

    def poll(self, ms=0):
        return [1] if keyboard.waiting() else []


class FakeSelect:
    POLLIN = 1

    def poll(self):
        return Poll()


class FakeSys:
    stdin = keyboard
    stdout = sys.stdout
    argv = []


_terminals = {}


def terminal(cols, rows):
    """An ansiterm.Terminal of cols x rows cells, cleared. One per size, used again: each
    holds its pixels and an LVGL canvas."""
    t = _terminals.get((cols, rows))
    if t is None:
        display_driver.WIDTH, display_driver.HEIGHT = cols * 8, rows * 16
        t = _terminals[(cols, rows)] = ansiterm.Terminal()
    else:
        t.text("\x1b[?1049l")
        t.reset()
    return t


import edit  # noqa: E402

edit.sys = FakeSys()
edit.select = FakeSelect()


def editor(path=None, cols=60, rows=30, numbers=False):
    """An Editor on a new terminal, started as edit.main() starts it."""
    keyboard.keys, keyboard.now = [], ""
    term = terminal(cols, rows)
    ed = edit.Editor(path, term)
    ed.send("\x1b[?1049h\x1b[0m\x1b[2J")
    return ed


def press(ed, *keys):
    """Types the keys; returns when they are all handled (or the editor has quit). The keys
    must not stop inside a question: its answer would be lost. Check it with see()."""
    keyboard.add(list(keys))
    try:
        ed.run()
    except Drained:
        if ed.prompt is not None:
            raise AssertionError("the keys end inside a question: %r" % ed.prompt)


def see(condition, *detail):
    """A key for press(): checks condition() at that point of the typing."""

    def check():
        assert condition(), "%r" % ([d() if callable(d) else d for d in detail],)

    return check


def typing(text):
    """The keys that type text, one character each; "\\n" is Enter."""
    return [ENTER if c == "\n" else c for c in text]


def screen(ed):
    """The grid of characters, one string per row, without trailing spaces. ed is an
    Editor or a Terminal."""
    t = getattr(ed, "term", ed)
    c = t.cols
    return ["".join(chr(b) if b < 128 else ansiterm.EXTRA[b - 128] for b in t.chars[r * c : (r + 1) * c]).rstrip()
            for r in range(t.rows)]


def cursor(ed):
    """Where the terminal's cursor is: (row, column), from 1 as in the escape sequences."""
    t = getattr(ed, "term", ed)
    return t.y + 1, t.x + 1


def reverse_row(ed, row):
    """True if the whole row is drawn in reverse (the bar): every cell's background is not 0."""
    t = ed.term
    return all(t.bgs[(row - 1) * t.cols + i] != 0 for i in range(t.cols))


def text(ed):
    return "\n".join(ed.lines)


def tmpdir():
    base = os.getenv("TMPDIR") or "/tmp"
    path = "%s/edit-test-%d" % (base.rstrip("/"), time.time_ns())
    os.mkdir(path)
    return path


def remove_tree(path):
    if os.stat(path)[0] & 0x4000:
        for n in os.listdir(path):
            remove_tree(path + "/" + n)
        os.rmdir(path)
    else:
        os.remove(path)


def write(path, data):
    with open(path, "wb") as f:
        f.write(data.encode() if isinstance(data, str) else data)


def read(path):
    with open(path, "rb") as f:
        return f.read()


def expect_screen(ed, expected):
    got = screen(ed)
    if got != expected:
        lines = ["screen differs (got | expected):"]
        for i in range(max(len(got), len(expected))):
            g = got[i] if i < len(got) else "<none>"
            e = expected[i] if i < len(expected) else "<none>"
            lines.append("%s %2d %r\n       %r" % ("  " if g == e else "!!", i + 1, g, e))
        raise AssertionError("\n".join(lines))
