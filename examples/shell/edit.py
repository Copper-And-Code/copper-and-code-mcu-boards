# A friendly editor for the ANSI terminal of ansiterm.py, or for any terminal on the
# serial port: no modes, you type and the text changes, the keys are on the screen. Runs
# from shell.py once copied to /bin/edit.py or /sd/bin/edit.py:
#
#   edit notes.txt
#
# or from the REPL: import edit; edit.main("notes.txt")
#
#   Ctrl-S save      Ctrl-Q quit      Ctrl-Z undo      Ctrl-Y redo
#   Ctrl-F find      Ctrl-N next      Ctrl-R replace   Ctrl-G go to line
#   Ctrl-X cut line  Ctrl-C copy line Ctrl-V paste     Ctrl-L line numbers
#
# Pressing Ctrl-X or Ctrl-C again adds the next line to what will be pasted. Search ignores
# case. Enter keeps the indentation, Tab is 4 spaces, Backspace on spaces goes back by 4.
#
# In PuTTY the serial flow control must be None, or Ctrl-S and Ctrl-Q stop the terminal.
import select
import sys

import micropython
import os

# The keys of the escape sequences, without ESC [ or ESC O: xterm, PuTTY, the Linux console.
SPECIAL = {
    "A": "up", "B": "down", "C": "right", "D": "left",
    "H": "home", "F": "end", "1~": "home", "4~": "end", "7~": "home", "8~": "end",
    "2~": "ins", "3~": "del", "5~": "pgup", "6~": "pgdn", "Z": "shift-tab",
    "P": "f1", "Q": "f2", "R": "f3", "S": "f4",  # ESC O P..S
    "11~": "f1", "12~": "f2", "13~": "f3", "14~": "f4", "15~": "f5",
    "17~": "f6", "18~": "f7", "19~": "f8", "20~": "f9", "21~": "f10", "23~": "f11", "24~": "f12",
    "[A": "f1", "[B": "f2", "[C": "f3", "[D": "f4", "[E": "f5",  # the Linux console
    # PuTTY sends Shift+F3..F10 as F13..F20 (Shift+F1 and F2 are F11 and F12 there)
    "25~": "shift-f3", "26~": "shift-f4", "28~": "shift-f5", "29~": "shift-f6",
    "31~": "shift-f7", "32~": "shift-f8", "33~": "shift-f9", "34~": "shift-f10",
}
MODIFIERS = {"2": "shift-", "3": "alt-", "4": "shift-alt-", "5": "ctrl-", "6": "shift-ctrl-",
             "7": "ctrl-alt-", "8": "shift-ctrl-alt-"}


def special(seq):
    """The name of the key an escape sequence stands for, "" if none. xterm adds the
    modifiers as a second number: ESC [ 15 ; 2 ~ is Shift+F5, ESC [ 1 ; 5 A is Ctrl+up."""
    if ";" in seq:
        parts = seq[:-1].split(";")
        mod = MODIFIERS.get(parts[-1])
        if mod is None or len(parts) != 2:
            return ""
        name = SPECIAL.get((parts[0] if parts[0] != "1" else "") + seq[-1], "")
        return mod + name if name else ""
    return SPECIAL.get(seq, "")
HELP = (
    (("^S", "Save"), ("^Q", "Quit"), ("^F", "Find"), ("^N", "Next"), ("^R", "Replace")),
    (("^X", "Cut"), ("^C", "Copy"), ("^V", "Paste"), ("^Z", "Undo"), ("^G", "Go to")),
)
BLUE, RESET, REVERSE = "\x1b[1;34m", "\x1b[0m", "\x1b[7m"
ESC = "\x1b"
BACKSPACE = ("\x7f", "\x08")
CANCEL = (ESC, "\x03")
ENTER = ("\r", "\n")
TAB = 4
MAX_UNDO = 30
# top bar, text, message line, two rows of keys
ROWS_AROUND_TEXT = 4


def expand(line):
    if "\t" not in line:
        return line
    out = ""
    for c in line:
        out += " " * (8 - len(out) % 8) if c == "\t" else c
    return out


def printable(text):
    for c in text:
        if c < " " or c == "\x7f":
            return "".join("?" if c < " " or c == "\x7f" else c for c in text)
    return text


