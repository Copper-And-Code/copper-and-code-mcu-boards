<!--
Draft issue for espressif/esp-nimble (or espressif/esp-idf, which takes NimBLE reports with an IDFGH number). Written on 2026-12-08 in the audit of the public repositories. Not filed.
Review, then file it yourself: no agent opens issues or pull requests upstream.
The sections "Before sending" and "The upstream's rules" are notes for the author: leave them
out of what is filed.
-->

# NimBLE (FreeRTOS NPL): `npl_freertos_callout_deinit()` frees the event before it stops the timer

The patch is on the branch `companion` of copper-and-code-mcu-boards, not on `main` yet.

## What happens

`npl_freertos_callout_deinit()` calls `ble_npl_event_deinit(&callout->ev)` (which sets
`ev.event` to NULL) and only then stops and deletes the callout's `esp_timer`. A timer that
fires in between runs `ble_npl_event_fn_wrapper()` -> `ble_npl_eventq_put()` with a NULL event:
"Guru Meditation Error: Core 0 panic'ed (LoadProhibited)" in the esp_timer task. Seen on an
ESP32-S3 (ESP32-4848S040) on 2026-12-04, with MicroPython: a scan stopped and BLE turned off
at once (`bluetooth.BLE().active(False)`), the teardown on one core and the esp_timer task on
the other. Not reproduced again in this audit; the smallest case to try:

```python
import bluetooth
ble = bluetooth.BLE()
for i in range(200):
    ble.active(True)
    ble.gap_scan(0, 30000, 30000)
    ble.gap_scan(None)
    ble.active(False)
```

## Related

[espressif/esp-idf#19348](https://github.com/espressif/esp-idf/issues/19348) (IDFGH-18599,
closed on 2026-11-12) is a neighbour: there the event is still queued when the callout goes,
and the host task crashes. Espressif answered that the release branches already had the fix
and that `master` needed more (their commit `58c67c15`). This report is the other path: the
timer callback itself, before the event reaches a queue. Read that issue and its fix before
filing, and say how the two differ.

## The change

`patches/esp-nimble/0001-npl-stop-a-callout-timer-before-freeing-its-event.patch`
(branch `companion`): the timer is stopped and deleted first, then the event is freed; the
timer's callback returns at once when `ev.event` is NULL. It narrows the window and does not
close it: a callback that has passed that check when the timer is stopped can still use the
event, or the callout, after they are freed. Closing it needs the teardown to wait for a
callback that is running; the report should say so and leave the design to Espressif.

## Versions

ESP-IDF v5.5.2 (esp-nimble `9551ac3`). Checked on 2026-12-08: the same order in
`npl_freertos_callout_deinit()` on the esp-nimble commits that ESP-IDF v5.5.6 (`71a1fd7`, the
latest v5.5 release), `release/v5.5` (`41057af`), `release/v6.0` (`93818ba`) and `master`
(`a717f96b5b`, branch `nimble-1.10.0-idf`) point to; `master` has a note in that function that
race conditions remain in the callout's lifecycle. Not run on ESP-IDF v5.5.6: its code has the
same order, but the crash was not tried there.

## The upstream's rules (read on 2026-12-08)

- espressif/esp-nimble is Espressif's fork of apache/mynewt-nimble, with issues open; the
  porting layer `porting/npl/freertos` of this report is Espressif's. ESP-IDF's
  [CONTRIBUTING.md](https://github.com/espressif/esp-idf/blob/master/CONTRIBUTING.md) sends to the
  [Contributions Guide](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/contribute/index.html):
  a pull request is accepted only if the contribution is "entirely your own work, or already
  licensed under an Apache License 2.0 compatible Open Source License", it follows the style
  guide and the pre-commit hook, and the contributor signs Espressif's Contributor Agreement.
  The guide says nothing about AI assistants. A change written with one must still meet those
  terms: file the analysis as an issue, and offer the patch in a pull request only if you can
  state that it meets them and sign the agreement.
- apache/mynewt-nimble has an
  [AGENTS.md](https://github.com/apache/mynewt-nimble/blob/master/AGENTS.md) for automated agents
  and AI assistants: before calling something a security issue, read its `THREAT_MODEL.md`; issues
  only in unreleased code are ordinary bugs. This one is a crash at teardown, an ordinary bug.
