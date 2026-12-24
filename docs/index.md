# copper-and-code-mcu-boards

**MicroPython and LVGL firmware for microcontroller boards with a touch screen.** Flash the board,
then `import display_driver`: the display, the touch and LVGL are running, and the same program
works on every board here. Write the GUI in Python, run it with `mpremote` or Thonny, or design it
in [Copper and Code Studio](https://copper-and-code.github.io/copper-and-code-studio/) and upload
it from there.

<div class="home-grid" markdown>
<div class="home-card" markdown>
**Download**

Ready images for every board in the
[releases](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases), with their
SHA-256 sums.
</div>
<div class="home-card" markdown>
**One driver, every board**

`WIDTH`, `HEIGHT`, `start()`, `stop()`, `backlight()` and what a Ctrl-C does are the same
everywhere: [the display_driver contract](display-driver.md).
</div>
<div class="home-card" markdown>
**On MicroPython and omnipython-lvgl**

Out-of-tree boards and C modules on MicroPython 1.29 and
[omnipython-lvgl](https://github.com/PyDevices/omnipython-lvgl) with LVGL 9.6, built from
[our fork](https://github.com/Copper-And-Code/omnipython-lvgl) with one fix ([Building](target.md)), and
the patches of `patches/` listed in the
[README](https://github.com/Copper-And-Code/copper-and-code-mcu-boards#readme).
</div>
</div>

## Status

The latest release is
[v0.1.19](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases/tag/v0.1.19)
(2026-12-24): a new image, **V13LINK**, experimental: the STM32H7_CORE V1.3 with WiFi and Bluetooth
through a Raspberry Pi Pico W, the [Copper and Code Link](https://github.com/Copper-And-Code/copper-and-code-link).
The code of the other images is that of
[v0.1.17](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases/tag/v0.1.17)
(2026-12-23: the display driver no longer loses a Ctrl-C, and on the ESP32 boards the screen no
longer stops when MicroPython's schedule queue is full): built in the same place on the same day, six
are byte-identical to v0.1.17's, and the JC1060P470C-I-W-Y's differs only in line numbers of the
camera driver's error messages and in its checksums. What was tried on a board, from the logs:

- **JC1060P470C-I-W-Y:** the v0.1.17 image: a 15 min soak at 60.92 fps, the Ctrl-C and the full
  queue, the start from power off ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/esp32-ctrlc-2026-12-22.md)). On v0.1.16 speed, camera,
  Ethernet, sound and microphone on their numbers ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/jc1060p470-2026-12-19-pr14-review.md)). Touch by
  finger, sound and microphone heard on the build before that, the same day ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/jc1060p470-2026-12-18-power.md)).
- **ESP32-4848S040:** the v0.1.17 image: a 15 min soak at 42.28 fps ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/soak-rp2350-4848S040-2026-12-23.md)),
  the Ctrl-C, also in the shell and the editors, and the full queue ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/esp32-ctrlc-2026-12-22.md)). Speed on
  v0.1.16 ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/jc1060p470-2026-12-19-pr14-review.md)). Touch by finger, Wi-Fi and the sound heard on a
  build of 2026-12-18 ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/esp32-4848s040-2026-12-18.md)).
- **STM32H7_CORE V1.3:** the v0.1.17 image: a 15 min soak at 58.32 fps, the Ctrl-C and the full queue
  ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/driver-fixes-V13-2026-12-22.md)). On v0.1.16 board checks with the SD card, soft resets, LVGL
  and the GC, speed, touch ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/v13-rp2350-before-v0.1.16-2026-12-19.md)). The sound calls on v0.1.14
  ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/v13-v0.1.14-2026-12-11.txt)).
- **STM32H7_CORE V1.3 with a Pico W (V13LINK, experimental):** one V1.3 with one Pico W, on 2026-12-23,
  an image from the same firmware sources with the Link 0.7.0: the Link's tests, 4 hours unattended
  with no error, a Bluetooth keyboard and a mouse ([results](https://github.com/Copper-And-Code/copper-and-code-link/blob/v0.7.0/docs/gates.md)).
- **Waveshare RP2350-Touch-LCD-4:** the v0.1.17 image, at 480x480: a 15 min soak at 57.74 fps
  ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/soak-rp2350-4848S040-2026-12-23.md)), the Ctrl-C, also in the shell and the editors
  ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/driver-ctrlc-2026-12-22.md)). On v0.1.16 board checks, LVGL, touch
  ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/v13-rp2350-before-v0.1.16-2026-12-19.md)). At 240x240, the
  board as Waveshare sells it, not tried since 2026-11-20, on LVGL 9.5
  ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/rp2350-nopsram-b20bb72-2026-11-20.txt)).
