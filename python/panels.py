# Timings of the panels, for st_ltdc.init() (STM32), esp_rgb.init() and esp_dsi.init() (ESP32).
#
#   import st_ltdc, panels
#   st_ltdc.init(**panels.get("IPS1024x600"))
#
# Values from the old lv_micropython driver (panels.py there). Pixel clock: the
# old driver ran both panels at 50 MHz (PLL3 M5 N40 R4); the refresh rates in the
# comments are calculated from it, see st_ltdc.info()["refresh_mhz"].
# polarity bits: st_ltdc.POL_HS (1) HSYNC active high, POL_VS (2) VSYNC active
# high, POL_DE (4) DE active high, POL_PC (8) pixel clock inverted (LTDC GCR.PCPOL).
# The old driver applied bit 3 the other way round (set -> LTDC_PCPOLARITY_IPC,
# which is PCPOL = 0), so its panels.py said 0 for the IPS and 8 for the RGB043M2:
# the values below give the panels the same PCPOL as the old driver did on hardware.

PANELS = {
    # The STM32F769I-DISCO's MB1166 display: 4" 800x480, OTM8009A on MIPI-DSI (the LTDC
    # feeds the DSI host, see modules/st_ltdc). Timings and clock of ST's BSP: PLLSAI N 384,
    # R 7, DIVR 2 = 27.429 MHz; total 870 x 512, 61.6 Hz. st_ltdc sets the polarities the
    # DSI needs itself (11: HS and VS active high, DE active low, clock inverted).
    "MB1166": {
        "width": 800,
        "height": 480,
        "hsync": 2,
        "hbp": 34,
        "hfp": 34,
        "vsync": 1,
        "vbp": 15,
        "vfp": 16,
        "polarity": 11,
        "pclk_hz": 27_429_000,
    },
    # 7" IPS 1024x600: total 1344 x 638, 58.3 Hz at 50 MHz.
    "IPS1024x600": {
        "width": 1024,
        "height": 600,
        "hsync": 7,
        "hbp": 164,
        "hfp": 149,
        "vsync": 5,
        "vbp": 22,
        "vfp": 11,
        "polarity": 8,  # PCPOL = 1, as the old driver set it
        "pclk_hz": 50_000_000,
    },
    # 4" ST7701 480x480 of the ESP32-4848S040: total 548 x 518, 42.3 Hz at 12 MHz.
    # Timings and clock as in HomeDing and Meshtastic for this board.
    "ST7701_4848S040": {
        "width": 480,
        "height": 480,
        "hsync": 8,
        "hbp": 50,
        "hfp": 10,
        "vsync": 8,
        "vbp": 20,
        "vfp": 10,
        "polarity": 12,  # DE active high, data on the falling edge
        "pclk_hz": 12_000_000,
    },
    # 7" JD9165 1024x600 of the JC1060P470C-I-W-Y, on 2 MIPI-DSI lanes (esp_dsi): total
    # 1241 x 635, 60.9 Hz at 48 MHz, the line (25.85 us) and frame of the maker's board support.
    # The maker asks for 52 MHz and 750 Mbit/s with front porch 160 on ESP-IDF 6.1, which divides
    # the clock with rounding and corrects the line length (48 MHz, front porch 57 in effect).
    # ESP-IDF 5.5.2 does neither: 52 MHz became 240 / 4 = 60 and the DSI host's line, truncated,
    # ended a lane clock early, so the image slid line by line (5.5.5, the board's version now,
    # rounds like 6.1). Here every ratio is whole, the same timing on all: 48 MHz
    # is 240 / 5, 768 Mbit/s is 40 MHz x 96 / 5, and 768 / 48 / 8 = 2 lane clocks per pixel.
    "JD9165_JC1060P470": {
        "width": 1024,
        "height": 600,
        "hsync": 24,
        "hbp": 136,
        "hfp": 57,
        "vsync": 2,
        "vbp": 21,
        "vfp": 12,
        "pclk_hz": 48_000_000,
        "lanes": 2,
        "lane_mbps": 768,
    },
    # 4.3" RGB043M2 800x480: total 884 x 510, 110.9 Hz at 50 MHz.
    "RGB043M2": {
        "width": 800,
        "height": 480,
        "hsync": 4,
        "hbp": 40,
        "hfp": 40,
        "vsync": 4,
        "vbp": 13,
        "vfp": 13,
        "polarity": 0,  # PCPOL = 0, as the old driver set it
        "pclk_hz": 50_000_000,
    },
}


def get(name):
    """Timings of panel `name` as keyword arguments for st_ltdc.init()."""
    try:
        return dict(PANELS[name])
    except KeyError:
        raise ValueError("unknown panel %r, known: %s" % (name, ", ".join(sorted(PANELS))))
