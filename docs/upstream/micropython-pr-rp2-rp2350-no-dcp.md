<!--
Draft pull request for micropython/micropython. Written on 2026-12-08 in the audit of the public repositories. Not filed.
Review, then file it yourself: no agent opens issues or pull requests upstream.
The sections "Before sending" and "The upstream's rules" are notes for the author: leave them
out of what is filed.
-->

# rp2: `MICROPY_RP2350_NO_DCP`, a float build without the RP2350's double coprocessor

## The case

On the RP2350 (Arm), `ports/rp2/CMakeLists.txt` always builds floats with
`float_aeabi_dcp.S` and wraps `__aeabi_f2d` with the SDK's version, which use the double
coprocessor (DCP). An emulator of the RP2350 that has no DCP (the `raspi-pico2` machine of
QEMU used by the Velxio simulator) stops at the first float that goes through it. The
copper-and-code-mcu-boards `VELXIO` variant of the RP2350-Touch-LCD-4 builds with
`PICO_DEFAULT_DOUBLE_IMPL compiler` and this option.

Smallest case: a firmware for the RP2350 run on a machine without the DCP, then `print(1.5)`
at the REPL. Not run again in this audit: the case is the reason the variant was made
(`boards/rp2/WAVESHARE_RP2350_TOUCH_LCD_4/mpconfigvariant_VELXIO.cmake`).

## The change

`patches/micropython/0002-rp2-rp2350-no-dcp-option.patch`: with `MICROPY_RP2350_NO_DCP` set,
`pico_float_micropython` takes `float_common_m33.S` (the M33 FPU only) and `__aeabi_f2d` is
not wrapped. Unset, nothing changes.

## Versions

MicroPython v1.29.0. Still the same on `master` at `e7aa3ab1ab` (2026-12-08): the RP2350 branch
of `ports/rp2/CMakeLists.txt` takes `float_aeabi_dcp.S` unconditionally.

## Before sending

- Upstream may not want an option for emulators. Ask in an issue or a discussion first.
- The real hardware always has the DCP: say so in the pull request.

## The upstream's rules (read on 2026-12-08)

- [CONTRIBUTING.md](https://github.com/micropython/micropython/blob/master/CONTRIBUTING.md) sends
  to the [Contributor Guidelines](https://github.com/micropython/micropython/wiki/ContributorGuidelines)
  and the [Code Conventions](https://github.com/micropython/micropython/blob/master/CODECONVENTIONS.md).
- Every commit is signed off (`git commit -s`), with the contributor's full real name and a working
  e-mail address: the owner does that, not an agent. The title starts with the path of what it
  changes (`rp2:`, `shared/readline:`, `extmod/nimble:`).
- **Generative AI** ([policy](https://github.com/micropython/micropython/wiki/ContributorGuidelines#generative-ai-policy)):
  AI tools are welcome, but the human contributor reads and validates the code, answers the
  review personally (no copying to and from a chatbot), and does not let an agent open the pull
  request. The [pull request template](https://github.com/micropython/micropython/blob/master/.github/pull_request_template.md)
  asks every pull request to answer "I used generative AI tools when creating this PR, but a human
  has checked the code and is responsible for the code and the description above": this change
  was written with an AI assistant, so that is the answer, and the owner must have read it first.
- The template also asks for a summary, what was tested and on which boards, and the trade-offs
  (code size).
