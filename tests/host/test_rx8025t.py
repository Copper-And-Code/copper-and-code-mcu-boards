# Host test of python/rx8025t.py against a register model of the RX8025T. Runs on CPython and
# on the unix port:
#   cd tests/host && python3 test_rx8025t.py
#   cd tests/host && micropython test_rx8025t.py
import sys

sys.path.insert(0, "../../python")
import rx8025t


class FakeRX8025T:
    """The 16 registers of the chip; it records the writes."""

    def __init__(self):
        self.regs = bytearray(16)
        self.writes = []

    def readfrom_mem(self, addr, reg, n):
        assert addr == 0x32, addr
        return bytes(self.regs[reg:reg + n])

    def writeto_mem(self, addr, reg, data):
        assert addr == 0x32, addr
        self.writes.append((reg, bytes(data)))
        self.regs[reg:reg + len(data)] = data


chip = FakeRX8025T()
rtc = rx8025t.RX8025T(chip)

# A chip that has just had power: VLF set, the time is not valid.
chip.regs[0x0E] = 0x02
assert rtc.lost()

# Thursday 17 December 2026, 09:30:45 (machine.RTC: weekday 3 = Thursday).
rtc.datetime((2026, 12, 17, 3, 9, 30, 45, 0))
assert chip.regs[0:7] == bytes((0x45, 0x30, 0x09, 1 << 4, 0x17, 0x12, 0x26)), chip.regs[0:7]
assert chip.writes[0] == (0x0F, b"\x41"), chip.writes  # RESET before the time
assert chip.writes[-2] == (0x0E, b"\x00") and chip.writes[-1] == (0x0F, b"\x40"), chip.writes
assert not rtc.lost()
assert rtc.datetime() == (2026, 12, 17, 3, 9, 30, 45, 0), rtc.datetime()

# Every weekday goes and comes back: Monday 0 ... Sunday 6, the chip's bit 0 is Sunday.
for wd in range(7):
    rtc.datetime((2027, 1, 4 + wd, wd, 23, 59, 59, 0))
    assert chip.regs[3] == 1 << ((wd + 1) % 7), (wd, chip.regs[3])
    assert rtc.datetime() == (2027, 1, 4 + wd, wd, 23, 59, 59, 0), (wd, rtc.datetime())

# The bits the chip leaves undefined are ignored on read.
chip.regs[0:7] = bytes((0x80 | 0x12, 0x80 | 0x34, 0xC0 | 0x21, 0x80 | 0x01, 0xC0 | 0x31, 0xE0 | 0x01, 0x99))
assert rtc.datetime() == (2099, 1, 31, 6, 21, 34, 12, 0), rtc.datetime()

for bad in (1999, 2100):
    try:
        rtc.datetime((bad, 1, 1, 0, 0, 0, 0, 0))
    except ValueError:
        pass
    else:
        raise AssertionError("year %d accepted" % bad)

print("rx8025t: ok")
