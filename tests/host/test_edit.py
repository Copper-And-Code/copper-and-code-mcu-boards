# SPDX-License-Identifier: MIT
# Host test of examples/shell/edit.py: every key of the editor, on the text and on the
# screen of a real ansiterm.Terminal (editor_harness.py). Runs on the unix port with LVGL:
#   cd tests/host && micropython-lvgl -X heapsize=16M test_edit.py
# TMPDIR, if set, is where the temporary directory goes (else /tmp).
from editor_harness import (
    BS, DEL, DOWN, END, END4, ENTER, ESC, HOME, HOME1, LEFT, PGDN, PGUP, RIGHT, TAB, UP,
    ctrl, cursor, editor, expect_screen, press, read, remove_tree, reverse_row, screen, see,
    text, tmpdir, typing, write,
)
import editor_harness as h

edit = h.edit
KEYS60 = [
    "^S Save     ^Q Quit     ^F Find     ^N Next     ^R Replace",
    "^X Cut      ^C Copy     ^V Paste    ^Z Undo     ^G Go to",
]
KEYS80 = [
    "^S Save         ^Q Quit         ^F Find         ^N Next         ^R Replace",
    "^X Cut          ^C Copy         ^V Paste        ^Z Undo         ^G Go to",
]


def at(ed, y, x):
    assert (ed.y, ed.x) == (y, x), "cursor at %r, expected %r" % ((ed.y, ed.x), (y, x))


KNOWN = []


def known_bug(name, fixed, detail):
    """A behaviour of edit.py today that is wrong: listed at the end, not a failure. Once
    fixed it fails here, to become a normal check."""
    if fixed:
        raise AssertionError("fixed: turn it into a normal check: " + name)
    KNOWN.append("%s (%r)" % (name, detail))


def lines_are(ed, expected):
    assert ed.lines == expected, "lines %r\n expected %r" % (ed.lines, expected)


