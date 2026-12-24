# SPDX-License-Identifier: MIT
# Copper and Code Quick: write MicroPython on the board, in windows. The editor is the one of
# edit.py with the same keys, inside a frame, with menus and dialogs (tui.py). From the shell,
# once copied to /bin (tui.py goes in /lib, edit.py beside this file):
#
#   quick [--ascii] [file]
#
# Esc or F10 opens the menus, Alt and a letter one of them. --ascii is for a terminal of the
# serial port that cannot show the frame characters. It needs 60 columns and 24 rows.
#
# While a changed text waits, a copy goes beside the file (name.~r): it is offered at the next
# start if the board was reset or switched off before Save. The file itself changes with Save.
import gc
import io
import micropython
import os
import sys

import edit
import tui

VERSION = "0.1"
MIN_COLS, MIN_ROWS = 60, 24
IMMEDIATE_ROWS = 3
MEASURE_MS = 1000  # a pause this long: the free memory is measured, which takes time on a large heap
IDLE_MS = 30_000  # and this long: the recovery copy is written
RECOVERY = ".~r"
UNTITLED = "untitled.py"


def exists(path):
    try:
        os.stat(path)
        return True
    except OSError:
        return False


class Stage:
    """What a program leaves in LVGL when it ends: screens, timers, objects on the terminal's
    screen. Hidden while Quick is on the display, shown again for the output, removed before
    the next run. Only what was not there before the run is touched."""

    def __init__(self, term):
        self.term = term
        self.before = None
        self.paused, self.hidden, self.screen = [], [], None

    def layers(self):
        import lvgl as lv

        return [self.term.screen, lv.layer_top(), lv.layer_sys(), lv.layer_bottom()]

    def timers(self):
        import lvgl as lv

        probe = lv.timer_create(lambda t: None, 100000, None)  # the newest: the head of the list
        found, t = [], probe.get_next()
        while t:
            found.append(t)
            t = t.get_next()
        probe.delete()
        return found

    def screens(self):
        """{address: screen} of the display; the binding has no call for it."""
        import lvgl as lv
        import struct
        import uctypes

        d = lv.display_get_default()
        n = d.screen_cnt
        at = struct.unpack("%dP" % n, bytes(d.screens.__dereference__(struct.calcsize("P") * n)))
        return {p: lv.obj.__cast__(uctypes.bytearray_at(p, 1)) for p in at}

    def children(self, o):
        return [o.get_child(i) for i in range(o.get_child_count())]

    def mark(self):
        """Before a run."""
        self.terminal = self.term.screen
        self.before = self.timers(), set(self.screens()), [self.children(o) for o in self.layers()]
        self.paused, self.hidden, self.screen = [], [], None

    def new(self):
        """The program's timers, screens and objects that still exist: asked every time, as
        a timer or an object may have ended by itself."""
        timers, screens, children = self.before
        layers = self.layers()
        if self.term.screen is not self.terminal:  # the program deleted it: built again, all ours
            layers, children = layers[1:], children[1:]
            screens = set(p for p, o in self.screens().items() if p in screens or o == self.term.screen)
        return ([t for t in self.timers() if t not in timers],
                [o for p, o in self.screens().items() if p not in screens],
                [c for o, old in zip(layers, children) for c in self.children(o) if c not in old])

    def park(self):
        """The terminal back on the display, the program's things out of the way."""
        import lvgl as lv

        active = lv.screen_active()
        try:
            ours = active == self.term.screen
        except Exception:  # the program deleted the terminal's screen: show() builds it again
            ours = False
        if not ours:
            self.screen = active
            self.term.show()
        timers, _, objects = self.new()
        for t in timers:
            if not t.get_paused():
                t.pause()
                self.paused.append(t)
        for o in objects:
            if not o.has_flag(lv.obj.FLAG.HIDDEN):
                o.add_flag(lv.obj.FLAG.HIDDEN)
                self.hidden.append(o)

    def show(self):
        """The display as the program left it."""
        import lvgl as lv

        timers, screens, objects = self.new()
        for o in objects:
            if o in self.hidden:
                o.remove_flag(lv.obj.FLAG.HIDDEN)
        for t in timers:
            if t in self.paused:
                t.resume()
        if self.screen is not None and self.screen in screens:
            lv.screen_load(self.screen)
        self.paused, self.hidden, self.screen = [], [], None  # park() lists them again

    def remove(self):
        if self.before is None:
            return
        self.term.show()  # first: the program's screen may be the active one
        timers, screens, objects = self.new()
        for t in timers:
            t.delete()
        for o in objects + screens:
            o.delete()
        self.before = None


