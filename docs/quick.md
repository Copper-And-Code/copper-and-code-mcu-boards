# Copper and Code Quick

Write MicroPython on the board and run it there, without a computer: an editor in windows, in
the style of the DOS-era IDEs, on the terminal of the [shell](../examples/shell/). Type, press
F5, see it run; an error brings you back to its line; ask the running program's objects one line
at a time.

It needs a terminal of 60 columns and 24 rows or more: the 480x480 boards (60x30), the 1024x600
ones (128x37), or any terminal on the serial port. The keyboard is the one of the serial port,
or the Bluetooth one of a Copper and Code Link companion on the STM32H7_CORE V1.3 (firmware V13LINK).
On the RP2350-Touch-LCD-4 it needs the PSRAM: without it the terminal is 30x15, use `edit`.

## On the board

| File | Where |
|---|---|
| `examples/shell/ansiterm.py`, `ansifont.py`, `shell.py`, `tui.py` | `/lib` (`/sd/lib`) |
| `examples/shell/quick.py`, `edit.py` | `/bin` (`/sd/bin`) |

Then, in the shell: `quick hello.py`. The editor is the one of `edit.py`, so the two stay side by
side. Compiled with `mpy-cross`, `quick.mpy` and `edit.mpy` start sooner (no `.py` of the same
name beside them). In picocom and PuTTY the character set is UTF-8; `quick --ascii` draws the
frames with `+ - |` for a terminal that has no others.

## Keys

| | |
|---|---|
| Esc or F10; Alt+letter | the menus; one of them |
| F5 | run the text, saved or not |
| F4 | the output again, and what the program left on the display |
| F6 | to the Immediate window and back |
| F1 | what the name at the cursor is and what it has |
| Ctrl-S, Ctrl-O, Ctrl-Q | save, open, quit |
| Ctrl-F, Ctrl-N, Ctrl-R, Ctrl-G | find, next, replace, go to line |
| Ctrl-X, Ctrl-C, Ctrl-V | cut, copy, paste lines; again, one line more |
| Ctrl-Z, Ctrl-Y | undo, redo |
| Ctrl-L | line numbers |
| Tab, Shift+Tab, Enter, Esc | in a dialog: next, previous, the button, cancel |

Every command is in the menus too, for a keyboard without function keys. F12 is not used: the
[home](../examples/home/) keeps it for its menu.

## How a program runs

- In the same session as Quick, with names of its own, on the terminal's main screen. The
  modules it imports are looked for beside it first; those that are files are read again at
  each run.
- At the end a key goes back to the windows. After an error the cursor is on its line and a window
  says what it is: Enter closes it, F4 shows the whole traceback (F4 does it later too). Ctrl-C goes
  back at once, the cursor on the line where the program was.
- What it made in LVGL stays, hidden, with its timers paused, so that the Immediate window can
  still ask about it: `b.get_width()`. F4 shows it at work. It is deleted before the next run
  and when Quick ends.
- Run > Check syntax compiles without running.

In the Immediate window an expression says its value, as in the REPL; `_` is the last one. Up and
down recall lines, the page keys scroll, Ctrl-C drops a line or stops one that does not end.

## If the board restarts

Before a run, and at a pause of 30 seconds, a changed text is copied beside the file, as
`name.~r`. The next time the file is opened Quick offers it. The file itself changes only with
Save.

With the home on the board, a tap on the terminal opens the menu of apps and choosing one resets
the board: `{"home": {"terminal_tap": false}}` in `cac_settings.json` turns the tap off (see the
home's README).

## Limits

- No breakpoints and no stepping: MicroPython is built without `sys.settrace`.
- One file at a time.
- A program shares the memory and the session with Quick. Its LVGL objects and timers are cleaned
  up; pins, interrupts, threads, the backlight, a changed setting of a module are not. After a
  program that uses them, a reset gives a clean board.
- A name the program gives to an object of LVGL is no longer valid once the next run has
  deleted the object.
- An automatic collection of a large heap is a pause: 0.45 s on the STM32H7_CORE (28 MB), 0.08 s on
  the RP2350-Touch-LCD-4 with PSRAM.
