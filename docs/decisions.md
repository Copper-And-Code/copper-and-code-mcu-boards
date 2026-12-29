# Decisions

Each entry: the date, what was decided and why. Newer entries go at the end.

## 2026-12-08: the license texts of the firmware live in this repository

The images of the releases hold code of others under its own licenses (README, "License"), and
the releases did not carry the texts. Copper and Code Studio's kits did, from its
`tools/kits/licenses/`. Decided, in the audit of 2026-12-08 (task M4):

- the texts are in `licenses/` of this repository, the one that builds the images: a change of
  a pin (MicroPython, omnipython-lvgl, ESP-IDF) and the check of its texts happen here, in the
  same commit. `scripts/licenses.py` refuses a text whose first line names another version than
  the pinned one;
- `scripts/build.sh` and `scripts/build_esp32.sh` leave `<image>-licenses.zip` next to each image,
  and a release carries it and lists it in `SHA256SUMS` (`docs/programming.md`);
- Studio's kits are meant to take the texts from here, as they already take files of this
  repository (`boardFiles` of `tools/board_kit.py`), but they do not yet: Studio still keeps its
  own copy in `tools/kits/licenses/`. The texts here were taken from Studio's `213118a`, but for
  `stm32/libm.txt`, which the script makes from the linker's map of each build; they were
  corrected since (code128 is BSD-2-Clause, LVGL's TLSF added). Pointing Studio's kits at this
  folder is a change for Studio's maintainers, not made here.

## 2026-12-08: no code of the Copper and Code Link in a release, while its repository is not public

The Copper and Code Link's host modules (`cclink`, `blehid`, `cclink_boot.py`, the companion's
`socket.py`, `network.py`, `ssl.py`, `tls.py`) live in the copper-and-code-link repository,
which is not published yet. An image that froze them would ship code whose source nobody can
read, under no published license. Decided, on review of pull request #2:

- until copper-and-code-link is public, no image of a release holds code of the Link;
- the ESP32-4848S040 images of the releases are built with `CCLINK_DIR=none`, so without BLE
  input (`display_driver.mouse` is `None`), and the build log must say
  `built without Copper and Code Link: no BLE input (CCLINK_DIR=none)`;
- `V13LINK` goes in no release: it cannot be built without the Link. The STM32H7_CORE's
  release images stay `V10` and `V13`;
- the steps are in `docs/programming.md`, "For the maintainer: what a release carries".
  When copper-and-code-link is published, a new entry here replaces this one.

## 2026-12-15: the binding stays on our fork until PyDevices releases 9.6.4

