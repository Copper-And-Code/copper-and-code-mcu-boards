# License texts

The texts of the licenses of the code of others that the firmware images hold. `scripts/licenses.py`
puts those of one image in `dist/<image>-licenses.zip` after each build of a board that
`licenses/<port>.md` covers (all the boards of the releases; not the STM32F769I-DISCO), with `LICENSES.md`
made from `rp2.md`, `stm32.md`, `esp32.md` or `esp32p4.md`; see the comment at the top of the script.

- `common/`: in every image (MicroPython's file systems and libraries, LVGL's libraries and
  fonts, omnipython-lvgl);
- `stm32/`, `esp32/`: in the images of that port.
- `esp32p4/`: in the JC1060P470's image (ESP32-P4), over `esp32/`: a text of the same name here
  replaces that of `esp32/`. The ESP32-P4 is built with ESP-IDF 5.5.5 (its chip v3.2 does
  not start on 5.5.2), the ESP32-S3 with 5.5.2: the ESP-IDF texts are here again with their first
  line for 5.5.5 (their sources are the same in both versions, checked 2026-12-17).

The first line of each text names its source. Texts that the build reads from the pinned
sources (MicroPython's and LVGL's licenses; on the RP2350 the Pico SDK's, TinyUSB's and Mbed
TLS's; the maths library's notices, from the linker's map) are not kept here.

This folder is the source of these texts for Copper and Code Studio's kits too
(`docs/decisions.md`, 2026-12-08). The texts came from Studio's `tools/kits/licenses/` at
`213118a`, where they had been checked against their sources; Studio's `stm32/libm.txt` is made
by the script here instead, from the map of each build.
