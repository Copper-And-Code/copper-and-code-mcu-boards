# How this project was built

This page says who did what, so that a reader can judge the project for what it is.

## In short

copper-and-code-mcu-boards was designed and directed by one person, Nunzio Raciti, and written
for the most part by AI coding agents working under his direction.

The author has read very little of the code line by line. He did not check it by reading it: he
checked it by running it on his boards, and by having the agents write a test suite. A
feature is described as tried on a board only if a log in [docs/log](log/) shows it.

## Who did what

**The author**

- chose what to build, in which order, and what to leave out;
- decided between the alternatives the agents proposed;
- came to this project with the STM32H743 boards already defined: he had written their board
  definitions months before and proposed them upstream, and they were adapted here to
  MicroPython 1.29 ([Credits](CREDITS.md) has the links). The display driver of those boards is
  not his old one: the agents wrote it again for this repository, keeping some of its settings;
- owns the hardware: the boards, the wiring, the PSRAM soldered on the RP2350-Touch-LCD-4, and
  the judgement of what is seen on a display;
- gives or refuses the go-ahead for anything that is published and for anything that touches a
  board.

**The agents** (Claude Code, with Anthropic's Claude models)

- wrote most of the source code, the tests, the build scripts and the documentation;
- ran the tests on the boards attached to the author's computer, when he asked, and wrote the
  logs;
- fixed what the reviews of the pull requests found.

Commits written this way carry a `Co-Authored-By` line naming the model: on 2026-12-14, at
[e9f3359](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/commit/e9f3359), 120 of the 122 commits on `main`. The other two are notes in the documentation written by the author on 2026-10-29.

## The method

- **Agents do not publish.** Pushes, tags, releases and anything that touches a board need the
  author's explicit go-ahead.
- **Claims follow logs.** A feature is described as tried on a board only if there is a log of
  it in [docs/log](log/), which held 230 files on 2026-12-14, at e9f3359. The status at the top of the
  [README](https://github.com/Copper-And-Code/copper-and-code-mcu-boards#readme) says, for each
  board of the releases, which image was tried and when, with a link to the log, and which boards were not tried.
- **Tests on the boards and on the computer.** `tests/hil` (37 files, 3046 lines on 2026-12-14) runs
  on the boards: board checks, panel, touch, speed, memory, Ctrl-C, soak. `tests/host` (11 files, 772 lines on
  2026-12-14) runs on the computer, on MicroPython's unix port and on Python.
- **Changes to the firmware are built on other machines.** The continuous integration builds
  the firmware images of the boards when a push changes their sources; it runs no tests.
- **Changes go through pull requests.** Since 2026-12-08 each change reaches `main` as a pull
  request, read by an automated reviewer before the author merges it.
- **Decisions are written down** with their date and reason, in [decisions.md](decisions.md).

## What the agents got wrong

These are three of the errors found so far, each found in a different way.

- **The backlight of the RP2350-Touch-LCD-4 is active low** ([eb2e217](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/commit/eb2e217)). The agents
  had concluded that duty 0 meant off, so `backlight(80)` gave about 20 % brightness. Found by
  the author's eye on the panel; `tests/hil/t08_backlight_order.py` checks it, by eye, today.
- **Two LTDC interrupts on the STM32H743** ([be477e3](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/commit/be477e3)). The error interrupt was not
  enabled, so underruns were never counted, and the panel fell to 19 fps during flash writes.
  Found by the flash stress test on the V1.3; `tests/hil/stm32/flash_stress.py` covers it today.
- **A message printed by the ESP32 build manifest** ([ccf774b](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/commit/ccf774b)). MicroPython's cmake
  reads that output as a list of modules, and the build failed in the continuous integration.
  Found by the CI, not by local builds; `tests/host/test_link_manifests.sh` checks it today.

## What this method does not give

- **A reading of the code.** The author has not read most of the code. What is known of it comes
  from the tests and from the boards.
- **Independent tests.** The tests on the boards were written by the same kind of agent that
  wrote the code, so a wrong assumption can sit in both. They run only on the author's boards,
  not in the continuous integration.
- **v0.1.14 on every board.** The DEV190806042 and the FK743M5-XIH6 were not tried on v0.1.14:
  their last test is of 2026-11-20, on a development build with LVGL 9.5. The
  RP2350-Touch-LCD-4 at 240x240, as Waveshare sells it, was not tried on v0.1.14 either. On the
  STM32H7_CORE V1.0 and V1.3, touch, speed and the soak ran on a build of `main` the same day,
  not on the release image.
- **v0.1.15 on a board.** No v0.1.15 image was tried on a board: it is built from the sources
  of v0.1.14.
- **Other users.** The repository records no test by anyone but the author: no issue has been
  opened, and every pull request is his. How many people have tried the firmware is not known.

## The history of the repository

Work started on 2026-10-29 with the Waveshare RP2350-Touch-LCD-4, in a repository named
mpy-lvgl-boards. The STM32H743 boards came on 2026-11-02, the ESP32-4848S040 on 2026-11-05.

The repository was published on GitHub on 2026-11-05, with its history from the first commit,
on the day of the first release, v0.1.0. On 2026-11-21 it took its current name. By 2026-12-14 there
had been 16 releases, v0.1.0 to v0.1.15 (2026-12-14).

Up to 2026-12-08 the commits went to `main` directly. Since then each change is a pull request
merged with "Squash and merge", so one commit of `main` can stand for several commits of its
branch.
