# SPDX-License-Identifier: MIT
# Epson RX8025T real-time clock on I2C (address 0x32), as on the JC1060P470C-I-W-Y, whose CR1220
# cell keeps it running while the board is off.
#
#   import rx8025t
#   rtc = rx8025t.RX8025T(i2c)
#   rtc.datetime()                  # (year, month, day, weekday, hours, minutes, seconds, 0)
#   rtc.datetime((2026, 12, 17, 3, 9, 30, 0, 0))   # weekday 0 = Monday, as machine.RTC
#   rtc.lost()                      # True: the clock stopped (no cell, flat cell): not valid
#
# The tuples are those of machine.RTC().datetime(). Writing the time clears the flag of lost().
# Registers (RX8025T application manual): 0x00-0x06 seconds to year in BCD, 0x03 the weekday as
# one bit, 0x0E flags (bit 1 VLF: the voltage was too low and the time is lost), 0x0F control.

ADDRESS = 0x32
_FLAG = 0x0E
_CONTROL = 0x0F
_VLF = 0x02


def _bcd(v):
    return (v >> 4) * 10 + (v & 0x0F)


def _tobcd(v):
    return ((v // 10) << 4) | (v % 10)


def _days(year, month):
    if month == 2:
        return 29 if year % 4 == 0 else 28  # right for 2000-2099
    return 30 if month in (4, 6, 9, 11) else 31


class RX8025T:
    def __init__(self, i2c, address=ADDRESS):
        self.i2c = i2c
        self.address = address

    def _read(self, reg, n):
        return self.i2c.readfrom_mem(self.address, reg, n)

    def _write(self, reg, data):
        self.i2c.writeto_mem(self.address, reg, bytes(data))

    def lost(self):
        """True when the clock stopped since it was last set: its time is not valid."""
        return bool(self._read(_FLAG, 1)[0] & _VLF)

    def datetime(self, dt=None):
        if dt is None:
            r = self._read(0, 7)
            week = r[3] & 0x7F
            sunday_first = 0
            while week > 1 and sunday_first < 6:
                week >>= 1
                sunday_first += 1
            return (2000 + _bcd(r[6]), _bcd(r[5] & 0x1F), _bcd(r[4] & 0x3F), (sunday_first + 6) % 7,
                    _bcd(r[2] & 0x3F), _bcd(r[1] & 0x7F), _bcd(r[0] & 0x7F), 0)
        year, month, day, weekday, hours, minutes, seconds = dt[:7]
        if not 2000 <= year <= 2099:
            raise ValueError("year 2000-2099")
        if not (1 <= month <= 12 and 1 <= day <= _days(year, month) and 0 <= weekday <= 6
                and 0 <= hours <= 23 and 0 <= minutes <= 59 and 0 <= seconds <= 59):
            raise ValueError("not a date and time")
        # The chip counts the weekday as one bit, bit 0 Sunday; machine.RTC has 0 for Monday.
        self._write(_CONTROL, (0x40 | 0x01,))  # RESET: the divider starts from 0 with the new seconds
        try:
            self._write(0, (_tobcd(seconds), _tobcd(minutes), _tobcd(hours), 1 << ((weekday + 1) % 7),
                            _tobcd(day), _tobcd(month), _tobcd(year - 2000)))
            self._write(_FLAG, (0x00,))  # VLF and the alarm flags cleared: the time is valid
        finally:
            # 2 s temperature compensation, running: also after an error, or the clock stays stopped
            self._write(_CONTROL, (0x40,))
        return None
