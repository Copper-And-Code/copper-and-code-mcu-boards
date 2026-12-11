# Audio out of the STM32H7_CORE (V1.0 and V1.3) through its DAC: beeps, tones and WAV files, in the
# background. The same calls as python/esp32/audio.py and python/stm32/audio.py, so buzzer.py
# and the apps use any of them.
#
#   import audio
#   audio.beep()                     # 880 Hz, 100 ms
#   audio.beep(440, 500, atten=2)    # atten: quieter by 6 dB a step
#   audio.tone(660)                  # until audio.finish()
#   audio.play("/sd/sound.wav")      # returns at once; PCM, 16 bit, mono or stereo
#   audio.playing()
#   audio.finish()                   # stop feeding: what is queued still plays
#   audio.stop()                     # silence at once
#   audio.volume(70)                 # 0 (mute) to 100, in software
#
# DAC1 channel 2 on PA5, 12 bit, 0 to 3.3 V around 1.65 V: a line level for an amplifier
# (a PAM8302 or the like), not a speaker. VREF+ must be wired to 3.3 V (on the V1.3 it is
# only on a header pin, the V1.0 has it wired): without it the DAC puts out nothing. Couple it through a capacitor (1 uF in series
# to A+, A- to GND): the 1.65 V bias straight into the amplifier saturates it, no sound
# and a hum. TIM6 clocks the DAC and DMA1 stream 6 reads a
# ring of samples over and over (pyb.DAC.write_timed, CIRCULAR); a machine.Timer every
# FEED_MS writes the next samples just behind where the DMA reads, at most LEAD_MS ahead.
# The ring is in the cached SDRAM, so each write is cleaned from the D-cache for the DMA.
# Stereo files are mixed to mono.
import array
import math
import struct

import micropython
from machine import Timer, mem32
from pyb import DAC

CHANNEL = 2              # DAC1 channel 2: PA5
RATE = 22050             # for beeps and tones
RING = 8192              # samples (16 KB), 0.37 s at 22.05 kHz
LEAD_MS = 120            # how far ahead of the DMA the samples are written
FEED_MS = 20
VOLUME = 70
MID = 2048               # the DAC's zero: half of 3.3 V
_NDTR = 0x400200A4       # DMA1 stream 6 NDTR: samples left before the ring wraps
_DCCMVAC = 0xE000EF68    # SCB: clean a D-cache line by address

_dac = None
_ring = None
_ring_mv = None
_ring_addr = 0
_rate = None
_lead = 0
_w = 0                   # next sample to write
_silent = 0              # samples of silence written since the sound ended
_timer = None
_file = None
_buf = None
_step = 2                # bytes per frame of the file: 2 mono, 4 stereo
_left = 0                # bytes (file) or samples (tone) still to play
_tone = None             # one block of whole periods, 12 bit
_off = 0
_atten = 0
_volume = VOLUME


@micropython.viper
def _clean(addr: uint, nbytes: int):
    reg = ptr32(0xE000EF68)
    a = addr & uint(0xFFFFFFE0)
    lines = (int(addr & uint(31)) + nbytes + 31) >> 5
    i = 0
    while i < lines:
        reg[0] = a
        a += uint(32)
        i += 1


@micropython.viper
def _convert(dst: ptr16, di: int, src: ptr8, n: int, step: int, g: int, sh: int):
    # n frames of 16-bit little-endian samples (stereo averaged) to 12-bit DAC values.
    i = 0
    j = 0
    while i < n:
        s = int(src[j]) | (int(src[j + 1]) << 8)
        if s & 0x8000:
            s -= 0x10000
        if step == 4:
            r = int(src[j + 2]) | (int(src[j + 3]) << 8)
            if r & 0x8000:
                r -= 0x10000
            s = (s + r) >> 1
        dst[di + i] = 2048 + (((s * g) >> 16) >> sh)
        i += 1
        j += step


@micropython.viper
def _fill(dst: ptr16, di: int, n: int, v: int):
    i = 0
    while i < n:
        dst[di + i] = v
        i += 1


def _gain():
    return _volume * 4096 // 100


def _pos():
    left = mem32[_NDTR] & 0xFFFF
    return (RING - left) % RING


def _wrote(start, n):
    _clean(_ring_addr + 2 * start, 2 * n)


def _run(rate):
    """The ring playing at rate, all silence, _w just ahead of the DMA."""
    global _dac, _ring, _ring_mv, _ring_addr, _rate, _lead, _w, _silent, _timer
    if _ring is None:
        import uctypes

        _ring = array.array("H", (MID for _ in range(RING)))
        _ring_mv = memoryview(_ring)
        _ring_addr = uctypes.addressof(_ring)
    if _dac is None:
        _dac = DAC(CHANNEL, bits=12, buffering=True)
        for v in range(0, MID + 1, 32):  # from 0 V to the middle slowly: no click
            _dac.write(v)
    if rate != _rate:
        _fill(_ring, 0, RING, MID)
        _wrote(0, RING)
        _dac.write_timed(_ring, rate, mode=DAC.CIRCULAR)
        _rate = rate
        _lead = rate * LEAD_MS // 1000
    _w = (_pos() + 64) % RING
    _silent = 0
    if _timer is None:
        _timer = Timer(-1, period=FEED_MS, mode=Timer.PERIODIC, callback=_tick)


