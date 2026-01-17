import time
from collections import deque
import board
import busio

import adafruit_ads1x15.ads1115 as ADS
from adafruit_ads1x15.analog_in import AnalogIn


class MQ135:
    def __init__(self, channel=0, gain=1, window_size=10, warmup_time=30):
        self.i2c = busio.I2C(board.SCL, board.SDA)
        self.ads = ADS.ADS1115(self.i2c)
        self.ads.gain = gain

        self.chan = AnalogIn(self.ads, channel)
        self.window = deque(maxlen=window_size)

        self.start_time = time.time()
        self.warmup_time = warmup_time
        self.baseline = None

    # ---------- INTERNAL HELPERS ----------

    def _voltage_to_iaqi(self, v):
        if v <= 1.1:
            return int((v / 1.1) * 50)
        elif v <= 1.4:
            return int(50 + (v - 1.1) / 0.3 * 50)
        elif v <= 1.8:
            return int(100 + (v - 1.4) / 0.4 * 100)
        elif v <= 2.2:
            return int(200 + (v - 1.8) / 0.4 * 100)
        elif v <= 2.7:
            return int(300 + (v - 2.2) / 0.5 * 100)
        else:
            return 500

    def _aqi_label(self, aqi):
        if aqi <= 50:
            return "Good"
        elif aqi <= 100:
            return "Satisfactory"
        elif aqi <= 200:
            return "Moderate"
        elif aqi <= 300:
            return "Poor"
        elif aqi <= 400:
            return "Very Poor"
        else:
            return "Severe"

    # ---------- PUBLIC API ----------

    def calibrate_baseline(self, samples=50, delay=0.2):
        readings = []
        for _ in range(samples):
            readings.append(self.chan.voltage)
            time.sleep(delay)
        self.baseline = sum(readings) / len(readings)
        return round(self.baseline, 3)

    def read_aqi(self):
        if time.time() - self.start_time < self.warmup_time:
            return {
                "voltage": None,
                "aqi": None,
                "label": "Warming Up",
                "ready": False
            }

        voltage = self.chan.voltage
        if self.baseline:
            voltage = max(voltage - self.baseline, 0.01)

        self.window.append(voltage)
        avg_v = sum(self.window) / len(self.window)

        aqi = self._voltage_to_iaqi(avg_v)

        return {
            "voltage": round(avg_v, 3),
            "aqi": aqi,
            "label": self._aqi_label(aqi),
            "ready": True
        }

    # ---------- STANDARDIZED API ----------
    def read(self):
        """
        Standard numeric read for aggregation / ML
        Returns AQI or None
        """
        data = self.read_aqi()
        return data["aqi"] if data["ready"] else None

