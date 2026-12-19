# SPDX-License-Identifier: MIT
# What else is on the JC1060P470C-I-W-Y, from its schematic (JC1060P470C_I_W_Y-V1.0): the pins,
# and helpers for the parts that MicroPython drives with its own classes.
#
#   import jc1060
#   lan = jc1060.ethernet()           # the RJ45: IP101GRI PHY on the P4's EMAC (RMII)
#   lan.active(True)                  # then lan.isconnected(), lan.ipconfig("addr4")
#   jc1060.battery()                  # (volts, percent), or None without a battery
#   jc1060.clock_from_rtc()           # system time from the RX8025T (done at boot)
#   jc1060.clock_to_rtc()             # and back (done at boot when the time is valid)
#   uart = jc1060.rs485(9600)         # the RS485 terminal (MAX485): a plain UART
#   jc1060.boot_button()              # True while BOOT is pressed (not with Ethernet on)
#
# The display, the touch, the speaker and the microSD are display_driver's, audio.py's and
# machine.SDCard's (docs/jc1060p470.md).
from machine import ADC, I2C, Pin, UART

# I2C on the touch's pins: GT911, ES8311 (0x18), RX8025T (0x32), the camera (0x36).
I2C_SCL, I2C_SDA = 8, 7
# Ethernet, IP101GRI at PHY address 1, its 50 MHz RMII clock out to GPIO 50.
ETH = {"mdc": 31, "mdio": 52, "reset": 51, "ref_clk": 50, "crs_dv": 28, "rxd0": 29, "rxd1": 30,
       "tx_en": 49, "txd0": 34, "txd1": 35}
# RS485 (MAX485, terminals A/B on J4) and the same UART at TTL level on J5. The direction follows
# TX by itself (74LVC1G132 and Q3): no DE pin to drive.
RS485_TX, RS485_RX = 26, 27
BATTERY = 53  # ADC2 channel 4, through 68k over 100k
BOOT = 35  # the BOOT key, to ground; also RMII TXD1
# The 26-pin expansion header JP1 (pin: GPIO): 3V3 on 1, 3, 18; VOUT-BAT (5 V) on 2, 4; GND on
# 5, 6, 16; 8 not connected.
EXPANSION = {7: 1, 9: 2, 11: 3, 13: 4, 15: 5, 17: 20, 19: 32, 21: 33, 10: 47, 12: 46, 14: 45,
             23: "I2C SDA (7)", 25: "I2C SCL (8)",
             18: "C6 U0RXD", 20: "C6 U0TXD", 24: "C6 IO9", 26: "C6 CHIP_PU"}

_i2c = None


def i2c():
    """The board's I2C bus: controller 0, made once and shared by the touch (display_driver), the
    codec (audio.py), the RTC and the camera. Take the bus from here: each call to I2C(0, ...)
    makes it again, and while the camera is open, with its sensor on the bus, that raises
    OSError."""
    global _i2c
    if _i2c is None:
        _i2c = I2C(0, scl=Pin(I2C_SCL), sda=Pin(I2C_SDA), freq=400_000)
    return _i2c


def ethernet():
    """The wired network: network.LAN with the board's pins. Then .active(True)."""
    import network

    p = {k: Pin(v) for k, v in ETH.items()}
    return network.LAN(mdc=p["mdc"], mdio=p["mdio"], reset=p["reset"], phy_addr=1,
                       phy_type=network.PHY_IP101, ref_clk=p["ref_clk"], ref_clk_mode=Pin.IN,
                       crs_dv=p["crs_dv"], rxd0=p["rxd0"], rxd1=p["rxd1"], tx_en=p["tx_en"],
                       txd0=p["txd0"], txd1=p["txd1"])


# The cell's voltage and its charge, from rest: rough, a cell under load reads lower.
_CHARGE = ((4.15, 100), (4.05, 90), (3.95, 75), (3.85, 60), (3.78, 45), (3.72, 30), (3.66, 15),
           (3.55, 5), (3.30, 0))


def battery():
    """(volts, percent) of the LiPo cell on BAT, or None when there is none (below 2.5 V)."""
    adc = ADC(Pin(BATTERY), atten=ADC.ATTN_11DB)
    uv = sum(adc.read_uv() for _ in range(8)) // 8
    volts = uv * 168 / 100 / 1_000_000
    if volts < 2.5:
        return None
    for (v1, p1), (v0, p0) in zip(_CHARGE, _CHARGE[1:]):
        if volts >= v0:
            return round(volts, 2), min(100, round(p0 + (p1 - p0) * (volts - v0) / (v1 - v0)))
    return round(volts, 2), 0


def rtc():
    import rx8025t

    return rx8025t.RX8025T(i2c())


def clock_valid():
    """True when the system time was set (by NTP, or from the RTC): not the 2000 of a power-on."""
    import time

    return time.localtime()[0] >= 2025


def clock_from_rtc():
    """Set the system time from the RX8025T. False when its time is not valid (it stopped)."""
    import machine

    r = rtc()
    if r.lost():
        return False
    machine.RTC().datetime(r.datetime())
    return True


def clock_to_rtc():
    """Write the system time into the RX8025T, which keeps it on its cell while the board is off."""
    import machine

    rtc().datetime(machine.RTC().datetime())


def sync_clock():
    """At boot: a valid system time goes to the RTC, else the RTC's time to the system. A soft
    reset and machine.reset() keep the system time; power-on does not."""
    try:
        if clock_valid():
            import machine
            import time

            r = rtc()
            now = machine.RTC().datetime()
            if not r.lost():
                t = r.datetime()
                drift = time.mktime(now[:3] + now[4:7] + (0, 0)) - time.mktime(t[:3] + t[4:7] + (0, 0))
                if abs(drift) < 2:
                    return "rtc in step"  # each write sets the seconds' fraction to 0: not for nothing
            r.datetime(now)
            return "to rtc"
        return "from rtc" if clock_from_rtc() else "rtc not set"
    except OSError as e:
        return "rtc: %r" % e


def rs485(baudrate=9600, **kw):
    """The RS485 port as a machine.UART (UART 1). Half duplex: what is sent is not received."""
    return UART(1, baudrate=baudrate, tx=RS485_TX, rx=RS485_RX, **kw)


def boot_button():
    """True while the BOOT key is pressed. GPIO 35 is also Ethernet's TXD1: not with LAN on."""
    return Pin(BOOT, Pin.IN, Pin.PULL_UP).value() == 0
