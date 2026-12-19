# OV02C10 sensor driver

From the demo of the board maker (Guition, JC1060P470C_I_W_Y, `1-Demo/P4V3X_DEMO/
IDF_6.1.0(P4V3_V3.8)/video_lcd_display/components/esp_cam_sensor/sensors/ov02c10`), a copy of
Espressif's esp_cam_sensor 2.1.0 with this driver added. The files say: Copyright Espressif
Systems (Shanghai) CO LTD, Apache-2.0 (`LICENSE`, from the same component). The published
esp_cam_sensor (2.7.0, used here for everything else) has no OV02C10.

Changed here: `include/ov02c10.h` declared `sc2336_detect` instead of `ov02c10_detect`.
