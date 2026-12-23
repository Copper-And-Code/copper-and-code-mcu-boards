# A Ctrl-C pending in the driver's timer callback while MicroPython's schedule queue is full:
# does the program get it? No Ctrl-C to type: the test makes it, in the driver of the firmware.
#   scripts/uart_run.py tests/hil/t11_ctrlc_queue_full.py --port PORT
# Lost, and printed as a traceback of _tick, on the RP2350 up to v0.1.16 (docs/display-driver.md).
# Boards whose driver has no _tick (ESP32, one shot timer) have nothing to test here.
import time

import display_driver as dd
import micropython

try:
    TIMES
except NameError:
    TIMES = 20


def nop(_):
    return


# No jump of the bytecode in these two, or the Ctrl-C would be raised here and not in _tick.
def fill():
    try:
        micropython.schedule(nop, None)
        return
    except:  # noqa: E722  full
        return


def crowded(_):
    fill(), fill(), fill(), fill(), fill(), fill(), fill(), fill(), fill(), fill()
    dd._tick(None)


def attempt():
    try:
        # At the next jump the scheduler makes the Ctrl-C pending, then runs crowded().
        micropython.schedule(crowded, None)
        micropython.schedule(micropython.kbd_intr, None)
        end = time.ticks_add(time.ticks_ms(), 20)
        while time.ticks_diff(end, time.ticks_ms()) > 0:
            pass
        return 0
    except KeyboardInterrupt:
        return 1


if hasattr(dd, "_tick"):
    dd.stop()  # its own ticks would come in between
    time.sleep_ms(50)
    got = 0
    for _ in range(TIMES):
        got += attempt()
        time.sleep_ms(30)  # the queue empties more slowly on the STM32
    dd.start()
    print("Ctrl-C with the queue full: %d of %d reached the program" % (got, TIMES))
    print("RESULT:", "OK" if got == TIMES else "FAILED")
else:
    print("RESULT: SKIPPED, no _tick in this driver")
