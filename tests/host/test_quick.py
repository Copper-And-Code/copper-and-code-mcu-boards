# SPDX-License-Identifier: MIT
# Host test of examples/shell/quick.py: the screens at three sizes, every menu item, the
# dialogs, files, the recovery copy, on a real ansiterm.Terminal with a keyboard of queued
# keys (editor_harness.py). Runs on the unix port with LVGL:
#   cd tests/host && micropython-lvgl -X heapsize=16M test_quick.py
import builtins
import gc
import io
import os
import sys

import lvgl as lv

import editor_harness as h
from editor_harness import (
    BS, DOWN, END, ENTER, ESC, HOME, PGDN, RIGHT, TAB, UP, ctrl, cursor, expect_screen, read, screen, see,
    typing, write,
)
import quick
import shell

F1, F10 = "\x1bOP", "\x1b[21~"


def alt(letter):
    return ESC + letter


def start(path=None, cols=60, rows=30, ascii=False):
    h.keyboard.keys, h.keyboard.now = [], ""
    q = quick.Quick(None, h.terminal(cols, rows), ascii)

    def measure():  # the free memory of the status bar: always the same here
        q.free = 184 * 1024

    q.measure = measure
    if path:
        q.open_file(path)
    return q


def press(q, *keys):
    """The keys must not end inside a menu or a dialog: check those with see()."""
    h.press(q, *keys)
    if not q.done and not q.in_immediate:
        assert q.screen.cursor == q.cursor_place(), "the keys end inside a dialog\n" + "\n".join(screen(q))


def has(q, *texts):
    def missing():
        rows = screen(q)
        return [x for x in texts if not any(x in r for r in rows)]
    return see(lambda: not missing(), missing, lambda: "\n".join(screen(q)))


def has_text(q, text):
    return any(text in r for r in screen(q))


def picture(q):
    return bytes(q.term.chars), bytes(q.term.fgs), bytes(q.term.bgs)


