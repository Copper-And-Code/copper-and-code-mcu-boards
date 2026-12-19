# STM32H7_CORE V1.3 and RP2350-Touch-LCD-4: the firmware of `main` before v0.1.16 (2026-12-19)

Since v0.1.15 these images have the MicroPython patch 0006 (`gc_realloc`) and `gt911.py` with the
stale touch cleared. Until now they had only been built.

- **Images**: built from `bbd9a39` (#16) without the Copper and Code Link.
  V1.3 `.dfu` sha256 `34f681f9…`, RP2350 `.uf2` `0c33f5eb…`.
- **Boards**: a V1.3 not seen in the earlier logs (USB serial 365C33563033, IPS 1024x600), and the
  RP2350 fb05bfd14aef915b (8 MB PSRAM). Both had the firmware of 2026-12-11.
- **Written** with `machine.bootloader()`, then `dfu-util` and a
  copy to the RP2350 disk. The files on the boards were left as they were.

| Test | V1.3 | RP2350 |
|---|---|---|
| `t01_board` | 7 checks ok | runs; RTC, touch and IMU on the bus |
| LVGL and soft reset | `t02` three times, `t05_lvgl_gc` 300/300 twice, `t03_softreset` twice: ok | `t02_lvgl_smoke` twice: ok |
| Blocks grown in place for 15 s with collections (patch 0006) | ok | ok |
| Nobody touching, 200 reads after the driver starts | no press | no press |
| `t03_panel` | 58.00 fps, 0 underruns, also writing flash | 57.80 fps, 0 underruns, also writing flash |
| `t05_perf` | full refresh 51.9 ms with two buffers (53.6 on 2026-12-11), 0 underruns | not run |
| Soak, 900 s | 35.0 LVGL refreshes/s, 58.32 fps, 0 underruns, 0 errors, 0 touch errors | 57.74 fps, 0 underruns, 0 errors |
| Touch, five squares by finger | 5/5, at most 23 px off | 5/5 |

The four boards' images of v0.1.16, built from the tag, are the same byte for byte as the ones
that ran: these two, the JC1060P470's of `5a18541` and the ESP32-4848S040's with the fix of #16
([log](jc1060p470-2026-12-19-pr14-review.md)).

## Not done

- `flash_stress` on the V1.3: it writes to the card, which held the owner's files.
- `t09_heap_states` on the RP2350: it needs a file that is not on the board.
- The sound of the V1.3, and the pictures of `t03_panel` by eye.
- The V1.0, the DEV190806042 and the FK743M5-XIH6: their images build; not run.
