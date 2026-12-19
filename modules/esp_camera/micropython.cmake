# esp_camera: the `camera` module of the JC1060P470 (OV02C10 on MIPI-CSI). The board asks for the
# component cac_camera (IDF_COMPONENTS), which brings esp_cam_sensor and esp_sccb_intf from the
# component manager and the OV02C10 driver. As for esp_dsi, the include directories are named by
# hand for the scan of the usermods (qstr, modules), which does not see the components'.
set(CAC_MANAGED ${MICROPY_PORT_DIR}/managed_components)
set(CAC_IDF $ENV{IDF_PATH}/components)
add_library(usermod_esp_camera INTERFACE)
target_sources(usermod_esp_camera INTERFACE ${CMAKE_CURRENT_LIST_DIR}/esp_camera.c)
target_include_directories(usermod_esp_camera INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
    ${CMAKE_CURRENT_LIST_DIR}/cac_camera/ov02c10/include
    ${CAC_MANAGED}/espressif__esp_cam_sensor/include
    ${CAC_MANAGED}/espressif__esp_sccb_intf/include
    ${CAC_MANAGED}/espressif__esp_sccb_intf/interface
    ${CAC_MANAGED}/espressif__esp_sccb_intf/sccb_i2c/include
    ${CAC_IDF}/esp_driver_cam/include
    ${CAC_IDF}/esp_driver_cam/interface
    ${CAC_IDF}/esp_driver_cam/csi/include
    ${CAC_IDF}/esp_driver_isp/include
    ${CAC_IDF}/esp_driver_ppa/include
    ${CAC_IDF}/esp_driver_i2c/include
    ${CAC_IDF}/esp_hw_support/ldo/include
    ${CAC_IDF}/esp_mm/include
)
target_link_libraries(usermod INTERFACE usermod_esp_camera)
