# The schedule queue full when the driver's timer fires: does the screen go on? machine.Timer drops
# the callback then, and the one shot timer of the ESP32 driver was not armed again: up to v0.1.16 the
# screen stopped until stop() and start() (docs/display-driver.md).
#   scripts/uart_run.py tests/hil/t13_queue_full_screen.py --port PORT
import time

import display_driver as dd
import lvgl as lv
import micropython

TIMES = 10
SRC = "x = 1\n" * 1500  # compiled in C, for longer than the driver's period, with no jump
beats = 0


def beat(_):
    global beats
    beats += 1


def nop(_):
    return


# No jump of the bytecode in here, or the queue would drain.
def fill():
    try:
        micropython.schedule(nop, None)
        return
    except:  # noqa: E722  full
        return


def crowd():
    fill(), fill(), fill(), fill(), fill(), fill(), fill(), fill(), fill(), compile(SRC, "x", "exec")


def served(ms=100):
    before = beats
    time.sleep_ms(ms)
    return beats > before


timer = lv.timer_create(beat, 20, None)
ok, longest = served(300), 0
for _ in range(TIMES):
    crowd()
    start = time.ticks_ms()
    while not served() and time.ticks_diff(time.ticks_ms(), start) < 3000:
        pass
    took = time.ticks_diff(time.ticks_ms(), start)
    longest = max(longest, took)
    if took >= 3000:
        ok = False
        dd.stop()
        dd.start()
timer.delete()
print("the screen went on after %d ms at most (3000: it did not)" % longest)
print("RESULT:", "OK" if ok else "FAILED")