PyDevices merged our two fixes on 2026-12-14: the constructor that gets NULL
([#58](https://github.com/PyDevices/omnipython-lvgl/pull/58), `a134cf7`, the same code as our
fork's `2e14f26` but for four comments) and `#undef LV_MEM_SIZE` in `lvmp_tlsf.c`
([#60](https://github.com/PyDevices/omnipython-lvgl/pull/60), `55c8e39`, the line of
`patches/omnipython-lvgl/0001-lvmp-tlsf-lvgl96-mem-size.patch`). Both are in the tags
v9.6.4.dev1 and v9.6.4.dev2, which PyDevices marks as pre-releases; their latest release is
still 9.6.3, which has neither. Decided: `OPL_SHA` stays at our fork's `v9.6.3-cac.1` for now.
Why:

- a pre-release is not a pin to build releases on;
- the dev tags bring more than our two fixes. PyDevices #59 adds a guard whose finaliser drops
  LVGL's state at every soft reset, requires `MICROPY_ENABLE_FINALISER`, calls a hook at the end
  of every `lv.init()`, and lets a build replace LodePNG with `pngio`. The soft reset is checked on
  the STM32H7_CORE only, by `tests/hil/stm32/t02_lvgl_softreset.py` and `t03_softreset.py`; the
  ESP32-4848S040 and the RP2350 have no such test yet. So the move needs a soft-reset check
  written for those two first, then a full round of hardware tests on the V1.3, the V1.0, the
  ESP32-4848S040 and the RP2350;
- Copper and Code Studio (its simulator and the web runtime) and the Linux boards build the same
  commit `2e14f26`: the binding should move in the three repositories together.

When PyDevices releases 9.6.4 (or later) with #58 and #60: in `scripts/build.sh` and
`scripts/build_esp32.sh`, move `OPL_URL` to `https://github.com/PyDevices/omnipython-lvgl.git`
and `OPL_SHA` to the commit of that release's tag,
drop `patches/omnipython-lvgl/0001-lvmp-tlsf-lvgl96-mem-size.patch`, check the license texts
(`scripts/licenses.py`), run the hardware tests, and tell Studio and the Linux boards. Until then
the fork is the source of the binding; after it, the fork stays only as the place for a future fix
of ours that PyDevices has not taken yet.

## 2026-12-24: V13LINK goes in the releases, as experimental

[copper-and-code-link](https://github.com/Copper-And-Code/copper-and-code-link) is public, under
the MIT license, so an image can freeze its host modules and say where their source is. This entry
replaces the one of 2026-12-08 about it. Decided:

- a release carries `STM32H7_CORE-V13LINK-<version>` next to `V10` and `V13`, marked **experimental**:
  tried on one V1.3 with one Pico W. Who has no companion wants `V13`;
- the release of the Link is pinned, `CCLINK_REF` in `scripts/build.sh`, and built from its tag. The
  build prints the version it found and says when it is another one;
- the image's `licenses.zip` names the Link and holds its license. The companion's own firmware (the
  Pico W's) is not in our releases: its radio stack is under other terms, and it is a matter of the
  Link's repository;
- the STM32H7_CORE V1.0 gets no such image: it has never been tried with a companion;
- the ESP32 images of the releases stay without BLE input (`CCLINK_DIR=none`): the reason of
  2026-12-08 is gone, but a release image with it has not been through the tests. To decide apart.

## 2026-12-29: the binding is PyDevices' release 9.6.4, not our fork

PyDevices released [omnipython-lvgl v9.6.4](https://github.com/PyDevices/omnipython-lvgl/releases/tag/v9.6.4)
(`4e54885`) on 2026-12-28, with #58 and #60. This entry replaces the one of 2026-12-15. Decided:

- `OPL_URL` and `OPL_SHA` of `scripts/build.sh` and `scripts/build_esp32.sh` name that release;
  `patches/omnipython-lvgl/` is gone. LVGL is the same commit as before (`d8a4e1d`);
- our own handling of the soft reset stays: the board hooks of the STM32 and RP2350 boards, and
  `lvgl_guard()` in the `_boot.py` of the ESP32 ones. The guard that 9.6.4 adds to `lv.init()`
  (#59) does the same work, and doing it twice only clears the same variables again. Taking ours
  out is a change of its own, after the round on the boards: if something breaks, it is clear
  which of the two did it;
- `tests/hil/softreset_host.py` with `tests/hil/t14_lvgl_softreset.py` checks the soft reset on
  every board, from six states LVGL can be left in. The test asked for on 2026-12-15;
- nothing of this is merged or released before the soft-reset test and a full round on the
  boards: V1.3, V1.0, ESP32-4848S040, RP2350, and the JC1060P470, which was not here on 2026-12-15.
  Done the same day, no fault of the binding found: `docs/log/opl-9.6.4-2026-12-29.md`;
- Copper and Code Studio (its simulator and the web runtime) and the Linux boards build the binding
  too, from the fork's `2e14f26`. Studio's README says that the board, the simulator and the browser
  run the same engine, compiled from the same sources: the three releases come out together, or that
  README says for a while that the versions differ.

The fork stays only as the place for a future fix of ours that PyDevices has not taken yet.
