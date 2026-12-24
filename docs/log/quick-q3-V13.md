# Quick, phase Q3 (Immediate, F1) on the STM32H7_CORE V1.3 (2026-12-22)

Branch `work/quick-windows`, files in RAM disks as in `quick-q1-V13.md`, port `/dev/ttyACM1`,
serial `365C33563033`. Nothing written to `/sd` or `/flash`.

**The demonstration of the plan, through the serial port with real keys:** the five lines typed
(the button "Hello"), F5, a key, F6, then in the Immediate window:

| line | what the window says |
|---|---|
| `b.get_width()` | `77` |
| `help(b)` | `object lvgl button is of type button` (printed past `print()`, caught on `os.dupterm()`) |
| `while True: pass`, then Ctrl-C | `^C` |
| `import time; time.sleep(9)`, then Ctrl-C | `^C` |
| `b.set_width(200); b.update_layout(); b.get_width()` | `200` |
| `print('a', 1); nope` | `a 1`, `NameError: name 'nope' isn't defined` |

A line takes 55-61 ms, the clean-up of LVGL included. The terminal is back on `os.dupterm()`
afterwards.

**F1**, names listed and time before the window: `lv` 640 (0.54 s), `lv.button` 602 (0.26 s),
an object `b` 602 (0.23 s), a timer 20 and `lv.display_get_default()` 133 (0.02-0.03 s), a
string, `time`, `display_driver`; a function has none; an unknown name gives a message.

**An error in a callback after the program ended** (left from Q2): a timer that divides by
zero, twice: both tracebacks on the output screen with file and line, Quick goes on.
