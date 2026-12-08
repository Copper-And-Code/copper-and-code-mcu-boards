# Security

## Reporting a vulnerability

Report it in private, by email to **copper.e.code@gmail.com**, not in a public issue. Say what
is affected, the firmware (release or commit) and the board, and how to reproduce it. This is a
personal project kept by one person, and there is no bounty.

## What is in scope

- The firmware images of the releases, and what this repository adds to MicroPython: the board
  definitions, the C modules in `modules/`, the frozen drivers in `python/`, the patches in
  `patches/`.
- The examples, and in particular those that talk on the network (`examples/weather.py`, the
  home's apps that use Wi-Fi) or read files from the card.
- The scripts that build and flash: `scripts/`.

## What is not

- The IDE: report it to
  [Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio), at the same
  address. The Linux boards:
  [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards).
- MicroPython, LVGL, omnipython-lvgl, ESP-IDF, the Pico SDK, STMicroelectronics' libraries and
  the other projects the firmware is built from, unless the fault comes from a patch of
  `patches/`: report to them.
- A board reachable from its serial port or its USB: MicroPython gives whoever holds the REPL
  full control of the board, by design.

## Supported versions

Only the latest release. A fix goes into the next one.
