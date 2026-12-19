# The audio side of the JC1060P470C-I-W-Y, for audio.py: ES8311 codec, amplifier, microphone.
#
#   import audio
#   audio.beep()                     # audio.py sets the codec for the rate of each sound
#   audio.record("/rec.wav", 3000)   # 3 s from the microphone, 16 kHz mono
#
# Frozen only in that board's firmware: audio.py takes its presence for the board, calls
# setup() and mute(), and gives record() as audio.record().
#
# The codec is on I2S (BCLK GPIO 12, LRCLK 10, DIN 9) and I2C (0x18, on the touch's bus:
# SCL 8, SDA 7), with the NS4150 amplifier enabled by GPIO 11 and a speaker on the board's
# connector. machine.I2S gives no MCLK, so the codec takes its clock from BCLK times 8: with 16
# bits in two slots that is 256 times the rate, as ES8311's tables want. The amplifier is on
# only while a sound plays. The board's analog MEMS microphone goes to the codec's ADC, whose
# samples come back on GPIO 48: record() sets the codec for the ADC instead of the DAC (the
# I2S is one direction at a time here), and waits.
import struct

from machine import I2S, Pin

SCK, WS, SD = 12, 10, 9
MIC_SD = 48  # the codec's ADC data
# DAC volume, 0.5 dB a step, 0xBF is 0 dB: -11.5 dB. At -7.5 dB a beep is loud.
VOLUME = 0xA8
# Microphone gain (register 0x16): 0 to 7, 6 dB a step, on top of the 30 dB of its PGA.
MIC_GAIN = 4
BLOCK = 4096
IBUF = 8192

_i2c = None
_pa = None


def setup(rate, adc=False):
    """ES8311 as I2S slave, DAC or ADC, 16 bits, clock from BCLK (as Espressif's esp_codec_dev
    driver sets it, Apache-2.0, with its table for MCLK = 256 x rate). Call it once BCLK runs:
    it is the codec's clock."""
    global _i2c, _pa
    if _i2c is None:
        import jc1060  # the board's one I2C bus, shared with the touch

        _i2c = jc1060.i2c()
        _pa = Pin(11, Pin.OUT, value=0)

    def w(reg, val):
        _i2c.writeto_mem(0x18, reg, bytes((val,)))

    def r(reg):
        return _i2c.readfrom_mem(0x18, reg, 1)[0]

    for reg, val in ((0x44, 0x08), (0x44, 0x08), (0x01, 0x30), (0x02, 0x00), (0x03, 0x10),
                     (0x16, 0x24), (0x04, 0x10), (0x05, 0x00), (0x0B, 0x00), (0x0C, 0x00),
                     (0x10, 0x1F), (0x11, 0x7F), (0x00, 0x80), (0x01, 0xBF)):
        w(reg, val)
    w(0x06, r(0x06) & ~0x20)
    for reg, val in ((0x13, 0x10), (0x1B, 0x0A), (0x1C, 0x6A), (0x44, 0x58)):
        w(reg, val)
    w(0x02, (r(0x02) & 0x07) | (3 << 3))  # pre-multiplier x8: BCLK x 8 = 256 x rate
    w(0x05, 0x00)
    w(0x03, (r(0x03) & 0x80) | 0x10)
    w(0x04, (r(0x04) & 0x80) | (0x20 if rate < 22050 else 0x10))
    w(0x07, r(0x07) & 0xC0)
    w(0x08, 0xFF)
    w(0x06, (r(0x06) & 0xE0) | 0x03)
    w(0x09, 0x4C if adc else 0x0C)  # DAC: I2S, 16 bits, on (bit 6: off)
    w(0x0A, 0x0C if adc else 0x4C)  # ADC: the same
    for reg, val in ((0x17, 0xBF), (0x0E, 0x02), (0x12, 0x00), (0x14, 0x1A), (0x0D, 0x01),
                     (0x15, 0x40), (0x37, 0x08), (0x45, 0x00), (0x32, VOLUME), (0x31, 0x00)):
        w(reg, val)
    if adc:
        w(0x16, MIC_GAIN)
    _pa.value(0 if adc else 1)


def mute():
    """The amplifier off."""
    if _pa is not None:
        _pa.value(0)


def _wav_header(rate, nbytes):
    return b"RIFF" + struct.pack("<I", 36 + nbytes) + b"WAVEfmt " + struct.pack(
        "<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) + b"data" + struct.pack("<I", nbytes)


def record(path, ms, rate=16000):
    """Record ms milliseconds from the microphone into a WAV file (16 bit, mono) and return the
    number of bytes of samples. Blocks while it records. Call it as audio.record(), which
    stops a sound that is playing first: the two share the I2S."""
    total = rate * ms // 1000 * 2
    i2s = I2S(0, sck=Pin(SCK), ws=Pin(WS), sd=Pin(MIC_SD), mode=I2S.RX, bits=16, format=I2S.MONO, rate=rate, ibuf=IBUF)
    try:
        setup(rate, adc=True)
        buf = bytearray(BLOCK)
        view = memoryview(buf)
        skip = rate // 10 * 2  # the first 100 ms: the ADC and its filter settle
        while skip > 0:
            skip -= i2s.readinto(view[:min(skip, len(buf))])
        with open(path, "wb") as f:
            f.write(_wav_header(rate, total))
            left = total
            while left > 0:
                n = i2s.readinto(view[:min(left, len(buf))])
                f.write(view[:n])
                left -= n
    finally:
        i2s.deinit()
    return total