class Editor:
    def __init__(self, path, term):
        self.term = term
        self.cols = term.cols if term else 80
        self.rows = term.rows if term else 24
        # The text area: a rectangle of the screen, rows and columns from 1. edit's own is
        # under the bar and as wide as the screen; place() moves it (a window of a full-screen program).
        self.text_top, self.text_left = 2, 1
        self.width, self.height = self.cols, self.rows - ROWS_AROUND_TEXT
        self.text_style = ""  # SGR before the text, "" for the terminal's own colours
        self.scroll_rows = True  # the terminal scrolls the area: it must span every column it has
        self.poll = select.poll()
        self.poll.register(sys.stdin, select.POLLIN)
        self.pushed = ""
        self.path = path
        self.lines = [""]
        self.y = self.x = self.want = self.top = self.left = 0
        self.crlf = self.dirty = self.done = self.numbers = False
        self.message = ""
        self.prompt = None  # the question being answered, with what was typed so far
        self.pattern = ""
        self.clip = []
        self.collecting = False  # Ctrl-X and Ctrl-C in a row build one block
        self.undo_stack, self.redo_stack = [], []
        self.last_edit = None
        self.forget_screen()
        if path:
            self.load(path)

    # ---- Screen ----

    def send(self, text):
        if self.term:
            self.term.text(text)
        else:
            sys.stdout.write(text)

    def place(self, top, left, width, height, style="", scroll_rows=False):
        """Moves the text area to rows top.. and columns left.. (from 1); the screen around
        it is the caller's, who then draws it and overrides draw_around()."""
        self.text_top, self.text_left, self.width, self.height = top, left, width, height
        self.text_style, self.scroll_rows = style, scroll_rows
        self.forget_screen()

    def forget_screen(self):
        self.shown = [None] * self.height
        self.shown_bar = self.shown_message = None
        self.shown_top = self.shown_left = None
        self.keys_drawn = False

    def gutter(self):
        return 6 if self.numbers else 0

    def column(self, line, i):
        return len(expand(line[:i]))

    def follow_cursor(self):
        if self.y < self.top:
            self.top = self.y
        elif self.y >= self.top + self.height:
            self.top = self.y - self.height + 1
        width = self.width - self.gutter() - 1
        c = self.column(self.lines[self.y], self.x)
        if c < self.left:
            self.left = max(0, c - width // 2)
        elif c >= self.left + width:
            self.left = c - width // 2

    def scroll_area(self, out, d):
        """The rows of the text area up by d, or down if d < 0, by the terminal."""
        top = self.text_top
        out.append("\x1b[%d;%dr\x1b[%d%s\x1b[r" % (top, top + self.height - 1, abs(d), "S" if d > 0 else "T"))

    def scroll_screen(self, out):
        if not self.scroll_rows or self.shown_top is None or self.shown_left != self.left:
            return
        d = self.top - self.shown_top
        if d == 0 or abs(d) >= self.height // 2:
            return
        self.scroll_area(out, d)
        if d > 0:
            self.shown = self.shown[d:] + [None] * d
        else:
            self.shown = [None] * -d + self.shown[:d]

    def to_edge(self):
        """True if the text area reaches the right edge: \x1b[K then clears the rest of a row."""
        return self.text_left - 1 + self.width >= self.cols

    def blank(self, n):
        return "\x1b[K" if self.to_edge() else " " * n

    def row_text(self, i, line):
        style = self.text_style
        head = "%s%5d%s%s " % (BLUE, i + 1, RESET, style) if self.numbers else ""
        width = self.width - self.gutter()
        text = printable(expand(line)[self.left : self.left + width])
        return style + head + text + (self.blank(width - len(text)) if len(text) < width else "")

    def bar_text(self):
        name = self.path or "New file"
        left = " " + name + (" (modified)" if self.dirty else "")
        right = "Line %d/%d  Col %d " % (self.y + 1, len(self.lines), self.x + 1)
        room = self.cols - len(right)
        if len(left) > room - 1:
            left = left[len(left) - room + 1 :] if room > 1 else ""  # its end, a space before the line
        return left + " " * (room - len(left)) + right

    def keys_text(self, row):
        keys = HELP[row]
        width = self.cols // len(keys)
        out = ""
        longest = max(len(name) for keys_row in HELP for _, name in keys_row)
        if width - 3 > longest:  # in columns, a space after each name, the same for both rows
            for key, name in keys:
                out += "%s%s%s %-*s" % (REVERSE, key, RESET, width - 3, name)
            return out
        used = 0  # a narrow terminal: the keys that fit, a space apart, the last column free
        for key, name in keys:
            n = len(key) + 1 + len(name)
            if used + n > self.cols - 1:
                break
            out += "%s%s%s %s " % (REVERSE, key, RESET, name)
            used += n + 1
        return out

    def draw_row(self, out, r, i):
        """Line i of the text in row r of the area; None: a row after the end."""
        row = self.text_style + self.blank(self.width) if i is None else self.row_text(i, self.lines[i])
        out.append("\x1b[%d;%dH%s" % (self.text_top + r, self.text_left, row))

    def draw_text(self, out):
        """The rows of the text area that changed."""
        if self.shown_left is not None and self.shown_left != self.left:
            self.shown = [None] * self.height  # scrolled sideways: every row changes
        self.scroll_screen(out)
        self.shown_top, self.shown_left = self.top, self.left
        numbers = self.numbers
        for r in range(self.height):
            i = self.top + r
            if i < len(self.lines):
                key = (self.lines[i], i) if numbers else self.lines[i]
                if self.shown[r] != key:
                    self.shown[r] = key
                    self.draw_row(out, r, i)
            elif self.shown[r] != 0:
                self.shown[r] = 0
                self.draw_row(out, r, None)
        if self.text_style:
            out.append(RESET)

    def draw_around(self, out):
        """edit's screen around the text: the bar, the message line, two rows of keys.
        Returns where the cursor goes while a question is asked, or None."""
        if not self.keys_drawn:
            self.keys_drawn = True
            for i in range(2):
                out.append("\x1b[%d;1H%s\x1b[K" % (self.height + 3 + i, self.keys_text(i)))
        bar = self.bar_text()
        if bar != self.shown_bar:
            self.shown_bar = bar
            out.append("\x1b[1;1H%s%s%s" % (REVERSE, printable(bar), RESET))
        text = self.prompt if self.prompt is not None else self.message
        text = printable(text)[-(self.cols - 1) :]
        if text != self.shown_message:
            self.shown_message = text
            out.append("\x1b[%d;1H%s\x1b[K" % (self.height + 2, text))
        if self.prompt is not None:
            return self.height + 2, len(text) + 1
        return None

    def cursor_place(self):
        """Row and column of the cursor on the screen, from 1."""
        c = self.column(self.lines[self.y], self.x) - self.left + self.gutter()
        return self.y - self.top + self.text_top, c + self.text_left

    def refresh(self):
        self.follow_cursor()
        out = []
        self.draw_text(out)
        where = self.draw_around(out) or self.cursor_place()
        out.append("\x1b[%d;%dH" % where)
        self.send("".join(out))

    # ---- Keys and questions ----

    def waiting(self, ms=0):
        return bool(self.poll.poll(ms))

    def read_key(self):
        if self.pushed:
            c, self.pushed = self.pushed, ""
            return c
        c = sys.stdin.read(1)
        if c != ESC or not self.waiting(25):
            return c
        c = sys.stdin.read(1)
        if c != "[" and c != "O":
            if c.isalpha() or c.isdigit():  # Esc and a letter at once: Alt and the letter
                return "alt-" + c
            self.pushed = c
            return ESC
        seq = ""
        while True:
            c = sys.stdin.read(1)
            seq += c
            if c.isalpha() or c == "~":
                return special(seq)

    def key(self):
        while True:
            if not self.pushed and not self.waiting():  # keep up with a paste
                self.refresh()
            k = self.read_key()
            if k:
                return k

    def ask(self, question, text=""):
        """A line of text; None if the answer was Esc."""
        while True:
            self.prompt = question + text
            k = self.key()
            if k in ENTER:
                self.prompt = None
                return text
            if k in CANCEL:
                self.prompt = None
                self.message = "Cancelled"
                return None
            if k in BACKSPACE:
                text = text[:-1]
            elif len(k) == 1 and k >= " ":
                text += k

    def choice(self, question, answers):
        """One of the letters of answers; None if the answer was Esc."""
        self.prompt = question
        while True:
            k = self.key()
            if k in CANCEL:
                self.prompt = None
                self.message = "Cancelled"
                return None
            if len(k) == 1 and k.lower() in answers:
                self.prompt = None
                return k.lower()

    # ---- Files ----

    def load(self, path):
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as e:
            if e.args[0] != 2:
                raise
            self.message = "New file"
            return
        try:
            text = data.decode()
        except UnicodeError:
            raise ValueError("%s is not a text file" % path)
        self.crlf = "\r\n" in text
        self.lines = text.split("\n")
        if self.crlf:
            self.lines = [s[:-1] if s.endswith("\r") else s for s in self.lines]
        if len(self.lines) > 1 and not self.lines[-1]:
            self.lines.pop()
        self.message = "Opened %d lines" % len(self.lines)

    def save(self):
        """True if saved. Through a temporary file: a full disk must not cost the old one."""
        path = self.path or self.ask("Save as: ")
        if not path:
            return False
        eol = "\r\n" if self.crlf else "\n"
        data = (eol.join(self.lines) + eol).encode()
        tmp = path + ".~"
        try:
            with open(tmp, "wb") as f:
                f.write(data)
        except OSError:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        try:
            os.remove(path)
        except OSError:
            pass
        os.rename(tmp, path)
        self.path = path
        self.dirty = False
        self.message = "Saved %d lines" % len(self.lines)
        return True

    def quit(self):
        if self.dirty:
            answer = self.choice("Save changes? y = yes, n = no, Esc = keep editing", "yn")
            if answer is None or (answer == "y" and not self.save()):
                return
        self.done = True

    # ---- Undo ----

    def edit(self, what):
        """Before a change. Keys of one kind in a row are undone together."""
        if what is None or what != self.last_edit:
            self.undo_stack.append((self.lines[:], self.y, self.x))
            del self.undo_stack[:-MAX_UNDO]
        self.redo_stack = []
        self.last_edit = what
        self.dirty = True

    def swap_state(self, source, target, empty):
        if not source:
            self.message = empty
            return
        target.append((self.lines[:], self.y, self.x))
        self.lines, self.y, self.x = source.pop()
        self.want = self.x
        self.dirty = True
        self.last_edit = None

    # ---- Typing ----

    def type_char(self, text):
        self.edit("type")
        line = self.lines[self.y]
        self.lines[self.y] = line[: self.x] + text + line[self.x :]
        self.x += len(text)

    def new_line(self):
        self.edit(None)
        line = self.lines[self.y]
        indent = ""
        if not self.waiting():  # a paste brings its own indentation
            indent = line[: min(self.x, len(line) - len(line.lstrip()))]
        self.lines[self.y : self.y + 1] = [line[: self.x], indent + line[self.x :]]
        self.y += 1
        self.x = len(indent)

    def backspace(self):
        line = self.lines[self.y]
        if self.x:
            self.edit("delete")
            n = 1
            if self.x % TAB == 0 and not line[: self.x].strip():
                n = TAB
            self.lines[self.y] = line[: self.x - n] + line[self.x :]
            self.x -= n
        elif self.y:
            self.edit(None)
            self.y -= 1
            self.x = len(self.lines[self.y])
            self.lines[self.y : self.y + 2] = [self.lines[self.y] + line]

    def delete(self):
        line = self.lines[self.y]
        if self.x < len(line):
            self.edit("delete")
            self.lines[self.y] = line[: self.x] + line[self.x + 1 :]
        elif self.y + 1 < len(self.lines):
            self.edit(None)
            self.lines[self.y : self.y + 2] = [line + self.lines[self.y + 1]]

    def collect(self, line):
        if not self.collecting:
            self.clip = []
        self.clip.append(line)
        self.collecting = True

    def cut_line(self):
        self.collect(self.lines[self.y])
        self.edit(None)
        del self.lines[self.y]
        self.lines = self.lines or [""]
        self.y = min(self.y, len(self.lines) - 1)
        self.x = 0
        self.message = "%d lines to paste" % len(self.clip)

    def copy_line(self):
        self.collect(self.lines[self.y])
        self.y = min(self.y + 1, len(self.lines) - 1)
        self.x = 0
        self.message = "%d lines to paste" % len(self.clip)

    def paste(self):
        if not self.clip:
            self.message = "Nothing to paste: Ctrl-X or Ctrl-C first"
            return
        self.edit(None)
        self.lines[self.y : self.y] = self.clip
        self.y += len(self.clip)
        self.x = 0

    # ---- Moving ----

    def move_row(self, rows):
        self.y = max(0, min(len(self.lines) - 1, self.y + rows))
        self.x = min(self.want, len(self.lines[self.y]))

    def left_key(self):
        if self.x:
            self.x -= 1
        elif self.y:
            self.y -= 1
            self.x = len(self.lines[self.y])

    def right_key(self):
        if self.x < len(self.lines[self.y]):
            self.x += 1
        elif self.y + 1 < len(self.lines):
            self.y += 1
            self.x = 0

    def go_to_line(self):
        text = self.ask("Go to line: ")
        if text:
            if not text.isdigit():
                raise ValueError("Not a line number: " + text)
            self.y = max(0, min(len(self.lines), int(text)) - 1)
            self.x = 0

    # ---- Find and replace ----

    def next_match(self, text, y, x):
        """The first match from (y, x) to the end of the file, ignoring case."""
        while y < len(self.lines):
            at = self.lines[y].lower().find(text, x)
            if at >= 0:
                return y, at
            y += 1
            x = 0
        return None

    def find_next(self):
        if not self.pattern:
            self.find()
            return
        text = self.pattern.lower()
        found = self.next_match(text, self.y, self.x + 1)
        if found is None:
            found = self.next_match(text, 0, 0)
            if found:
                self.message = "Back to the top"
        if found is None:
            self.message = "Not found: " + self.pattern
            return
        self.y, self.x = found

    def find(self):
        text = self.ask("Find: ", self.pattern)
        if text:
            self.pattern = text
            self.find_next()

    def replace(self):
        old = self.ask("Replace: ", self.pattern)
        if not old:
            return
        new = self.ask("With: ")
        if new is None:
            return
        self.pattern = old
        size = len(self.undo_stack)
        self.edit(None)
        y, x = self.y, self.x
        count = 0
        everything = False
        while True:
            found = self.next_match(old.lower(), y, x)
            if found is None:
                break
            y, x = found
            self.y, self.x = y, x
            answer = "y"
            if not everything:
                answer = self.choice("Replace this? y = yes, n = no, a = all, Esc = stop", "yna")
            if answer is None:
                break
            everything = everything or answer == "a"
            if answer == "n":
                x += len(old)
                continue
            line = self.lines[y]
            self.lines[y] = line[:x] + new + line[x + len(old) :]
            x += len(new)
            count += 1
        if not count:
            del self.undo_stack[size:]
        self.message = "%d replaced" % count

    # ---- Keys ----

    def handle(self, k):
        collecting, self.collecting = self.collecting, False
        moved = True
        if k == "up":
            self.move_row(-1)
        elif k == "down":
            self.move_row(1)
        elif k == "pgup":
            self.move_row(-self.height)
        elif k == "pgdn":
            self.move_row(self.height)
        else:
            moved = False
        if moved:
            self.last_edit = None
            return
        if k == "left":
            self.left_key()
        elif k == "right":
            self.right_key()
        elif k == "home":
            self.x = 0
        elif k == "end":
            self.x = len(self.lines[self.y])
        elif k in ENTER:
            self.new_line()
        elif k in BACKSPACE:
            self.backspace()
        elif k == "del":
            self.delete()
        elif k == "\t":
            self.type_char(" " * (TAB - self.x % TAB))
        elif k == "\x13":  # Ctrl-S
            self.save()
        elif k == "\x11":  # Ctrl-Q
            self.quit()
        elif k == "\x1a":  # Ctrl-Z
            self.swap_state(self.undo_stack, self.redo_stack, "Nothing to undo")
        elif k == "\x19":  # Ctrl-Y
            self.swap_state(self.redo_stack, self.undo_stack, "Nothing to redo")
        elif k == "\x06":  # Ctrl-F
            self.find()
        elif k == "\x0e":  # Ctrl-N
            self.find_next()
        elif k == "\x12":  # Ctrl-R
            self.replace()
        elif k == "\x07":  # Ctrl-G
            self.go_to_line()
        elif k == "\x18":  # Ctrl-X
            self.collecting = collecting
            self.cut_line()
        elif k == "\x03":  # Ctrl-C
            self.collecting = collecting
            self.copy_line()
        elif k == "\x16":  # Ctrl-V
            self.paste()
        elif k == "\x0c":  # Ctrl-L
            self.numbers = not self.numbers
            self.left = 0
            self.forget_screen()
        elif len(k) == 1 and k >= " " and k != "\x7f":
            self.type_char(k)
        self.want = self.x

    def run(self):
        while not self.done:
            k = self.key()
            self.message = ""
            try:
                self.handle(k)
            except (ValueError, OSError, UnicodeError) as e:
                self.prompt = None
                self.message = "Error: %s" % (e if str(e) else "disk")


def terminal():
    """The terminal on the display, started if it is not, or None on a serial port only."""
    try:
        import ansiterm
    except ImportError:
        return None
    return ansiterm.term or ansiterm.start()


def main(path=None):
    term = terminal()
    editor = Editor(path, term)
    micropython.kbd_intr(-1)  # Ctrl-C is a key here
    editor.send("\x1b[?1049h\x1b[0m\x1b[2J")
    try:
        editor.run()
    finally:
        editor.send("\x1b[?1049l")
        micropython.kbd_intr(3)


def cli(args):
    """The shell's entry point, for edit.mpy: edit [file]."""
    main(args[0] if args else None)


if __name__ == "__main__":
    cli(sys.argv[1:])
