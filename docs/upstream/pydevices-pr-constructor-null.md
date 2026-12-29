<!--
Sent on 2026-12-11: PyDevices/omnipython-lvgl pull request #58,
https://github.com/PyDevices/omnipython-lvgl/pull/58 (from the branch constructor-null of
Copper-And-Code/omnipython-lvgl). The text filed is the one in the pull request; this draft,
written on 2026-12-08 in the audit of the public repositories, is kept as the record.
The sections "Before sending" and "The upstream's rules" are notes for the author: leave them
out of what is filed.
-->

> **Sent on 2026-12-11** as [PyDevices/omnipython-lvgl#58](https://github.com/PyDevices/omnipython-lvgl/pull/58),
> **merged on 2026-12-14** (`a134cf7`), in the release v9.6.4 of 2026-12-28.

# A constructor that gets NULL from LVGL raises `RuntimeError` instead of crashing

## Smallest case

On any port, before a display exists:

```python
import lvgl as lv
lv.init()
lv.obj()
```

LVGL 9.6 returns NULL from `lv_obj_create(NULL)` when there is no display (9.5 stopped on an
assertion). The generated `make_new()` checks `!lv_obj`, but `lv_to_mp()` has already turned
NULL into `None`, so the `None` goes on and is read as an LVGL object: a segmentation fault
(MicroPython on a board resets; in WebAssembly the page stops).

## The change

Commit `2e14f26` of [Copper-And-Code/omnipython-lvgl](https://github.com/Copper-And-Code/omnipython-lvgl/commit/2e14f26b860c3f8660f2924a470fd683816837a5)
(branch `cac/9.6.3`, tag `v9.6.3-cac.1`, on top of release 9.6.3): `binding/emit_c_micropython_style.py`
compares with `mp_const_none` and raises
`RuntimeError("LVGL could not create the object: is there a display?")`; the two generated
files follow. The firmware v0.1.12 of copper-and-code-mcu-boards and Copper and Code Studio
0.9.9 are built from it.

## Versions

Release 9.6.3 (`a3565a4`). Still the same on `main` at `f806ec6a8b` (checked on 2026-12-11): line 515 of
`binding/emit_c_micropython_style.py` is `if (!lv_obj) return mp_const_none;`.

## Before sending

- Rebase on `main` and run `./regenerate_all.sh`: the generated files must come from the
  generator, as CONTRIBUTING.md asks.
- Add a test under `ports/micropython/tests` (constructing an object with no display raises).
- The CircuitPython output changes the same way: say so.
- Not verified in this audit: whether the CPython port has the same path.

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
  request anyway, as the commits of copper-and-code-mcu-boards do (`Co-Authored-By`).
- [Code of conduct](https://github.com/PyDevices/.github/blob/main/CODE_OF_CONDUCT.md) of the
  organisation.
