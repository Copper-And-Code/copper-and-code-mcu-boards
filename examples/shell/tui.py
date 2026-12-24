# SPDX-License-Identifier: MIT
# Text windows for full-screen programs on the terminal of ansiterm.py, or any terminal of the
# serial port: a screen kept in memory, frames, shadows, menus, dialogs, lists, text fields and
# buttons. Only what changed is sent to the terminal; a window that closes gives back the cells
# it covered, so nothing under it has to be drawn again.
#
#   screen = tui.Screen(cols, rows, sys.stdout.write)
#   screen.frame(2, 1, 10, 40, tui.FRAME, title="hello.py")
#   screen.flush()
#
# Rows and columns count from 1, as in the escape sequences. The frame characters are those of
# ansifont.EXTRA (UTF-8); with ascii=True they become + - | = # and the like, for a terminal
# that cannot show them.
try:
    from ansifont import EXTRA
except ImportError:  # a terminal of the serial port only
    EXTRA = "─│┌┐└┘├┤┬┴┼═║╔╗╚╝╠╣╦╩╬╟╢╤╧█▀▄▌▐░▒▓▲▼◀▶↑↓·✓■•"

ASCII = {
    "─": "-", "│": "|", "┌": "+", "┐": "+", "└": "+", "┘": "+", "├": "+", "┤": "+", "┬": "+",
    "┴": "+", "┼": "+", "═": "=", "║": "|", "╔": "+", "╗": "+", "╚": "+", "╝": "+", "╠": "+",
    "╣": "+", "╦": "+", "╩": "+", "╬": "+", "╟": "+", "╢": "+", "╤": "+", "╧": "+", "█": "#",
    "▀": "#", "▄": "#", "▌": "#", "▐": "#", "░": ":", "▒": ":", "▓": "#", "▲": "^", "▼": "v",
    "◀": "<", "▶": ">", "↑": "^", "↓": "v", "·": ".", "✓": "*", "■": "#", "•": "*",
}
QUESTION = 63

# Colours: the 256 of xterm nearest to Copper and Code's own (the landing page): the screen
# #17110A 233, copper #A44A12 130, copper fill #C8742F 172, amber #FFB55A 215, patina #1C7566
# 29, paper #EEF3F0 255, paper deep 254, ink #0F2C28 235, ink soft 239.


def sgr(fg, bg, bold=False):
    return "\x1b[0;%s38;5;%d;48;5;%dm" % ("1;" if bold else "", fg, bg)


TEXT = sgr(252, 233)  # a window's text
FRAME = sgr(172, 233)  # its frame
TITLE = sgr(215, 233, True)  # its title
BAR = sgr(255, 130)  # menu bar, status bar
BAR_KEY = sgr(215, 130, True)  # the letter of Alt+letter in the menu bar
BAR_ON = sgr(233, 215)  # the menu bar's title that is open
MENU = sgr(235, 254)  # menus, dialogs
MENU_KEY = sgr(130, 254, True)  # a letter that picks an item
MENU_OFF = sgr(246, 254)  # an item not available now
MENU_ON = sgr(255, 130)  # the selected item
FIELD = sgr(235, 255)  # a text field
FOCUS = sgr(255, 29, True)  # the button or field with the focus
SHADOW = sgr(240, 232)  # what a shadow does to the cells under it


