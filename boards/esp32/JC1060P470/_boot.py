import gc
import vfs
from flashbdev import bdev

try:
    if bdev:
        vfs.mount(bdev, "/")
except OSError:
    import inisetup

    inisetup.setup()

gc.collect()

# LVGL's state must be forgotten at every soft reset, whoever used LVGL: see esp_dsi.c.
import esp_dsi

esp_dsi.lvgl_guard()
del esp_dsi

# The RX8025T keeps the time while the board is off (on its CR1220 cell): at power-on the system
# time comes from it, and a time set later (NTP) goes back to it at the next boot. See jc1060.py.
try:
    import jc1060

    jc1060.sync_clock()
    del jc1060
except Exception as e:  # the board must start all the same
    print("_boot: clock:", repr(e))
