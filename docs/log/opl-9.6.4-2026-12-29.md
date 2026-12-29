# omnipython-lvgl 9.6.4 on the boards (2026-12-29)

Images of `005ebb8` (`v0.1.19-5-g005ebb8`): PyDevices' release v9.6.4 in place of our fork's
`2e14f26`. Raw logs in `opl-9.6.4/`. "Before" is what the board had: v0.1.19 (V13LINK) on the V1.3,
the image of 2026-12-22 on the RP2350, of 2026-12-23 on the ESP32-4848S040, of 2026-12-17 on the
JC1060P470, of 2026-12-11 on the V1.0.

| | STM32H7_CORE V1.3 (USB serial 365C33563033) | RP2350-Touch-LCD-4 (fb05bfd14aef915b) |
|---|---|---|
| soft reset, six states (`softreset_host.py`) | 19 of 19 on V13, 13 of 13 on V13LINK; before 13 of 13 | 19 of 19, and 21 of 21; before 13 of 13 |
| `t02_lvgl_softreset.py`, `t03_softreset.py` | 4 and 3 in a row, ok | not for this board |
| board check, LVGL smoke test | ok (V13 and V13LINK) | ok |
| LVGL and the GC (`t05_lvgl_gc.py`) | ok (V13 and V13LINK) | ok |
| Ctrl-C, `sleep`, `stdin`, `cb`, 60 each | 60 of 60 in each | 60 of 60 in each |
| `t11`, `t12`, `t13` | OK | OK |
| full redraw | 49.5 ms at least, before 49.9 | 11.2 ms, before 11.2; by heap state 11.9, before 11.7 to 11.8 |
| soak, 900 s | 58.32 fps, 35.0 refreshes/s, 0 underruns, 0 errors, 0 touch errors | 57.75 fps, 0 underruns, 0 errors |
| LVGL out of memory (`t07`) | goes on drawing | goes on drawing |
| by eye: colours, frame | right (V13LINK) | right |
| touch squares, by finger | 5 of 5 (V13LINK) | 4 of 5, then the missing one in a second run |
| LVGL button, by finger | 5 of 5 (V13LINK) | 3 of 3 |

| | ESP32-4848S040 (dc:b4:d9:04:87:c0) | JC1060P470 (80:f1:b2:d8:13:bd) | STM32H7_CORE V1.0 |
|---|---|---|---|
| soft reset, six states | 19 of 19; before 13 of 13 | 19 of 19; before 7 of 7 | 19 of 19; before 7 of 7 |
| `t02_lvgl_softreset.py`, `t03_softreset.py` | not for this board | not for this board | 4 and 3 in a row, ok |
| board check, LVGL smoke test | smoke ok | smoke ok | ok |
| LVGL and the GC | ok | ok | ok |
| Ctrl-C, `sleep`, `stdin`, `cb`, 60 each | 60 of 60 in each; `cb` before: 60 | 60 of 60 in each | 60 of 60 in each |
| `t11`, `t12`, `t13` | `t12`, `t13` OK | `t12`, `t13` OK | OK |
| full redraw, at least | 68.6 ms, before 69.0 | 70.9 ms, before 72.4 | 49.7 ms, before 49.7 |
| soak, 900 s | 42.28 fps, 49.0 refreshes/s, 0 errors | 60.92 fps, 54.5 refreshes/s, 0 errors | 58.32 fps, 34.9 refreshes/s, 0 underruns, 0 errors (*) |
| LVGL out of memory (`t07`) | goes on drawing | goes on drawing | goes on drawing (*) |
| by eye: colours, frame | right | right | right |
| touch squares, by finger | 5 of 5 | 5 of 5 | 4 of 5, then 5 of 5 in a second run |
| LVGL button, by finger | 3 of 3 | 3 of 3 | 3 of 3 |
| from an app to the home and to another, by hand | works | works | not tried |

(*) On `8fec402`, the same code with the fix of the panel's stop (see below), which these two tests do not
run through. On it also: soft reset 7 of 7, `t05_perf.py` and the board check ok.

Four things that were not the binding:

- **The RP2350's USB dropped** in the first two runs, after 8 and 3 soft resets, and in a third on
  another port, after 7. The chip never restarted (`time.ticks_ms()`), the same drop had come with the old
  firmware and nobody using the board, and one came in the ROM bootloader. With another cable: none in
  27 minutes, the whole round included. Kernel lines: `opl-9.6.4/usb-RP2350-kernel.txt`.
- **The V1.3's SD card was not mounted** after the new image was written by UART, with V13 and with
  V13LINK. The author checked the card, and since then the same V13LINK image mounts it at every start
  (6 of 6). Cause not known: the contact, or a card left stuck, since a flash by UART does not take its power
  away. The board check reports a missing card as a note, not as a failure.
- **The V1.0's panel out of sync**, with 1.4 million FIFO underruns a second, after `t05_perf.py` had
  stopped and started it: a fault of our `st_ltdc`, in the images since the first one. It comes without LVGL
  too, 3 starts of 200, and it can hang the chip. The numbers above are of a run without it, but for the
  Ctrl-C ones, taken while the panel was out of sync. The fix is
  [#28](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/pull/28), `st-ltdc-stop-2026-12-29.md`.
- **`t07` on the ESP32s**, which it had never run on: it asked for the whole free memory in one block, which
  their heap does not have, and on the JC1060P470 its own watchdog of 8 s reset the board while it filled
  27 MB. Test corrected, then ok on both.
