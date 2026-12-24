# copper-and-code-mcu-boards

**Status:** the latest release is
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
  queue, the start from power off ([log](docs/log/esp32-ctrlc-2026-12-22.md)). On v0.1.16 speed, camera,
  Ethernet, sound and microphone on their numbers ([log](docs/log/jc1060p470-2026-12-19-pr14-review.md)). Touch by
  finger, sound and microphone heard on the build before that, the same day ([log](docs/log/jc1060p470-2026-12-18-power.md)).
- **ESP32-4848S040:** the v0.1.17 image: a 15 min soak at 42.28 fps ([log](docs/log/soak-rp2350-4848S040-2026-12-23.md)),
  the Ctrl-C, also in the shell and the editors, and the full queue ([log](docs/log/esp32-ctrlc-2026-12-22.md)). Speed on
  v0.1.16 ([log](docs/log/jc1060p470-2026-12-19-pr14-review.md)). Touch by finger, Wi-Fi and the sound heard on a
  build of 2026-12-18 ([log](docs/log/esp32-4848s040-2026-12-18.md)).
- **STM32H7_CORE V1.3:** the v0.1.17 image: a 15 min soak at 58.32 fps, the Ctrl-C and the full queue
  ([log](docs/log/driver-fixes-V13-2026-12-22.md)). On v0.1.16 board checks with the SD card, soft resets, LVGL
  and the GC, speed, touch ([log](docs/log/v13-rp2350-before-v0.1.16-2026-12-19.md)). The sound calls on v0.1.14
  ([log](docs/log/v13-v0.1.14-2026-12-11.txt)).
