# SPDX-License-Identifier: MIT
# Host test of examples/shell/tui.py, the text windows, on a real ansiterm.Terminal: what the
# terminal shows is compared with the cells the program asked for. Runs on the unix port with
# LVGL:
#   cd tests/host && micropython-lvgl -X heapsize=16M test_tui.py
from editor_harness import screen as term_rows, terminal

import tui


def pad(s, n):
    return s + " " * (n - len(s))


def make(cols=60, rows=16, ascii=False):
    """A Screen drawing on a terminal, and the text it sends, in a list."""
    t = terminal(cols, rows)
    sent = []

    def write(s):
        sent.append(s)
        t.text(s)

    return tui.Screen(cols, rows, write, ascii=ascii), t, sent


def same(s, t):
    """The terminal shows every cell of the Screen: its character and its colours."""
    for r in range(1, s.rows + 1):
        for c in range(1, s.cols + 1):
            i = (r - 1) * s.cols + c - 1
            assert t.chars[i] == s.chars[i], "cell %d,%d: terminal %r, screen %r" % (r, c, t.chars[i], s.chars[i])
            fg, bg = tui_colours(s.style_at(r, c))
            assert (t.fgs[i], t.bgs[i]) == (fg, bg), (r, c, t.fgs[i], t.bgs[i], fg, bg)


def tui_colours(sgr):
    parts = sgr[2:-1].split(";")
    return int(parts[parts.index("38") + 2]), int(parts[parts.index("48") + 2])


# ---- Drawing and what is sent ----
s, t, sent = make()
s.flush()  # the first flush sends every cell
same(s, t)
s.text(2, 3, "hello")
s.frame(4, 2, 6, 20, title="hello.py")
s.flush()
same(s, t)
rows = term_rows(t)
assert rows[1] == "  hello", rows[1]
assert rows[3] == " ┌──── hello.py ────┐" and rows[8] == " └──────────────────┘", rows[3:9]
assert rows[4] == " │                  │", rows[4]

del sent[:]
s.flush()
assert len("".join(sent)) < 20, sent  # nothing changed: only the cursor
s.text(2, 3, "jello")
del sent[:]
s.flush()
out = "".join(sent)
assert "j" in out and "ello" not in out, out  # one cell sent
same(s, t)
s.text(1, 58, "wide text")  # cut at the edge, nothing wraps
s.text(16, 60, "X")  # the last cell of the screen
s.flush()
same(s, t)
s.text(0, 1, "no")
s.text(17, 1, "no")
s.text(1, 1, "a", width=3)
s.text(1, 10, "é€")  # characters the terminal does not have
s.flush()
same(s, t)
assert s.row_text(1)[0:3] == "a  " and s.row_text(1)[9:11] == "??", s.row_text(1)

# ---- Frames ----
s, t, _ = make(cols=30, rows=8)
s.frame(1, 1, 5, 20, double=True, title="Save as")
s.divider(3, 1, 20, double_sides=True)
s.frame(1, 22, 8, 8, title="abcdefgh")  # cut to fit
s.flush()
same(s, t)
rows = term_rows(t)
assert rows[0] == "╔════ Save as ═════╗ ┌─ ab ─┐", rows[0]
assert rows[2] == "╟──────────────────╢ │      │", rows[2]
assert rows[7] == " " * 21 + "└──────┘", rows[7]

# ---- A window over text gives the cells back ----
s, t, sent = make()
for r in range(1, 17):
    s.text(r, 1, pad("line %d of the text under the window" % r, 60))
s.frame(1, 1, 16, 60, title="under")
s.flush()
before_chars, before_styles = bytes(s.chars), bytes(s.styles)
saved = s.save(3, 5, 8, 24)
s.fill(3, 5, 6, 22, " ", tui.MENU)
s.frame(3, 5, 6, 22, tui.MENU, title="menu")
s.shadow(3, 5, 6, 22)
s.flush()
same(s, t)
assert s.style_at(9, 8) == tui.SHADOW and s.char_at(9, 8) == "o", (s.style_at(9, 8), s.char_at(9, 8))
assert term_rows(t)[8].startswith("│ine 9 of the text under the window"), term_rows(t)[8]  # the text kept
s.restore(saved)
del sent[:]
s.flush()
assert bytes(s.chars) == before_chars and bytes(s.styles) == before_styles, "not given back"
same(s, t)
assert len("".join(sent)) < 24 * 8 * 30, len("".join(sent))  # only the window's cells

# ---- Rows scrolled by the terminal ----
s, t, sent = make(cols=40, rows=12)
for r in range(1, 13):
    s.text(r, 1, "row %d" % r, tui.MENU if r % 2 else tui.TEXT, 40)
