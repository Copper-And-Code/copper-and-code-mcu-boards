# User C modules of the ESP32 boards. A file rather than a list: the ";" of a list
# does not survive make's shell. scripts/build_esp32.sh sets OMNIPYTHON_LVGL_DIR.
include($ENV{OMNIPYTHON_LVGL_DIR}/ports/micropython/micropython.cmake)
# The panel driver of the chip: RGB parallel on the ESP32-S3, MIPI-DSI on the ESP32-P4.
if(IDF_TARGET STREQUAL "esp32p4")
    include(${CMAKE_CURRENT_LIST_DIR}/esp_dsi/micropython.cmake)
    # The camera of the JC1060P470: only for the boards that ask for its component.
    if("cac_camera" IN_LIST IDF_COMPONENTS)
        include(${CMAKE_CURRENT_LIST_DIR}/esp_camera/micropython.cmake)
    endif()
else()
    include(${CMAKE_CURRENT_LIST_DIR}/esp_rgb/micropython.cmake)
endif()

# LVGL's memory pools (omnipython-lvgl#10, #15): on with the board's LVMP_POOL_TLSF
# (mpconfigboard.h, where the scan for root pointers sees it too). LVMP_POOLS=none
# (scripts/build_esp32.sh) turns them off in the compiled code, for comparisons; the root
# pointer stays registered, unused.
if("$ENV{LVMP_POOLS}" STREQUAL "none")
    target_compile_definitions(lv_micropython INTERFACE LVMP_POOL_TLSF=0)
endif()
