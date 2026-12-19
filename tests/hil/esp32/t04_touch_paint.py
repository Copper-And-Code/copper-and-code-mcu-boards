# Phase 4 (fingers) on the ESP32 boards: GT911 orientation and coordinates, no LVGL.
#   scripts/uart_run.py tests/hil/esp32/t04_touch_paint.py --dtr 0 --boot-wait 5 --timeout 170
# Same test as tests/hil/stm32/t04_touch_paint.py: 5 white squares (4 corners + centre),
# a green dot where the finger is; each new press prints the point and the nearest
# square. Ends after 5 presses or 150 s. Expected: every press lands on its square.
import time
from array import array

import gt911
import panels
from machine import Pin, SoftI2C


# The board, by the panel module its firmware has.
try:
    import esp_dsi as panel  # JC1060P470C-I-W-Y

    TIMING = "JD9165_JC1060P470"
except ImportError:
    import esp_rgb as panel  # ESP32-4848S040

    TIMING = "ST7701_4848S040"
# GT911: RST and INT are wired only on the JC1060P470C-I-W-Y (display_driver.py).
TOUCH = {"scl": 8, "sda": 7, "rst": 22, "irq": 21} if TIMING == "JD9165_JC1060P470" else {"scl": 45, "sda": 19, "rst": None, "irq": None}
timing = panels.get(TIMING)
panel.init(**timing, buffers=1, backlight=100)
W, H = timing["width"], timing["height"]
fb = panel.framebuffer(0)
# esp_dsi's panel reads the framebuffer's memory by DMA, and what the CPU writes stays in its
# cache until flush() writes it back: without it a dot shows late, and the last one never.
# esp_rgb feeds its panel through the CPU and has nothing to flush.
flush = getattr(panel, "flush", lambda: None)


def rect(x0, y0, w, h, c):
    x0, x1 = max(0, x0), min(W, x0 + w)
    if x1 <= x0:
        return
    row = array("H", [c] * (x1 - x0))
    for y in range(max(0, y0), min(H, y0 + h)):
        fb[y * W + x0 : y * W + x1] = row


rect(0, 0, W, H, 0x0000)
M = 40
targets = {
    "top-left": (0, 0),
    "top-right": (W - M, 0),
    "bottom-right": (W - M, H - M),
    "bottom-left": (0, H - M),
    "centre": (W // 2 - M // 2, H // 2 - M // 2),
}
for x, y in targets.values():
    rect(x, y, M, M, 0xFFFF)
flush()

if TIMING == "JD9165_JC1060P470":
    import jc1060  # the board's one hardware I2C bus, shared with the codec, clock and camera

    bus = jc1060.i2c()
else:
    bus = SoftI2C(scl=Pin(TOUCH["scl"]), sda=Pin(TOUCH["sda"]), freq=400_000)
t = gt911.GT911(i2c=bus, rst=TOUCH["rst"], irq=TOUCH["irq"])
print("GT911 product id", t.product_id(), "cmd 0x%02x" % t.i2c.readfrom_mem(t.addr, 0x8040, 1, addrsize=16)[0])

n = 100
t0 = time.ticks_us()
for i in range(n):
    t.read()
print("read() no touch, avg us:", time.ticks_diff(time.ticks_us(), t0) // n)

print("touch the 5 white squares, one at a time")
presses = 0
was = False
end = time.ticks_add(time.ticks_ms(), 150_000)
while presses < 5 and time.ticks_diff(end, time.ticks_ms()) > 0:
    p, x, y = t.read()
    if p:
        rect(x - 3, y - 3, 7, 7, 0x07E0)
        flush()
    if p and not was:
        presses += 1
        best = min(targets, key=lambda k: (targets[k][0] + M // 2 - x) ** 2 + (targets[k][1] + M // 2 - y) ** 2)
        tx, ty = targets[best][0] + M // 2, targets[best][1] + M // 2
        print("press %d: x %d y %d -> nearest %s (centre %d,%d, off %d,%d)" % (presses, x, y, best, tx, ty, x - tx, y - ty))
    was = p
    time.sleep_ms(10)
# The fifth press ends the count, not the drawing: its dot follows the finger until it lifts
# (3 s at most), as for the other four.
end = time.ticks_add(time.ticks_ms(), 3000)
while was and time.ticks_diff(end, time.ticks_ms()) > 0:
    was, x, y = t.read()
    if was:
        rect(x - 3, y - 3, 7, 7, 0x07E0)
        flush()
    time.sleep_ms(10)
print("done, presses:", presses)