s.flush()
for n in (1, -1, 3, -2):
    want = [s.row_text(r) for r in range(1, 13)]
    del sent[:]
    s.scroll(3, 10, n)
    for r in range(11 - n, 11) if n > 0 else range(3, 3 - n):
        s.text(r, 1, "new %d" % r, tui.FRAME, 40)
    s.flush()
    same(s, t)
    kept = want[2 + n : 10] if n > 0 else want[2 : 10 + n]
    now = [s.row_text(r) for r in range(1, 13)]
    assert now[:2] == want[:2] and now[10:] == want[10:]
    assert (now[2 : 10 - n] if n > 0 else now[2 - n : 10]) == kept, now
    assert "row 6" not in "".join(sent), "the rows were drawn again"

# ---- The scroll bar ----
s, t, _ = make(cols=20, rows=12)
s.scroll_bar(1, 1, 12, 0, 10, 100)
s.scroll_bar(1, 3, 12, 90, 10, 100)
s.scroll_bar(1, 5, 12, 45, 10, 100)
s.scroll_bar(1, 7, 12, 0, 10, 5)
s.flush()
same(s, t)
col = lambda c: "".join(s.char_at(r, c) for r in range(1, 13))
assert col(1) == "▲█░░░░░░░░░▼" and col(3) == "▲░░░░░░░░░█▼", (col(1), col(3))
assert col(5) == "▲░░░░█░░░░░▼" and col(7) == "▲░░░░░░░░░░▼", (col(5), col(7))

# ---- A terminal without the frame characters ----
s, t, _ = make(cols=20, rows=6, ascii=True)
s.frame(1, 1, 4, 12, title="abc")
s.frame(1, 14, 4, 6, double=True)
s.scroll_bar(1, 20, 4, 0, 1, 3)
s.flush()
same(s, t)
rows = term_rows(t)
assert rows[0] == "+-- abc ---+ +====+^" and rows[3] == "+----------+ +====+v", rows[:4]
assert all(c < 128 for c in bytes(s.chars)), "a frame character in ascii mode"

# ---- After someone else drew on the terminal ----
s, t, sent = make(cols=20, rows=4)
s.text(1, 1, "mine")
s.flush()
t.text("\x1b[2J\x1b[Hsomething else")
s.flush()
assert term_rows(t)[0] == "something else"  # the program does not know: nothing sent
s.invalidate()
s.flush()
same(s, t)
s.cursor = (2, 5)
s.flush()
assert (t.y, t.x) == (1, 4) and t.cursor_on
s.cursor = None
s.flush()
assert not t.cursor_on

# ---- Menus and dialogs, with keys from a queue ----
def ui_with(cols=60, rows=16):
    """A UI over a screen full of text; play(f, keys) calls f with those keys. A function
    among the keys is a check, called when the program waits for the next key."""
    s, t, _ = make(cols, rows)
    for r in range(1, rows + 1):
        s.text(r, 1, ("text %d " % r) * 12)
    queue = []

    def get_key():
        while callable(queue[0]):
            same(s, t)
            queue.pop(0)()
        return queue.pop(0)

    ui = tui.UI(s, get_key)

    def play(f, *keys):
        queue[:] = keys
        s.cursor = (5, 5)
        s.flush()
        before = bytes(s.chars), bytes(s.styles)
        answer = f()
        assert not queue, "keys left: %r" % queue
        s.flush()
        same(s, t)
        assert (bytes(s.chars), bytes(s.styles)) == before, "the screen was not given back"
        assert s.cursor == (5, 5), s.cursor
        return answer

    return ui, t, play


def shows(t, *texts):
    """A check: these texts are on the terminal."""
    def check():
        rows = term_rows(t)
        for x in texts:
            assert any(x in r for r in rows), "%r not in\n%s" % (x, "\n".join(rows))
    return check


ui, t, play = ui_with()
saved_ok = [False]
menus = [
    ("&File", [("&New", "", "new"), ("&Open...", "^O", "open"),
               ("&Save", "^S", "save", lambda: saved_ok[0]), None, ("E&xit", "^Q", "exit")]),
    ("&Edit", [("&Undo", "^Z", "undo")]),
    ("&Run", [("&Run", "F5", "run"), ("&Check", "", "check")]),
]
bar = tui.MenuBar(ui, menus)
bar.draw()
UP, DOWN, ENTER, ESC, TAB = "up", "down", "\r", "\x1b", "\t"
assert play(bar.run, shows(t, " File  Edit  Run"), ESC) is None


