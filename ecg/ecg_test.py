import time
import board
import busio
import numpy as np
from collections import deque
from scipy.signal import find_peaks
from adafruit_ads1x15.ads1115 import ADS1115
from adafruit_ads1x15.analog_in import AnalogIn

# ======================
# CONFIG
# ======================
SAMPLE_RATE = 250          # Hz (ECG standard)
BUFFER_SECONDS = 5         # seconds of data
MIN_BPM = 40
MAX_BPM = 180

BUFFER_SIZE = SAMPLE_RATE * BUFFER_SECONDS

# ======================
# I2C + ADC
# ======================
i2c = busio.I2C(board.SCL, board.SDA)
ads = ADS1115(i2c)
ads.gain = 1

channel = AnalogIn(ads, 0)

# ======================
# BUFFERS
# ======================
ecg_buffer = deque(maxlen=BUFFER_SIZE)
time_buffer = deque(maxlen=BUFFER_SIZE)

print("ECG Heart Rate Test Started")
print("Wear ECG pads and stay still")
print("Press CTRL+C to stop\n")

last_peak_time = None
bpm = 0

try:
    while True:
        start = time.time()

        voltage = channel.voltage
        now = time.time()

        ecg_buffer.append(voltage)
        time_buffer.append(now)

        if len(ecg_buffer) >= SAMPLE_RATE * 3:
            signal = np.array(ecg_buffer)

            # Remove DC offset
            signal = signal - np.mean(signal)

            # Simple peak detection
            peaks, _ = find_peaks(
                signal,
                distance=SAMPLE_RATE * 0.4,   # at least 150 bpm max
                height=0.05                  # adjust if needed
            )

            if len(peaks) >= 2:
                peak_times = np.array(time_buffer)[peaks]
                rr_intervals = np.diff(peak_times)

                rr_intervals = rr_intervals[
                    (60 / rr_intervals >= MIN_BPM) &
                    (60 / rr_intervals <= MAX_BPM)
                ]

                if len(rr_intervals) > 0:
                    bpm = int(60 / np.mean(rr_intervals))

        print(f"ECG: {voltage:.3f} V | BPM: {bpm}")

        # Maintain sample rate
        elapsed = time.time() - start
        time.sleep(max(0, (1 / SAMPLE_RATE) - elapsed))

except KeyboardInterrupt:
    print("\nECG Test Stopped")

