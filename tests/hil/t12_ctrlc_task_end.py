# A Ctrl-C pending when the driver's _task has finished serving LVGL: does the program get it, and
# is the timer armed again (ESP32)? No Ctrl-C to type: the test makes it, in the driver of the firmware.
#   scripts/uart_run.py tests/hil/t12_ctrlc_task_end.py --port PORT
# Raised in _task, so lost, on the ESP32 up to v0.1.16 (docs/display-driver.md).
import time

import display_driver as dd
import micropython

try:
    TIMES
except NameError:
    TIMES = 20


class Touch:
    """In place of the driver's: reading `interrupted`, the last thing _task does, makes a Ctrl-C."""

    @property
    def interrupted(self):
        micropython.schedule(micropython.kbd_intr, None)
        return False


class OneShot:
    armed = 0

    def init(self, **kw):
        OneShot.armed += 1

    def deinit(self):
        pass


def attempt():
    """1 if _task returned and the program got the Ctrl-C after it."""
    returned = 0
    try:
        dd._task(None)  # called, not scheduled: the Ctrl-C comes up at the second jump from there
        returned = 1
        end = time.ticks_add(time.ticks_ms(), 20)
        while time.ticks_diff(end, time.ticks_ms()) > 0:
            pass
        return 0
    except KeyboardInterrupt:
        return returned


one_shot = hasattr(dd, "_arm")
touch = dd.touch
dd.stop()
time.sleep_ms(50)
got = 0
try:
    dd.touch = Touch()
    if one_shot:
        dd._timer = OneShot()
    for _ in range(TIMES):
        got += attempt()
finally:
    dd.touch = touch
    dd._timer = None
    dd.start()
print("Ctrl-C at the end of _task: %d of %d reached the program" % (got, TIMES))
ok = got == TIMES
if one_shot:
    print("timer armed again: %d of %d" % (OneShot.armed, TIMES))
    ok = ok and OneShot.armed == TIMES
print("RESULT:", "OK" if ok else "FAILED")