- **STM32H7_CORE V1.0:** v0.1.17 to v0.1.19 not tried. The v0.1.14 image tried on 2026-12-11: board checks,
  soft resets, LVGL and the GC, the panel at 57.98 fps, the sound calls with no amplifier
  ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/v10-v0.1.14-2026-12-11.txt)). Touch, speed, flash writes and a 15 min soak on the
  build of main at 3c433cd ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/v10-3c433cd-2026-12-11.txt)).
- **DEV190806042:** v0.1.17 to v0.1.19 not tried. Last tried on 2026-11-20 with a development build on
  LVGL 9.5 (v0.1.8-dirty) ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/dev-flash-v0.1.8-dirty-2026-11-20.txt)).
- **FK743M5-XIH6:** v0.1.17 to v0.1.19 not tried. Last tried on 2026-11-20 with a development build on
  LVGL 9.5 (v0.1.8-dirty) ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/log/fk-flash-v0.1.8-dirty-2026-11-20.txt)).

## Boards

| Board | MCU | Display | State |
|---|---|---|---|
| [Waveshare RP2350-Touch-LCD-4](boards/rp2350-touch-lcd-4.md) | RP2350B | 4" 480x480 RGB, touch | works. **240x240** as Waveshare ships it; **480x480** with an 8 MB PSRAM soldered on U9. 57.74 fps at 480x480 on v0.1.17 |
| [STM32H7_CORE V1.3 and V1.0](stm32h743.md) | STM32H743 | RGB panel on LTDC, 1024x600 tested, touch | works, 58 fps (V1.3 on v0.1.17, V1.0 on v0.1.14); sound from the DAC on PA5 ([Sound](stm32h743.md#sound-the-dac-on-pa5-stm32h7_core-v10-and-v13)); on the V1.3 WiFi and Bluetooth with a Pico W, experimental ([Copper and Code Link](https://github.com/Copper-And-Code/copper-and-code-link)) |
| [DEV190806042](stm32h743.md) | STM32H743 | RGB panel on LTDC, 1024x600 tested, touch | works, 58 fps on v0.1.8-dirty (LVGL 9.5); v0.1.17 to v0.1.19 not tried |
| [FK743M5-XIH6](stm32h743.md) | STM32H743 | RGB panel on LTDC, 1024x600 tested, touch | works, 58 fps on v0.1.8-dirty (LVGL 9.5); v0.1.17 to v0.1.19 not tried |
| [ESP32-4848S040](esp32-4848s040.md) | ESP32-S3 | 4" 480x480 RGB, touch | works, 42 fps on v0.1.17; SD card on v0.1.7 |
| [JC1060P470C-I-W-Y](jc1060p470.md) | ESP32-P4 | 7" 1024x600 MIPI-DSI, touch | works, since v0.1.16: 60.8 fps, touch, audio, microSD, Ethernet, Wi-Fi, camera |
| STM32F769I-DISCO | STM32F769NI | 4" 800x480 MIPI-DSI, touch | in development, in no release yet |

## Start

1. Download the image for your board from the
   [latest release](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases/latest).
2. Flash it: the RP2350 takes the `.uf2` on its USB drive; the STM32 boards [with DFU](flash-dfu.md);
   the ESP32-4848S040 [with esptool](esp32-4848s040.md), the JC1060P470C-I-W-Y with esptool too,
   [at another address](jc1060p470.md#build-and-flash).
3. Run an [example](examples.md):

```python
import display_driver
import lvgl as lv

label = lv.label(lv.screen_active())
label.set_text("Hello")
label.center()
```

The program can end there: `display_driver` keeps LVGL running from a timer.

## Building

`scripts/build.sh <port> <BOARD> [VARIANT]` fetches the pinned sources and toolchain and writes the
firmware into `dist/`: see [Building](target.md) and the
[repository](https://github.com/Copper-And-Code/copper-and-code-mcu-boards).

> A personal, experimental project for makers. Its author works at STMicroelectronics,
> which makes some of the chips used here; the project is not part of that work and uses
> public documentation only. It is not sponsored or endorsed by ST or by any other
> manufacturer of the boards and chips it uses; their names only identify the hardware.
>
> It is not affiliated with or endorsed by MicroPython, LVGL or PyDevices, whose
> names belong to their owners.

MIT licence; third-party data and provenance in [Credits](CREDITS.md).