def _halt():
    global _dac, _rate, _timer
    if _timer:
        _timer.deinit()
        _timer = None
    _close()
    # A new DAC object clears DMAEN: the DMA waits for requests that no longer come.
    _dac = DAC(CHANNEL, bits=12, buffering=True)
    _dac.write(MID)
    _rate = None


def _close():
    global _file
    f, _file = _file, None
    if f:
        f.close()


def _tick(_):
    try:
        micropython.schedule(_feed, None)
    except RuntimeError:
        pass  # schedule queue full: the next tick feeds


def _feed(_=None):
    global _w, _left, _off, _silent
    if _timer is None:
        return
    pos = _pos()
    room = min((pos - _w - 1) % RING, _lead - (_w - pos) % RING)
    while room > 0:
        n = min(room, RING - _w)
        if _left > 0 and _file:
            n = min(n, _left // _step, len(_buf) // _step)
            got = _file.readinto(memoryview(_buf)[:n * _step]) // _step
            if not got:
                _left = 0
                _close()
                continue
            n = got
            _convert(_ring, _w, _buf, n, _step, _gain(), _atten)
            _left -= n * _step
        elif _left > 0:
            n = min(n, _left, len(_tone) - _off)
            _ring_mv[_w:_w + n] = memoryview(_tone)[_off:_off + n]
            _off = (_off + n) % len(_tone)
            _left -= n
        else:
            _fill(_ring, _w, n, MID)
            _silent += n
        _wrote(_w, n)
        _w = (_w + n) % RING
        room -= n
    if _left <= 0 and _silent >= RING:
        _halt()


def volume(percent=None):
    """Volume 0..100 (0 mutes); with no argument, the current one. A tone keeps the
    volume it started with."""
    global _volume
    if percent is None:
        return _volume
    _volume = max(0, min(100, int(percent)))


def stop():
    """Silence within 64 samples (3 ms at 22 050 Hz): those already ahead of the DMA play."""
    global _left, _w
    _left = 0
    _close()
    if _timer:
        _w = (_pos() + 64) % RING
        _feed()


def playing():
    # True until the last sound has left the DAC, as in the other audio.py: the newest
    # _silent samples written are silence, so more than that ahead of the DMA is sound.
    return _timer is not None and (_left > 0 or (_w - _pos()) % RING > _silent)


def finish():
    global _left
    _left = 0
    _close()


def _start_tone(freq, samples, atten):
    global _tone, _off, _left
    _close()
    period = max(2, round(RATE / freq))
    amp = (16000 >> atten) * _gain() >> 12
    one = [MID + int(amp * math.sin(2 * math.pi * i / period)) // 16 for i in range(period)]
    _tone = array.array("H", one * max(1, 1024 // period))
    _off = 0
    _left = samples
    _run(RATE)
    _feed()


def beep(freq=880, ms=100, atten=1):
    _start_tone(freq, RATE * ms // 1000, atten)


def tone(freq=880, atten=1):
    _start_tone(freq, 1 << 30, atten)


def _wav_data(f):
    """Leave f at the samples; returns (rate, channels, bytes of samples)."""
    head = f.read(12)
    if head[:4] != b"RIFF" or head[8:12] != b"WAVE":
        raise ValueError("not a WAV file")
    channels = rate = None
    while True:
        h = f.read(8)
        if len(h) < 8:
            raise ValueError("no data in the WAV file")
        tag, size = h[:4], struct.unpack("<I", h[4:])[0]
        if tag == b"data":
            if channels is None:
                raise ValueError("no format in the WAV file")
            return rate, channels, size
        if tag == b"fmt ":
            fmt = f.read(size + (size & 1))
            code, channels, rate, _, _, bits = struct.unpack("<HHIIHH", fmt[:16])
            if code != 1 or bits != 16 or channels not in (1, 2) or not rate:
                raise ValueError("only PCM, 16 bit, mono or stereo")
        else:
            f.seek(size + (size & 1), 1)


def play(path, atten=0):
    global _file, _left, _buf, _step, _atten
    f = open(path, "rb")
    try:
        rate, channels, size = _wav_data(f)
    except Exception:
        f.close()
        raise
    _close()
    _step = 2 * channels
    _atten = atten
    _file, _left = f, size - size % _step  # first: a failure below closes it
    try:
        if _buf is None:
            _buf = bytearray(4096)
        _run(rate)
        _feed()
    except Exception:
        _left = 0
        _halt()  # closes the file too: back to no sound, the DAC at mid-scale
        raise
