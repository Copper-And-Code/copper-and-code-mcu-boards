# The terminal that draws in runs, on the STM32H7_CORE V1.3 (2026-12-22)

Branch `work/quick-windows` at `301e8be` (`d010c45`, `420b7bd`), native USB, serial `365C33563033`,
firmware v1.29.0-patched 2026-12-19, terminal 128x37. In RAM disks (`/qlib`, `/qbin`), nothing written
to `/sd` or `/flash`. The terminal and windows of `a5a05ec` and of `420b7bd` in turn, twice each, no
reset between them; 500 lines, medians in ms, first and second round, display running:

| | `a5a05ec` | `420b7bd` |
|---|---|---|
| Quick: a menu opened and closed | 148.4, 146.8 | **106.0, 114.2** |
| Quick: a dialog | 91.6, 91.7 | **68.6, 67.9** |
| Quick: the file picker on `/` | 188.8, 187.5 | **126.6, 125.6** |
| Quick: the whole screen | 333.1, 364.0 | **214.2, 211.6** |
| Quick: one key | 12.3, 12.5 | 10.5, 10.2 |
| Quick: page down | 194.9, 198.4 | 181.5, 180.9 |
| Quick: down on the last row | 122.4, 121.1 | 108.2, 105.2 |
| `edit`: the whole screen | 177.3, 181.6 | **132.4, 131.8** |
| `edit`: page down | 161.7, 164.2 | 120.7, 120.0 |
| `edit`: one key | 15.1, 15.5 | 10.6, 10.6 |

Single pauses remain with both: 361.9 ms once in a dialog (new), 465.0 and 559.3 once each in a page
(old). Probably an automatic `gc.collect()`, about 450 ms here (`quick-q1-V13.md`); not proven.

**Ctrl-C with the faster terminal**, files in RAM: programs started from Quick 40/40, 0.05 s on
average, 0.15 at most; the official tests, editors `.mpy` 75/75 (`editor-ctrlc-V13-fast-terminal.txt`),
shell 120/120, no traceback, `output` 0.45 s on average and 1.10 at most
(`shell-ctrlc-V13-fast-terminal.txt`).
