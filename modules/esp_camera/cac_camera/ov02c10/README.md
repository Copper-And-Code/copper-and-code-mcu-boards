# OV02C10 sensor driver

From the demo of the board maker (Guition, JC1060P470C_I_W_Y), a copy of
Espressif's esp_cam_sensor 2.1.0 with this driver added. The files say: Copyright Espressif
Systems (Shanghai) CO LTD, Apache-2.0 (`LICENSE`, from the same component). The published
esp_cam_sensor (2.7.0, used here for everything else) has no OV02C10.

The folder in the demo:

    1-Demo/P4V3X_DEMO/IDF_6.1.0(P4V3_V3.8)/video_lcd_display/components/esp_cam_sensor/sensors/ov02c10

Changed here:

- `include/ov02c10.h` declares `ov02c10_detect`; the copy had `sc2336_detect`.
- The gain limit is the last index of the table at most, and the gain's description gives the
  number of entries (it was one less: the highest gain was never used).
- The 2-lane format's VTS and HTS are those its register table writes (1164 and 2280; the
  description had 2328 and 1140, so an exposure longer than the frame was accepted).
