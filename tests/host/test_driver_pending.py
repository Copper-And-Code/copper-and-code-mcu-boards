# Host test: a Ctrl-C pending while a callback of the driver ends stays pending, for the
# program, and is not raised in the callback, where MicroPython's scheduler prints and drops it
# (docs/display-driver.md). Without LVGL, but with a unix port that takes
# micropython.schedule(micropython.kbd_intr, None) as the boards do:
#   cd ports/unix && make CFLAGS_EXTRA=-DMICROPY_SCHEDULER_STATIC_NODES=1
#   cd tests/host && micropython test_driver_pending.py
#
# How: the scheduled kbd_intr runs at the next jump of the bytecode and makes the Ctrl-C
# pending; the jump after that raises it. So a callback must not take, after its last safe
# place, the two jumps that would raise it there. Each case puts it at the worst place.
# python/stm32/display_driver.py has the same code, and needs more of its hardware to load.
import sys

import micropython as real

try:
    real.schedule(real.kbd_intr, None)
    for _ in range(9):
        pass
    print("RESULT: FAILED, no KeyboardInterrupt from kbd_intr")
    sys.exit(1)
except ValueError:
    print("RESULT: SKIPPED, this unix port has no MICROPY_SCHEDULER_STATIC_NODES")
    sys.exit(0)
except KeyboardInterrupt:
    pass


class Any:
    WIDTH = HEIGHT = 480

    def __getattr__(self, name):
        return lambda *args, **kw: Any()


class Timer:
    PERIODIC, ONE_SHOT = 1, 0

    def __init__(self, *args, **kw):
        pass

    def deinit(self):
        pass


class Module:
    pass


machine = Module()
machine.Timer = Timer
sys.modules.update({"machine": machine, "lvgl": Any(), "rgbpanel": Any(), "gt911": Any()})
sys.path.insert(0, "../../python")
import display_driver as dd  # noqa: E402

fake = Module()  # the driver's view of micropython
fake.kbd_intr = real.kbd_intr
dd.micropython = fake
handed = []
dd._hand_on = lambda resuming=False: handed.append(1)
failed = []


# No jump in these: they would be the place where it is raised.
def ctrl_c(*args):
    real.schedule(real.kbd_intr, None)


def ctrl_c_queue_full(f, arg):
    real.schedule(real.kbd_intr, None)
    raise RuntimeError("schedule queue full")


def ctrl_c_and_a_jump():
    real.schedule(real.kbd_intr, None)
    if handed:
        pass


def case(name, callback):
    """The program gets it: after the callback, or from it (handed on)."""
    handed.clear()
    returned = got = False
    try:
        callback(None)
        returned = True
        for _ in range(9):
            pass
    except KeyboardInterrupt:
        got = True
    ok = returned and (got or bool(handed))
    print("ok  " if ok else "FAIL", name)
    if not ok:
        failed.append(name)


fake.schedule = ctrl_c
case("_tick, during schedule()", dd._tick)
fake.schedule = ctrl_c_queue_full
case("_tick, with the queue full", dd._tick)
fake.schedule = lambda f, arg: None

dd.touch = None  # one jump less before the end of the try
dd.lv = Module()
dd.lv.timer_handler = ctrl_c
case("_task, at the end of lv.timer_handler()", dd._task)

dd._resumer, dd.start = Timer(), ctrl_c_and_a_jump
case("_resume, at the end of start()", dd._resume)

# The ESP32 driver: one shot timer, armed again by _task whatever happens.
del sys.modules["display_driver"]


class OneShot(Timer):
    armed = 0

    def init(self, period=0, mode=1, callback=None):
        OneShot.armed += 1


machine.Timer = OneShot
machine.Pin = machine.PWM = machine.SoftI2C = lambda *args, **kw: Any()
panels = Module()
panels.get = lambda name: {"width": 480, "height": 480}
os = Module()
os.uname = lambda: machine
machine.machine = "ESP32"
sys.modules.update({"esp_rgb": Any(), "panels": panels, "os": os})
sys.path.insert(0, "../../python/esp32")
import display_driver as dd  # noqa: E402


class Touch:
    @property
    def interrupted(self):  # the last thing _task looks at
        real.schedule(real.kbd_intr, None)
        return False


def armed_after(name, callback, expected):
    OneShot.armed = 0
    case(name, callback)
    if OneShot.armed != expected:
        print("FAIL", name, "timer armed", OneShot.armed)
        failed.append(name)


handed.clear()
dd.lv = Module()
dd.lv.timer_handler = ctrl_c
dd.touch = None
armed_after("ESP32 _task, at the end of lv.timer_handler()", dd._task, 1)
dd.lv.timer_handler = lambda: None
dd.touch = Touch()
armed_after("ESP32 _task, after the last if", dd._task, 1)
dd.lv.timer_handler = dd.stop
armed_after("ESP32 _task, stop() while LVGL is served", dd._task, 0)

# _watch: the callback of the one shot timer was dropped, the schedule queue was full.
dd.start()


def watch(_):
    ctrl_c()
    dd._watch(None)


dd._served = True
armed_after("ESP32 _watch, the service runs", watch, 0)
armed_after("ESP32 _watch, it did not run since the last time", watch, 1)
dd.stop()
armed_after("ESP32 _watch, after stop()", watch, 0)

print("RESULT:", "FAILED " + ", ".join(failed) if failed else "OK")