- **STM32H7_CORE V1.3 with a Pico W (V13LINK, experimental):** one V1.3 with one Pico W, on 2026-12-23,
  an image from the same firmware sources with the Link 0.7.0: the Link's tests, 4 hours unattended
  with no error, a Bluetooth keyboard and a mouse ([results](https://github.com/Copper-And-Code/copper-and-code-link/blob/v0.7.0/docs/gates.md)).
- **Waveshare RP2350-Touch-LCD-4:** the v0.1.17 image, at 480x480: a 15 min soak at 57.74 fps
  ([log](docs/log/soak-rp2350-4848S040-2026-12-23.md)), the Ctrl-C, also in the shell and the editors
  ([log](docs/log/driver-ctrlc-2026-12-22.md)). On v0.1.16 board checks, LVGL, touch
  ([log](docs/log/v13-rp2350-before-v0.1.16-2026-12-19.md)). At 240x240, the
  board as Waveshare sells it, not tried since 2026-11-20, on LVGL 9.5
  ([log](docs/log/rp2350-nopsram-b20bb72-2026-11-20.txt)).
- **STM32H7_CORE V1.0:** v0.1.17 to v0.1.19 not tried. The v0.1.14 image tried on 2026-12-11: board checks,
  soft resets, LVGL and the GC, the panel at 57.98 fps, the sound calls with no amplifier
  ([log](docs/log/v10-v0.1.14-2026-12-11.txt)). Touch, speed, flash writes and a 15 min soak on the
  build of main at 3c433cd ([log](docs/log/v10-3c433cd-2026-12-11.txt)).
- **DEV190806042:** v0.1.17 to v0.1.19 not tried. Last tried on 2026-11-20 with a development build on
  LVGL 9.5 (v0.1.8-dirty) ([log](docs/log/dev-flash-v0.1.8-dirty-2026-11-20.txt)).
- **FK743M5-XIH6:** v0.1.17 to v0.1.19 not tried. Last tried on 2026-11-20 with a development build on
  LVGL 9.5 (v0.1.8-dirty) ([log](docs/log/fk-flash-v0.1.8-dirty-2026-11-20.txt)).

How this project was built, by whom and with which limits: [docs/how-it-was-built.md](docs/how-it-was-built.md).

Website: **https://copper-and-code.github.io/copper-and-code-mcu-boards/**. Part of
[Copper and Code](https://copper-and-code.github.io/copper-and-code/); the same MicroPython and
LVGL on Linux boards: [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards).

> A personal, experimental project for makers. Its author works at STMicroelectronics,
> which makes some of the chips used here; the project is not part of that work and uses
> public documentation only. It is not sponsored or endorsed by ST or by any other
> manufacturer of the boards and chips it uses; their names only identify the hardware.
>
> It is not affiliated with or endorsed by MicroPython, LVGL or PyDevices, whose
> names belong to their owners.

MicroPython + LVGL firmware for boards that upstream MicroPython does not cover, built as
out-of-tree boards and user C modules on MicroPython v1.29.0 and on the LVGL binding
[omnipython-lvgl](https://github.com/PyDevices/omnipython-lvgl) of PyDevices (the successor
of lvgl-micropython, now archived), with LVGL 9.6. The binding is built from
[our fork](https://github.com/Copper-And-Code/omnipython-lvgl), at tag `v9.6.3-cac.1`: PyDevices'
release 9.6.3 with one fix of ours on top (a constructor that gets NULL from LVGL raises
`RuntimeError` instead of crashing). PyDevices merged that fix
([#58](https://github.com/PyDevices/omnipython-lvgl/pull/58)) and the fix in the first patch below
([#60](https://github.com/PyDevices/omnipython-lvgl/pull/60)) on 2026-12-14; both are in their
pre-releases v9.6.4.dev1 and dev2, not yet in a release. Why the firmware stays on the fork for now:
[docs/decisions.md](docs/decisions.md). The build scripts apply more patches from `patches/`:

- `omnipython-lvgl/0001-lvmp-tlsf-lvgl96-mem-size.patch`: LVGL's TLSF pools with LVGL 9.6
  (the STM32 and RP2350 boards);
- `micropython/0001-rp2-board-sram-heap-hook.patch`: a board keeps part of the SRAM heap,
  for the RP2350's framebuffer when the PSRAM holds the heap;
- `micropython/0002-rp2-rp2350-no-dcp-option.patch`: a float build without the RP2350's
  double coprocessor, for the emulator variants;
- `micropython/0003-readline-drop-unknown-csi-sequences.patch`: the REPL drops the escape
  sequences it does not know (F5, Ctrl+arrows) instead of typing their last bytes;
- `micropython/0004-nimble-gattc-read-long.patch`: `bluetooth.BLE.gattc_read` reads values
  longer than one ATT packet (a BLE HID report map), for the ESP32;
- `esp-nimble/0001-npl-stop-a-callout-timer-before-freeing-its-event.patch`: ESP-IDF 5.5.2's
  NimBLE stops a timer before freeing its event (`scripts/build_esp32.sh` applies it to the
  ESP-IDF tree in place).

The pinned commits are in [docs/target.md](docs/target.md).

Every board ships a frozen `display_driver.py`, so `import display_driver` is all an
application needs, e.g. code generated by
[Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio). The names it offers
(`WIDTH`, `HEIGHT`, `start()`, `stop()`, `running()`, ...) and what a Ctrl-C does are the
same on every board: [docs/display-driver.md](docs/display-driver.md).

Beyond the [examples](examples/README.md): a Linux-like [shell](examples/shell/) on the screen,
with `vi`, `edit` and [Quick](docs/quick.md), an editor in windows that runs the program on the
board, and a [home](examples/home/README.md) that starts the shell and a touch menu of apps
(ESP32-4848S040, JC1060P470C-I-W-Y, STM32H7_CORE).

| Board | MCU | Display | State |
|---|---|---|---|
| [Waveshare RP2350-Touch-LCD-4](boards/rp2/WAVESHARE_RP2350_TOUCH_LCD_4/README.md) | RP2350B | 4" 480x480 RGB (ST7701S), GT911 touch | works, tested on hardware. Two resolutions, chosen at boot: **240x240** (shown as 2x2 pixels) as Waveshare ships it; **480x480** with an 8 MB QSPI PSRAM (APS6404L) soldered on the empty U9 footprint (since v0.1.8). At 480x480: 57.80 fps and touch on v0.1.16, a 15 min soak on v0.1.17. At 240x240: 57.73 fps and a 1 h soak on 2026-11-10, on omnipython-lvgl c34fbee (LVGL 9.5) |
| [STM32H7_CORE V1.3](docs/stm32h743.md) | STM32H743 | RGB panel on LTDC (1024x600 tested), GT911 touch | works, tested on hardware: 58.00 fps, SD card and touch on v0.1.16 (2026-12-19); a 15 min soak on v0.1.17 (2026-12-23). WiFi and Bluetooth with a Pico W: `V13LINK`, experimental, since v0.1.19 |
| [STM32H7_CORE V1.0](docs/stm32h743.md) | STM32H743 | RGB panel on LTDC (1024x600 tested), GT911 touch | works, tested on hardware: 57.98 fps on v0.1.14; touch and a 15 min soak on main at 3c433cd (2026-12-11) |
| [ESP32-4848S040](docs/esp32-4848s040.md) | ESP32-S3 | 4" 480x480 RGB (ST7701), GT911 touch | works, tested on hardware: 42.28 fps, a 15 min soak on v0.1.17 (2026-12-23); touch and audio on a build of 2026-12-18; SD card on v0.1.7 (2026-11-21) |
| [JC1060P470C-I-W-Y](docs/jc1060p470.md) (Guition) | ESP32-P4 (rev. 3) | 7" 1024x600 MIPI-DSI (JD9165), GT911 touch | works, tested on hardware, since v0.1.16: 60.8 fps, touch, audio and microphone (ES8311), microSD, Ethernet, Wi-Fi through the ESP32-C6, camera; a 15 min soak on v0.1.17 (2026-12-23). On the bench one board needed both USB cables at full backlight. Not tested: RS485, the BLE input |
| [DEV190806042](docs/stm32h743.md) | STM32H743 | RGB panel on LTDC (1024x600 tested), GT911 touch | works, tested on hardware before LVGL 9.6: 58.00 fps on v0.1.8-dirty (2026-11-20); touch and a 15 min soak on v0.1.5-dirty (2026-11-10) |
| [FK743M5-XIH6](docs/stm32h743.md) | STM32H743 | RGB panel on LTDC (1024x600 tested), GT911 touch | works, tested on hardware before LVGL 9.6: 58.00 fps and SD card on v0.1.8-dirty (2026-11-20); touch on v0.1.5-dirty (2026-11-10), a 15 min soak on v0.1.5-1-g3f8dc1d (2026-11-11) |
| [STM32F769I-DISCO](boards/stm32/STM32F769_DISCO/) (MB1225B) | STM32F769NI | MB1166 A-02: 4" 800x480 MIPI-DSI (OTM8009A), FT6206 touch | **in development, in no release yet**: tested on hardware, ~60 fps, touch, SD card, Ethernet, audio, `machine` on the Arduino connector |

The STM32H7_CORE V1.0 and V1.3 have sound from v0.1.14: beeps, tones and WAV files through the
DAC on PA5, to an amplifier such as a PAM8302 ([Sound](docs/stm32h743.md#sound-the-dac-on-pa5-stm32h7_core-v10-and-v13)).

## Build

```bash
scripts/build.sh <port> <BOARD> [VARIANT]   # pinned sources and toolchain in .work/,
                                            # patches/ applied, firmware in dist/
scripts/build.sh rp2 WAVESHARE_RP2350_TOUCH_LCD_4   # same as scripts/build_rp2.sh
scripts/build.sh stm32 STM32H7_CORE V13             # V10 or V13, the variant is required
scripts/build.sh esp32 ESP32_4848S040               # needs ESP-IDF v5.5.2, see scripts/build_esp32.sh
scripts/build.sh esp32 JC1060P470                   # needs ESP-IDF v5.5.5 (ESP32-P4 v3.2, docs/jc1060p470.md)
scripts/build.sh stm32 STM32F769_DISCO              # flash with st-flash (ST-LINK on the board)
```

The [Copper and Code Link](https://github.com/Copper-And-Code/copper-and-code-link) gives the
STM32H7_CORE V1.3 WiFi and Bluetooth through a Raspberry Pi Pico W. **Experimental**, tried on one
V1.3 with one Pico W. Two builds take files from its repository, from the directory
`copper-and-code-link` next to this one, or from `CCLINK_DIR`:

- `scripts/build.sh stm32 STM32H7_CORE V13LINK`, the V1.3 with the Link: without that
  repository the build stops;
- the BLE input of the ESP32-4848S040 (`blehid`, a Bluetooth mouse, keyboard or gamepad on the
  board): without it the image is built with no BLE input, and the build says so.

The releases carry V13LINK, marked experimental. Their ESP32 images are built with
`CCLINK_DIR=none`, without the BLE input ([docs/decisions.md](docs/decisions.md)).

The ESP32 build also patches ESP-IDF's NimBLE in the ESP-IDF checkout, only with
`PATCH_ESP_IDF=1` ([docs/esp32-4848s040.md](docs/esp32-4848s040.md)).

Flashing an STM32 board over USB: [docs/flash-dfu.md](docs/flash-dfu.md). Over the UART
(ST bootloader): `scripts/stm32_uart_flash.py flash <file>.hex --verify`; use the script
of a commit after v0.1.5, the older one fails on images over 1 MB, which every STM32 image
since v0.1.5 is (`docs/stm32h743.md`, Bench).

## Layout

```text
boards/<port>/<BOARD>/   board definitions (BOARD_DIR)
modules/                 user C modules (rgbpanel: RGB panel scan-out with PIO + DMA;
                         st_ltdc: LTDC and DMA2D on the STM32H743, and MIPI-DSI on the F769;
                         esp_rgb: RGB panel on the ESP32-S3; esp_dsi: MIPI-DSI on the ESP32-P4;
                         esp_camera: MIPI-CSI camera on the ESP32-P4)
python/                  frozen drivers (display_driver.py, gt911.py, ui.py, buzzer.py)
examples/                small LVGL examples to run with mpremote
scripts/                 build scripts; UART flasher and script runner (STM32)
patches/<project>/       patches to the pinned external sources, applied by the build scripts
licenses/                the license texts of the code of others in the images (scripts/licenses.py)
tests/hil/               tests run on the board with mpremote; tests/host/ on the unix port
docs/                    measurements, logs (docs/log/), credits, upstream reports
hardware/                a printable box for the RP2350-Touch-LCD-4 (CadQuery, untested)
```

## License

The code of this repository is MIT, see [LICENSE](LICENSE), except the font in `examples/shell/ansifont.py`: SIL OFL 1.1, see [OFL.txt](examples/shell/OFL.txt). Third-party data and provenance (e.g. the ST7701S init
sequence from Waveshare's demo) are listed in [docs/CREDITS.md](docs/CREDITS.md).

Each patch of `patches/` is under the license of the files it changes: MIT for
`patches/micropython/` (MicroPython) and `patches/omnipython-lvgl/` (omnipython-lvgl),
Apache-2.0 for `patches/esp-nimble/` (NimBLE, in Espressif's esp-nimble).

The firmware images of the releases are built from this repository together with code of
others, which keeps its own license; the MIT license of this repository does not apply to it:

- in every image: MicroPython (MIT, with the third-party parts its `LICENSE` lists, such as
  littlefs, FatFs and uzlib), LVGL (MIT, with the libraries and fonts it bundles) and
  omnipython-lvgl (MIT);
- in the ESP32 images: ESP-IDF (Apache-2.0) and the third-party code it links (FreeRTOS, lwIP,
  Mbed TLS, wpa_supplicant, newlib, NimBLE and others, see ESP-IDF's `COPYRIGHT.rst`), and
  Espressif's Wi-Fi, PHY and Bluetooth libraries (Apache-2.0); in the
  ESP32-4848S040's, HomeDing's ST7701 init sequence (BSD-3-Clause,
  [LICENSE-HomeDing.txt](modules/esp_rgb/LICENSE-HomeDing.txt)); in the JC1060P470's, the JD9165
  init sequence and the OV02C10 camera driver, Espressif's code (Apache-2.0);
- in the STM32 images: STMicroelectronics' HAL and CMSIS (BSD-3-Clause), Arm's CMSIS-Core
  (Apache-2.0), and STMicroelectronics' USB device library in MicroPython's `ports/stm32/usbdev`,
  under the MCD-ST Liberty SW License Agreement V2 (SLA0044), which lets it run only on
  STMicroelectronics devices and keeps it out of any open-source license;
- in the RP2350 image: the Raspberry Pi Pico SDK (BSD-3-Clause), TinyUSB (MIT) and Mbed TLS
  (Apache-2.0).

The texts of these licenses are in `licenses/`, but for MicroPython's, LVGL's and, in the RP2350
image, the Pico SDK's, TinyUSB's and Mbed TLS's, which are read from the pinned sources at build
time (`licenses/README.md`). `scripts/build.sh` puts those of what an image links in
`<image>-licenses.zip`, next to the image in `dist/`, and a release carries that zip
with each image (from v0.1.13; the earlier releases do not have it). The kits
of the ESP32-4848S040 and of the STM32H7_CORE made by
[Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio) carry the
same texts, in their `licenses` folder.
