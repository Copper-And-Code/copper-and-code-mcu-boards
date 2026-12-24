# Quick, phase Q1 on the STM32H7_CORE V1.3 (2026-12-22)

Branch `work/quick-windows`. Port `/dev/ttyACM1` (native USB, serial `365C33563033`),
firmware v1.29.0-patched 2026-12-19, terminal 128x37. All in RAM disks (`/qlib`, `/bin`),
nothing written to `/sd` or `/flash`; files uploaded in raw paste mode and checked by CRC32
(the plain raw REPL loses bytes on this USB: it has no flow control).

A text of 500 lines, medians (worst case), the display running and redrawn by LVGL:

| | `edit` | Quick at `677dd1b` | Quick at `83d331b` |
|---|---|---|---|
| one key | 16.0 ms (46.7) | 42.9 (58.5) | 14.3 (48.0) |
| page down | 179.5 (182.6) | 229.4 (243.4) | 204.0 (224.2) |
| down on the last row | not measured | 196.9 (502.8) | 140.7 (164.8) |
| the whole screen | 195.2 (195.4) | 575.7 (582.9) | 374.2 (875.1) |
| a menu opened and closed | - | 163.0 (221.8) | 160.0 (197.2) |
| a dialog opened and closed | - | 121.4 (144.2) | 97.3 (98.1) |
| the file picker | - | 261.8 (278.4) | 204.9 (213.7) |

(Whole screen, page, menu, dialog and picker of the last column: one step before `83d331b`,
which changed only how rows far apart are sent.) With the display stopped: a key 8.0 ms
against 13.6 for `edit`, down on the last row 54.6.

- Heap: modules `edit` 10.7 KB, `tui` 12.2 KB, `quick` 7.6 KB; the object 23.7 KB with the
  references of 500 lines; an open dialog 1.5 KB. Compiled on the board from the `.py`:
  `edit` 0.6 s, `tui` 0.5 s, `quick` 0.35 s.
- `gc.collect()` takes 450 ms here (28 MB of heap, 17 MB in use after these measures): an
  automatic collection is a pause of that length in any program, seen in Quick and in the
  terminal alone. One move of the cursor took 1.5 s and was not seen again.

End to end through the serial port, `quick.cli(["/qlib/e2e.py"])` with real keys: typing with
the indentation after `:`, F10, Alt+F S, Ctrl-G, cut, undo, Ctrl-Q with Yes: the file is the
one expected. Then used by hand by the owner: "perfect".