tmp = tmpdir()
h.os.chdir(tmp)  # relative names: the bar shows them whole
try:
    # ---- The screen: 60x30 (480x480 panel) and 80x24 (serial terminal) ----
    ed = editor(cols=60, rows=30)
    press(ed)
    expect_screen(ed, [" New file" + " " * 35 + "Line 1/1  Col 1"] + [""] * 27 + KEYS60)
    assert reverse_row(ed, 1) and not reverse_row(ed, 2)
    assert cursor(ed) == (2, 1)

    ed = editor(cols=80, rows=24)
    press(ed, *typing("hello"))
    expect_screen(ed, [" New file (modified)" + " " * 44 + "Line 1/1  Col 6", "hello"]
                  + [""] * 20 + KEYS80)
    assert cursor(ed) == (2, 6)

    path = "three.txt"
    write(path, "one\ntwo\nthree\n")
    ed = editor(path, cols=60, rows=10)
    press(ed)
    expect_screen(ed, [
        " " + path + " " * (43 - len(path)) + "Line 1/3  Col 1",
        "one", "two", "three", "", "", "",
        "Opened 3 lines",
    ] + KEYS60)

    # narrow terminals: the keys that fit, the last column free, nothing wraps or scrolls
    ed = editor(cols=30, rows=15)  # the RP2350 without PSRAM
    press(ed, "hi")
    expect_screen(ed, ["le (modified) Line 1/1  Col 3", "hi"] + [""] * 11 + [
        "^S Save ^Q Quit ^F Find",
        "^X Cut ^C Copy ^V Paste",
    ])
    ed = editor(cols=50, rows=8)  # both rows packed, as soon as one name does not fit a column
    press(ed)
    expect_screen(ed, [" New file" + " " * 25 + "Line 1/1  Col 1"] + [""] * 5 + [
        "^S Save ^Q Quit ^F Find ^N Next ^R Replace",
        "^X Cut ^C Copy ^V Paste ^Z Undo ^G Go to",
    ])
    ed = editor(cols=30, rows=15)  # the end of the name, and a space before the line
    press(ed, *[ENTER] * 1200, *["x"] * 9)
    assert screen(ed)[0] == "ified) Line 1201/1201  Col 10", screen(ed)[0]
    ed = editor(cols=30, rows=15)
    ed.cols = 17  # no room at all for the name: none, and the bar keeps its width
    assert ed.bar_text() == " Line 1/1  Col 1 ", repr(ed.bar_text())
    ed = editor(cols=40, rows=8)
    press(ed)
    assert screen(ed)[6:] == ["^S Save ^Q Quit ^F Find ^N Next", "^X Cut ^C Copy ^V Paste ^Z Undo"]

    # ---- Typing ----
    ed = editor()
    press(ed, *typing("abc"))
    lines_are(ed, ["abc"])
    at(ed, 0, 3)
    assert ed.dirty
    press(ed, LEFT, LEFT, "X")
    lines_are(ed, ["aXbc"])
    press(ed, "\x01", "\x1c", "\x1f")  # control keys with no command type nothing
    lines_are(ed, ["aXbc"])

    # Enter splits the line and keeps the indentation
    ed = editor()
    press(ed, *typing("    if x:\nreturn"))
    lines_are(ed, ["    if x:", "    return"])
    press(ed, HOME, ENTER)
    lines_are(ed, ["    if x:", "", "    return"])  # Enter at column 0 takes no indentation
    ed = editor()
    press(ed, *typing("ab"), LEFT, ENTER)
    lines_are(ed, ["a", "b"])
    at(ed, 1, 0)
    ed = editor()
    press(ed, *typing("x"), "\n")  # a bare \n is Enter too
    lines_are(ed, ["x", ""])

    # a paste brings its own indentation: no more is added
    ed = editor()
    press(ed, "def f():\r    a = 1\r    return a\r")
    lines_are(ed, ["def f():", "    a = 1", "    return a", "    "])  # its last Enter indents

    # Tab is spaces up to the next multiple of 4; Backspace on spaces goes back by 4
    ed = editor()
    press(ed, TAB)
    lines_are(ed, ["    "])
    press(ed, "a", TAB)
    lines_are(ed, ["    a   "])
    ed = editor()
    press(ed, TAB, TAB, BS)
    lines_are(ed, ["    "])
    press(ed, "a", "b", BS)
    lines_are(ed, ["    a"])  # after text: one character
    press(ed, "\x08")  # Ctrl-H is Backspace too
    lines_are(ed, ["    "])
    press(ed, BS)
    lines_are(ed, [""])
    press(ed, " ", " ", " ", BS)
    lines_are(ed, ["  "])  # column 3 is not a multiple of 4: one space

    # Backspace at the start of a line joins it to the previous one; Del joins the next
    ed = editor()
    press(ed, *typing("ab\ncd"), HOME, BS)
    lines_are(ed, ["abcd"])
    at(ed, 0, 2)
    press(ed, HOME, BS)  # nothing before
    lines_are(ed, ["abcd"])
    press(ed, DEL)
    lines_are(ed, ["bcd"])
    press(ed, END, DEL)  # nothing after
    lines_are(ed, ["bcd"])
    press(ed, ENTER, "e", UP, END, DEL)
    lines_are(ed, ["bcde"])

    # ---- Moving ----
    path = "move.txt"
    write(path, "".join("line %d\n" % i for i in range(1, 41)) + "short\n" + "x" * 100 + "\n")
    ed = editor(path, cols=60, rows=10)  # 6 rows of text
    press(ed, DOWN, DOWN)
    at(ed, 2, 0)
    press(ed, END)
    at(ed, 2, 6)
    press(ed, HOME)
    at(ed, 2, 0)
    press(ed, END4)
    at(ed, 2, 6)
    press(ed, HOME1)
    at(ed, 2, 0)
    press(ed, LEFT)  # column 0: the end of the line before
    at(ed, 1, 6)
    press(ed, RIGHT)  # end of line: the start of the next
    at(ed, 2, 0)
    press(ed, UP, UP, UP)  # stops at the first line
    at(ed, 0, 0)
    press(ed, LEFT)
    at(ed, 0, 0)
    press(ed, PGDN)
    at(ed, 6, 0)
    expect_screen(ed, [
        " %s%sLine 7/42  Col 1" % (path, " " * (42 - len(path))),
        "line 2", "line 3", "line 4", "line 5", "line 6", "line 7",
        "",
    ] + KEYS60)
    assert cursor(ed) == (7, 1)
    press(ed, PGUP)
    at(ed, 0, 0)
    expect_screen(ed, [screen(ed)[0], "line 1", "line 2", "line 3", "line 4", "line 5", "line 6", ""]
                  + KEYS60)
    press(ed, PGDN, PGDN, PGDN, PGDN, PGDN, PGDN, PGDN, PGDN)  # stops at the last line
    at(ed, 41, 0)
    press(ed, RIGHT)
    at(ed, 41, 1)  # the last line: right goes no further than its end
    press(ed, END, RIGHT)
    at(ed, 41, 100)
    # the wanted column: up from column 100 lands at the end of "short", then on 100 again
    press(ed, UP)
    at(ed, 40, 5)
    press(ed, DOWN)
    at(ed, 41, 100)
    assert ed.left == 71 and cursor(ed) == (7, 30), (ed.left, cursor(ed))  # scrolled sideways
    rows = screen(ed)
    assert rows[1:7] == ["", "", "", "", "", "x" * 29], rows  # every row, the short ones empty
    press(ed, HOME)
    assert ed.left == 0 and screen(ed)[1:7] == ["line 37", "line 38", "line 39", "line 40", "short", "x" * 60]
    press(ed, ctrl("l"), END)  # with line numbers too
    assert ed.left == 74 and screen(ed)[6] == "   42 " + "x" * 26 and screen(ed)[1] == "   37", screen(ed)
    ed = editor(cols=30, rows=8)
    press(ed, "0123456789" * 5)  # typing redraws the row it changes
    assert ed.left == 36 and screen(ed)[1] == ("0123456789" * 5)[36:], (ed.left, screen(ed)[1])

    # ---- The key reader (Q0.3) ----
    ed = editor()

    def keys_of(*chunks):
        """What read_key() gives for keys that arrive as these chunks, until they are used up."""
        h.keyboard.keys, h.keyboard.now = list(chunks), ""
        got = []
        try:
            while True:
                got.append(ed.read_key())
        except h.Drained:
            return got

    for raw, name in (
        ("\x1bOP", "f1"), ("\x1bOQ", "f2"), ("\x1bOR", "f3"), ("\x1bOS", "f4"),  # xterm
        ("\x1b[11~", "f1"), ("\x1b[12~", "f2"), ("\x1b[13~", "f3"), ("\x1b[14~", "f4"),  # PuTTY
        ("\x1b[15~", "f5"), ("\x1b[17~", "f6"), ("\x1b[18~", "f7"), ("\x1b[19~", "f8"),
        ("\x1b[20~", "f9"), ("\x1b[21~", "f10"), ("\x1b[23~", "f11"), ("\x1b[24~", "f12"),
        ("\x1b[[A", "f1"), ("\x1b[[E", "f5"),  # the Linux console
        ("\x1b[15;2~", "shift-f5"), ("\x1b[1;2P", "shift-f1"), ("\x1b[28~", "shift-f5"),  # xterm, PuTTY
        ("\x1b[34~", "shift-f10"), ("\x1b[15;5~", "ctrl-f5"), ("\x1b[1;5A", "ctrl-up"),
        ("\x1b[1;3D", "alt-left"), ("\x1b[2~", "ins"), ("\x1b[7~", "home"), ("\x1b[8~", "end"),
        ("\x1bOA", "up"), ("\x1b[A", "up"), ("\x1b[H", "home"), ("\x1b[3~", "del"),
        ("\x1b[Z", "shift-tab"), ("\x1bf", "alt-f"), ("\x1bF", "alt-F"), ("\x1b5", "alt-5"),
    ):
        got = keys_of(raw)
        assert got == [name], (raw, got)
    for raw in ("\x1b[15;9~", "\x1b[1;2;3A", "\x1b[99~", "\x1b[<0;10;5M", "\x1bO2P"):
        assert keys_of(raw) == [""], (raw, keys_of(raw))  # dropped, as before
    assert keys_of("\x1b") == [ESC]  # Esc alone
    assert keys_of("\x1b", "f") == [ESC, "f"]  # Esc, then a letter later: not Alt
    assert keys_of("\x1b\x1b") == [ESC, ESC]
    assert keys_of("\x1b\r") == [ESC, "\r"]
    assert keys_of("\x1b-") == [ESC, "-"]
    # edit ignores what it has no command for: no letter typed, no change
    ed = editor()
    press(ed, "a", "\x1bf", "\x1b[15~", "\x1b[1;5A", "\x1b[2~", "b")
    lines_are(ed, ["ab"])
    press(ed, ctrl("f"), "\x1bx", ESC)  # Alt+x is no answer to a question; Esc still cancels
    assert ed.message == "Cancelled"

    # unknown sequences are dropped; Esc alone does nothing in the text
    ed = editor()
    press(ed, "a", "\x1b[Z", "\x1b[15~", ESC, "b")
    lines_are(ed, ["ab"])

    # ---- Undo and redo ----
    ed = editor()
    press(ed, *typing("abc"), ENTER, *typing("de"))
    press(ed, ctrl("z"))
    lines_are(ed, ["abc", ""])  # the keys typed in a row go together
    press(ed, ctrl("z"))
    lines_are(ed, ["abc"])  # Enter is one step
    press(ed, ctrl("z"))
    lines_are(ed, [""])
    at(ed, 0, 0)
    press(ed, ctrl("z"))
    assert ed.message == "Nothing to undo"
    press(ed, ctrl("y"), ctrl("y"))
    lines_are(ed, ["abc", ""])
    at(ed, 1, 0)
    press(ed, ctrl("y"))
    lines_are(ed, ["abc", "de"])
    press(ed, ctrl("y"))
    assert ed.message == "Nothing to redo"
    press(ed, ctrl("z"), "x")
    press(ed, ctrl("y"))  # a new change drops what could be redone
    assert ed.message == "Nothing to redo"
    lines_are(ed, ["abc", "x"])
    # up, down and the page keys split the keys typed in a row; left, right, Home and End do not
    ed = editor()
    press(ed, "a", "b", DOWN, "c", ctrl("z"))
    lines_are(ed, ["ab"])
    ed = editor()
    press(ed, "a", "b", LEFT, "c", ctrl("z"))
    lines_are(ed, [""])
    # only the last MAX_UNDO steps are kept
    ed = editor()
    for i in range(edit.MAX_UNDO + 5):
        press(ed, ENTER)
    press(ed, *[ctrl("z")] * (edit.MAX_UNDO + 5))
    assert len(ed.lines) == 6 and ed.message == "Nothing to undo", (len(ed.lines), ed.message)

    # ---- Cut, copy, paste ----
    ed = editor()
    press(ed, "\x19")  # nothing in Ctrl-Y here: a redo with nothing to redo
    press(ed, ctrl("v"))
    assert ed.message == "Nothing to paste: Ctrl-X or Ctrl-C first"
    press(ed, "a\rb\rc\rd")  # a paste, one key
    press(ed, ctrl("g"), *typing("2"), ENTER)
    at(ed, 1, 0)
    press(ed, ctrl("x"), ctrl("x"))
    lines_are(ed, ["a", "d"])
    assert ed.clip == ["b", "c"] and ed.message == "2 lines to paste"
    press(ed, ctrl("v"))
    lines_are(ed, ["a", "b", "c", "d"])
    at(ed, 3, 0)
    press(ed, UP, ctrl("x"), DOWN, ctrl("x"))  # a move key ends the block, even one that cannot move
    assert ed.clip == ["d"], ed.clip
    lines_are(ed, ["a", "b"])
    press(ed, ctrl("z"), ctrl("z"))
    lines_are(ed, ["a", "b", "c", "d"])
    press(ed, UP, UP, UP)
    at(ed, 0, 0)
    press(ed, ctrl("c"), ctrl("c"))  # copy: the text stays, the cursor goes down
    lines_are(ed, ["a", "b", "c", "d"])
    assert ed.clip == ["a", "b"] and ed.message == "2 lines to paste"
    at(ed, 2, 0)
    press(ed, ctrl("v"))
    lines_are(ed, ["a", "b", "a", "b", "c", "d"])
    press(ed, END, ctrl("c"), ctrl("c"), ctrl("c"), ctrl("c"))  # last line: stays there
    assert ed.clip == ["c", "d", "d", "d"], ed.clip
    ed = editor()
    press(ed, "only", ctrl("x"))
    lines_are(ed, [""])
    at(ed, 0, 0)

    # ---- Find ----
    ed = editor(cols=60, rows=10)
    press(ed, "one\rTwo\rthree two\rfour")
    press(ed, ctrl("g"), "1", ENTER, ctrl("f"), *typing("two"),
          see(lambda: ed.prompt == "Find: two" and screen(ed)[7] == "Find: two"),
          see(lambda: cursor(ed) == (8, 10), lambda: cursor(ed)),
          ENTER)
    at(ed, 1, 0)  # ignores case
    press(ed, ctrl("n"))
    at(ed, 2, 6)
    press(ed, ctrl("n"))
    at(ed, 1, 0)
    assert ed.message == "Back to the top" and screen(ed)[7] == "Back to the top"
    press(ed, ctrl("f"), see(lambda: ed.prompt == "Find: two"),  # the last text is offered again
          BS, BS, BS, *typing("zzz"), ENTER)
    assert ed.message == "Not found: zzz"
    at(ed, 1, 0)
    press(ed, ctrl("f"), "x", ESC)
    assert ed.message == "Cancelled" and ed.prompt is None and ed.pattern == "zzz"
    press(ed, ctrl("f"), ctrl("c"))  # Ctrl-C cancels a question too
    assert ed.message == "Cancelled"
    ed = editor()
    press(ed, "abc", ctrl("n"), *typing("b"), ENTER)  # Ctrl-N with no text asks for it
    at(ed, 0, 1)

    # ---- Replace ----
    ed = editor()
    press(ed, "a cat\rcat cat\rdog")
    press(ed, ctrl("g"), "1", ENTER)
    press(ed, ctrl("r"), see(lambda: ed.prompt == "Replace: "),
          *typing("cat"), ENTER, see(lambda: ed.prompt == "With: "), *typing("cow"), ENTER,
          see(lambda: ed.prompt == "Replace this? y = yes, n = no, a = all, Esc = stop"),
          see(lambda: (ed.y, ed.x) == (0, 2)), "y",
          see(lambda: (ed.y, ed.x) == (1, 0)), "n",
          see(lambda: (ed.y, ed.x) == (1, 4)), "Y")  # capitals answer too
    lines_are(ed, ["a cow", "cat cow", "dog"])
    assert ed.message == "2 replaced"
    press(ed, ctrl("z"))  # one step for the whole replace
    lines_are(ed, ["a cat", "cat cat", "dog"])
    press(ed, ctrl("g"), "1", ENTER, ctrl("r"), ENTER, *typing("x"), ENTER, "a")
    assert ed.pattern == "cat"
    lines_are(ed, ["a x", "x x", "dog"])  # the last text was offered again; a = all
    assert ed.message == "3 replaced"
    press(ed, ctrl("g"), "1", ENTER, ctrl("r"), BS, BS, BS, *typing("x"), ENTER, *typing("y"), ENTER,
          see(lambda: ed.prompt is not None), "n", see(lambda: ed.prompt is not None), ESC)
    lines_are(ed, ["a x", "x x", "dog"])
    assert ed.message == "0 replaced"
    press(ed, ctrl("z"))  # nothing replaced: nothing to undo for it
    lines_are(ed, ["a cat", "cat cat", "dog"])
    press(ed, ctrl("r"), ESC)
    assert ed.message == "Cancelled"
    press(ed, ctrl("r"), "q", ENTER, ESC)
    assert ed.message == "Cancelled"
    press(ed, ctrl("g"), "1", ENTER, ctrl("r"), BS, BS, BS, *typing("Dog"), ENTER, ENTER, "y")
    lines_are(ed, ["a cat", "cat cat", ""])  # replaced with nothing

    # ---- Go to line ----
    ed = editor()
    press(ed, "1\r2\r3\r4")
    press(ed, ctrl("g"), "2", ENTER)
    at(ed, 1, 0)
    press(ed, ctrl("g"), "9", "9", ENTER)
    at(ed, 3, 0)
    press(ed, ctrl("g"), "0", ENTER)
    at(ed, 0, 0)
    press(ed, ctrl("g"), "x", ENTER)
    assert ed.message == "Error: Not a line number: x" and ed.prompt is None
    press(ed, ctrl("g"), ENTER)  # empty: nothing
    at(ed, 0, 0)

    # ---- Line numbers ----
    ed = editor(cols=60, rows=10)
    press(ed, "a\rb", ctrl("l"))
    expect_screen(ed, [screen(ed)[0], "    1 a", "    2 b", "", "", "", "", ""] + KEYS60)
    assert cursor(ed) == (3, 8)
    press(ed, ctrl("l"))
    expect_screen(ed, [screen(ed)[0], "a", "b", "", "", "", "", ""] + KEYS60)

    # ---- What the screen shows of a line ----
    write("tabs.txt", "x\ty\x01z\x7f\n")
    ed = editor("tabs.txt", cols=60, rows=10)
    press(ed, END)
    assert screen(ed)[1] == "x       y?z?", screen(ed)[1]  # a tab of the file: to the next 8
    assert cursor(ed) == (2, 13), cursor(ed)
    press(ed, HOME, RIGHT, RIGHT)
    assert cursor(ed) == (2, 9)

    # ---- Files ----
    path = "new.txt"
    ed = editor(path)
    assert ed.message == "New file" and ed.lines == [""]
    press(ed, *typing("first\nsecond"), ctrl("s"))
    assert read(path) == b"first\nsecond\n" and not ed.dirty
    assert ed.message == "Saved 2 lines"
    assert "new.txt.~" not in h.os.listdir(tmp)
    assert "(modified)" not in screen(ed)[0]

    path = "dos.txt"
    write(path, b"a\r\nb\r\n")
    ed = editor(path)
    lines_are(ed, ["a", "b"])
    press(ed, END, "!", ctrl("s"))
    assert read(path) == b"a!\r\nb\r\n"  # the line ends of the file are kept

    path = "noeol.txt"
    write(path, b"x\ny")
    ed = editor(path)
    lines_are(ed, ["x", "y"])
    press(ed, ctrl("s"))
    assert read(path) == b"x\ny\n"

    write("empty.txt", b"")
    ed = editor("empty.txt")
    lines_are(ed, [""])
    assert ed.message == "Opened 1 lines"

    write("bin.dat", b"\xff\xfe\x00")
    try:
        editor("bin.dat")
        raise AssertionError("a binary file opened")
    except ValueError as e:
        assert str(e) == "bin.dat is not a text file", str(e)

    ed = editor()  # no name: Save asks for one
    press(ed, "z", ctrl("s"), see(lambda: ed.prompt == "Save as: "), ESC)
    assert ed.message == "Cancelled" and ed.dirty
    press(ed, ctrl("s"), *typing("named.txt"), ENTER)
    assert read("named.txt") == b"z\n" and ed.path == "named.txt"
    assert screen(ed)[0].startswith(" named.txt ")

    ed = editor("nodir/f.txt")
    press(ed, "q", ctrl("s"))
    assert ed.message == "Error: [Errno 2] ENOENT" and ed.dirty, ed.message

    # ---- Quit ----
    ed = editor()
    press(ed, ctrl("q"))
    assert ed.done  # nothing changed: no question

    ed = editor("q.txt")
    question = "Save changes? y = yes, n = no, Esc = keep editing"
    press(ed, "a", ctrl("q"), see(lambda: ed.prompt == question and screen(ed)[27] == question),
          "x", see(lambda: ed.prompt == question), ESC)  # other keys are not an answer
    assert not ed.done and ed.message == "Cancelled"
    press(ed, ctrl("q"), "n")
    assert ed.done and "q.txt" not in h.os.listdir(tmp)

    ed = editor("q.txt")
    press(ed, "a", ctrl("q"), "y")
    assert ed.done and read("q.txt") == b"a\n"

    ed = editor()
    press(ed, "a", ctrl("q"), "y", ESC)  # yes, but no name given: keeps editing
    assert not ed.done and ed.dirty

    # ---- The text area placed elsewhere, as a window of a full-screen program ----
    def pad(text, n):
        return text + " " * (n - len(text))

    class Framed(edit.Editor):
        def draw_around(self, out):
            return None  # the screen around the area is someone else's

    def framed(cols, rows, top, left, width, height, **kw):
        """An editor in an area framed by "#", on a screen filled with "."."""
        h.keyboard.keys, h.keyboard.now = [], ""
        term = h.terminal(cols, rows)
        ed = Framed(None, term)
        term.text("\x1b[?7l" + "".join("\x1b[%d;1H%s" % (r + 1, "." * cols) for r in range(rows)))
        frame = "#" * (width + 2)
        term.text("\x1b[%d;%dH%s\x1b[%d;%dH%s" % (top - 1, left - 1, frame, top + height, left - 1, frame))
        for r in range(height):
            term.text("\x1b[%d;%dH#\x1b[%d;%dH#" % (top + r, left - 1, top + r, left + width))
        term.text("\x1b[?7h")
        ed.place(top, left, width, height, **kw)
        return ed

    def outside(ed, top, left, width, height):
        """Everything out of the area as framed() drew it."""
        rows = screen(ed)
        for r, line in enumerate(rows):
            line = pad(line, ed.cols)
            for c, ch in enumerate(line):
                inside = top - 1 <= r < top - 1 + height and left - 1 <= c < left - 1 + width
                frame = top - 2 <= r <= top - 1 + height and left - 2 <= c <= left - 1 + width
                if inside:
                    continue
                want = "#" if frame else "."
                assert ch == want, "row %d col %d: %r, not %r\n%s" % (r + 1, c + 1, ch, want, "\n".join(rows))

    def area(ed):
        rows = screen(ed)
        return [pad(rows[ed.text_top - 1 + r], ed.cols)[ed.text_left - 1 : ed.text_left - 1 + ed.width]
                for r in range(ed.height)]

    T, L, W, H = 4, 6, 18, 4  # on 40x12
    ed = framed(40, 12, T, L, W, H)
    press(ed, *typing("def f():\nreturn 1"))
    assert area(ed) == [pad("def f():", W), pad("return 1", W), " " * W, " " * W], area(ed)
    assert cursor(ed) == (T + 1, L + 8)
    outside(ed, T, L, W, H)
    # sideways: the area's width, not the screen's
    press(ed, END, *typing(" + 1234567890"))
    assert ed.left > 0 and cursor(ed)[1] < L + W, (ed.left, cursor(ed))
    outside(ed, T, L, W, H)
    assert area(ed)[1].rstrip() == ("return 1 + 1234567890")[ed.left : ed.left + W].rstrip()
    press(ed, HOME)
    assert area(ed)[1] == "return 1 + 1234567890"[:W], area(ed)
    # down past the last row: the rows are drawn again, the frame stays
    press(ed, END, *typing("\na\nb\nc\nd"))
    assert area(ed) == [pad(s, W) for s in ("a", "b", "c", "d")], area(ed)
    assert cursor(ed) == (T + 3, L + 1), cursor(ed)
    outside(ed, T, L, W, H)
    press(ed, PGUP)  # four rows up, from the sixth line: the second at the top
    assert area(ed)[0].startswith("return 1") and cursor(ed) == (T, L + 1), (area(ed), cursor(ed))  # the column kept
    press(ed, PGUP)
    assert area(ed)[0].startswith("def f():")
    outside(ed, T, L, W, H)
    # line numbers inside the area
    press(ed, ctrl("l"))
    assert area(ed)[0] == pad("    1 def f():", W), area(ed)
    outside(ed, T, L, W, H)
    press(ed, ctrl("l"))
    # colours of the area's own: every cell of it, and none outside
    ed = framed(40, 12, T, L, W, H, style="\x1b[37;44m")
    press(ed, "x")
    t = ed.term
    for r in range(t.rows):
        for c in range(t.cols):
            inside = T - 1 <= r < T - 1 + H and L - 1 <= c < L - 1 + W
            assert (t.bgs[r * t.cols + c] == 4) == inside, (r, c)
    assert t.bg == 0, "the colours are given back after the area"
    outside(ed, T, L, W, H)
    # an area as wide as the screen may let the terminal scroll its rows
    ed = framed(40, 12, 3, 1, 40, 5, scroll_rows=True)
    h.keyboard.keys = []
    press(ed, "".join("%d\r" % i for i in range(1, 8)) + "8")
    assert [r.rstrip() for r in area(ed)] == ["4", "5", "6", "7", "8"], area(ed)
    sent = []
    send = ed.send
    ed.send = lambda text: (sent.append(text), send(text))
    press(ed, UP, UP, UP, UP, UP)
    assert [r.rstrip() for r in area(ed)] == ["3", "4", "5", "6", "7"], area(ed)
    assert any("\x1b[3;7r\x1b[1T\x1b[r" in x for x in sent), sent  # the terminal scrolled rows 3-7
    rows = screen(ed)
    assert rows[0] == "." * 40 and rows[1] == "#" * 40 and rows[8] == "." * 40, rows
    ed.place(3, 1, 40, 5)  # without scrolling: the same text, drawn row by row
    ed.send = lambda text: (sent.append(text), send(text))
    press(ed, DOWN)
    assert [r.rstrip() for r in area(ed)] == ["3", "4", "5", "6", "7"], area(ed)
    del sent[:]
    press(ed, DOWN, DOWN, DOWN, DOWN, DOWN)
    assert [r.rstrip() for r in area(ed)] == ["4", "5", "6", "7", "8"], area(ed)
    assert not any("r\x1b[" in x for x in sent), sent

    # ---- edit.main(): the alternate screen, and the shell's screen comes back ----
    term = h.terminal(60, 30)
    h.ansiterm.term = term
    term.text("mpy@host:/$ edit\r\n")
    h.keyboard.keys, h.keyboard.now = ["a", ctrl("q"), "n"], ""
    edit.main()
    assert screen(term)[0] == "mpy@host:/$ edit" and screen(term)[1:] == [""] * 29
    assert term.alt is None and cursor(term) == (2, 1)
    # cli(args), the entry point of edit.mpy: the same as main(path)
    write("cli.txt", "from cli\n")
    h.keyboard.keys, h.keyboard.now = [see(lambda: screen(term)[1] == "from cli"), ctrl("q")], ""
    edit.cli(["cli.txt"])
    assert term.alt is None
finally:
    h.os.chdir("/")
    remove_tree(tmp)

for bug in KNOWN:
    print("known bug:", bug)
print("test_edit: OK")
