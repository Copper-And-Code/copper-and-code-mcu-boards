# The microphone of the JC1060P470C-I-W-Y (analog MEMS on the ES8311's ADC): audio.record().
#   scripts/uart_run.py tests/hil/esp32/t09_microphone.py --dtr 0 --boot-wait 30 --soft-reset --timeout 60
# After the beep, speak for 5 s near the board; the recording plays back after a double beep.
# ok when the recording is not silent and not clipped all the time; listen for the rest.
import array
import os
import time

import audio

PATH = "/_t09_mic.wav"
MS = 5000

time.sleep(2)
audio.beep(880, 200)
audio.finish()
time.sleep_ms(500)  # record() stops any sound: let the beep out first (about 150 ms late)
t0 = time.ticks_ms()
n = audio.record(PATH, MS)
print("recorded %d bytes in %d ms" % (n, time.ticks_diff(time.ticks_ms(), t0)))

# level per half second: peak and RMS of the 16-bit samples
peaks = []
with open(PATH, "rb") as f:
    f.seek(44)
    s = array.array("h", bytearray(16000))  # 0.5 s at 16 kHz
    while True:
        k = f.readinto(s)
        if not k:
            break
        m = k // 2
        peak = max(abs(s[i]) for i in range(m))
        rms = (sum(s[i] * s[i] for i in range(0, m, 4)) / (m // 4)) ** 0.5
        mean = sum(s[i] for i in range(0, m, 4)) / (m // 4)
        peaks.append(peak)
        print("peak %5d  rms %6.0f  mean %6.0f" % (peak, rms, mean))

time.sleep_ms(300)
for i in range(2):
    audio.beep(660, 100)
    while audio.playing():  # the next sound would cut it: it comes out about 150 ms late
        time.sleep_ms(10)
audio.play(PATH)
while audio.playing():  # finish() now would cut the file after its first buffer
    time.sleep_ms(50)
time.sleep_ms(300)
os.remove(PATH)
loud = max(peaks) if peaks else 0
clipped = sum(1 for p in peaks if p >= 32767)
print("loudest %d, half seconds clipped %d of %d" % (loud, clipped, len(peaks)))
print("RESULT:", "ok" if loud > 1000 and clipped < len(peaks) else "FAILED")
