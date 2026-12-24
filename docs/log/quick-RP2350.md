# Quick on the RP2350-Touch-LCD-4 with PSRAM (2026-12-22)

Branch `work/quick-windows`, in RAM disks (`/qlib`, `/qbin`), nothing written to the flash.
Native USB, serial `fb05bfd14aef915b`, firmware v1.29.0-patched 2026-12-19, terminal 60x30.

**Heap and start**, on the board just reset, 6.5 MB free with the terminal up:

| module | `.py`: load, heap kept, used while loading | `.mpy` |
|---|---|---|
| `edit` | 323 ms, 15.9 KB, 73 KB | 50 ms, 16.4 KB, 39 KB |
| `tui` | 474 ms, 13.1 KB, 80 KB | 24 ms, 13.1 KB, 37 KB |
| `quick` | 664 ms, 15.9 KB, 95 KB | 45 ms, 16.0 KB, 48 KB |
| together | **1.46 s**, 45 KB | **0.12 s**, 46 KB |

("Used while loading": with the collector off, so an upper bound.) The object 10.9 KB, a text of
500 lines 40 KB, the alternate screen 466 KB (the copy of the pixels; without room for it the
terminal keeps the cells alone).

**Times**, 500 lines, medians (worst), display running:

| | `edit` | Quick |
|---|---|---|
| one key | 26.7 ms (28.6) | 32.7 (44.3) |
| down on the last row | 86.2 (91.3) | 139.0 (150.5) |
| page down | 296.2 (299.7) | 375.7 (399.0) |
| the whole screen | 328.9 (337.0) | 718.9 (721.3) |
| a menu, a dialog, the file picker: opened and closed | - | 318, 233, 565 |

**F5**: `hello`, `button`, `animation`, `snake`, `bricks`, `paddles`, `repeat`, `tictactoe`,
`backlight`, 5 times each: 45/45, nothing left after each clean-up, 144 to 192 B of heap from
run 1 to run 5, F5 and back 0.5 to 1.2 s.

**Ctrl-C** at random moments: an endless loop 10/10, a loop that prints 10/10, `sleep` in a
loop 10/10, a program that ends at about that moment 9 stopped and 1 ended. 0.05 s. (The
driver of this board can lose a Ctrl-C, see `shell-edit-RP2350.md` of `work/shell-edit`; it did not
happen in these 40.)

## The terminal that draws in runs (the same afternoon, `d010c45` and `420b7bd`)

The board switched on again, no reset between the runs; the terminal and windows of `a5a05ec` and of
`420b7bd` in turn, twice each. Medians in ms, first and second round:

| | `a5a05ec` | `420b7bd` |
|---|---|---|
| Quick: a menu opened and closed | 327.2, 325.8 | **175.0, 173.9** |
| Quick: a dialog | 238.1, 240.6 | **145.6, 143.8** |
| Quick: the file picker on `/` | 580.1, 584.7 | **325.2, 324.1** |
| Quick: the whole screen | 740.1, 738.2 | **416.1, 405.2** |
| Quick: one key | 33.6, 33.3 | 24.7, 25.0 |
| Quick: page down | 394.8, 384.2 | 343.6, 331.1 |
| Quick: down on the last row | 139.3, 139.7 | 109.8, 108.6 |
| `edit`: the whole screen | 333.3, 346.0 | 254.7, 254.0 |
| `edit`: one key | 27.7, 28.5 | 22.0, 21.4 |

Loading the modules took about twice as long in every run after the first, with the old terminal too
(`edit` 335 ms, then 522 to 670): the state of the session, not the terminal. The times of loading
above, on the board just reset, stay the ones to read.

**Ctrl-C with the faster terminal**, files in RAM: programs started from Quick 40/40, 0.05 s; the
official tests, editors `.mpy` 75/75 (`editor-ctrlc-RP2350-fast-terminal.txt`), shell 120/120,
`output` 0.40 s on average and 0.75 at most (`shell-ctrlc-RP2350-fast-terminal.txt`). No traceback this
time: the defect of `display_driver.py` needs a Ctrl-C at one precise instant, and nothing here
changed the driver, so it is still there.