class Catch(io.IOBase):
    """In the place of the terminal: what is printed goes to a list."""

    def __init__(self, parts):
        self.parts = parts

    def write(self, buf):
        self.parts.append(bytes(buf).decode())
        return len(buf)

    def readinto(self, buf):
        return None

    def ioctl(self, op, arg):
        return 0


def one_line(e):
    """An exception as the last line of its traceback."""
    return ("%s: %s" % (type(e).__name__, e)).rstrip(": ")


def fold(text, width):
    """text in rows of at most width characters, broken at the spaces."""
    rows = []
    while len(text) > width:
        i = text.rfind(" ", 0, width + 1)
        if i < 1:
            i = width
        rows.append(text[:i])
        text = text[i:].lstrip()
    return rows + [text]


def word_at(line, x):
    """The name at x in a line, with what comes before its dots: "b.get_width", or ""."""
    part = lambda c: c.isalpha() or c.isdigit() or c == "_"
    b = x
    while b < len(line) and part(line[b]):
        b += 1
    a = x
    while a > 0 and (part(line[a - 1]) or line[a - 1] == "."):
        a -= 1
    word = line[a:b].strip(".")
    return word if word and not word[0].isdigit() else ""


class Quick(edit.Editor):
    def __init__(self, path, term, ascii=False):
        super().__init__(None, term)
        self.screen = tui.Screen(self.cols, self.rows, self.send, ascii)
        self.ui = tui.UI(self.screen, self.read_key)
        self.immediate = True
        self.uncopied = False  # changes that are not in the recovery copy
        self.free = None  # the free memory in the status bar, None: to measure
        self.stage = Stage(self.term) if hasattr(self.term, "screen") else None
        self.names = None  # the names of the last program run, and of the Immediate window
        self.has_run = False
        self.in_immediate = False  # where the keys go
        self.typed = tui.Field(0, 0, self.cols - 6)
        self.said = []  # the lines of the Immediate window, over the one being typed
        self.back_rows = 0  # how far it is scrolled back
        self.asked, self.recall = [], 0  # its history
        self.modules = None  # the modules there were before the first run
        self.added_path = None
        has_clip = lambda: bool(self.clip)
        has_run = lambda: self.has_run
        self.menus = [
            ("&File", [("&New", "", self.new), ("&Open...", "^O", self.open), ("&Save", "^S", self.save),
                       ("Save &as...", "", self.save_as), None, ("E&xit", "^Q", self.quit)]),
            ("&Edit", [("&Undo", "^Z", self.undo, lambda: bool(self.undo_stack)),
                       ("&Redo", "^Y", self.redo, lambda: bool(self.redo_stack)), None,
                       ("Cu&t line", "^X", self.cut_line), ("&Copy line", "^C", self.copy_line),
                       ("&Paste", "^V", self.paste, has_clip)]),
            ("&Search", [("&Find...", "^F", self.find), ("Find &next", "^N", self.find_next),
                         ("&Replace...", "^R", self.replace), ("&Go to line...", "^G", self.go_to_line)]),
            ("&Run", [("&Run", "F5", self.start), ("&Check syntax", "", self.check)]),
            ("&View", [("&Output", "F4", self.show_output, has_run), ("&Line numbers", "^L", self.toggle_numbers),
                       ("&Immediate", "F6", self.switch_window),
                       ("&Hide or show Immediate", "", self.toggle_immediate)]),
            ("&Help", [("&Word at the cursor", "F1", self.help_word), ("&Keys", "", self.help_keys),
                       ("&About...", "", self.about)]),
        ]
        self.bar = tui.MenuBar(self.ui, self.menus)
        self.layout()
        if path:
            self.open_file(path)

    # ---- Screen ----

    def layout(self):
        """The frames; the text area inside them. Called again when a window comes or goes."""
        below = IMMEDIATE_ROWS + 1 if self.immediate else 0
        # The frame's sides are the same in every row: the terminal may scroll them with the text.
        self.place(3, 2, self.cols - 2, self.rows - 4 - below, scroll_rows=True)

    def scroll_area(self, out, d):
        self.screen.scroll(self.text_top, self.text_top + self.height - 1, d)
        self.shown_bar = None  # the scroll bar moved with the rows

    def draw_row(self, out, r, i):
        s, row = self.screen, self.text_top + r
        if i is None:
            s.text(row, self.text_left, "", tui.TEXT, self.width)
            return
        g = self.gutter()
        if g:
            s.text(row, self.text_left, "%5d " % (i + 1), tui.FRAME)
        line = edit.printable(edit.expand(self.lines[i])[self.left : self.left + self.width - g])
        s.text(row, self.text_left + g, line, tui.TEXT, self.width - g)

    def draw_frames(self):
        s = self.screen
        title = (self.path or UNTITLED) + (" *" if self.dirty else "")
        if title != self.shown_title:
            if self.shown_title is None:
                self.bar.draw()
                s.frame(2, 1, self.rows - 2, self.cols)
                self.shown_bar = None  # it is on the frame's right side
                if self.immediate:
                    s.divider(self.text_top + self.height, 1, self.cols, title="Immediate",
                              title_style=tui.BAR_ON if self.in_immediate else tui.TITLE)
            s.text(2, 1, "┌" + "─" * (self.cols - 2) + "┐", tui.FRAME)
            shown = " %s " % title[-(self.cols - 8) :]
            s.text(2, 1 + (self.cols - len(shown)) // 2, shown, tui.TITLE)
            self.shown_title = title
        bar = self.top, len(self.lines)
        if bar != self.shown_bar:
            self.shown_bar = bar
            s.scroll_bar(self.text_top, self.cols, self.height, self.top, self.height, len(self.lines))

    def draw_immediate(self):
        """The last lines, then the one being typed; the cursor's place in it."""
        s, f = self.screen, self.typed
        top, width = self.text_top + self.height + 1, self.cols - 2
        room = width - 5
        first = max(0, f.pos - room)
        lines = self.said + [">>> " + edit.printable(f.value[first : first + room])]
        end = len(lines) - self.back_rows
        shown = lines[max(0, end - IMMEDIATE_ROWS) : end]
        for r in range(IMMEDIATE_ROWS):
            s.text(top + r, 2, shown[r] if r < len(shown) else "", tui.TEXT, width)
        return None if self.back_rows else (top + len(shown) - 1, 6 + f.pos - first)

    def draw_status(self):
        left = " Ln %d  Col %d  " % (self.y + 1, self.x + 1)
        right = "  F1 Help  F10 Menu  %7s " % ("" if self.free is None else "%dK free" % (self.free // 1024))
        text = self.prompt if self.prompt is not None else self.message
        room = self.cols - len(left)
        if len(text) > room - len(right):  # a long message takes the place of the keys
            right = ""
        middle = edit.printable(text)[: room - len(right)]
        self.screen.text(self.rows, 1, left + middle + " " * (room - len(middle) - len(right)) + right, tui.BAR)

    def refresh(self):
        self.follow_cursor()
        self.draw_text(None)
        self.draw_frames()
        self.draw_status()
        place = self.draw_immediate() if self.immediate else None
        self.screen.cursor = place if self.in_immediate else self.cursor_place()
        self.screen.flush()

    def forget_screen(self):
        super().forget_screen()
        self.shown_title = None

    def measure(self):
        gc.collect()
        self.free = gc.mem_free()

    # ---- Keys ----

    def key(self):
        while True:
            if not self.pushed and not self.waiting():
                self.refresh()
                if self.free is None and not self.waiting(MEASURE_MS):
                    self.measure()
                    self.refresh()
                if self.uncopied and self.dirty and not self.waiting(IDLE_MS):
                    self.write_recovery()
                    self.refresh()
            k = self.read_key()
            if k:
                return k

    def handle(self, k):
        menu = self.bar.find(k)
        if k == edit.ESC or k == "f10" or menu is not None:
            self.refresh()
            command = self.bar.run(menu)
            if command:
                self.run_command(command)
        elif k == "\x0f":  # Ctrl-O
            self.open()
        elif k == "f1":
            self.help_word()
        elif k == "f5":
            self.start()
        elif k == "f4":
            if self.has_run:
                self.show_output()
            else:
                self.message = "No program has run yet: F5"
        elif k == "f6":
            self.switch_window()
        elif self.in_immediate and self.immediate_key(k):
            pass
        else:
            super().handle(k)

    def run_command(self, command):
        """A command of the menus, as its key would do it."""
        if command not in (self.cut_line, self.copy_line):
            self.collecting = False
        command()
        self.want = self.x

    def undo(self):
        self.swap_state(self.undo_stack, self.redo_stack, "Nothing to undo")

    def redo(self):
        self.swap_state(self.redo_stack, self.undo_stack, "Nothing to redo")

    def edit(self, what):
        super().edit(what)
        self.uncopied = True

    def swap_state(self, source, target, empty):
        if source:
            self.uncopied = True
        super().swap_state(source, target, empty)

    def new_line(self):
        pasting = self.waiting()
        super().new_line()
        before = self.lines[self.y - 1].strip()
        if not pasting and before.endswith(":") and not before.startswith("#"):
            self.lines[self.y] = " " * edit.TAB + self.lines[self.y]
            self.x += edit.TAB

    # ---- Questions ----

    def ask(self, question, text=""):
        """The questions of edit.py, in a dialog."""
        self.refresh()
        answer = self.ui.ask(question.rstrip(": "), question, text)
        if answer is None:
            self.message = "Cancelled"
        return answer

    def keep_changes(self):
        """Before the text goes away. True to go on: saved, or not wanted."""
        if not self.dirty:
            return True
        self.refresh()
        name = self.path or UNTITLED
        answer = self.ui.message("Changes", "Save the changes to %s?" % name[-(self.cols - 34) :], ("Yes", "No", "Cancel"))
        if answer == 0:
            return self.save()
        if answer == 1:
            self.drop_recovery()
            return True
        return False

    # ---- Files ----

    def folder(self):
        path = tui.join_path(os.getcwd(), self.path or UNTITLED)
        return path[: path.rfind("/")] or "/"

    def new(self):
        if self.keep_changes():
            self.set_text(None, [""])

    def set_text(self, path, lines):
        self.path, self.lines = path, lines
        self.y = self.x = self.want = self.top = self.left = 0
        self.crlf = self.dirty = self.uncopied = False
        self.undo_stack, self.redo_stack, self.last_edit = [], [], None
        self.forget_screen()
        self.free = None

    def open(self):
        if self.keep_changes():
            self.refresh()
            path = self.ui.pick_file("Open", os, self.folder())
            if path:
                self.open_file(path)

    def open_file(self, path):
        """The file, or a new one of that name. One that cannot be read leaves the text as it is."""
        old = self.path, self.lines, self.crlf
        try:
            self.lines, self.crlf = [""], False
            self.load(path)
            lines, crlf, message = self.lines, self.crlf, self.message
        except (ValueError, OSError):
            self.path, self.lines, self.crlf = old
            raise
        self.set_text(path, lines)
        self.crlf, self.message = crlf, message
        self.offer_recovery()

    def save(self):
        if not self.path:
            return self.save_as()
        saved = super().save()
        self.drop_recovery()
        self.free = None
        return saved

    def save_as(self):
        self.refresh()
        name = self.path or UNTITLED
        path = self.ui.pick_file("Save as", os, self.folder(), name[name.rfind("/") + 1 :])
        if not path:
            return False
        if path != tui.join_path(os.getcwd(), self.path or "") and exists(path):
            if self.ui.message("Save as", "%s exists.\nReplace it?" % path[-(self.cols - 20) :], ("Yes", "No")) != 0:
                return False
        self.drop_recovery()
        old, self.path = self.path, path
        try:
            return self.save()
        except OSError:
            self.path, self.uncopied = old, True
            raise

    def quit(self):
        if self.keep_changes():
            self.done = True

    # ---- The recovery copy ----

    def recovery_path(self):
        return (self.path or UNTITLED) + RECOVERY

    def write_recovery(self):
        self.uncopied = False  # also when it fails: not again at every pause
        try:
            with open(self.recovery_path(), "wb") as f:
                for line in self.lines:
                    f.write(line.encode())
                    f.write(b"\n")
        except OSError:
            self.message = "No recovery copy: the disk is full or read-only"

    def drop_recovery(self):
        self.uncopied = False
        try:
            os.remove(self.recovery_path())
        except OSError:
            pass

    def offer_recovery(self):
        """At the start and when a file is opened: the changes a reset left behind."""
        path = self.recovery_path()
        if not exists(path):
            return
        self.refresh()
        answer = self.ui.message("Recovery", "Changes that were not saved were found.\nUse them?", ("Yes", "No"))
        if answer == 1:
            self.drop_recovery()
        if answer != 0:
            return
        with open(path, "rb") as f:
            lines = f.read().decode().split("\n")
        self.edit(None)  # one undo gives the file back
        self.lines = lines[:-1] or [""]
        self.uncopied = False
        self.message = "Recovered: Save to keep the changes"

    # ---- Run ----

    def run(self):
        while not self.done:
            try:
                super().run()
            except KeyboardInterrupt:  # one that landed late, after the program had ended
                self.prompt = None
                self.screen.invalidate()
                self.forget_screen()

    def output_screen(self, on):
        """The terminal's main screen, where programs write, or back to the windows."""
        if on:
            self.send("\x1b[0m\x1b[?1049l\x1b[?25h")
        else:
            self.send("\x1b[?1049h\x1b[0m\x1b[2J")
            self.screen.invalidate()
            self.forget_screen()

    def wait_key(self):
        """Any key, with the program's own screen shown too: the home gives a Bluetooth keyboard's
        text to the terminal only while the terminal is shown, or while it wants keys."""
        if self.term:
            self.term.wants_keys = True
        try:
            while not self.read_key():
                pass
        finally:
            if self.term:
                self.term.wants_keys = False

    def start(self):
        """F5: the text as it is, saved or not, in this session."""
        import shell

        if shell.term is None:
            shell.term = self.term  # its print() looks there for a Ctrl-C
        if self.dirty:
            self.write_recovery()  # a program can stop or restart the board
        self.clear_run()
        if self.modules is None:
            self.modules = set(sys.modules)
        path = self.path or UNTITLED
        self.added_path = path[: path.rfind("/")] or "/" if "/" in path else ""
        sys.path.insert(0, self.added_path)  # a program finds the modules beside it
        code = "\n".join(self.lines) + "\n"
        self.names, self.has_run = {}, True
        self.output_screen(True)
        if self.stage:
            self.stage.mark()
        error = self.breakable(lambda: shell.run_code(code, path, [], self.names))
        if error is None:
            print("\n[%s has ended: press a key]" % path)
            self.wait_key()
        elif isinstance(error, KeyboardInterrupt):
            print("^C")
        else:
            sys.print_exception(error)
        self.back()
        if error is not None:
            self.go_to_error(error, True)

    def breakable(self, f):
        """f() with Ctrl-C stopping it: the exception it returns or raises, or None."""
        try:
            try:
                micropython.kbd_intr(3)
                error = f()
            finally:
                micropython.kbd_intr(-1)  # Ctrl-C is a key again
        except SystemExit:
            error = None
        except (Exception, KeyboardInterrupt) as e:
            error = e
        if self.term and hasattr(self.term, "interrupted"):
            self.term.interrupted = False
        return error

    def back(self):
        if self.stage:
            self.stage.park()
        self.output_screen(False)
        self.free = None

    def show_output(self):
        self.output_screen(True)
        if self.stage:
            self.stage.show()
        self.wait_key()
        self.back()

    def clear_run(self):
        """What the last program left: its LVGL things, its names, the modules it imported
        from files, which may have changed since."""
        if self.stage:
            self.stage.remove()
        self.names, self.has_run = None, False
        if self.added_path in sys.path:
            sys.path.remove(self.added_path)
        self.added_path = None
        for name in list(sys.modules):
            if self.modules is not None and name not in self.modules:
                f = getattr(sys.modules[name], "__file__", None)
                if f and exists(f):  # a frozen one, such as the display's driver, stays
                    del sys.modules[name]
        gc.collect()

    def go_to_error(self, e, ran=False):
        """The cursor on the line of this file where e was raised, the message in a window and in
        the bar; ran: the output screen has the traceback. Ctrl-C needs no window."""
        self.in_immediate = False
        self.shown_title = None
        text = io.StringIO()
        sys.print_exception(e, text)
        places = []  # (file, line), the innermost last
        for part in text.getvalue().split("\n"):
            i, j = part.find('File "'), part.rfind('", line ')
            if 0 <= i < j:
                digits = part[j + 8 :].split(",")[0]
                if digits.isdigit():
                    places.append((part[i + 6 : j], int(digits)))
        mine = self.path or UNTITLED
        line = None
        for name, n in places:
            if name == mine:
                line = n
        if isinstance(e, KeyboardInterrupt):
            what = "Stopped here" if line else "Stopped"
        else:
            what = one_line(e)
            if places and places[-1][0] != mine:
                what += " (%s, line %d)" % places[-1]
        if line is not None:
            self.y = max(0, min(len(self.lines), line) - 1)
            self.x = self.want = 0
        self.message = what
        if isinstance(e, KeyboardInterrupt):
            return
        title = "Error in line %d" % (self.y + 1) if line else "Error"  # a missing ) is found after the end
        buttons, keys = (("OK", "F4 Output"), {"f4": 1}) if ran else (("OK",), None)
        try:
            self.refresh()
            rows = fold(edit.printable(what.replace("\n", " ")), min(self.cols - 8, 60))[:6]
            answer = self.ui.message(title, "\n".join(rows), buttons, keys, self.cursor_place()[0])
        except MemoryError:  # the program's things still fill it: the bar has the message
            self.screen.invalidate()
            self.forget_screen()
            answer = None
        if answer == 1:
            self.show_output()

    # ---- The Immediate window ----

    def switch_window(self):
        """F6: the keys go to the other window."""
        if not self.immediate:
            self.toggle_immediate()
            self.in_immediate = False
        self.in_immediate = not self.in_immediate
        self.shown_title = None  # the title that is lit changes
        self.collecting = False

    def immediate_key(self, k):
        """True for a key of the Immediate window; the others do what they do in the text."""
        f = self.typed
        if k in edit.ENTER:
            line, f.value, f.pos = f.value.strip(), "", 0
            self.back_rows = 0
            self.say(">>> " + line)
            if line:
                if not self.asked or self.asked[-1] != line:
                    self.asked = self.asked[-29:] + [line]
                self.execute(line)
            self.recall = len(self.asked)
        elif k == "up" or k == "down":
            self.recall = max(0, min(len(self.asked), self.recall + (1 if k == "down" else -1)))
            f.value = self.asked[self.recall] if self.recall < len(self.asked) else ""
            f.pos = len(f.value)
        elif k == "pgup" or k == "pgdn":
            step = IMMEDIATE_ROWS if k == "pgup" else -IMMEDIATE_ROWS
            self.back_rows = max(0, min(len(self.said) + 1 - IMMEDIATE_ROWS, self.back_rows + step))
            return True
        elif k == "\x03":  # Ctrl-C drops the line
            f.value, f.pos = "", 0
        elif k == "\t":
            for _ in range(edit.TAB):
                f.key(" ")
        elif not f.key(k):
            return False
        self.back_rows = 0
        return True

    def say(self, text):
        """Text in the Immediate window, long lines on more rows, the last 200 rows kept."""
        width = self.cols - 2
        for line in text.split("\n"):
            line = edit.printable(edit.expand(line))
            while True:
                self.said.append(line[:width])
                line = line[width:]
                if not line:
                    break
        self.said = self.said[-200:]

    def execute(self, line):
        """A line with the names of the last program; an expression says its value."""
        if self.names is None:
            self.names = {"__name__": "__main__"}
            if self.stage:
                self.stage.mark()
        names, parts = self.names, []

        def show(*args, sep=" ", end="\n", file=None):
            (file.write if file else parts.append)(sep.join([str(a) for a in args]) + end)

        def value(x):  # what the REPL's own mode calls for each expression
            if x is not None:
                names["_"] = x
                show(repr(x))

        def go():
            exec(compile(line, "Immediate", "single"), names)

        printed = names.get("print")
        names["print"], names["__repl_print__"] = show, value
        catch = self.term and hasattr(os, "dupterm")  # help() and the like print past show()
        if catch:
            terminal = os.dupterm(Catch(parts))
        try:
            error = self.breakable(go)
        finally:
            if catch:
                os.dupterm(terminal)
            names.pop("print", None)
            names.pop("__repl_print__", None)
            if printed:
                names["print"] = printed
        text = "".join(parts[-400:]).replace("\r", "")
        if text:
            self.say(text[:-1] if text.endswith("\n") else text)
        if error is not None:
            self.say("^C" if isinstance(error, KeyboardInterrupt) else one_line(error))
        if self.stage:
            self.stage.park()  # what the line made is not to cover the windows
        if not self.term:
            self.screen.invalidate()  # it may have written over them
        self.free = None

    # ---- View, Help ----

    def toggle_numbers(self):
        self.numbers = not self.numbers
        self.left = 0
        self.forget_screen()

    def toggle_immediate(self):
        self.immediate = not self.immediate
        self.in_immediate = False
        self.layout()

    def check(self):
        """Compiles the text without running it; the cursor goes to the line that is wrong."""
        try:
            compile("\n".join(self.lines) + "\n", self.path or UNTITLED, "exec")
            self.message = "No syntax errors"
        except SyntaxError as e:
            self.go_to_error(e)

    def find_name(self, word):
        """(True, the object) that a name of the text stands for, or (False, None): from the
        last run, the text's imports, the builtins. A module that is a file is not imported
        for this: it would run."""
        import builtins

        path = word.split(".")
        root = path[0]
        if self.names and root in self.names:
            o = self.names[root]
        elif hasattr(builtins, root):
            o = getattr(builtins, root)
        else:
            module = root
            for line in self.lines:
                w = line.split()
                if len(w) == 4 and w[0] == "import" and w[2] == "as" and w[3] == root:
                    module = w[1]
            o = sys.modules.get(module)
            if o is None:
                near = self.folder().rstrip("/") + "/" + module
                if exists(near + ".py") or exists(near + ".mpy") or exists(near):
                    return False, None
                try:
                    o = __import__(module)
                except Exception:
                    return False, None
        for name in path[1:]:
            try:
                o = getattr(o, name)
            except AttributeError:
                return False, None
        return True, o

    def help_word(self):
        """F1: what the name at the cursor is and what it has, from the live objects."""
        if self.in_immediate:
            word = word_at(self.typed.value, self.typed.pos)
        else:
            word = word_at(self.lines[self.y], self.x)
        if not word:
            self.help_keys()
            return
        self.refresh()
        trail = [word]
        while trail:
            word = trail[-1]
            found, o = self.find_name(word)
            if not found:
                self.message = "%s is not known yet: F5 runs the program" % word
                return
            kind = type(o).__name__
            text = "%s: %s" % (word, kind)
            if isinstance(o, (int, float, str, bytes, bool, list, tuple, dict)):
                text += "\n= " + edit.printable(repr(o))
            names = sorted([n for n in dir(o) if not n.startswith("__")])
            if not names:
                self.ui.message("Help", "\n".join([s[: self.cols - 8] for s in text.split("\n")]))
                trail.pop()
                continue
            name = self.ui.pick("Help", text + "\nEnter: more on a name    Esc: back", names)
            if name is None:
                trail.pop()
            else:
                trail.append(word + "." + name)

    def help_keys(self):
        """The keys, from the menus, and those of the text."""
        self.refresh()
        keys = [(it[1], tui.label(it[0])[0].rstrip(".")) for _, items in self.menus for it in items if it and it[1]]
        cells = ["%-4s%-14s" % k for k in keys]
        n = (len(cells) + 1) // 2
        rows = [cells[i] + (cells[i + n] if i + n < len(cells) else "") for i in range(n)]
        self.ui.message("Keys", "\n".join(rows + ["", "Esc or F10: menus    Alt+letter: a menu", "^X or ^C again: one more line"]))

    def about(self):
        self.refresh()
        self.ui.message("About", "Copper and Code Quick %s\nAn editor for MicroPython on the board\n\n"
                        "MIT License, (c) 2026 Nunzio Raciti" % VERSION)


def main(path=None, ascii=False):
    term = edit.terminal()
    if term and (term.cols < MIN_COLS or term.rows < MIN_ROWS):
        print("Quick needs a terminal of %d columns and %d rows: use edit" % (MIN_COLS, MIN_ROWS))
        return
    quick = Quick(None, term, ascii)
    micropython.kbd_intr(-1)  # Ctrl-C is a key here
    quick.send("\x1b[?1049h\x1b[0m\x1b[2J")
    try:
        try:
            if path:
                quick.open_file(path)
            else:
                quick.offer_recovery()
        except (ValueError, OSError) as e:
            quick.message = "Error: %s" % e
        quick.run()
        quick.clear_run()
    finally:
        quick.send("\x1b[0m\x1b[?25h\x1b[?1049l")
        micropython.kbd_intr(3)


def cli(args):
    """The shell's entry point, for quick.mpy: quick [--ascii] [file]."""
    files = [a for a in args if a != "--ascii"]
    main(files[0] if files else None, "--ascii" in args)


if __name__ == "__main__":
    cli(sys.argv[1:])
