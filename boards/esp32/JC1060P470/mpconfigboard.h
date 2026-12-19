#define MICROPY_HW_BOARD_NAME               "JC1060P470C-I-W-Y"
#define MICROPY_HW_MCU_NAME                 "ESP32-P4"

// As MicroPython's ESP32_GENERIC_P4 with its C6_WIFI variant.
#define MICROPY_PY_NETWORK_WLAN             (1)
#define MICROPY_PY_BLUETOOTH                (1)
#define MICROPY_PY_ESPNOW                   (0)
#define MICROPY_PY_MACHINE_I2S              (1)
#define MICROPY_PY_MACHINE_SDCARD           (1)
// The microSD slot is on the pins of SDMMC slot 0 (CLK 43, CMD 44, D0-D3 39-42), whose
// I/O is powered by the chip's LDO 4.
#define MICROPY_HW_SDMMC_LDO_CHAN_ID        (4)
#define USB_SERIAL_JTAG_PACKET_SZ_BYTES     (64)
// The REPL is on the USB Serial/JTAG of the port marked USB1, and on the native USB; UART0
// (GPIO 37, 38) is on a header.
#define MICROPY_HW_ENABLE_UART_REPL         (1)

// Panel (schematic JC1060P470C_I_W_Y-V1.0 and the maker's board support for the IDF 6.1
// demos): JD9165 on 2 DSI lanes, the D-PHY fed 2.5 V by LDO 3, reset on GPIO 0 (the maker's
// Arduino demos say 5: the schematic has GPIO0 on LCD_RST), backlight (LCD_PWM) on GPIO 23.
#define MICROPY_HW_DSI_RST                  (0)
#define MICROPY_HW_DSI_BL                   (23)
#define MICROPY_HW_DSI_PHY_LDO_CHAN         (3)
#define MICROPY_HW_DSI_PHY_LDO_MV           (2500)

// LVGL's memory pools (omnipython-lvgl#15): LVGL's allocations in TLSF pools held in GC
// blocks, so they do not walk the GC heap. Here, not in the cmake file, so that the scan for
// root pointers sees it too. LVMP_POOLS=none (scripts/build_esp32.sh) sets 0.
#ifndef LVMP_POOL_TLSF
#define LVMP_POOL_TLSF (1)
#endif
