# Terminal, edit and shell of `work/shell-edit` on the STM32H7_CORE V1.3 (2026-12-22)

Branch `work/shell-edit` (from `origin/main` `36b8e92`). Board:

- Port `/dev/ttyACM1`, the board's native USB (`f055:9800`, serial `365C33563033`, USB 3-4),
  the only board connected when the checks began. Opening it did not reset the board.
- `STM32H7_CORE V1.3 with STM32H743`, `v1.29.0-patched on 2026-12-19`, build
  `STM32H7_CORE-V13` (not V13LINK: no Link companion, so no Bluetooth keyboard here). The home
  had started the Photo Frame app.
- `/sd/lib` and `/sd/bin`: `ansiterm.py`, `ansifont.py`, `edit.py`, `vi.py` as `origin/main`;
  `shell.py` as `14c53f9`; `home.py` neither. **Nothing was written to `/sd` or `/flash`.**

Method: two FAT disks in RAM for this session only, `/qlib` (first in `sys.path`:
`ansiterm.py`, `ansifont.py`, `shell.py` of the branch) and `/bin` (first in the shell's
`PATH`: `edit.py`, `vi.py`, later `edit.mpy`, `vi.mpy`), each file checked by size and CRC32.
The old files of the SD were used, read only, for the comparisons. The RAM disks go away at
the next reset.

## Frame characters

`tests/hil/frames_card.py` with the branch's terminal: 128x37, 44 characters. Photo by the
owner, `shell-edit-V13/frames-card.png` (turned by 90 degrees): the dialog double-framed all round, the window, the Immediate line, the
menu with its shadow and the scroll bar with its triangles continuous, `??` for the two
unknown characters. The row of the 44 characters is too small in the photo to tell double
lines from single ones there.

## edit, old (`/sd/bin/edit.py`) against new (`/bin/edit.py`), on the same terminal

- A file of 60 lines (`/qlib/shell.py`): the 128x37 grid of characters identical.
- End on a line of 200 characters: both scroll to `left` 137, the old one leaves the row
  showing its first 128 characters, the new one shows the last 63. The fix holds on the board.

## Ctrl-C

The shell of the branch started from `/qlib` in the raw REPL (`import shell; shell.main()`).
`editor_ctrlc_host.py` ran from a copy in which `/shell.py` is `/qlib/shell.py` (no
`/shell.py` on this board; the editors never save).

| test | files | result |
|---|---|---|
| `editor_ctrlc_host.py /dev/ttyACM1 15` | branch, `edit.py`, `vi.py` | **75/75, RESULT: OK** (`editor-ctrlc-V13-shell-edit.txt`) |
| `shell_ctrlc_host.py --file /qlib/shell.py --repeat 30` | branch | **120/120, RESULT: OK** (`shell-ctrlc-V13-shell-edit.txt`) |
| `editor_ctrlc_host.py /dev/ttyACM1 15` | branch, `edit.mpy`, `vi.mpy` (`mpy-cross` v1.29.0) | **75/75, RESULT: OK** (`editor-ctrlc-V13-shell-edit-mpy.txt`); `which edit vi` gave the `.mpy` |

The case `output` of the shell's test (Ctrl-C while `cat` sends 32 KB to the display), 30
times each, to compare with the files of the SD on the same port:

| files | average | at most |
|---|---|---|
| branch, first run (in the full test) | 0.48 s | 2.01 s |
| branch, second run | 0.51 s | 1.55 s |
| SD (old shell and terminal), first run | 0.48 s | 0.90 s |
| SD, second run | 0.48 s | 1.30 s |

The averages are the same; the longest waits vary from run to run on both, and were longer
in both runs of the branch. No traceback, no failure. To watch on the other boards, not a
failure here.

Not done here: the check with the home (it loads its files from `/sd/lib` at boot: the new
files would have to be written to the card), and the Link companion's keyboard (not in this
firmware). A first try of the `.mpy` run stopped before it began: the bench helper on the PC
gave up on an answer of the raw REPL that came late; fixed there, the board was fine.

At the end the shell was left with `exit` and the board is at its REPL; the RAM disks stay
mounted until the next reset.
