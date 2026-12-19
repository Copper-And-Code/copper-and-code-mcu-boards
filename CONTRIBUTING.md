# Contributing to copper-and-code-mcu-boards

Thank you for your interest. This is a personal project, kept by one person: answers may take some
days, and not every proposal will be taken.

## Reporting a bug

Open an issue with the **Bug** template. Say:

- the board, and the panel if it has more than one;
- the firmware: the release (`ESP32_4848S040-v0.1.12.bin`, ...) or the commit you built, and what
  `import os; os.uname()` prints on the board;
- how the board is connected (its own USB, a USB-serial adapter) and the operating system of the
  computer;
- what you did, what you expected and what happened, with the text of the console;
- the smallest program that shows it.

A board this repository does not have yet goes in the **New board** template. A problem of the
IDE belongs to [Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio),
one of a Linux board to [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards).

A security problem is not reported in an issue: see [SECURITY.md](SECURITY.md).

## Building and testing

`scripts/build.sh <port> <BOARD> [VARIANT]` fetches the pinned sources and, for the rp2 and stm32
ports, the toolchain, and builds; the esp32 port needs ESP-IDF installed at the board's version, v5.5.2
(v5.5.5 for the JC1060P470; `IDF_PATH`, see `scripts/build_esp32.sh`)
([README](README.md#build), [Building](docs/target.md)). The CI builds the boards of the
releases when a push or a pull request changes their files. Before a pull request:

- build every board your change touches;
- run the host tests that concern it (`tests/host/`: each file says how, on CPython or on
  MicroPython's unix port), and `tests/host/test_build_patches.sh` after a change to `scripts/` or `patches/`;
- on hardware, run the tests of `tests/hil/` for the boards you have, and keep their output in
  `docs/log/`. Say which boards you could not try.

## Pull requests

- One change per pull request, with a description of what it changes, why, and how you checked
  it.
- Code, comments, commit messages and documents in English.
- What you write in a document is what you checked: a claim that was not verified stays out, or
  says that it was not verified. A measurement says on which board and which commit.
- A change to the sources of others (MicroPython, omnipython-lvgl, ESP-IDF) goes in `patches/`
  with a draft for its upstream in `docs/upstream/`.
- The code of this repository is MIT ([LICENSE](LICENSE)), but for the files that say otherwise
  (`examples/shell/ansifont.py`, SIL OFL 1.1): a contribution is accepted under the license of
  the file it changes, MIT for a new file.
  Code of others keeps its license; its text goes in `licenses/` (`scripts/licenses.py`).

## Contributions written with an AI assistant

They are welcome: most of this repository was written by AI agents under the author's direction
(the commits say so with `Co-Authored-By`; [how it was built](docs/how-it-was-built.md) says it in full). Say so in the pull request, with the tool you used,
and read and test what you submit as if you had written it yourself: you answer for it.

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md).