def file_open():
    rows = term_rows(t)
    assert [r[0:16] for r in rows[1:8]] == [
        "┌──────────────┐", "│ New          │", "│ Open...   ^O │", "│ Save      ^S │",
        "├──────────────┤", "│ Exit      ^Q │", "└──────────────┘"], rows[1:8]
    assert ui.screen.style_at(3, 4) == tui.MENU_ON and ui.screen.style_at(5, 4) == tui.MENU_OFF
    assert not t.cursor_on


assert play(bar.run, DOWN, file_open, ENTER) == "new"
assert play(bar.run, ENTER, DOWN, ENTER) == "open"
assert play(bar.run, ENTER, DOWN, DOWN, ENTER) == "exit"  # Save is off, the line is skipped
assert play(bar.run, ENTER, UP, ENTER) == "exit"  # around the top
assert play(bar.run, ENTER, "s", "x") == "exit"  # the letter of an item that is off does nothing
saved_ok[0] = True
assert play(bar.run, ENTER, "s") == "save"
assert play(bar.run, "right", DOWN, shows(t, "Undo"), "right", shows(t, "Check"), DOWN, ENTER) == "check"
assert play(bar.run, "left", ENTER, ENTER) == "run"
assert play(bar.run, "e", ENTER) == "undo"  # the letter of a menu, from the bar
assert play(lambda: bar.run(bar.find("alt-r")), "c") == "check"
assert play(lambda: bar.run(bar.find("alt-R")), "alt-f", "n") == "new"
assert play(bar.run, ENTER, "pgup", "f10") is None
assert bar.find("alt-q") is None and bar.find("f10") is None

# a message
assert play(lambda: ui.message("Quit", "Save the changes?", ("Yes", "No", "Cancel")),
            shows(t, "═ Quit ═", "Save the changes?", "< Yes >    < No >    < Cancel >"), ENTER) == 0
ask3 = lambda: ui.message("Quit", "Save?", ("Yes", "No", "Cancel"))
assert play(ask3, TAB, ENTER) == 1
assert play(ask3, "shift-tab", ENTER) == 2
assert play(ask3, "right", "right", "right", "left", ENTER) == 2
assert play(ask3, "x", ESC) is None

# a line of text
name = lambda: ui.ask("Save as", "File name:", "hello.py")
assert play(name, shows(t, "═ Save as ═", "File name:", "[hello.py", "< OK >    < Cancel >"), ENTER) == "hello.py"
assert play(name, "\x7f", "\x7f", "t", "x", "t", ENTER) == "hello.txt"
assert play(name, "home", "del", "J", "right", "left", "end", "!", ENTER) == "Jello.py!"
assert play(name, TAB, ENTER) == "hello.py"
assert play(name, TAB, TAB, ENTER) is None
assert play(name, ESC) is None
long = "a" * 30 + "b" * 30
assert play(lambda: ui.ask("T", "Q", long), shows(t, "[" + "a" * 11 + "b" * 30 + " ]"), "home", shows(t, "[" + "a" * 30), ENTER) == long


# the file picker, on folders that exist only here
class FakeOs:
    tree = {"/": ["sd", "boot.py", ".hidden"], "/sd": ["b.py", "a.py", "apps"],
            "/sd/apps": ["f%02d.py" % i for i in range(20)]}

    def ilistdir(self, path):  # the kind as a board gives it; "apps": not said, as for a link
        for n in self.tree[path]:
            full = path.rstrip("/") + "/" + n
            yield n, 0 if n == "apps" else 0x4000 if full in self.tree else 0x8000, 0

    def stat(self, path):
        if path in self.tree:
            return (0x4000,)
        folder, name = path[: path.rfind("/")] or "/", path[path.rfind("/") + 1 :]
        if name in self.tree.get(folder, ()):
            return (0x8000,)
        raise OSError(2)


pick = lambda: ui.pick_file("Open", FakeOs(), "/sd")
assert play(pick, shows(t, "═ Open ═", "/sd", " ../", " apps/", " a.py", " b.py"), "c", ENTER) == "/sd/c"
assert play(pick, TAB, DOWN, DOWN, ENTER) == "/sd/a.py"
assert play(pick, TAB, DOWN, ENTER, shows(t, "/sd/apps", " f03.py"), "end", shows(t, " f19.py"), ENTER) == "/sd/apps/f19.py"
assert play(pick, TAB, ENTER, shows(t, " sd/", " boot.py"), DOWN, ENTER) == "/boot.py"
assert play(pick, *(list("../boot.py") + [ENTER])) == "/boot.py"
assert play(pick, *(list("/sd/apps") + [ENTER, shows(t, " f00.py"), ESC])) is None
assert tui.join_path("/a/b", "../../../c/./d") == "/c/d" and tui.join_path("/", "x") == "/x"

print("test_tui: OK")
