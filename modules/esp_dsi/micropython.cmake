# esp_dsi: MIPI-DSI panel on the ESP32-P4 (ESP-IDF esp_lcd). The board asks for the component
# (IDF_COMPONENTS). As for esp_rgb, the include directories are named by hand: the usermods
# are also built for the micropython.elf target, which does not see the component's.
add_library(usermod_esp_dsi INTERFACE)
target_sources(usermod_esp_dsi INTERFACE ${CMAKE_CURRENT_LIST_DIR}/esp_dsi.c)
target_include_directories(usermod_esp_dsi INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
    $ENV{IDF_PATH}/components/esp_lcd/include
    $ENV{IDF_PATH}/components/esp_lcd/interface
    $ENV{IDF_PATH}/components/esp_lcd/dsi/include
    $ENV{IDF_PATH}/components/esp_hw_support/ldo/include
)
target_link_libraries(usermod INTERFACE usermod_esp_dsi)
