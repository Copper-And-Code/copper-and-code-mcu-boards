<!--
Draft pull request for micropython/micropython. Written on 2026-12-08 in the audit of the public repositories. Not filed.
Review, then file it yourself: no agent opens issues or pull requests upstream.
The sections "Before sending" and "The upstream's rules" are notes for the author: leave them
out of what is filed.
-->

# rp2: let a board keep part of the SRAM heap (`MICROPY_BOARD_SRAM_HEAP`)

## The case

A board with PSRAM gets its GC heap there (`MICROPY_HW_ENABLE_PSRAM`), and the SRAM heap goes
to the GC too (split heap) or is left unused. A board that needs a large buffer in SRAM has no
way to take it before `gc_init()`. The Waveshare RP2350-Touch-LCD-4 with an APS6404L on U9 needs
a 480x480 RGB565 framebuffer (450 KiB) in SRAM: its panel DMA reads the framebuffer
continuously, and a DMA that reads PSRAM through the QMI holds up the panel DMA. With the
framebuffer in SRAM it does not (`docs/rp2350-touch-lcd4.md`, section PSRAM).

There is no fault to show: the change is a hook, and without it a board must allocate the
buffer from the GC heap (where it can land in PSRAM) or patch `main.c`.

## The change

`patches/micropython/0001-rp2-board-sram-heap-hook.patch` of copper-and-code-mcu-boards:
`ports/rp2/main.c` calls `MICROPY_BOARD_SRAM_HEAP(&start, &end, psram_size)` once before the
GC is set up, with the SRAM heap bounds and the PSRAM size (0 without PSRAM); the board may
shrink the range, or empty it when PSRAM takes the heap. `ports/rp2/mpconfigport.h` defines
it as nothing by default, so no board changes.

## Versions

MicroPython v1.29.0 (`0fd6c573ea`). Still missing on `master` at `e7aa3ab1ab` (2026-12-08):
`ports/rp2/main.c` calls `gc_init(&__GcHeapStart, &__GcHeapEnd)` directly.

## Before sending

- Port the patch to `master` and build the rp2 boards that use PSRAM.
- The pull request needs a user of the hook, or a reason to accept one without: say which board
  needs it (this one is out-of-tree), or propose it together with a board definition.
- Measure the code size of a board without the hook (the template asks for it): it should not
  change.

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
