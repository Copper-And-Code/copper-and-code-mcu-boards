# STM32H7_CORE V1.3: an image with the driver's fixes of #19 (2026-12-22)

Board with USB serial 365C33563033, IPS 1024x600, before with v0.1.16 (V13, compared with the image byte for byte).
Image V13LINK (with the Copper and Code Link, not in the releases) built from `main` `39d3060`, written with
`machine.bootloader()` and dfu-util, read back the same. The 36 files of `/flash` have the same sha256 before, after
and at the end. The companion of the Link was not connected.

| test | result |
|---|---|
| `t11_ctrlc_queue_full.py` | 200 of 200, no traceback |
| `t12_ctrlc_task_end.py` | 200 of 200, no traceback |
| `t13_queue_full_screen.py` | OK twice, the screen goes on after 100 ms at most |
| editors, `.py` | 75/75, OK (`editor-ctrlc-V13LINK-image-39d3060.txt`) |
| editors, `.mpy` | 75/75, OK (`editor-ctrlc-V13LINK-image-39d3060-mpy.txt`) |
| shell | 120/120, no traceback, OK (`shell-ctrlc-V13LINK-image-39d3060.txt`) |

`t11` first stopped with `RuntimeError: schedule queue full`: of the test, which now waits 30 ms between two attempts, not
5. The V13 image of the releases, without the Link, was built from the same commit and not run on a board.

## 2026-12-23: the image of the releases (V13, without the Link), and the soaks

Same board, both images built from `39d3060`. V13 written, read back the same, tested, soaked; then V13LINK put back, read
back the same. The 36 files have the same sha256 after each write.

| | V13LINK | V13 |
|---|---|---|
| `t11_ctrlc_queue_full.py` | 200 of 200 (2026-12-22) | 200 of 200 |
| `t12_ctrlc_task_end.py` | 200 of 200 (2026-12-22) | 200 of 200 |
| `t13_queue_full_screen.py` | OK twice, 100 ms at most (2026-12-22) | OK twice, 101 ms at most |
| `stm32/t05_soak.py`, 900 s | 34.9 LVGL refreshes/s, 58.32 fps, 0 underruns, 0 errors, 0 touch errors | the same |

Logs: `stm32-soak-V13LINK-39d3060.txt`, `stm32-soak-V13-39d3060.txt`. The Ctrl-C tests of the editors and of the shell ran on
V13LINK only.

With V13LINK, on the first opening of the port after a restart, the answers of the REPL come about 2 s late (six restarts, all
answered: 1.8 s when opened 2 s after the restart, 2.4 s when opened at 6 s). A script that waits 1.5 s takes the board for a silent
one. Cause not looked for; not measured with v0.1.16.

Not done: the panel by eye during the soaks, touch by finger, the companion of the Link.
