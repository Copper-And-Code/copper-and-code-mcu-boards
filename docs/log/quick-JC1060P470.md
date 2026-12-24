# Quick on the JC1060P470C-I-W-Y (2026-12-23)

Branch `work/quick-windows` at `1ac0ae1`, in RAM disks (`/qlib`, `/qbin`), nothing written to the flash. MAC
`80:F1:B2:D8:28:D0`, USB Serial/JTAG, firmware v1.29.0-patched 2026-12-22 (the driver of v0.1.17), terminal 128x37.

**Heap and start**, after a soft reset:

| module | `.py`: load, heap kept, used while loading | `.mpy` |
|---|---|---|
| `edit` | 278 ms, 14.3 KB, 72 KB | 153 ms, 14.9 KB, 37 KB |
| `tui` | 150 ms, 13.7 KB, 84 KB | 17 ms, 13.7 KB, 39 KB |
| `quick` | 262 ms, 20.4 KB, 100 KB | 87 ms, 20.7 KB, 53 KB |
| together | **0.69 s**, 48 KB | **0.26 s**, 49 KB |

The object 23.2 KB (a larger screen than the 60x30 ones: 11.4 KB there), a text of 500 lines 40 KB, the alternate screen
1.19 MB; 24.6 MB free with all of it loaded.

**Time**, 500 lines, medians (worst) in ms, display running, no pause between keys: a menu opened and closed 111.7
(232.7), a dialog 79.7 (101.3), the file picker on `/` 285.4 (427.3), the whole screen 284.1 (299.8), one key 14.3 (128.5),
page down 164.0 (273.3), down on the last row 142.7 (149.4). `edit`: the whole screen 158.8, one key 11.5, page down 143.1.

**F5**: `hello`, `button`, `animation`, `snake`, `bricks`, `paddles`, `repeat`, `tictactoe`, `backlight`, 5 times each:
45/45, nothing left after each clean-up, 96 to 192 B of heap from run 1 to run 5, F5 and back 0.65 to 0.94 s.

**Ctrl-C** at random moments: an endless loop, a loop that prints, `sleep` in a loop, a program near its end: 10/10 each,
0.06 s, 0.10 at most.

**The demonstration of the plan, the keys sent one by one through the serial port:** the five lines typed, Ctrl-S, F5, a key,
F6, then in the Immediate window:

| line | what the window says |
|---|---|
| `b.get_width()` | `77` |
| `help(b)` | `object lvgl button is of type button` |
| `while True: pass`, then Ctrl-C | `^C` |
| `import time; time.sleep(9)`, then Ctrl-C | `^C` |
| `b.set_width(300); b.update_layout(); b.get_width()` | `300` |
| `print('a', 1); nope` | `a 1`, `NameError: name 'nope' isn't defined` |
| `_ + 1` | `301` |

A line takes 37-46 ms.

**F1**, names listed and time before the window: `lv` 640 (0.25 s), `lv.button` 602 (0.24 s), the object `b` 602 (0.24 s), `time` 13,
`display_driver` 44 (0.02-0.04 s); a function has none; an unknown name opens no window.

**The official Ctrl-C tests**, the shell, its editors and the faster terminal of the branch, files in RAM: editors, `.mpy`, 75/75
(`editor-ctrlc-JC1060P470-fast-terminal.txt`); shell 120/120, no traceback, `output` 0.34 s on average and 0.60 at most
(`shell-ctrlc-JC1060P470-fast-terminal.txt`). The 144 files of the board have the same sha256 before and after.

Not done: Quick by hand, the display by eye, a card (`/sd`).
