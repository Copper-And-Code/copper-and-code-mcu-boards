<!--
Sent on 2026-12-14: PyDevices/omnipython-lvgl pull request #60,
https://github.com/PyDevices/omnipython-lvgl/pull/60 (from the branch lvmp-tlsf-lvgl96 of
Copper-And-Code/omnipython-lvgl). The text filed is the one in the pull request; this draft,
written on 2026-12-08 in the audit of the public repositories, is kept as the record.
The sections "Before sending" and "The upstream's rules" are notes for the author: leave them
out of what is filed.
-->

> **Sent on 2026-12-14** as [PyDevices/omnipython-lvgl#60](https://github.com/PyDevices/omnipython-lvgl/pull/60),
> **merged the same day** (`55c8e39`), in the release v9.6.4 of 2026-12-28.

# `lvmp_tlsf.c`: LVGL 9.6 defines `LV_MEM_SIZE` with every allocator

## Smallest case

Build the MicroPython port with LVGL's TLSF pools (`LVMP_POOL_TLSF`, as the STM32 and RP2350
boards of copper-and-code-mcu-boards do) against release 9.6.3, with `-Werror`:
`ports/micropython/src/lvmp_tlsf.c` defines `LV_MEM_SIZE` after `lv_conf_internal.h` of LVGL
9.6 has defined it already, and the build stops on the redefinition. Before 9.6,
`lv_conf_internal.h` defined it only with `LV_STDLIB_BUILTIN`.

## The change

`patches/omnipython-lvgl/0001-lvmp-tlsf-lvgl96-mem-size.patch` of copper-and-code-mcu-boards:
`#undef LV_MEM_SIZE` before the `#define`. One line.

## Versions

Release 9.6.3 (`a3565a4`). Still the same on `main` at `f806ec6a8b` (checked on 2026-12-11): line 32 of
`ports/micropython/src/lvmp_tlsf.c` defines it with no `#undef`.

## Before sending

- Check that upstream's CI builds a port with `LVMP_POOL_TLSF`; if none does, say which build
  shows it and offer one.
- The pull request of the pools (#6) came from the same author: link it.

## The upstream's rules (read on 2026-12-08)

- [CONTRIBUTING.md](https://github.com/PyDevices/omnipython-lvgl/blob/main/CONTRIBUTING.md): a
  change to the generator, `lv_conf.h` or the LVGL submodule is regenerated with
  `./regenerate_all.sh` and the files under `generated/` are committed with it; the tests are
  `pytest -q tests ports/micropython/tests ports/circuitpython/tests` and the CPython ones; "don't
  commit changes inside an interpreter checkout".
- The [pull request template](https://github.com/PyDevices/.github/blob/main/PULL_REQUEST_TEMPLATE.md)
  asks, in plain prose, what changes for a user, why, how it was checked (what was run and what was
  seen) and what was not verified.
- Neither file says anything about contributions written with an AI assistant. Say it in the pull
  request anyway, as this repository's own commits do (`Co-Authored-By`).
- [Code of conduct](https://github.com/PyDevices/.github/blob/main/CODE_OF_CONDUCT.md) of the
  organisation.
