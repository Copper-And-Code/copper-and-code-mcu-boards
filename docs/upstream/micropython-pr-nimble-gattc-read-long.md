<!--
Draft pull request for micropython/micropython. Written on 2026-12-08 in the audit of the public repositories. Not filed.
Review, then file it yourself: no agent opens issues or pull requests upstream.
The sections "Before sending" and "The upstream's rules" are notes for the author: leave them
out of what is filed.
-->

# extmod/nimble: `gattc_read` reads values longer than the MTU

The patch is on the branch `companion` of copper-and-code-mcu-boards, not on `main` yet.

## Smallest case

On an ESP32 (NimBLE), connect as a central to a peripheral with a characteristic longer than
the ATT MTU allows (MTU 23: more than 22 bytes), for example the HID report map of a BLE mouse,
and call `ble.gattc_read(conn, value_handle)`. From reading the code (not run again in this
audit, see "Before sending"): one `_IRQ_GATTC_READ_RESULT` arrives with the
first 22 bytes, then `_IRQ_GATTC_READ_DONE` with status 0: the value is cut and nothing says
so. `mp_bluetooth_gattc_read()` calls `ble_gattc_read()`, one ATT Read.

## The change

`patches/micropython/0004-nimble-gattc-read-long.patch` (branch `companion`): `ble_gattc_read_long()`,
which goes on with Read Blob. A long value comes as several `_IRQ_GATTC_READ_RESULT`, then one
`_IRQ_GATTC_READ_DONE`; a short one as before. The value handle is passed through `arg`, since
NimBLE gives no attribute at the end of a long read.

This changes what an application sees (several results for one read): the documentation of
`gattc_read` must say so, and the BTstack binding behaves differently. Upstream may prefer a
new method, or an option.

## Versions

MicroPython v1.29.0. Still the same on `master` at `e7aa3ab1ab` (2026-12-08):
`extmod/nimble/modbluetooth_nimble.c` line 1465 calls `ble_gattc_read()`.

## Before sending

- Look for an existing issue about long reads in MicroPython's tracker.
- A test in `tests/multi_bluetooth/` (two boards) with a characteristic longer than the MTU.
- Say which boards it was tried on: the ESP32-4848S040 with a BLE mouse (the patch's message).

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
