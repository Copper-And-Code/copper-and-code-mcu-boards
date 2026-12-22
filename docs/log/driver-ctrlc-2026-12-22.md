# The Ctrl-C lost in `_tick`: the driver of the firmware against the fixed one (2026-12-22)

Branch `work/driver-ctrlc` (from `origin/main` `36b8e92`). The functions of the service
(`_hand_on`, `_resume`, `_task`, `_tick`) of the fixed `display_driver.py` were put in the running
driver, in RAM, on the firmware v1.29.0-patched 2026-12-19 of both boards. Then an image with the change
was built and written to the RP2350 (last part of its section).

## RP2350-Touch-LCD-4 with PSRAM (serial `fb05bfd14aef915b`)

`tests/hil/t11_ctrlc_queue_full.py` makes the situation: the schedule queue full and a Ctrl-C pending
when `_tick` runs. On the board just reset, in turn, 100 each time:

| driver | reached the program |
|---|---|
| of the firmware | **0 of 100**, 0 of 100 |
| fixed | **100 of 100**, 100 of 100 |

Each one lost is the traceback seen in the tests of the morning (`shell-edit-RP2350.md`):

    File "display_driver.py", line 122, in _tick
    KeyboardInterrupt:

By chance it is rare. With one Ctrl-C at a random moment while the board compiles, 5 ms and 1 ms
timer, 120 each: no traceback with either driver (one Ctrl-C with no answer within 1.2 s with the
firmware's, not explained: a slow answer or a lost one). At 0.090 to 0.155 s from the start of `vi`, 104 each: none
with either. In the morning it had been 2 in 36. So these runs prove nothing for or against; the
one above does.

**The official tests with the fixed driver**, after a reset, files in RAM (`/shell.py` read as
`/qlib/shell.py`):

| test | result |
|---|---|
| shell, 30 repetitions | 120/120, no traceback, OK (`shell-ctrlc-RP2350-driver-ctrlc.txt`) |
| editors, `.mpy` | 75/75, OK (`editor-ctrlc-RP2350-driver-ctrlc-mpy.txt`) |
| editors, `.py` | 74/75, FAILED: `vi-normal` 13 (`editor-ctrlc-RP2350-driver-ctrlc.txt`); `vi-startup`, which failed twice in the morning, 15/15 |

`vi-normal` 13 is the test, not the driver. It sends the Ctrl-C 1.066 s after the command and takes the
editor for started. With a `vi.py` that says when it is up, the same delays
(`editor-ctrlc-RP2350-driver-ctrlc-up.txt`): the same case fails, and `vi` was not up yet; it takes
0.686 to 1.111 s from the source. There a Ctrl-C has to stop the command, and did.

The same test is the control:

| driver | result | `vi` up, median (range) |
|---|---|---|
| of the firmware (`editor-ctrlc-RP2350-firmware-driver-up.txt`) | 75/75 | 1.013 s (0.941 to 1.034) |
| the firmware's code put in RAM (`editor-ctrlc-RP2350-firmware-code-in-ram-up.txt`) | 74/75: `edit-startup` 13, **the traceback in `_tick`** | 0.990 s (0.942 to 1.079) |
| fixed, in RAM (`editor-ctrlc-RP2350-driver-ctrlc-up.txt`) | 74/75: `vi` not up yet, as above | 1.075 s (0.686 to 1.111) |
| the same again (`editor-ctrlc-RP2350-driver-ctrlc-up2.txt`) | 75/75 | 1.072 s (0.946 to 1.126) |

So the defect did come back by itself once, with the old code.

**The start of `vi`**: 15 starts each time, median 962 and 955 ms with the firmware's driver, 965 and 959
with the fixed one, 967 with the firmware's code in RAM. Compiling `vi.py` alone: 450 ms with all three.
In the editor test above the fixed one was 60 to 85 ms slower, twice. It is not the driver: with both in
RAM in **one session**, swapped between the starts, so with the memory in the same state, 40 starts each
in two sessions, fixed less old is **-8.5 ms and +0.8 ms** on average. The start itself goes from 0.91 to
1.37 s in those sessions with either driver, by what ran before it (a second `vi` in a row takes 0.3 s
more). What made the difference between the sessions of the editor test was not found.

**An image with the change**, built from `404d26e` (`v0.1.16-3-g404d26e`, `.uf2` sha256 `47b46e90...`), written
with `machine.bootloader()` and a copy to the RP2350 disk. The 153 files of the flash have the same sha256
before, after and at the end. The driver of the firmware, nothing in RAM but the shell and the editors:

| test | result |
|---|---|
| `t11_ctrlc_queue_full.py` | **100 of 100**, 100 of 100 (before 0 and 0), no traceback |
| editors, `.py` | 75/75, OK (`editor-ctrlc-RP2350-image-404d26e.txt`) |
| editors, `.mpy` | 75/75, OK (`editor-ctrlc-RP2350-image-404d26e-mpy.txt`) |
| shell | 120/120, no traceback, OK (`shell-ctrlc-RP2350-image-404d26e.txt`) |

## STM32H7_CORE V1.3 (serial `365C33563033`)

It lost none before (no threads): only a check that nothing got worse. One Ctrl-C at a random
moment, in turn, firmware's and fixed: compiling 80/80 and 80/80, in `time.sleep_ms()` 120/120 and
120/120, in a loop 120/120 and 120/120.
