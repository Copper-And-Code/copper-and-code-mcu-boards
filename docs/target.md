# Build target and pinned inputs

Recorded 2026-10-29 (Phase 0), for the RP2350 board. Since 2026-12-07 (v0.1.11) every board uses
omnipython-lvgl from Copper-And-Code/omnipython-lvgl, our fork of PyDevices/omnipython-lvgl, at `OPL_SHA`
in `scripts/build_esp32.sh` and `scripts/build.sh` (`2e14f26b860c3f8660f2924a470fd683816837a5`, tag v9.6.3-cac.1
on the fork's branch `cac/9.6.3`: release 9.6.3 with one fix, a constructor that gets NULL from LVGL
raises `RuntimeError` instead of crashing, merged upstream as PyDevices/omnipython-lvgl#58 on 2026-12-14; v0.1.11 had 9.6.3 itself, `a3565a4`), with its `lvgl` submodule (LVGL 9.6.0, `d8a4e1d`), and the patch in
`patches/omnipython-lvgl/` for the boards with LVGL's TLSF pools (stm32, rp2). From 2026-11-10 to v0.1.10 it was
PyDevices/omnipython-lvgl `a13f5c7` (tag v9.5.54, LVGL 9.5, `85aa60d`; `665dec5` from 2026-11-11, `c34fbee` before);
the lvgl-micropython and lvgl-bindings rows below are the RP2350 inputs up to v0.1.5.

| Input | Commit | Tag / note |
|---|---|---|
| micropython/micropython | `0fd6c573ea815774668bbb16b8e197c8822368b2` | `v1.29.0` |
| micropython `lib/pico-sdk` | `98a542c1a62fb549ffb5d66a3e5892b06276b670` | `2.3.0` |
| PyDevices/lvgl-micropython | `3e287e725886673d0a3b019a68d83ccf66ae4196` | HEAD on 2026-10-29 |
| PyDevices/lvgl-bindings | `7740c2fae0daa10992f5f8fe54acf670a70e2d3b` | `v9.5.23`, = `LVGL_BINDINGS_COMMIT` |
| lvgl (submodule of lvgl-bindings) | `85aa60d18b3d5e5588d7b247abf90198f07c8a63` | LVGL 9.5 |
| Copper-And-Code/RP2350Touch4-Exp (reference only) | `a78b701595a8c57695069e0a637ad549d2b5e082` | |

| Tool | Version |
|---|---|
| arm-none-eabi-gcc | xPack 15.2.1-1.1 (`work/tools/`, 15.2.1 20251203) |
| picotool | 2.0.0 (`~/.pico-sdk/picotool/2.0.0`) |
| mpremote | 1.27.0 |
| Python | 3.11.7 |

## Workspace layout

```text
work/
  micropython/                 v1.29.0, rp2 + unix submodules
  omnipython-lvgl/             PyDevices, at OPL_SHA, with lvgl submodule
  copper-and-code-mcu-boards/  this repo
  tools/                       xPack toolchain
../RP2350Touch4-Exp/           reference C demo (read only)
```

## Build commands

`scripts/build_rp2.sh` does all of this with the pins above (sources in `.work/` unless
`WORK_DIR` is set). By hand, in the workspace:

```bash
export PATH=$PWD/tools/xpack-arm-none-eabi-gcc-15.2.1-1.1/bin:$PATH
B=$PWD/copper-and-code-mcu-boards/boards/rp2/WAVESHARE_RP2350_TOUCH_LCD_4

# with LVGL (default manifest; omnipython-lvgl beside copper-and-code-mcu-boards, or
# LVMP_DIR=<omnipython-lvgl>/ports/micropython)
make -C micropython/ports/rp2 BOARD_DIR=$B BUILD=build-TLCD4 -j

# bring-up build without LVGL
make -C micropython/ports/rp2 BOARD_DIR=$B BUILD=build-TLCD4-nolvgl FROZEN_MANIFEST=$B/manifest_nolvgl.py -j
```

MicroPython 1.29 takes the LVGL C module from the manifest
(`include("$(LVMP_DIR)/manifest.py")`, which calls `c_module(".")`), not from
`USER_C_MODULES`. `LVMP_DIR` reaches the manifest as the CMake variable
`MICROPY_MANIFEST_LVMP_DIR`, set in `mpconfigboard.cmake`.
