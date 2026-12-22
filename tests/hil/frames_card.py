# SPDX-License-Identifier: MIT
# The frame characters of the terminal (examples/shell/ansiterm.py, ansifont.EXTRA), by eye:
# every character of EXTRA, the VT100 line drawing set, two characters the font does not have,
# and a window with a scroll bar, a menu with its shadow and a double-framed dialog. Fits a
# terminal of 60x30 (480x480) and wider. Needs ansiterm.py and ansifont.py on the board (/lib).
#
#   mpremote run tests/hil/frames_card.py          the ESP32 boards, the RP2350
#   scripts/uart_run.py tests/hil/frames_card.py   the STM32 boards
#
# Look for: double lines drawn double, filled triangles (not arrows), half blocks, three
# shades, a check mark; frames with no gap between cells; "??" for the two unknown ones.
# The card stays on the display; the REPL is taken off it, `import os, ansiterm;
# os.dupterm(ansiterm.term)` gives it back.
import os

import ansiterm
import ansifont

t = ansiterm.term or ansiterm.start()
os.dupterm(None)  # the REPL's echo would draw over the card
W = min(60, t.cols)
BG, FR = "\x1b[48;5;236m\x1b[38;5;252m", "\x1b[48;5;236m\x1b[38;5;173m"
BAR, MENU, SHADE = "\x1b[48;5;173m\x1b[38;5;16m", "\x1b[48;5;252m\x1b[38;5;16m", "\x1b[48;5;234m\x1b[38;5;240m"


def at(row, col, text):
    return "\x1b[%d;%dH%s" % (row, col, text)


def title(text, left, right, line="─"):
    text = " %s " % text
    n = W - 2 - len(text)
    return left + line * (n // 2) + text + line * (n - n // 2) + right


extra = getattr(ansifont, "EXTRA", "")
out = ["\x1b[?25l" + BG + "\x1b[2J"]
out.append(at(1, 1, "Frame characters: %d in ansifont.EXTRA, %dx%d" % (len(extra), t.cols, t.rows)))
out.append(at(2, 1, " ".join(extra[:29])))
out.append(at(3, 1, " ".join(extra[29:])))
out.append(at(4, 1, "ESC(0: \x1b(0lqqwqqk x x tqqnqqu mqqvqqj a ~\x1b(B  é € -> ??"))
code = ["import lvgl as lv", "", "b = lv.button(lv.screen_active())", "b.center()",
        'lv.label(b).set_text("Hello")', ""]
y = 6
out.append(at(y, 1, BAR + (" File  Edit  Search  Run  View  Help" + " " * W)[:W]))
out.append(at(y + 1, 1, FR + title("hello.py", "┌", "┐")))
for i, (line, bar) in enumerate(zip(code, "▲█░░░▼")):
    out.append(at(y + 2 + i, 1, FR + "│" + BG + line + " " * (W - 2 - len(line)) + FR + bar))
out.append(at(y + 8, 1, FR + title("Immediate", "├", "┤")))
out.append(at(y + 9, 1, "│" + BG + ">>> b.get_width()" + " " * (W - 19) + FR + "│"))
out.append(at(y + 10, 1, "└" + "─" * (W - 2) + "┘"))
# a menu open over the window, with its shadow
menu = ["┌──────────────┐", "│ New          │", "│ Open...   ^O │", "│ Save      ^S │",
        "│ Save as...   │", "├──────────────┤", "│ Exit      ^Q │", "└──────────────┘"]
out.append(at(y, 2, "\x1b[48;5;16m\x1b[38;5;173m File " + BG))
for i, m in enumerate(menu):
    line = m if i != 3 else "│\x1b[48;5;173m" + m[1:-1] + MENU + "│"
    out.append(at(y + 1 + i, 2, MENU + line + SHADE + ("▒" if i else "")))
out.append(at(y + 1 + len(menu), 3, SHADE + "▒" * len(menu[0])))
# a dialog under it
dialog = ["╔═════════ Save as ══════════╗", "║                            ║",
          "║ File name: [hello.py_    ] ║", "║                            ║",
          "║   < OK >     < Cancel >    ║", "╚════════════════════════════╝"]
dy = y + 12
for i, d in enumerate(dialog):
    out.append(at(dy + i, 4, MENU + d + SHADE + ("▒" if i else "")))
out.append(at(dy + len(dialog), 5, SHADE + "▒" * len(dialog[0])))
out.append("\x1b[0m" + at(min(t.rows, dy + len(dialog) + 2), 1, "Double lines double, triangles filled, no gaps."))
t.text("".join(out))