class Screen:
    """The cells of the screen, as the program wants them and as the terminal shows them."""

    def __init__(self, cols, rows, write, ascii=False):
        cols = min(cols, 254)  # a column fits a byte
        self.cols, self.rows, self.write, self.ascii = cols, rows, write, ascii
        n = cols * rows
        self.chars = bytearray(b" " * n)
        self.styles = bytearray(n)
        self.style_names = [TEXT]
        self.style_ids = {TEXT: 0}
        self.shown_chars = bytearray(b"\xff" * n)  # unknown: everything is sent at the first flush
        self.shown_styles = bytearray(b"\xff" * n)
        # The columns written since the last flush, row by row, from 0: first and end.
        self.first, self.end = bytearray(rows), bytearray(bytes((cols,)) * rows)
        self.codes = {}
        for i, ch in enumerate(EXTRA):
            self.codes[ch] = ord(ASCII.get(ch, "?")) if ascii else 128 + i
        self.cursor = None  # (row, col) shown, or None: hidden

    # ---- Cells ----

    def style(self, name):
        i = self.style_ids.get(name)
        if i is None:
            i = self.style_ids[name] = len(self.style_names)
            self.style_names.append(name)
        return i

    def code(self, ch):
        o = ord(ch)
        if 32 <= o < 127:
            return o
        return self.codes.get(ch, QUESTION)

    def text(self, row, col, s, style=TEXT, width=None):
        """s at row, col, cut at the screen's edge, or padded with spaces to width."""
        if width is not None:
            s = s[:width] + " " * (width - len(s))
        if not 1 <= row <= self.rows:
            return
        st = self.style(style)
        self.touch(row, col, col + len(s))
        i = (row - 1) * self.cols
        data = s.encode()
        if len(data) == len(s) and col >= 1 and data and min(data) >= 32 and max(data) < 127:
            data = data[: max(0, self.cols - col + 1)]  # ASCII, nearly all text: in one go
            a = i + col - 1
            self.chars[a : a + len(data)] = data
            self.styles[a : a + len(data)] = bytes((st,)) * len(data)
            return
        for k, ch in enumerate(s):
            c = col + k
            if 1 <= c <= self.cols:
                self.chars[i + c - 1] = self.code(ch)
                self.styles[i + c - 1] = st

    def touch(self, row, col, end):
        """Columns col to end - 1 of a row are written."""
        r, a, b = row - 1, max(0, col - 1), min(self.cols, max(1, end) - 1)
        if a < self.first[r]:
            self.first[r] = a
        if b > self.end[r]:
            self.end[r] = b

    def run(self, row, col, ch, n, style):
        """The same character n times, cut at the edges."""
        a, b = max(1, col), min(self.cols + 1, col + n)
        if 1 <= row <= self.rows and a < b:
            i = (row - 1) * self.cols - 1
            self.chars[i + a : i + b] = bytes((self.code(ch),)) * (b - a)
            self.styles[i + a : i + b] = bytes((self.style(style),)) * (b - a)
            self.touch(row, a, b)

    def fill(self, row, col, height, width, ch=" ", style=TEXT):
        for r in range(row, row + height):
            self.run(r, col, ch, width, style)

    def restyle(self, row, col, height, width, style):
        """The cells keep their characters and take this style (a shadow)."""
        a, b = max(1, col), min(self.cols + 1, col + width)
        if a >= b:
            return
        cells = bytes((self.style(style),)) * (b - a)
        for r in range(max(1, row), min(self.rows, row + height - 1) + 1):
            i = (r - 1) * self.cols - 1
            self.styles[i + a : i + b] = cells
            self.touch(r, a, b)

    def char_at(self, row, col):
        c = self.chars[(row - 1) * self.cols + col - 1]
        return chr(c) if c < 128 else EXTRA[c - 128]

    def row_text(self, row):
        return "".join(self.char_at(row, c) for c in range(1, self.cols + 1))

    def style_at(self, row, col):
        return self.style_names[self.styles[(row - 1) * self.cols + col - 1]]

    # ---- Shapes ----

    def frame(self, row, col, height, width, style=FRAME, double=False, title=None,
              title_style=TITLE, fill=None):
        """A box of height x width with its corners at row, col; the title in the top line."""
        h, v, tl, tr, bl, br = "═║╔╗╚╝" if double else "─│┌┐└┘"
        for r, left, right in ((row, tl, tr), (row + height - 1, bl, br)):
            self.run(r, col, h, width, style)
            self.run(r, col, left, 1, style)
            self.run(r, col + width - 1, right, 1, style)
        for r in range(row + 1, row + height - 1):
            self.run(r, col, v, 1, style)
            self.run(r, col + width - 1, v, 1, style)
        if fill is not None:
            self.fill(row + 1, col + 1, height - 2, width - 2, " ", fill)
        if title:
            t = " %s " % title[: width - 6]
            self.text(row, col + (width - len(t)) // 2, t, title_style)

    def divider(self, row, col, width, style=FRAME, double_sides=False, title=None,
                title_style=TITLE):
        """A line across a box at row: ├──┤, or ╟──╢ in a double frame."""
        left, right = ("╟", "╢") if double_sides else ("├", "┤")
        self.run(row, col, "─", width, style)
        self.run(row, col, left, 1, style)
        self.run(row, col + width - 1, right, 1, style)
        if title:
            t = " %s " % title[: width - 6]
            self.text(row, col + (width - len(t)) // 2, t, title_style)

    def shadow(self, row, col, height, width):
        """The shadow of a box: two columns on its right and one row under it, one cell down
        and two right, the cells under it kept and dimmed."""
        self.restyle(row + 1, col + width, height, 2, SHADOW)
        self.restyle(row + height, col + 2, 1, width, SHADOW)

    def scroll_bar(self, row, col, height, first, shown, total, style=FRAME):
        """A vertical bar of height cells, for lines first..first+shown of total."""
        if height < 3:
            return
        self.text(row, col, "▲", style)
        self.text(row + height - 1, col, "▼", style)
        track = height - 2
        if total <= shown:
            for r in range(track):
                self.text(row + 1 + r, col, "░", style)
            return
        thumb = max(1, track * shown // total)
        top = (track - thumb) * first // max(1, total - shown)
        for r in range(track):
            self.text(row + 1 + r, col, "█" if top <= r < top + thumb else "░", style)

    # ---- What a window covers ----

    def save(self, row, col, height, width):
        """The cells of a rectangle, to give back with restore()."""
        rows = []
        for r in range(max(1, row), min(self.rows, row + height - 1) + 1):
            a = (r - 1) * self.cols + max(1, col) - 1
            b = (r - 1) * self.cols + min(self.cols, col + width - 1)
            rows.append((a, bytes(self.chars[a:b]), bytes(self.styles[a:b])))
        return rows

    def restore(self, saved):
        for a, chars, styles in saved:
            self.chars[a : a + len(chars)] = chars
            self.styles[a : a + len(styles)] = styles
            row, c = divmod(a, self.cols)
            self.touch(row + 1, c + 1, c + 1 + len(chars))

    # ---- To the terminal ----

    def invalidate(self):
        """The terminal's screen is unknown (cleared, or drawn by someone else): send it all."""
        self.shown_chars[:] = b"\xff" * len(self.shown_chars)
        self.first[:], self.end[:] = bytes(self.rows), bytes((self.cols,)) * self.rows

    def scroll(self, top, bottom, n):
        """Rows top..bottom, whole rows, moved up by n (down if negative): the terminal does
        it, much faster than drawing them. The rows that come in are the caller's to draw."""
        self.flush()  # what the terminal moves must be what the cells say
        cols = self.cols
        a, b, d = (top - 1) * cols, bottom * cols, abs(n) * cols
        for cells in (self.chars, self.styles, self.shown_chars, self.shown_styles):
            if n > 0:
                cells[a : b - d] = cells[a + d : b]
            else:
                cells[a + d : b] = cells[a : b - d]
        new = b - d if n > 0 else a
        self.shown_chars[new : new + d] = b"\xff" * d
        for r in range(new // cols, (new + d) // cols):
            self.first[r], self.end[r] = 0, cols
        self.write("\x1b[%d;%dr\x1b[%d%s\x1b[r" % (top, bottom, abs(n), "S" if n > 0 else "T"))

    def flush(self):
        """Sends the cells that changed since the last flush, then places the cursor. Rows
        far from each other go in writes of their own, with the cursor off: ansiterm redraws
        everything between the first and the last row of a write."""
        out = []
        last = None  # the last row sent
        cols = self.cols
        chars, styles, sc, ss = self.chars, self.styles, self.shown_chars, self.shown_styles
        current = -1
        for r in range(self.rows):
            a, b = self.first[r], self.end[r]
            if a >= b:
                continue
            self.first[r], self.end[r] = 255, 0
            row = r * cols
            i, end = row + a, row + b
            if last is not None and r - last > 3 and out:
                self.write("\x1b[?25l" + "".join(out))
                out = []
                current = -1
            at = -1  # where the terminal's cursor is, in this row
            k = i
            while k < end:
                st = styles[k]
                if chars[k] == sc[k] and st == ss[k]:
                    k += 1
                    continue
                j = k + 1  # k..j: changed cells of one style
                while j < end and styles[j] == st and (chars[j] != sc[j] or ss[j] != st):
                    j += 1
                if at != k:
                    out.append("\x1b[%d;%dH" % (r + 1, k - row + 1))
                if st != current:
                    out.append(self.style_names[st])
                    current = st
                run = bytes(chars[k:j])
                text = run.rstrip(b" ")
                blanks = len(run) - len(text)
                if blanks < 8:
                    text, blanks = run, 0
                if text:
                    if max(text) < 128:
                        out.append(text.decode())
                    else:
                        out.append("".join([chr(c) if c < 128 else EXTRA[c - 128] for c in text]))
                at = j
                if blanks:  # erased in one go; the cursor stays before them
                    out.append("\x1b[%dX" % blanks)
                    at = -1
                k = j
            if at != -1 or out:
                last = r
            sc[i:end] = chars[i:end]
            ss[i:end] = styles[i:end]
        end = "\x1b[0m\x1b[%d;%dH\x1b[?25h" % self.cursor if self.cursor else "\x1b[0m\x1b[?25l"
        if self.cursor and out and abs(self.cursor[0] - 1 - last) > 3:
            self.write("\x1b[?25l" + "".join(out))
            out = []
        self.write("".join(out) + end)


# ---- Keys ----
# get_key() of UI gives what edit.Editor.read_key() gives: a character, or a name such as
# "up", "f10", "alt-f", "shift-tab".
ESC = "\x1b"
ENTER = ("\r", "\n")
BACKSPACE = ("\x7f", "\x08")


def label(text):
    """("Save as", 5) from "Save &as": the text, and where its letter is (None without one)."""
    i = text.find("&")
    return (text, None) if i < 0 else (text[:i] + text[i + 1 :], i)


class UI:
    """A screen and where the keys come from. menu() and the dialogs run until answered."""

    def __init__(self, screen, get_key):
        self.screen, self.get_key = screen, get_key

    def key(self):
        self.screen.flush()
        while True:
            k = self.get_key()
            if k:
                return k

    def put_label(self, row, col, text, style, key_style, width=None):
        text, i = label(text)
        self.screen.text(row, col, text, style, width)
        if i is not None:
            self.screen.text(row, col + i, text[i], key_style)

    # ---- Dialogs ----

    def message(self, title, text, buttons=("OK",), keys=None, avoid=None):
        """Lines of text and buttons: the index of the button, None for Esc. keys: the answers of
        more keys, {"f4": 1}. avoid: a row of the screen to leave in sight."""
        lines = text.split("\n")
        width = max([len(s) for s in lines] + [24, buttons_width(buttons)]) + 4
        d = Dialog(self, title, width, len(lines) + 4, avoid)
        d.keys = keys or {}
        for i, s in enumerate(lines):
            d.text(1 + i, 2, s)
        d.buttons(buttons)
        return d.run()

    def ask(self, title, question, value="", width=48):
        """One line of text, None for Esc or Cancel."""
        d = Dialog(self, title, width, 6)
        d.text(1, 2, question)
        field = d.add(Field(2, 2, d.width - 6, value))
        d.buttons(("OK", "Cancel"))
        return field.value if d.run() == 0 else None

    def pick(self, title, text, items, width=44, height=18):
        """Lines of text over a list: the item chosen with Enter, None for Esc."""
        lines = text.split("\n")
        d = Dialog(self, title, width, min(height, self.screen.rows - 4, len(lines) + max(3, len(items)) + 5))
        for i, s in enumerate(lines):
            d.text(1 + i, 2, s[: d.width - 4])
        n = len(lines) + 2
        found = d.add(List(n, 2, d.height - n - 3, d.width - 4, items))
        d.buttons(("Close",))
        if d.run() == 0 and d.focus is found:
            return found.value()
        return None

    def pick_file(self, title, os, folder, name="", height=16):
        """A path chosen in a list of files or typed, None for Esc or Cancel."""
        d = Dialog(self, title, 44, min(height, self.screen.rows - 4))
        d.text(1, 2, "File name:")
        field = d.add(Field(1, 13, d.width - 17, name))
        files = d.add(List(4, 2, d.height - 7, d.width - 4))
        d.buttons(("OK", "Cancel"))
        while True:
            files.set(read_folder(os, folder))
            d.text(3, 2, folder[-(d.width - 4) :], d.width - 4)
            answer = d.run(keep=True)
            if answer != 0:
                d.close()
                return None
            name = files.value() if d.focus is files else field.value or files.value()
            if not name:
                continue
            path = join_path(folder, name)
            if name.endswith("/") or is_folder(os, path):
                folder, field.value, field.pos = path, "", 0
                d.focus = files
                continue
            d.close()
            return path


def join_path(folder, name):
    """folder and name as one absolute path, without . and .. ."""
    parts = []
    for p in (name if name.startswith("/") else folder + "/" + name).split("/"):
        if p == "..":
            if parts:
                parts.pop()
        elif p and p != ".":
            parts.append(p)
    return "/" + "/".join(parts)


def is_folder(os, path):
    try:
        return path == "/" or os.stat(path)[0] & 0x4000 != 0
    except OSError:
        return False


def read_folder(os, folder):
    """The names in a folder, ../ and the folders first, each folder with a /."""
    folders, files = [], []
    try:
        for e in os.ilistdir(folder):  # the kind with the name: a stat() for each is slow in the flash
            n, kind = e[0], e[1]
            if n[0] != ".":
                if kind != 0x4000 and kind != 0x8000:  # not said, or a link
                    kind = 0x4000 if is_folder(os, join_path(folder, n)) else 0x8000
                (folders if kind == 0x4000 else files).append(n)
    except OSError:
        pass
    return ([] if folder == "/" else ["../"]) + [n + "/" for n in sorted(folders)] + sorted(files)


# ---- Menus ----


class MenuBar:
    """menus: [("&File", [("&New", "", command), None, ("E&xit", "^Q", command, enabled)])].

    None is a line between items; enabled is a function, an item without it always works.
    run() gives the command picked, or None."""

    def __init__(self, ui, menus, row=1):
        self.ui, self.menus, self.row = ui, menus, row
        self.places = []
        col = 1
        for title, _ in menus:
            self.places.append(col)
            col += len(label(title)[0]) + 2

    def draw(self, on=None):
        s = self.ui.screen
        s.text(self.row, 1, "", BAR, s.cols)
        for i, (title, _) in enumerate(self.menus):
            text, k = label(title)
            s.text(self.row, self.places[i], " %s " % text, BAR_ON if i == on else BAR)
            if k is not None and i != on:
                s.text(self.row, self.places[i] + 1 + k, text[k], BAR_KEY)

    def find(self, key):
        """The menu that Alt+letter opens, or None."""
        if key.startswith("alt-") and len(key) == 5:
            for i, (title, _) in enumerate(self.menus):
                text, k = label(title)
                if k is not None and text[k].lower() == key[4].lower():
                    return i
        return None

    def run(self, first=None):
        """From Esc or F10 the bar alone (first None), from Alt+letter with a menu open."""
        i, is_open = (0, False) if first is None else (first, True)
        cursor, self.ui.screen.cursor = self.ui.screen.cursor, None
        try:
            while True:
                self.draw(i)
                k, command = self.drop(i) if is_open else (self.ui.key(), None)
                if command is not None:
                    return command
                if k == "left" or k == "right":
                    i = (i + (1 if k == "right" else -1)) % len(self.menus)
                elif self.find(k) is not None:
                    i, is_open = self.find(k), True
                elif not is_open and (k == "down" or k in ENTER):
                    is_open = True
                elif k == ESC or k == "f10":
                    return None
                elif not is_open and len(k) == 1 and self.find("alt-" + k) is not None:
                    i, is_open = self.find("alt-" + k), True
        finally:
            self.draw()
            self.ui.screen.cursor = cursor

    def drop(self, i):
        """The menu i open: (key that leaves it, None) or (None, command)."""
        ui, s = self.ui, self.ui.screen
        items = self.menus[i][1]
        on = [it is not None and (len(it) < 4 or bool(it[3]())) for it in items]
        width = max(len(label(it[0])[0]) + len(it[1]) + (3 if it[1] else 0) for it in items if it) + 4
        height = len(items) + 2
        row, col = self.row + 1, min(self.places[i], s.cols - width - 1)
        saved = s.save(row, col, height + 1, width + 2)
        at = on.index(True) if True in on else 0
        try:
            s.frame(row, col, height, width, MENU, fill=MENU)
            s.shadow(row, col, height, width)
            while True:
                for n, it in enumerate(items):
                    if it is None:
                        s.divider(row + 1 + n, col, width, MENU)
                        continue
                    style = MENU_ON if n == at and on[n] else MENU if on[n] else MENU_OFF
                    s.text(row + 1 + n, col + 1, "", style, width - 2)
                    ui.put_label(row + 1 + n, col + 2, it[0], style, MENU_KEY if style is MENU else style)
                    s.text(row + 1 + n, col + width - 2 - len(it[1]), it[1], style)
                k = ui.key()
                if k == "up" or k == "down":
                    if True in on:
                        at = (at + (1 if k == "down" else -1)) % len(items)
                        while not on[at]:
                            at = (at + (1 if k == "down" else -1)) % len(items)
                elif k in ENTER:
                    if on[at]:
                        return None, items[at][2]
                elif len(k) == 1 and k > " ":
                    for n, it in enumerate(items):
                        if on[n]:
                            text, p = label(it[0])
                            if p is not None and text[p].lower() == k.lower():
                                return None, it[2]
                else:
                    return k, None
        finally:
            s.restore(saved)


# ---- Dialogs ----


class Field:
    """One line of text to edit; it scrolls sideways inside its width."""

    def __init__(self, row, col, width, value=""):
        self.row, self.col, self.width, self.value = row, col, width, value
        self.pos, self.first = len(value), 0

    def draw(self, d, focus):
        self.pos = min(self.pos, len(self.value))
        room = self.width - 1  # the cursor may stand after the last character
        if self.pos < self.first:
            self.first = self.pos
        elif self.pos > self.first + room:
            self.first = self.pos - room
        r, c = d.row + self.row, d.col + self.col
        s = d.ui.screen
        s.text(r, c, "[", MENU)
        s.text(r, c + 1, self.value[self.first :], FIELD, self.width)
        s.text(r, c + 1 + self.width, "]", MENU)
        if focus:
            s.cursor = (r, c + 1 + self.pos - self.first)

    def key(self, k):
        v, p = self.value, self.pos
        if k == "left":
            self.pos = max(0, p - 1)
        elif k == "right":
            self.pos = min(len(v), p + 1)
        elif k == "home":
            self.pos = 0
        elif k == "end":
            self.pos = len(v)
        elif k in BACKSPACE:
            if p:
                self.value, self.pos = v[: p - 1] + v[p:], p - 1
        elif k == "del":
            self.value = v[:p] + v[p + 1 :]
        elif len(k) == 1 and k >= " ":
            self.value, self.pos = v[:p] + k + v[p:], p + 1
        else:
            return False
        return True


class List:
    """Lines to choose from, with a scroll bar."""

    def __init__(self, row, col, height, width, items=()):
        self.row, self.col, self.height, self.width = row, col, height, width
        self.set(items)

    def set(self, items):
        self.items, self.at, self.first = list(items), 0, 0

    def value(self):
        return self.items[self.at] if self.items else None

    def draw(self, d, focus):
        if self.at < self.first:
            self.first = self.at
        elif self.at >= self.first + self.height:
            self.first = self.at - self.height + 1
        s = d.ui.screen
        for r in range(self.height):
            n = self.first + r
            text = " " + self.items[n] if n < len(self.items) else ""
            style = (MENU_ON if focus else MENU) if n == self.at else FIELD
            s.text(d.row + self.row + r, d.col + self.col, text, style, self.width - 1)
        s.scroll_bar(d.row + self.row, d.col + self.col + self.width - 1, self.height, self.first,
                     self.height, len(self.items), MENU)

    def key(self, k):
        step = {"up": -1, "down": 1, "pgup": -self.height, "pgdn": self.height,
                "home": -len(self.items), "end": len(self.items)}.get(k)
        if step is None:
            if len(k) == 1 and k > " ":  # a letter: the next item that begins with it
                n = len(self.items)
                for i in range(1, n + 1):
                    if self.items[(self.at + i) % n][:1].lower() == k.lower():
                        self.at = (self.at + i) % n
                        break
                return True
            return False
        self.at = max(0, min(len(self.items) - 1, self.at + step))
        return True


class Button:
    def __init__(self, row, col, text, answer):
        self.row, self.col, self.text, self.answer = row, col, text, answer

    def draw(self, d, focus):
        d.ui.screen.text(d.row + self.row, d.col + self.col, "< %s >" % self.text, FOCUS if focus else MENU)

    def key(self, k):
        return False


def buttons_width(names):
    """The columns of a row of buttons, 4 spaces apart."""
    return sum(len(n) + 8 for n in names) - 4


class Dialog:
    """A double-framed window in the middle of the screen. Tab and Shift+Tab move the focus,
    Enter presses the button with the focus or the first one, Esc answers None."""

    def __init__(self, ui, title, width, height, avoid=None):
        s = ui.screen
        self.ui, self.title = ui, title
        self.width, self.height = min(width, s.cols - 2), min(height, s.rows - 1)
        self.row = max(1, (s.rows - self.height) // 2)
        if avoid is not None and self.row <= avoid <= self.row + self.height:  # its shadow too
            self.row = avoid + 1 if avoid + 1 + self.height < s.rows else max(1, avoid - self.height - 1)
        self.col = max(1, (s.cols - self.width) // 2 + 1)
        self.parts, self.focus, self.keys = [], None, {}
        self.before = s.cursor
        self.saved = s.save(self.row, self.col, self.height + 1, self.width + 2)
        s.frame(self.row, self.col, self.height, self.width, MENU, True, title, MENU_KEY, MENU)
        s.shadow(self.row, self.col, self.height, self.width)

    def text(self, row, col, text, width=None):
        self.ui.screen.text(self.row + row, self.col + col, text[: self.width - col - 1], MENU, width)

    def add(self, part):
        self.parts.append(part)
        if self.focus is None:
            self.focus = part
        return part

    def buttons(self, names):
        col = (self.width - buttons_width(names)) // 2
        for i, n in enumerate(names):
            self.add(Button(self.height - 2, col, n, i))
            col += len(n) + 8

    def move_focus(self, step):
        self.focus = self.parts[(self.parts.index(self.focus) + step) % len(self.parts)]

    def run(self, keep=False):
        """The answer of the button pressed, None for Esc. keep=True leaves the dialog open,
        for a caller that checks the answer and may run() again; close() then ends it."""
        try:
            while True:
                self.ui.screen.cursor = None
                for p in self.parts:
                    p.draw(self, p is self.focus)
                k = self.ui.key()
                if k in self.keys:
                    return self.keys[k]
                if self.focus.key(k):
                    continue
                if k == ESC:
                    return None
                if k in ENTER:
                    if isinstance(self.focus, Button):
                        return self.focus.answer
                    return 0
                if k == "\t" or (k in ("right", "down") and isinstance(self.focus, Button)):
                    self.move_focus(1)
                elif k == "shift-tab" or (k in ("left", "up") and isinstance(self.focus, Button)):
                    self.move_focus(-1)
        finally:
            if not keep:
                self.close()

    def close(self):
        self.ui.screen.restore(self.saved)
        self.ui.screen.cursor = self.before
