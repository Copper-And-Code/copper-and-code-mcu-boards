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
