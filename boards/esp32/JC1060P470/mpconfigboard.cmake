# JC1060P470C-I-W-Y (Guition): ESP32-P4 of revision 3 or later, 16 MB flash, 32 MB PSRAM,
# 7" 1024x600 JD9165 panel on MIPI-DSI, GT911 touch, Wi-Fi and BLE on an ESP32-C6 (ESP-Hosted
# over SDIO, as on Espressif's ESP32-P4 Function EV board: MicroPython's C6_WIFI variant).
include(boards/mpconfigboard_esp32p4_common.cmake)

# The partition table lives here, outside the port: sdkconfig needs its full path,
# which only CMake knows.
file(WRITE ${CMAKE_BINARY_DIR}/sdkconfig.partitions
    "CONFIG_PARTITION_TABLE_CUSTOM_FILENAME=\"${MICROPY_BOARD_DIR}/partitions-16MiB.csv\"\n")

list(APPEND SDKCONFIG_DEFAULTS
    boards/sdkconfig.p4_wifi_common
    boards/sdkconfig.p4_wifi_c6
    ${MICROPY_BOARD_DIR}/sdkconfig.board
    ${CMAKE_BINARY_DIR}/sdkconfig.partitions
)

list(APPEND IDF_COMPONENTS esp_lcd)

# The camera (modules/esp_camera): a component that brings Espressif's sensor drivers in.
list(APPEND EXTRA_COMPONENT_DIRS ${MICROPY_BOARD_DIR}/../../../modules/esp_camera/cac_camera)
# The component manager's lockfile of this board (patches/micropython/0005): the port's one
# for the ESP32-P4 plus the camera's components.
set(MICROPY_BOARD_LOCKFILE ${MICROPY_BOARD_DIR}/dependencies.lock)
list(APPEND IDF_COMPONENTS cac_camera esp_driver_cam esp_driver_isp esp_driver_ppa)

set(MICROPY_FROZEN_MANIFEST ${MICROPY_BOARD_DIR}/manifest.py)
