# Licenses of the firmware

The texts of the licenses of what the firmware image `{IMAGE}` holds. Keep this folder with
the image when you pass it on.

Built by [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards)
for {BOARD} from MicroPython {MPY_REF} and omnipython-lvgl {OPL_SHA} with LVGL {LVGL}, and ESP-IDF v{IDF_VER}. What it
links, read from the linker's map of a build of the same sources:

| Part | License | Text |
|---|---|---|
| copper-and-code-mcu-boards: the board and its drivers | MIT | `copper-and-code-mcu-boards.txt` |
| The ST7701 init sequence of the panel, from HomeDing | BSD-3-Clause | `HomeDing.txt` |
| MicroPython | MIT, with the third-party parts it lists | `MicroPython.txt` |
| littlefs, the file system of the flash | BSD-3-Clause | `littlefs.txt` |
| FatFs (oofatfs), the file system of the card | BSD-1-Clause | `oofatfs.txt` |
| uzlib, for `deflate` | Zlib | `uzlib.txt` |
| re1.5, for `re` | BSD-3-Clause | `re1.5.txt` |
| Berkeley DB 1.x, for `btree` | BSD | `berkeley-db.txt` |
| omnipython-lvgl, the binding of LVGL | MIT | `omnipython-lvgl.txt` |
| LVGL | MIT | `LVGL.txt` |
| In LVGL: LodePNG, QR Code generator, AnimatedGIF, code128, printf, TLSF (the allocator of the pools) | Zlib, MIT, Apache-2.0, BSD-2-Clause, MIT, BSD-3-Clause | `lodepng.txt`, `qrcodegen.txt`, `AnimatedGIF.txt`, `code128.txt`, `printf.txt`, `lv_tlsf.txt` |
| In LVGL's built-in fonts: Montserrat and the symbols of Font Awesome 5 | SIL OFL 1.1 | `Montserrat-OFL.txt`, `FontAwesome5.txt` |
| ESP-IDF, and Espressif's Wi-Fi, PHY and Bluetooth controller libraries | Apache-2.0 | `ESP-IDF.txt` |
| The third-party code of ESP-IDF and of the chip's ROM, summarised by Espressif | various | `ESP-IDF-COPYRIGHT.txt` |
| In ESP-IDF: FreeRTOS, lwIP, Mbed TLS, wpa_supplicant, newlib, NimBLE, mDNS, TLSF, the SD/MMC driver | MIT, BSD-3-Clause, Apache-2.0, BSD-3-Clause, BSD, Apache-2.0, Apache-2.0, BSD-3-Clause, ISC | `FreeRTOS.txt`, `lwIP.txt`, `MbedTLS.txt`, `wpa_supplicant.txt`, `newlib.txt`, `NimBLE.txt`, `mdns.txt`, `TLSF.txt`, `sdmmc.txt` |

The GCC runtime libraries (libgcc, libstdc++) are under the GCC Runtime Library Exception,
which asks for no notice.

Each text names its source on its first line.
