# LVGL display driver for the ESP32 boards: the ESP32-4848S040 (ESP32-S3, RGB panel, esp_rgb)
# and the JC1060P470C-I-W-Y (ESP32-P4, MIPI-DSI panel, esp_dsi), both with GT911 touch.
#
# `import display_driver` is all an application needs, as on the RP2350 board:
# it starts the panel, LVGL on its framebuffers and a periodic
# lv.timer_handler(), so the application has no main loop.
#
# LVGL renders in DIRECT mode into the two framebuffers (in PSRAM, outside the GC
# heap); the flush (in C) shows the new one at the next frame: no tearing.
# The GT911 is registered as LVGL pointer device (touch, indev). Its RST and INT are
# not wired on the ESP32-4848S040; on the JC1060P470C-I-W-Y they are, and the reset selects
# address 0x5D.
#
# Importing again is safe. After a soft reset the panel keeps scanning out the
# last image (esp_rgb.init() with the same timings does not restart it) and the
# board's soft-reset hook has already deinitialised LVGL.
#
# display_driver.stop() stops the periodic timer_handler, for applications
# that want their own loop; display_driver.start() restarts it.
#
# The names an application may use, and what they promise, are the contract in
# docs/display-driver.md (CONTRACT). Everything else here is internal.

import gt911
import os
import lvgl as lv
import micropython
import panels
from machine import PWM, Pin, SoftI2C, Timer

CONTRACT = 1  # version of the contract in docs/display-driver.md
PERIOD_MS = 5
# After a Ctrl-C handed on to the program, the next service run waits this long, so
# that the scheduler run that raises it has no service run queued behind it.
HOLD_MS = 30
WATCH_MS = 500  # how often _watch looks whether the service still runs
# LVGL's display refresh period. The binding's lv_conf.h has 33 ms (30 Hz at
# most); the panels run at about 58 Hz, and the flush no longer blocks for the
# vertical blanking, so animations can follow the panel.
REFR_PERIOD_MS = 16
BUFFERS = 2

TIMER_ID = 0
BACKLIGHT = 70  # percent, at start
BACKLIGHT_HZ = 2000
# The board, by the panel module its firmware has.
try:
    import esp_dsi as _panel  # JC1060P470C-I-W-Y

    PANEL = "JD9165_JC1060P470"
    BACKLIGHT_PIN = 23
    _TOUCH = {"scl": 8, "sda": 7, "rst": 22, "irq": 21}
except ImportError:
    import esp_rgb as _panel  # ESP32-4848S040

    PANEL = "ST7701_4848S040"
    BACKLIGHT_PIN = 38
    _TOUCH = {"scl": 45, "sda": 19, "rst": None, "irq": None}
_timing = panels.get(PANEL)
_panel.init(**_timing, buffers=BUFFERS, backlight=0)
WIDTH, HEIGHT = _timing["width"], _timing["height"]

if not lv.is_initialized():
    lv.init()
_panel.lv_tick_install()
disp = lv.display_get_default()
if disp is None:
    _panel.lv_display_create()
    disp = lv.display_get_default()
    disp.get_refr_timer().set_period(REFR_PERIOD_MS)

# GT911 reports panel pixels (its configuration holds the panel size).
try:
    if "Velxio" in os.uname().machine:
        # The Velxio simulator answers the GT911 on the I2C controller, not bit by bit.
        from machine import I2C

        _touch_i2c = I2C(0, scl=Pin(_TOUCH["scl"]), sda=Pin(_TOUCH["sda"]), freq=400_000)
    elif PANEL == "JD9165_JC1060P470":
        # The I2C controller, shared with the codec, the RTC and the camera (whose driver needs
        # the controller): one bus object for all, made once by jc1060.i2c().
        import jc1060

        _touch_i2c = jc1060.i2c()
    else:
        _touch_i2c = SoftI2C(scl=Pin(_TOUCH["scl"]), sda=Pin(_TOUCH["sda"]), freq=400_000)
    touch = gt911.GT911(i2c=_touch_i2c, rst=_TOUCH["rst"], irq=_TOUCH["irq"])
    indev = touch.lv_register()
except OSError as e:
    touch = indev = None
    print("display_driver: no touch:", e)

