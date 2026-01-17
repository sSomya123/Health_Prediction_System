import time
import board
import busio

from adafruit_ads1x15.ads1115 import ADS1115
from adafruit_ads1x15.analog_in import AnalogIn

# I2C setup
i2c = busio.I2C(board.SCL, board.SDA)

# ADS1115 setup
ads = ADS1115(i2c)
ads.gain = 1

# Channel A0 (AD8232 OUTPUT)
ecg = AnalogIn(ads, 0)   # 0 = A0

print("ECG test started")
print("Touch OUTPUT pin or connect electrodes")
print("Press CTRL+C to stop\n")

try:
    while True:
        print(f"ECG Voltage: {ecg.voltage:.4f} V")
        time.sleep(0.05)   # ~20 samples/sec
except KeyboardInterrupt:
    print("\nTest stopped")

