import time
import board
import busio
from collections import deque

from adafruit_ads1x15.ads1115 import ADS1115
from adafruit_ads1x15.analog_in import AnalogIn

# =====================
# CONFIG
# =====================
SAMPLE_RATE = 100
WIDTH = 60
MIN_V = 1.2
MAX_V = 2.2

# =====================
# ADC SETUP
# =====================
i2c = busio.I2C(board.SCL, board.SDA)
ads = ADS1115(i2c)
ads.gain = 1
ecg = AnalogIn(ads, 0)

buffer = deque([1.6]*WIDTH, maxlen=WIDTH)

print("Live ECG (Terminal)")
print("Press CTRL+C to stop\n")

try:
    while True:
        v = ecg.voltage
        buffer.append(v)

        # Clear screen
        print("\033[H\033[J", end="")

        # Draw graph
        for val in buffer:
            pos = int((val - MIN_V) / (MAX_V - MIN_V) * WIDTH)
            pos = max(0, min(WIDTH - 1, pos))
            print(" " * pos + "*")

        print(f"\nVoltage: {v:.3f} V")
        time.sleep(1 / SAMPLE_RATE)

except KeyboardInterrupt:
    print("\nStopped")

