# Quick, phase Q2 (F5) on the STM32H7_CORE V1.3 (2026-12-22)

Branch `work/quick-windows`, files in RAM disks as in `quick-q1-V13.md`. Port `/dev/ttyACM1`,
serial `365C33563033`, firmware v1.29.0-patched 2026-12-19.

**Found here:** at `aac5f4e` a program run with F5 could not be stopped. Ctrl-C is a key in
the windows (`kbd_intr(-1)`) and was not given back to the program; an endless loop needed
the reset button (the owner's). Fixed in `8b8e216`, with a host test. All that follows on
Ctrl-C and errors is with the fix, after the reset.

- **Examples of the repo**, each 5 times in a row with F5 (at `aac5f4e`, one `gc.collect()`
  less): `hello`, `button`, `animation`, `snake`, `bricks`, `paddles`, `repeat`, `tictactoe`,
  `backlight`: 45/45, no error. After each clean-up no timer, screen or object left; heap
  lost from run 1 to run 5: 96 to 192 B. F5 and back: 1.1 to 1.6 s, the wait for the key
  apart, about half of it `gc.collect()`. Not run: `weather` (network, files),
  `c64_keyboard` (its keyboard).
  A first try gave `'module' object has no attribute 'px'`: the session was still the one of
  the home's Photo Frame app, whose own `ui.py` was first in `sys.path`.
- **Ctrl-C through the serial port**, at random moments, 10 times each: an endless loop
  10/10, a loop that prints 10/10, `time.sleep(5)` in a loop 10/10, a program that ends by
  itself at about the same moment 9 stopped and 1 ended. Quick alive every time, the cursor
  on the line that ran, the answer in 0.05-0.08 s (0.30 at most).
- **Errors**, line and message: `SyntaxError`, `NameError`, `ZeroDivisionError` inside a
  function, `ValueError` in an imported module (the line of the call, the module's named in
  the message), `MemoryError`, `TypeError` from an LVGL call: 6/6.
- **20 runs** of a small program: no heap lost from run 2 to run 20.
- **Recovery** (with the owner's consent to write in `/flash`): `/flash/quick_test.py`, never
  saved, run with F5, calls `machine.reset()`. After the restart its copy
  `/flash/quick_test.py.~r` holds the three lines; Quick offers it, the text comes back;
  leaving without saving removes the copy. `/flash` listed the same before and after.

Not done: an error in a callback after the program ended (visible on the output screen), and
the other boards.
