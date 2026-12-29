# The panel out of sync after a stop (2026-12-29)

Board: STM32H7_CORE V1.0 with the IPS1024x600. Raw logs in `st-ltdc-stop/`.

**Found** in the round for omnipython-lvgl 9.6.4: `t05_perf.py` stops the scan-out and starts it again, and
from that start on the LTDC's FIFO ran dry 1.4 million times a second. The picture was out of sync, by eye. The
interrupts took the CPU's time too: a Python loop 341 ms, 221 ms with the panel off; a full redraw 72.1 ms at least,
49.7 before. It went through soft resets. The registers were right (`registers-V10-out-of-sync.txt`).

**Not the binding:** the same comes with `st_ltdc` alone, LVGL not imported. The code that stops the panel is of
2026-11-02, in every release since v0.1.0.

**Cause:** `scanout_stop()` turned the LTDC and its clock off at once, also in the middle of a read of the SDRAM.
Shown by turning the layer off first and waiting for the end of the frame, from Python, on the same image:

| 40 s of restarts, no LVGL | restarts | out of sync | chip hung |
|---|---|---|---|
| as it was, run 1 | about 200 | 3 | yes |
| as it was, run 2 | under 50 | 0 | yes |
| layer off first, from Python | 349 | 0 | no |
| fixed driver, run 1 (`t03_restart.py`) | 347 | 0 | no |
| fixed driver, run 2 | 347 | 0 | no |

A first run, started with the panel already out of sync, also hung; it had no watchdog and the board needed its RESET.

**With the fix** (image `8fec402`: this change and omnipython-lvgl 9.6.4): `deinit()` takes 17.2 ms at most;
`t05_perf.py` as before the fault, 0 underruns; board check ok; `t03_softreset.py` three times, the scan-out goes on;
soak of 900 s, 58.32 fps, 0 underruns, 0 errors.

Not tried: the other STM32 boards. The V1.3, the DEV190806042, the FK743M5-XIH6 and the STM32F769I-DISCO
share the code; their images build.
