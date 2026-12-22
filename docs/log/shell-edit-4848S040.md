# Terminal, edit and shell of `work/shell-edit` on the ESP32-4848S040 (2026-12-22)

Branch `work/shell-edit` (from `origin/main` `36b8e92`). Board: the second ESP32-4848S040, no
relays, MAC `dc:b4:d9:04:87:c0`, CH340 on `/dev/ttyUSB0`, firmware v1.29.0-patched 2026-12-19,
480x480, terminal 60x30, no `/sd` mounted. Its shell is in the flash (`/lib`, `/bin`;
`ansiterm.py`, `ansifont.py`, `edit.py`, `vi.py` as `origin/main`). Nothing was written there:
the branch's files went into two RAM disks, `/qlib` and `/qbin`, checked by size and CRC32.

**Opening the port.** With DTR low and RTS low, as `scripts/uart_run.py --dtr 0` sets them, the
board restarted at the open (`rst:0x1 (POWERON)`), and a RAM disk would be lost. With both high,
the levels Linux gives at the open, it does not: 4 opens out of 4, a variable still there. The
tests below ran with that change of one line in copies of the host scripts.

## Frame characters

`tests/hil/frames_card.py`: 60x30, 44 characters, 384 cells of them on the screen shown. By eye:
to do.

## edit, old (`/bin/edit.py`) against new (`/qbin/edit.py`), 500 lines, medians (worst)

| | old | new |
|---|---|---|
| the whole screen | 247.9 ms (299.2) | 253.2 (333.4) |
| one key | 20.6 (37.7) | 21.1 (38.8) |
| down on the last row | 79.5 (79.9) | 80.1 (81.0) |

The same screen, cell by cell; End on a line of 200 characters shows its last 29 with the new
one, still the first 60 with the old one. `gc.collect()` 70 ms, 3.4 MB free.

## Ctrl-C

The shell of the branch from RAM, the official tests with `/shell.py` replaced by
`/qlib/shell.py`, the editors from `/qbin`.

| test | result |
|---|---|
| editors, `.py`, 15 repetitions | 75/75, OK (`editor-ctrlc-4848S040-shell-edit.txt`) |
| shell, 30 repetitions | 120/120, no traceback, OK (`shell-ctrlc-4848S040-shell-edit.txt`) |
| editors, `.mpy`, 15 repetitions | 75/75, OK (`editor-ctrlc-4848S040-shell-edit-mpy.txt`) |

The shell's times against those of 2026-11-13 on this kind of board
(`shell-ctrlc-4848S040-contract.txt`): `output` 0.50 s on average and 0.90 at most (0.48 and
0.80), `long` 0.10 (0.09), `line` 0.05 (0.05), `edge` 0.13 (0.13). The lost Ctrl-C seen on the
RP2350 (`shell-edit-RP2350.md`) did not happen here.

Not done: the home with the new files (they would have to be written to the flash).
