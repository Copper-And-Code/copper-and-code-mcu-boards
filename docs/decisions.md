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
