# Licenses of the firmware

The texts of the licenses of what the firmware image `{IMAGE}` holds. Keep this folder with
the image when you pass it on.

Built by [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards)
for {BOARD} from MicroPython {MPY_REF} and omnipython-lvgl {OPL_SHA} with LVGL {LVGL}. What it
links, read from the linker's map of a build of the same sources:

| Part | License | Text |
|---|---|---|
| copper-and-code-mcu-boards: the board and its drivers | MIT | `copper-and-code-mcu-boards.txt` |
| MicroPython | MIT, with the third-party parts it lists | `MicroPython.txt` |
| The Raspberry Pi Pico SDK | BSD-3-Clause | `pico-sdk.txt` |
| TinyUSB, the USB device stack | MIT | `TinyUSB.txt` |
| Mbed TLS, for `hashlib`, `cryptolib` and `tls` | Apache-2.0 | `MbedTLS.txt` |
| The maths library, from fdlibm and musl | Sun's permissive notice, MIT | `libm.txt` |
| littlefs, the file system of the flash | BSD-3-Clause | `littlefs.txt` |
| FatFs (oofatfs), the file system of the card | BSD-1-Clause | `oofatfs.txt` |
| uzlib, for `deflate` | Zlib | `uzlib.txt` |
| re1.5, for `re` | BSD-3-Clause | `re1.5.txt` |
| omnipython-lvgl, the binding of LVGL | MIT | `omnipython-lvgl.txt` |
| LVGL | MIT | `LVGL.txt` |
| In LVGL: LodePNG, QR Code generator, AnimatedGIF, code128, printf, TLSF (the allocator of the pools) | Zlib, MIT, Apache-2.0, BSD-2-Clause, MIT, BSD-3-Clause | `lodepng.txt`, `qrcodegen.txt`, `AnimatedGIF.txt`, `code128.txt`, `printf.txt`, `lv_tlsf.txt` |
| In LVGL's built-in fonts: Montserrat and the symbols of Font Awesome 5 | SIL OFL 1.1 | `Montserrat-OFL.txt`, `FontAwesome5.txt` |

The GCC runtime library (libgcc) is under the GCC Runtime Library Exception, which asks for no
notice.

Each text names its source on its first line.