# A BLE mouse straight on the board (Copper and Code Link, path B: blehid): a second pointer
# with a cursor, for every application. BLE comes on only if a device is bonded
# (blehid.input.pair(60) from the REPL bonds one; the cursor shows at its first move). Firmwares
# without blehid: nothing happens.
try:
    from blehid import input as _bt
    from cclink import pointer as _pointer

    mouse = _pointer.register(WIDTH, HEIGHT, disp, source=_bt)
except ImportError as e:
    mouse = None
    # A firmware without blehid says nothing; a blehid or cclink that is there but broken says why.
    if str(e) not in ("no module named 'blehid'", "no module named 'cclink'"):
        print("display_driver: no mouse:", repr(e))
except Exception as e:  # never stops the display
    mouse = None
    print("display_driver: no mouse:", repr(e))

_timer = None
_watcher = None
_served = True  # _task ran since the last _watch
_backlight = PWM(Pin(BACKLIGHT_PIN), freq=BACKLIGHT_HZ, duty_u16=0)
_percent = 0


# Ctrl-C: the program gets it, and the screen goes on (docs/display-driver.md).
# lv.timer_handler() takes most of the CPU, so a Ctrl-C usually becomes pending while it
# runs, in C. The VM raises it at the next jump; without one inside the try that is
# after it, where the scheduler prints and drops it. The `if` below is that jump. The
# KeyboardInterrupt caught here is then scheduled again for the program, and the next
# service run waits HOLD_MS: run sooner, it would be in the same scheduler run and get
# it again. A Ctrl-C that lands in the touch read callback is kept by gt911 and handed
# on here in the same way. One that lands in a Python callback of the application is
# made pending again by the binding and caught here too (docs/display-driver.md).
# After that `if` there must be no jump: a Ctrl-C raised there is lost, and in the finally
# the timer is not armed either: the screen stops. The end of a try is a jump, `return` is
# none; so is an `if`, and the finally picks its function by index instead.
def _task(_):
    global _served
    _served = True
    delay = PERIOD_MS
    try:
        lv.timer_handler()
        if touch is not None and touch.interrupted:
            touch.interrupted = False
            raise KeyboardInterrupt
        return
    except KeyboardInterrupt:
        micropython.schedule(micropython.kbd_intr, None)
        delay = HOLD_MS
        return
    finally:
        (_arm, _stopped)[_timer is None](delay)


def _stopped(period):
    return  # stop() came, or nothing to do: the timer is not armed


# machine.Timer drops its callback when MicroPython's schedule queue is full, and a one shot timer
# armed only by that callback never fires again: the screen stopped (during a compilation, with
# three timers of 1 ms of the application, or with one just after a Ctrl-C). This periodic one
# arms it again, after WATCH_MS to twice that. No jump in here either, for a pending Ctrl-C.
def _watch(_):
    global _served
    late, _served = not _served, False
    (_stopped, _arm)[late & (_timer is not None)](PERIOD_MS)


# One shot, armed again when the work is done, not a periodic timer: with a periodic one, each
# tick takes a place in MicroPython's schedule queue (8 places). During a time.sleep_ms()
# the queue drains at 200 callbacks/s, it fills up, and whatever else is scheduled is lost,
# such as the I2S callback of audio.py.
# Deprecated as a public name (examples/shell/ansiterm.py before CONTRACT 1 called it):
# it goes away with the next contract version, as _task and _timer.
def _arm(period=PERIOD_MS):
    _timer.init(period=period, mode=Timer.ONE_SHOT, callback=_task)


def backlight(percent=None):
    """Set the backlight (0-100, PWM) or, with no argument, read it."""
    global _percent
    if percent is None:
        return _percent
    _percent = max(0, min(100, percent))
    _backlight.duty_u16(65535 * _percent // 100)


def start():
    """Serve LVGL in the background every PERIOD_MS. Does nothing if it already does."""
    global _timer, _watcher
    if _timer is None:
        _timer = Timer(TIMER_ID)
        _arm()
        # A virtual timer (-1): the hardware ones stay for the applications.
        _watcher = Timer(-1, period=WATCH_MS, mode=Timer.PERIODIC, callback=_watch)


def stop():
    """Stop serving LVGL; the screen keeps the last image. Does nothing if stopped."""
    global _timer, _watcher
    if _timer is not None:
        _watcher.deinit()
        _watcher = None
        _timer.deinit()
        _timer = None


def running():
    """True while LVGL is served in the background."""
    return _timer is not None


backlight(BACKLIGHT)
start()
