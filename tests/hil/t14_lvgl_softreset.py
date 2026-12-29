# LVGL after a soft reset, on every port: the board side of softreset_host.py, which puts MODE in
# front of it, runs it, soft-resets the board and runs it again. Each run looks first at what the
# one before left, then uses the screen for a second, then leaves LVGL in the state MODE says:
#   none      never imported: the reset has nothing of LVGL's to forget
#   bare      lv.init() and a display in memory, no display_driver
#   running   display_driver, animations under way, its timer at work
#   deinit    as running, then stop(), lv.deinit(), lv.init() again
#   churn     as running, in the middle of making and deleting objects
#   inside    as churn, and machine.soft_reset() called by the program itself
# LVGL keeps its state in the GC heap: if a reset does not forget it, the next lv.init() works on
# freed memory, and the board hangs or restarts.
import gc
import time

_mode = MODE  # noqa: F821  from softreset_host.py
_bad = []


def check(name, ok, more=""):
    if not ok:
        _bad.append(name)
        print("  FAILED: %s %s" % (name, more))


check("the names of the run before are gone (no soft reset?)", "LEFT_BY" not in globals())
gc.collect()
_free = gc.mem_free()

import lvgl as lv  # noqa: E402

check("LVGL is forgotten", not lv.is_initialized())
_t0 = time.ticks_ms()
_refr = 0


def on_refr(e):
    global _refr
    _refr += 1


def soft_display():
    lv.init()
    d = lv.display_create(160, 120)
    d.set_color_format(lv.COLOR_FORMAT.RGB565)
    buf = bytearray(160 * 120 * 2)
    d.set_buffers(buf, None, len(buf), lv.DISPLAY_RENDER_MODE.FULL)
    d.set_flush_cb(lambda d, area, px: d.flush_ready())
    d.add_event_cb(on_refr, lv.EVENT.REFR_READY, None)
    lv.label(lv.screen_active()).set_text("soft reset test")
    lv.tick_inc(50)
    lv.refr_now(d)
    return d, buf


def scene(name):
    scr = lv.obj()
    scr.set_style_bg_color(lv.color_hex(0x103040), 0)
    t = lv.label(scr)
    t.set_text("soft reset test: " + name)
    t.set_style_text_color(lv.color_hex(0xFFFFFF), 0)
    t.align(lv.ALIGN.TOP_MID, 0, 20)
    for i in range(3):
        bar = lv.bar(scr)
        bar.set_size(lv.pct(60), 16)
        bar.align(lv.ALIGN.CENTER, 0, 30 * i - 30)
        a = lv.anim_t()
        a.init()
        a.set_var(bar)
        a.set_values(0, 100)
        a.set_duration(400 + 150 * i)
        a.set_reverse_duration(400)
        a.set_repeat_count(lv.ANIM_REPEAT_INFINITE)
        a.set_custom_exec_cb(lambda a, v, bar=bar: bar.set_value(v, False))
        a.start()
        _keep.append(a)
    lv.screen_load(scr)
    return scr


def churn(scr, rounds):
    for r in range(rounds):
        held = [lv.label(scr) for _ in range(40)]
        for i, o in enumerate(held):
            o.set_text("%d " % i * 8)
            o.set_pos(10 * (i % 8), 12 * (i // 8))
        for o in held[r % 2 :: 2]:  # half stays, until the screen goes
            o.delete()
        time.sleep_ms(10)


_keep = []
if _mode == "none":
    pass
elif _mode == "bare":
    _keep.append(soft_display())
    check("drawn", _refr > 0)
else:
    import display_driver as dd

    check("one display", lv.display_get_default() == dd.disp and dd.disp.get_next() is None)
    check("the driver runs", dd.running())
    dd.disp.add_event_cb(on_refr, lv.EVENT.REFR_READY, None)
    _scr = scene(_mode)
    time.sleep_ms(1000)
    check("the screen moves", _refr >= 15, "%d refreshes in 1 s" % _refr)
    gc.collect()
    n = _refr
    time.sleep_ms(300)
    check("it moves after a collection", _refr > n)
    if _mode == "deinit":
        dd.stop()
        lv.deinit()
        check("deinit", not lv.is_initialized())
        _keep.append(soft_display())
    elif _mode in ("churn", "inside"):
        churn(_scr, 6)

try:
    import lvgl_micropython

    _rev = getattr(lvgl_micropython, "__revision__", "?")
except ImportError:
    _rev = "?"
gc.collect()
print(
    "%-8s free %d -> %d, %d refreshes, %d ms, binding %s" % (_mode, _free, gc.mem_free(), _refr, time.ticks_diff(time.ticks_ms(), _t0), _rev)
)
print("RESULT: " + ("FAILED: " + ", ".join(_bad) if _bad else "OK"))
LEFT_BY = _mode
if _mode == "inside":
    import machine

    churn(_scr, 1)
    machine.soft_reset()
