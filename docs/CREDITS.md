# Credits and provenance

- **Waveshare** — RP2350-Touch-LCD-4 hardware and schematic (pin assignment in
  `boards/rp2/WAVESHARE_RP2350_TOUCH_LCD_4/`), and the original C demo.
- **Dr Jon Durrant (DrJonEA)** — `RP2350Touch4-Exp` (MIT), used as reference for the
  board header layout. The `lib/RP2350Touch4/bsp/*` files in that repo come from the
  Waveshare demo and carry no licence header. Taken from them, as data only:
  the ST7701S init sequence (`modules/rgbpanel/st7701_init.h`, re-encoded) and the
  panel timing values (porches/sync widths in `modules/rgbpanel/rgbpanel.pio`).
  The PIO programs and the DMA code are rewritten (DE driven with the pixels,
  IRQ-free chained DMA, pixel doubling).
- **PyDevices** — `omnipython-lvgl`, and before it `lvgl-micropython` and `lvgl-bindings`
  (LVGL binding).
- **MicroPython** — `ports/rp2/boards/WAVESHARE_RP2350B_CORE` as starting point of the
  board definition (MIT).
- **Nunzio Raciti (Copper-And-Code)** — the STM32H743 boards come from earlier work of
  the same author, reused and adapted to MicroPython 1.29 out-of-tree boards. The sources
  can be read in pull requests that were closed without being merged:
  `boards/stm32/STM32H7_CORE/` from commit `7d0f87a84`, the head of
  [micropython/micropython#19262](https://github.com/micropython/micropython/pull/19262);
  `boards/stm32/{DEV190806042,FK743M5-XIH6}/` (`mpconfigboard.h` and `mpconfigboard.mk`) from commits `c3545d440`,
  `a763dc856` and `d84e00f8e`, in
  [lvgl/lv_micropython#104](https://github.com/lvgl/lv_micropython/pull/104) (head
  `a763dc856`) and [#105](https://github.com/lvgl/lv_micropython/pull/105) (head
  `d84e00f8e`, all three). Schematics and photos: `Copper-And-Code/stm32h7-boards-docs`
  (schematic owners listed there). See `docs/stm32-inventory.md`.
- **HomeDing, Matthias Hertel** (BSD 3-Clause) — the ST7701 init sequence of the
  ESP32-4848S040 panel (`modules/esp_rgb/st7701_init.h`, re-encoded as data, with a
  software reset added and the display not inverted); licence in
  `modules/esp_rgb/LICENSE-HomeDing.txt`. Board pinout from the HomeDing board page.
- **Espressif** (Apache-2.0) — the JD9165 init sequence of the JC1060P470C-I-W-Y's panel
  (`modules/esp_dsi/jd9165_init.h`, as data), from `esp32_p4_function_ev_board.c` of
  Espressif's board support (esp-bsp), as the board's maker (JCZN/Guition) ships it in its
  ESP-IDF 6.1 demos; the ES8311 set-up of `python/esp32/jc1060_audio.py` (as register writes)
  follows Espressif's `esp_codec_dev` driver (Apache-2.0).
- **STMicroelectronics** (BSD 3-Clause) — the OTM8009A panel driver of the
  STM32F769I-DISCO's MB1166 display, `modules/st_ltdc/otm8009a.c` and `.h` from
  `STMicroelectronics/stm32-otm8009a` v1.0.5 (licence in the files' headers; the weak
  `OTM8009A_IO_Delay` stub removed, `st_ltdc.c` provides it). The DSI, LTDC and SDRAM
  settings follow ST's `32f769idiscovery-bsp`; the board's pin names come from ST's
  `STM32_open_pin_data` and Zephyr's `boards/st/stm32f769i_disco` (Apache-2.0, as data).
  The WM8994 codec's set-up for the headphone output (`python/stm32/audio.py`, as register
  writes) and the SAI frame and clocks (`modules/st_audio/st_audio.c`) follow ST's
  `wm8994.c` (BSD 3-Clause) and the board's BSP audio driver.

## Font of the terminal

`examples/shell/ansifont.py` is the ASCII part of `Lat15-Terminus16` from Debian's
console-setup and the frame characters of its `EXTRA` (lines, corners, blocks, arrows) from
`ter-u16n.bdf` of Terminus 4.48, written by `scripts/make_ansifont.py` with no glyph drawn by
hand, from [Terminus Font](https://terminus-font.sourceforge.net/), copyright
Dimitar Toshkov Zhekov, under the SIL Open Font License 1.1 ([OFL.txt](../examples/shell/OFL.txt)):
that file only, the rest of the repo is MIT. "Terminus Font" is a Reserved Font Name, and
this is a Modified Version, so `ansifont.py` does not go by that name.
