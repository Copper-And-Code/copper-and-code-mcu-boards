# Terminal, edit and shell of `work/shell-edit` on the RP2350-Touch-LCD-4 (2026-12-22)

Branch `work/shell-edit` (from `origin/main` `36b8e92`). Board: Waveshare RP2350-Touch-LCD-4
with PSRAM, native USB `/dev/ttyACM1`, serial `fb05bfd14aef915b`, firmware v1.29.0-patched
2026-12-19, 480x480, terminal 60x30. Its shell is in the flash (`/lib`, `/bin`; `ansiterm.py`,
`ansifont.py`, `edit.py`, `vi.py` as `origin/main`). Nothing was written there: the branch's
files went into two RAM disks, `/qlib` and `/qbin`, checked by size and CRC32.

## Frame characters

`tests/hil/frames_card.py`: 60x30, 44 characters. Photo by the owner,
`shell-edit-RP2350/frames-card.jpg` (cropped and turned): in the second row the double lines are
double, the triangles filled, frames with no gaps, `??` for the two unknown characters.

## edit, old (`/bin/edit.py`) against new (`/qbin/edit.py`), 500 lines, medians (worst)

| | old | new |
|---|---|---|
| the whole screen | 307.4 ms (324.2) | 318.3 (336.2) |
| one key | 25.1 (35.7) | 25.8 (27.5) |
| down on the last row | 83.4 (83.9) | 84.2 (84.7) |

The same screen, cell by cell; End on a line of 200 characters shows its last 29 with the new
one, still the first 60 with the old one.

## Ctrl-C

The shell of the branch from RAM, the official tests with `/shell.py` replaced by
`/qlib/shell.py`, the editors from `/qbin`.

| test | result |
|---|---|
| editors, `.py`, 15 repetitions, first run | 74/75, **FAILED**: a traceback in `vi-startup` 12 (`editor-ctrlc-RP2350-shell-edit.txt`) |
| shell, 30 repetitions, first run | 120/120 stopped, **FAILED**: 3 tracebacks in `edge` (`shell-ctrlc-RP2350-shell-edit.txt`) |
| editors, `.py`, on the board just reset | 74/75, **FAILED**: the same case, `vi-startup` 12 (`...-shell-edit-2.txt`) |
| shell, after it | `long`, `line`, `edge` 90/90; `output` **FAILED** at the 5th: a Ctrl-C lost, `cat` went on (`...-shell-edit-2.txt`) |
| editors, `.mpy`, on the board just reset | 75/75, OK (`editor-ctrlc-RP2350-shell-edit-mpy.txt`) |

**One cause for all of them, and it is not in this branch.** Every time the same traceback:

    Traceback (most recent call last):
      File "display_driver.py", line 122, in _tick
    KeyboardInterrupt:

`display_driver.py` is frozen in the firmware (`python/display_driver.py`, not touched here);
its `_tick` runs every 5 ms whatever the program. MicroPython leaves a `try` by dropping its
handler first and looking for a pending Ctrl-C after (`MP_BC_POP_EXCEPT_JUMP` in `py/vm.c`):
one that is pending in that instant is raised outside the handler, printed, and **lost** to
the program. Line 122 is the last of that `try`.

*Corrected the same evening:* there is a second place, and it gives the same line 122. With the
schedule queue full, `schedule()` raises `RuntimeError`, and the comparison of
`except RuntimeError` is a jump too, already outside the `try`. Reproduced on the unix port with a
Ctrl-C pending at each point; it fits better with where it happened, at the end of a long
compilation. Which of the two it was on the board is not known.

**With the old files too.** `vi-startup` 12 is always the same delay, 0.103 s after `vi` is
entered, while MicroPython compiles it: aimed there (0.060 to 0.150 s, steps of 5 ms, twice),
each time on the board just reset:

| shell, terminal and `vi` | Ctrl-C | tracebacks |
|---|---|---|
| of the board's flash (`ansiterm.py`, `vi.py` as `origin/main`) | 36 | **2** (at 0.100 and 0.145 s), line 122 |
| of this branch | 36 | 0 |

Elsewhere it is rare: none in 560 Ctrl-C with the old files and 560 with the new ones (the
shell just after a reset, `sleep 0.3` stopped halfway or at its end, in turns), none in 1 975
against the driver alone. On the STM32H7_CORE V1.3 (`shell-edit-V13.md`) the tests found none.

For who repeats this: each new start of the shell in one session keeps the terminal of the one
before (460 KB here); after some fifteen the heap is full and the shell does not start.