tmp = h.tmpdir()
os.chdir(tmp)
try:
    # ---- The main screen, at the sizes of the boards and of a serial terminal ----
    code = 'import lvgl as lv\n\nb = lv.button(lv.screen_active())\nb.center()\nlv.label(b).set_text("Hello")\n'
    write("hello.py", code)
    for cols, rows in ((60, 30), (80, 24), (128, 37)):
        q = start("hello.py", cols, rows)
        press(q, DOWN, DOWN, END)
        inside = code.split("\n")[:-1]
        n = rows - 8  # rows of text
        bar = "▲" + "░" * (n - 2) + "▼"
        line = lambda s, edge="│": "│" + s + " " * (cols - 2 - len(s)) + edge
        title = lambda t, l, r: l + "─" * ((cols - len(t)) // 2 - 1) + t + "─" * (cols - 1 - (cols - len(t)) // 2 - len(t)) + r
        left, right = " Ln 3  Col 34  Opened 5 lines", "  F1 Help  F10 Menu  184K free"
        left = left if q.message else " Ln 3  Col 34"
        expect_screen(q, [" File  Edit  Search  Run  View  Help", title(" hello.py ", "┌", "┐")]
                      + [line(inside[i] if i < len(inside) else "", bar[i]) for i in range(n)]
                      + [title(" Immediate ", "├", "┤")] + [line(">>>")] + [line("")] * 2 + ["└" + "─" * (cols - 2) + "┘"]
                      + [left + " " * (cols - 1 - len(left) - len(right)) + right])
        assert cursor(q) == (5, 35), cursor(q)

        # every menu open, and closed: the screen comes back cell by cell
        before = picture(q)
        for letter, text in (("f", "Save as..."), ("e", "Undo"), ("s", "Find next"), ("r", "Check syntax"),
                             ("v", "Line numbers"), ("h", "About...")):
            press(q, alt(letter), has(q, text, "┌──"), see(lambda: picture(q) != before), ESC)
            assert picture(q) == before, "menu %s left something" % letter
        for key in (alt("h") + "k", ctrl("o"), ctrl("f"), ctrl("g")):
            press(q, key, has(q, "╔═", "═╝"), ESC)
            press(q, UP, DOWN)  # the message of the dialog goes
            press(q, END)
            assert picture(q) == before, "a dialog left something"

    # ---- The window ----
    write("long.py", "".join("line %d\n" % i for i in range(1, 101)))
    q = start("long.py", 60, 24)
    press(q, PGDN, PGDN)
    assert (q.y, q.x) == (32, 0) and "line 33" in screen(q)[17], screen(q)
    assert "".join(r[59] for r in screen(q)[2:18]) == "▲░░██░░░░░░░░░░▼", [r[59:] for r in screen(q)]
    sent = []
    send = q.screen.write
    q.screen.write = lambda s: (sent.append(s), send(s))
    was = picture(q)
    press(q, *[DOWN] * 5)  # the cursor was on the last row: the terminal scrolls
    assert screen(q)[17].startswith("│line 38") and "line 30" not in "".join(sent) and "S" in "".join(sent), screen(q)
    drawn = picture(q)
    q.screen.invalidate()
    q.refresh()
    assert picture(q) == drawn, "scrolled is not the same as drawn"
    press(q, *[UP] * 20 + [DOWN] * 15)
    assert picture(q) == was and (q.y, q.top) == (32, 17), (q.y, q.top)  # up and down again
    q.screen.write = send
    press(q, alt("v"), "l")  # line numbers
    assert screen(q)[17].startswith("│   33 line 33"), screen(q)[17]
    press(q, alt("v"), "h")  # the Immediate window goes, its rows to the text
    assert q.height == 20 and not any("Immediate" in r for r in screen(q)), screen(q)
    press(q, alt("v"), "h", ctrl("l"))
    assert q.height == 16 and "Immediate" in screen(q)[18] and "33 line" not in screen(q)[17]
    press(q, HOME, *typing("x" * 80))
    assert q.left > 0 and all(r[0] == "│" and r[59] in "▲█░▼" for r in screen(q)[2:18]), screen(q)
    assert "long.py *" in screen(q)[1]

    # ---- Typing ----
    q = start()
    press(q, *typing("def f(x):\nif x:\nreturn 1\n"))
    assert q.lines == ["def f(x):", "    if x:", "        return 1", "        "], q.lines
    q = start()
    press(q, *typing("# note:\nx"))
    assert q.lines == ["# note:", "x"], q.lines
    q = start()
    press(q, "if x:\r    y = 1\r")  # a paste brings its own
    assert q.lines[:2] == ["if x:", "    y = 1"], q.lines

    # ---- Edit and Search, from the menus ----
    q = start()
    press(q, "one\rtwo\rthree")
    press(q, alt("e"), "u")
    assert q.lines != ["one", "two", "three"]
    press(q, alt("e"), "r")
    assert q.lines == ["one", "two", "three"], q.lines
    press(q, alt("s"), "g", "1", ENTER)
    press(q, alt("e"), "t", alt("e"), "t")  # two lines in one block, as with the key
    assert q.lines == ["three"] and q.clip == ["one", "two"], (q.lines, q.clip)
    press(q, alt("e"), "p", alt("s"), "g", "1", ENTER, alt("e"), "c")
    assert q.lines == ["one", "two", "three"] and q.clip == ["one"], (q.lines, q.clip)
    press(q, alt("s"), "f", has(q, "═ Find ═"), *typing("THREE"), ENTER)
    assert (q.y, q.x) == (2, 0)
    press(q, ctrl("g"), "1", ENTER, alt("s"), "n")
    assert (q.y, q.x) == (2, 0)
    press(q, ctrl("g"), "1", ENTER, alt("s"), "r", BS, BS, BS, BS, BS, *typing("o"), ENTER,
          has(q, "═ With ═"), "0", ENTER, has(q, "Replace this?"), "y", "a")
    assert q.lines == ["0ne", "tw0", "three"] and q.message == "2 replaced", (q.lines, q.message)
    press(q, ctrl("g"), "x", ENTER)
    assert q.message == "Error: Not a line number: x"

    # ---- Run > Check syntax ----
    q = start()
    press(q, "a = 1\rb = 2\r", alt("r"), "c")
    assert q.message == "No syntax errors", q.message
    press(q, "c = = 3\rd = 4", alt("r"), "c", has(q, "Error in line 3"), ENTER)
    assert (q.y, q.x) == (2, 0) and q.message.startswith("SyntaxError"), (q.y, q.message)

    # ---- Run ----
    def to_terminal(*args, sep=" ", end="\n", **kw):  # the unix port has no dupterm
        h.ansiterm.term.text((sep.join(str(a) for a in args) + end).replace("\n", "\r\n"))

    shell.print = quick.print = to_terminal
    print_exception = sys.print_exception

    class Sys:  # tracebacks to the terminal too
        def __getattr__(self, name):
            return getattr(sys, name)

        def print_exception(self, e, file=None):
            if file is not None:
                return print_exception(e, file)
            t = io.StringIO()
            print_exception(e, t)
            to_terminal(t.getvalue(), end="")

    quick.sys = Sys()
    F4, F5 = "\x1bOS", "\x1b[15~"

    def program(text, path="prog.py", **kw):
        write(path, text)
        if path + ".~r" in os.listdir(tmp):
            os.remove(path + ".~r")  # of a run before, changed and not saved
        q = start(path, **kw)
        h.ansiterm.term = q.term
        q.term.text("shell$ quick prog.py\r\n")
        q.output_screen(False)
        return q

    q = program("x = 6 * 7\nprint('the answer', x)\n")
    press(q, UP)
    windows = picture(q)
    press(q, F5, has(q, "shell$ quick prog.py", "the answer 42", "[prog.py has ended: press a key]"), " ")
    assert picture(q) == windows and q.names["x"] == 42 and not q.dirty
    press(q, F4, has(q, "the answer 42"), " ")
    assert picture(q) == windows
    press(q, alt("v"), "o", has(q, "the answer 42"), " ", "#", F5, ENTER)  # changed, not saved; an error is in a window
    assert read("prog.py").startswith(b"x = 6") and q.lines[0] == "#x = 6 * 7"
    assert q.names.get("x") is None and q.message.startswith("NameError") and q.y == 1, (q.message, q.y)
    q = start()
    press(q, F4)
    assert q.message == "No program has run yet: F5"
    h.ansiterm.term = q.term
    press(q, "a = 1", F5, has(q, "[untitled.py has ended"), " ")
    assert q.names["a"] == 1 and "untitled.py.~r" in os.listdir(tmp)
    q.drop_recovery()

    # Ctrl-C is a key in the windows and stops a program: also one that never ends by itself
    interrupt = [-1]

    class FakeMicropython:
        def kbd_intr(self, c):
            interrupt[0] = c

    real, shell_real = quick.micropython, shell.micropython
    quick.micropython = shell.micropython = FakeMicropython()
    for text in ("seen.append(interrupt[0])\n", "seen.append(interrupt[0])\n1 / 0\n"):
        seen = []
        builtins.seen, builtins.interrupt = seen, interrupt
        q = program(text)
        press(q, F5, see(lambda: interrupt[0] == -1), " " if "/" not in text else ENTER)
        assert seen == [3] and interrupt == [-1], (seen, interrupt)
    del builtins.seen, builtins.interrupt
    quick.micropython, shell.micropython = real, shell_real

    # an error: the line, the message, the traceback on the output screen
    for text, line, message in (
        ("a = 1\nb = = 2\n", 2, "SyntaxError: invalid syntax"),
        ("a = 1\n\nprint(c)\n", 3, "NameError: name 'c' isn't defined"),
        ("def f():\n    return 1 / 0\n\nf()\n", 2, "ZeroDivisionError: divide by zero"),
        ("import helper\n\nhelper.f()\n", 3, "ValueError: inside (./helper.py, line 2)"),
        ("import nothing_here\n", 1, "ImportError: no module named 'nothing_here'"),
        ("x = 1\nraise KeyboardInterrupt\n", 2, "Stopped here"),
        ("a = []\nwhile True:\n    a.append(bytearray(1000000))\n", 3, "MemoryError: memory allocation failed, allocating 1000000 bytes"),
    ):
        write("helper.py", "def f():\n    raise ValueError('inside')\n")
        q = program(text)
        title = "Error in line %d" % line
        if "Stopped" in message:  # Ctrl-C: no window
            press(q, F5, see(lambda: not has_text(q, "Error in line")))
        else:
            press(q, F5, has(q, title, message[: message.find(":")], "< OK >", "< F4 Output >"), ENTER)
        assert not has_text(q, title)
        assert q.y == line - 1 and q.x == 0, (text, q.y, q.message)
        assert q.message == message or (q.message.replace("(helper.py", "(./helper.py") == message), q.message
        q.names.clear()
        press(q, F4, has(q, "^C" if "Stopped" in message else message[: message.find(":")]), " ")
        q.clear_run()  # as when Quick ends

    # the window of an error: keys that do not close it, F4 in it, its place, long messages, 3 sizes
    for cols, rows in ((60, 30), (80, 24), (128, 37)):
        for line in (1, rows // 2 - 2, rows - 8, 200):
            text = "#\n" * (line - 1) + "print(`ciao`)\n" + "#\n" * 20
            q = program(text, cols=cols, rows=rows)

            def in_sight():  # the line with the error, under or over the window
                s = screen(q)
                return "print(`ciao`)" in s[q.cursor_place()[0] - 1] and any("Error in line %d " % line in r for r in s)

            press(q, F5, see(in_sight), "x", F5, " ", see(in_sight), F4, has(q, "Traceback", "SyntaxError"), " ")
            assert q.lines == text.split("\n")[:-1] and q.y == line - 1 and q.message == "SyntaxError: invalid syntax"
            windows = picture(q)
            press(q, F5, see(in_sight), ESC)
            assert picture(q) == windows
            press(q, F5, see(in_sight), RIGHT, ENTER, has(q, "Traceback", "SyntaxError"), " ")
            assert picture(q) == windows
    q = program("raise ValueError('one two three four five six seven ' * 9)\n")
    press(q, F5, has(q, "ValueError: one two", "Error in line 1"), ENTER)
    assert not has_text(q, "Error in line")
    q = program("a = 1\nprint(a\n")  # the line said is one of the text
    press(q, F5, has(q, "Error in line 2", "SyntaxError"), ENTER)
    assert q.y == 1, q.y
    q = program("b = = 2\n")
    press(q, alt("r"), "c", has(q, "Error in line 1", "SyntaxError: invalid syntax", "< OK >"),
          see(lambda: not has_text(q, "F4 Output")), ENTER)
    assert quick.fold("one two three", 7) == ["one two", "three"] and quick.fold("onetwothree", 4) == ["onet", "woth", "ree"]
    assert quick.fold("", 4) == [""] and quick.fold("abcd", 4) == ["abcd"]

    # sys.exit() is no error; a module beside the program is read again at each run
    q = program("import helper, sys\nprint(helper.v)\nsys.exit()\n")
    write("helper.py", "v = 'first'\n")
    press(q, F5, has(q, "first", "has ended"), " ")
    write("helper.py", "v = 'second'\n")
    path = sys.path[:]
    press(q, F5, has(q, "second"), " ")
    assert sys.path == path and "helper" in sys.modules
    q.clear_run()
    assert "helper" not in sys.modules and len(sys.path) == len(path) - 1

    # LVGL: what a program leaves is hidden on return, shown by F4, removed by the next run
    lvgl = """import lvgl as lv
ticks = [0]
def tick(t):
    ticks[0] += 1
b = lv.button(lv.screen_active())
lv.label(b).set_text("Hello")
b.set_width(78)
top = lv.label(lv.layer_top())
timer = lv.timer_create(tick, 1, None)
"""
    q = program(lvgl)
    stage, hidden = q.stage, lv.obj.FLAG.HIDDEN
    timers, screens, children = len(stage.timers()), len(stage.screens()), [len(stage.children(o)) for o in stage.layers()]

    def serve(n=3):
        for _ in range(n):
            lv.tick_inc(5)  # the unix port has no tick source
            lv.timer_handler()

    count = lambda: (len(stage.timers()), len(stage.screens()), [len(stage.children(o)) for o in stage.layers()])
    free = []
    for run in range(5):
        press(q, F5, see(lambda: not q.names["b"].has_flag(hidden) and not q.names["timer"].get_paused()), serve,
              see(lambda: q.names["ticks"][0] > 0), " ")
        n = q.names
        assert n["b"].has_flag(hidden) and n["top"].has_flag(hidden) and n["timer"].get_paused()
        assert count() == (timers + 1, screens, [children[0] + 1, children[1] + 1] + children[2:]), count()
        n["b"].update_layout()
        assert n["b"].get_width() == 78  # the object is still there to ask
        was = n["ticks"][0]
        serve()
        assert n["ticks"][0] == was, "a timer runs behind the windows"
        press(q, F4, see(lambda: not n["b"].has_flag(hidden)), serve, " ")
        assert n["ticks"][0] > was and n["b"].has_flag(hidden) and n["timer"].get_paused()
        n = None
        gc.collect()
        free.append(gc.mem_free())
    q.clear_run()
    assert count() == (timers, screens, children), count()
    assert abs(free[4] - free[1]) < 3000, free
    # a program with a screen of its own, which deletes a timer by itself
    q = program("import lvgl as lv\ns = lv.obj()\nlv.screen_load(s)\nt = lv.timer_create(lambda t: None, 1, None)\n"
                "t.set_repeat_count(1)\n")
    stage = q.stage
    waits = lambda: lv.screen_active() == q.names["s"] and q.term.wants_keys  # for the home's keyboard
    press(q, F5, see(waits), serve, " ")
    assert lv.screen_active() == q.term.screen and not q.term.wants_keys
    press(q, F4, see(waits), " ")
    assert lv.screen_active() == q.term.screen and not q.term.wants_keys
    press(q, F5, " ", ctrl("q"))
    q.clear_run()
    assert count() == (timers, screens, children), (count(), timers, screens, children)
    # a program that deletes the terminal's own screen: it is built again
    q = program("import lvgl as lv\nold = lv.screen_active()\ns = lv.obj()\nlv.label(s)\nlv.screen_load(s)\nold.delete()\n")
    press(q, F5, " ")
    assert lv.screen_active() == q.term.screen and "prog.py" in screen(q)[1]
    lv.refr_now(None)
    press(q, F4, see(lambda: lv.screen_active() == q.names["s"]), " ")
    q.clear_run()
    assert lv.screen_active() == q.term.screen and count() == (timers, screens, children), count()

    # ---- The Immediate window ----
    F6 = "\x1b[17~"
    pane = lambda: [r[1:-1].rstrip() for r in screen(q)[25:28]]
    q = program(lvgl, cols=60, rows=30)
    press(q, F5, " ", F6)
    assert pane() == [">>>", "", ""] and cursor(q) == (26, 6), (pane(), cursor(q))
    assert [r[59] for r in screen(q)[2:24]] == ["▲"] + ["░"] * 20 + ["▼"], "the scroll bar went away"
    assert q.screen.style_at(25, 30) == quick.tui.BAR_ON and q.lines[0] == "import lvgl as lv"
    q.names["b"].update_layout()
    press(q, *(typing("b.get_width()") + [ENTER]))
    assert pane() == [">>> b.get_width()", "78", ">>>"], pane()  # the demonstration of the plan
    assert q.names["_"] == 78 and not q.dirty
    press(q, *(typing("w = _ + 2") + [ENTER] + typing("print(w, 'px'); w") + [ENTER]))
    assert pane() == ["80 px", "80", ">>>"], pane()
    press(q, *(typing("None") + [ENTER] + typing("w") + [ENTER]))
    assert pane() == [">>> w", "80", ">>>"], pane()
    press(q, *(typing("nope") + [ENTER]))
    assert pane()[1] == "NameError: name 'nope' isn't defined", pane()
    press(q, *(typing("1 +") + [ENTER]))
    assert pane()[1] == "SyntaxError: invalid syntax", pane()
    press(q, *(typing("raise KeyboardInterrupt") + [ENTER]))
    assert pane()[1] == "^C", pane()
    press(q, *(typing("for i in range(3): print('row', i)") + [ENTER]))
    assert pane() == ["row 1", "row 2", ">>>"], pane()
    press(q, "\x1b[5~")
    assert pane()[1:] == [">>> for i in range(3): print('row', i)", "row 0"] and cursor(q) is not None, pane()
    press(q, "\x1b[6~", "\x1b[6~", UP, UP)
    assert pane()[2] == ">>> raise KeyboardInterrupt", pane()
    press(q, DOWN, DOWN, *(typing("'x' * 100") + [ENTER]))
    assert pane() == ["'" + "x" * 57, "x" * 43 + "'", ">>>"], pane()
    press(q, *typing("ab"), HOME, "c", h.LEFT, h.DEL, END, BS)
    assert pane()[2] == ">>> a" and q.lines[0] == "import lvgl as lv", pane()
    press(q, ctrl("c"), *typing("y" * 70))  # longer than the window
    assert pane()[2] == ">>> " + "y" * 53 and cursor(q) == (28, 59), (pane(), cursor(q))
    press(q, ctrl("c"))
    # what a line makes in LVGL does not cover the windows; F4 shows it
    press(q, *(typing("m = lv.label(lv.screen_active()); m.set_text('late')") + [ENTER]))
    assert q.names["m"].has_flag(hidden) and lv.screen_active() == q.term.screen
    press(q, F4, see(lambda: not q.names["m"].has_flag(hidden) and not q.names["b"].has_flag(hidden)), " ")
    assert q.names["m"].has_flag(hidden) and q.names["b"].has_flag(hidden) and q.names["timer"].get_paused()
    assert q.names["print"] is not None and "print" in q.names
    press(q, F6, "#", F6, F5, ENTER)  # F6 back to the text; F5 from the Immediate window too
    assert q.lines[0][0] == "#" and q.message.startswith("NameError") and not q.in_immediate
    press(q, F6, *(typing("lv") + [ENTER]))
    assert "NameError" in pane()[1], pane()  # the names are those of the last run
    q.clear_run()
    assert count() == (timers, screens, children), count()
    q = start()
    h.ansiterm.term = q.term
    press(q, F6, *(typing("k = 5") + [ENTER] + typing("k * 2") + [ENTER]))  # with no program run
    assert pane() == [">>> k * 2", "10", ">>>"], pane()
    press(q, F4)
    assert q.message == "No program has run yet: F5"
    press(q, alt("v"), "h", "z")
    assert q.lines == ["z"] and not any("Immediate" in r for r in screen(q))
    press(q, F6, "k", ENTER)
    assert pane() == [">>> k", "5", ">>>"], pane()
    q.clear_run()

    # ---- F1 on a name ----
    word = quick.word_at
    assert [word("x = b.get_width() + 1", i) for i in (0, 1, 4, 5, 6, 15, 16, 20)] == [
        "x", "x", "b", "b", "b.get_width", "b.get_width", "", ""], [word("x = b.get_width() + 1", i) for i in range(21)]
    q = program(lvgl)
    press(q, *[RIGHT] * 7, F1, has(q, "═ Help ═", "lvgl: module", "ANIM"), ESC)  # no run needed: an import
    press(q, DOWN, HOME, F1)
    assert q.message == "ticks is not known yet: F5 runs the program", q.message
    press(q, F5, " ", HOME, F1, has(q, "ticks: list", "= [0]", "append"), ESC)
    press(q, *[DOWN] * 5, HOME, *[RIGHT] * 9, F1, has(q, "b.set_width: "), ESC)
    press(q, HOME, F1, has(q, "b: button"), "g", has(q, " get_"), *([DOWN] * 1), ENTER, has(q, "b.get_"), ESC, ESC)
    press(q, F6, *typing("timer"), F1, has(q, "timer: ", "pause"), ESC)
    assert q.typed.value == "timer"
    q.clear_run()
    write("helper.py", "print('imported!')\n")
    q = program("import helper\nlen(helper)\n")
    press(q, *[RIGHT] * 8, F1)
    assert "helper is not known yet" in q.message and "helper" not in sys.modules
    press(q, DOWN, HOME, F1, has(q, "len: "), ESC, END, F1, has(q, "═ Keys ═"), ESC)

    quick.sys, h.ansiterm.term = sys, None
    os.remove("prog.py")

    # ---- Help ----
    q = start("hello.py")
    press(q, alt("h"), "k", has(q, "═ Keys ═", "^S  Save", "F5  Run", "F6  Immediate", "Alt+letter"), ENTER)
    press(q, alt("h"), "a", has(q, "Copper and Code Quick", "MIT License"), ENTER)

    # ---- Files ----
    q = start("hello.py")
    press(q, "#", ctrl("s"))
    assert read("hello.py") == ("#" + code).encode() and q.message == "Saved 5 lines"
    assert " *" not in screen(q)[1]
    press(q, alt("f"), "a", has(q, "═ Save as ═", "[hello.py"), HOME, "x", ENTER)
    assert read("xhello.py") == read("hello.py") and q.path == tmp + "/xhello.py", q.path
    press(q, alt("f"), "a", *([BS] * 9 + typing("hello.py") + [ENTER, has(q, "exists.", "Replace it?"), TAB, ENTER]))
    assert q.path == tmp + "/xhello.py", q.path
    press(q, "2", alt("f"), "a", *([BS] * 9 + typing("hello.py") + [ENTER, ENTER]))
    assert q.path == tmp + "/hello.py" and read("hello.py") == ("#2" + code).encode()
    press(q, "3", alt("f"), "n", has(q, "Save the changes to", "< Yes >    < No >    < Cancel >"), ESC)
    assert q.dirty and q.lines[0].startswith("#23"), q.lines[0]
    press(q, alt("f"), "n", TAB, ENTER)  # No
    assert q.path is None and q.lines == [""] and not q.dirty and "untitled.py" in screen(q)[1]
    assert read("hello.py") == ("#2" + code).encode()
    press(q, "z", ctrl("o"), ENTER, has(q, "═ Save as ═"), *([BS] * 11 + typing("z.py") + [ENTER]),
          has(q, "═ Open ═", " long.py"), *(typing("long.py") + [ENTER]))
    assert read("z.py") == b"z\n" and q.path == tmp + "/long.py" and len(q.lines) == 100, q.path
    write("bin.dat", b"\xff\xfe")
    press(q, ctrl("o"), *(typing("bin.dat") + [ENTER]))
    assert "not a text file" in q.message and q.path == tmp + "/long.py" and len(q.lines) == 100, q.message
    press(q, ctrl("o"), *(typing("fresh.py") + [ENTER]))
    assert q.message == "New file" and q.lines == [""] and q.path == tmp + "/fresh.py"
    press(q, "q", ctrl("q"), has(q, "═ Changes ═"), ESC)
    assert not q.done
    press(q, alt("f"), "x", ENTER)  # Exit, Yes
    assert q.done and read("fresh.py") == b"q\n"
    write("dos.py", b"a\r\nb\r\n")
    q = start("dos.py")
    press(q, "x", ctrl("s"))
    assert read("dos.py") == b"xa\r\nb\r\n"

    # ---- The recovery copy (R6) ----
    q = start("hello.py")
    original = read("hello.py")
    press(q, *typing("new "))  # the keyboard is silent: a pause
    assert read("hello.py.~r") == b"new " + original and read("hello.py") == original
    q = start()  # the board was reset
    h.keyboard.keys = [has(q, "═ Recovery ═", "not saved"), ENTER]
    q.open_file("hello.py")
    assert q.lines[0].startswith("new ") and q.dirty and q.message.startswith("Recovered"), q.message
    press(q, ctrl("z"))
    assert q.lines[0] == original.decode().split("\n")[0]
    press(q, ctrl("y"), ctrl("s"))
    assert read("hello.py") == b"new " + original and "hello.py.~r" not in os.listdir(tmp)
    press(q, "x", ctrl("q"), TAB, ENTER)  # changes not wanted: no copy stays
    assert q.done and "hello.py.~r" not in os.listdir(tmp)
    write("hello.py.~r", "junk\n")
    q = start()
    h.keyboard.keys = [TAB, ENTER]
    q.open_file("hello.py")
    assert "junk" not in q.lines and "hello.py.~r" not in os.listdir(tmp)

    # ---- A terminal without the frame characters ----
    q = start("hello.py", 80, 24, ascii=True)
    press(q, alt("f"), has(q, "+--------------+", "| Exit      ^Q |"), ESC, ctrl("f"), has(q, "+=", "= Find ="), ESC)
    assert screen(q)[1].startswith("+---") and all(b < 128 for b in q.term.chars), screen(q)[:3]

    # ---- quick.main() ----
    term = h.terminal(60, 30)
    h.ansiterm.term = term
    term.text("mpy@host:/$ quick hello.py\r\n")
    h.keyboard.keys, h.keyboard.now = [see(lambda: " hello.py " in screen(term)[1]), F10, "right", ESC, ctrl("q")], ""
    h.keyboard.keys[2] = RIGHT
    quick.cli(["hello.py"])
    assert screen(term)[0] == "mpy@host:/$ quick hello.py" and term.alt is None and term.cursor_on
    h.ansiterm.term = h.terminal(30, 15)
    h.keyboard.keys = []
    quick.cli([])  # too small: a message, and it ends
finally:
    os.chdir("/")
    h.remove_tree(tmp)

print("test_quick: OK")
