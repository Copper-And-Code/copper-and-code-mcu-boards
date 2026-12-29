# The scan-out stopped and started again many times, at another point of the frame each time.
#   scripts/uart_run.py tests/hil/stm32/t03_restart.py --timeout 60
# No LVGL. A start that leaves the LTDC out of step shows FIFO underruns without end (a picture out of
# sync); a stop in the middle of a read of the SDRAM can also hang the chip: then the watchdog resets
# the board and there is no RESULT line. Runs 40 s. The watchdog cannot be turned off: it resets the
# board 8 s after the end too.
# Before the fix of 2026-12-29 (scanout_stop() in modules/st_ltdc): 3 bad starts of 200, then a hang.
import time

import machine
import panels
import st_ltdc
import stm32_board

timing = panels.get(stm32_board.panel())
wdt = machine.WDT(timeout=8000)


def underruns(ms):
    u0 = st_ltdc.underruns()
    time.sleep_ms(ms)
    return st_ltdc.underruns() - u0


print("board", stm32_board.NAME)
st_ltdc.init(**timing, buffers=2, backlight=100)
t0 = time.ticks_ms()
n = bad = 0
longest = 0
while time.ticks_diff(time.ticks_ms(), t0) < 40_000:
    wdt.feed()
    time.sleep_us(n * 397 % 17_150)  # a frame of the IPS1024x600
    t = time.ticks_us()
    st_ltdc.deinit()
    longest = max(longest, time.ticks_diff(time.ticks_us(), t))
    st_ltdc.init(**timing, buffers=2, backlight=100)
    time.sleep_ms(18)
    u = underruns(30)
    n += 1
    if u:
        bad += 1
        print("restart", n, "underruns in 30 ms:", u)
    elif n % 100 == 0:
        print("restart", n)
print("longest deinit() %d us" % longest)
print("RESULT:", "ok" if bad == 0 else "FAILED", "%d restarts, %d bad" % (n, bad))
