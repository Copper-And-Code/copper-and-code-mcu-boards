# The camera of the JC1060P470C-I-W-Y (OV02C10 on MIPI-CSI): 60 s of preview on the panel.
#   scripts/uart_run.py tests/hil/esp32/t08_camera.py --dtr 0 --boot-wait 30 --soft-reset --timeout 120
# Look: the picture upright, colours natural, neither too dark nor too bright.
# ok when the sensor gives at least 25 frames/s and snapshot() returns pictures.
import gc
import time

import lvgl as lv

import camera
import display_driver  # noqa: F401
import jc1060

SECONDS = 60
W, H = 1024, 576

i2c = jc1060.i2c()
print("i2c", [hex(a) for a in i2c.scan()])
cam = camera.Camera(i2c)
print("info", cam.info())
buf = bytearray(W * H * 2)
scr = lv.screen_active()
scr.set_style_bg_color(lv.color_hex(0x000000), 0)
canvas = lv.canvas(scr)
canvas.set_buffer(buf, W, H, lv.COLOR_FORMAT.RGB565)
canvas.center()

t0 = time.ticks_ms()
f0 = cam.frames
shots = none = 0
while time.ticks_diff(time.ticks_ms(), t0) < SECONDS * 1000:
    img = cam.snapshot(W, H)
    if img is None:
        none += 1
    else:
        buf[:] = img
        canvas.invalidate()
        shots += 1
    time.sleep_ms(30)
dt = time.ticks_diff(time.ticks_ms(), t0) / 1000
fps = (cam.frames - f0) / dt
print("sensor frames/s %.1f, snapshots %d (%.1f/s), none %d" % (fps, shots, shots / dt, none))

# mean of R, G, B (5, 6, 5 bits) over the last picture
r = g = b = n = 0
for i in range(0, len(buf), 2 * 97):
    v = buf[i] | (buf[i + 1] << 8)
    r += v >> 11
    g += (v >> 5) & 63
    b += v & 31
    n += 1
print("mean r %.1f/31 g %.1f/63 b %.1f/31" % (r / n, g / n, b / n))
print("exposure", cam.exposure(), "gain", cam.gain(), "wb", cam.info()["wb"])
cam.close()
gc.collect()
print("mem_free", gc.mem_free())
print("RESULT:", "ok" if fps >= 25 and shots > 0 else "FAILED")
