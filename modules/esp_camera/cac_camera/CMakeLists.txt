# The camera's component: the OV02C10 sensor driver (ov02c10/, Apache-2.0) and, through its
# manifest, Espressif's esp_cam_sensor and esp_sccb_intf. The CSI controller, the ISP and the
# PPA are ESP-IDF's drivers. The MicroPython module itself is modules/esp_camera/esp_camera.c.
idf_component_register(
    SRCS "ov02c10/ov02c10.c"
    INCLUDE_DIRS "ov02c10/include"
    PRIV_INCLUDE_DIRS "ov02c10/private_include"
    REQUIRES esp_cam_sensor esp_sccb_intf esp_driver_cam esp_driver_isp esp_driver_ppa esp_driver_gpio
)
