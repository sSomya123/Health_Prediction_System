import time
import numpy as np
import board
import busio

import adafruit_ads1x15.ads1115 as ADS
from adafruit_ads1x15.analog_in import AnalogIn


class ECGADS1115:
    """
    ECG acquisition using AD8232 + ADS1115
    Designed for ML feature extraction
    """

    def __init__(
        self,
        channel=0,
        gain=1,
        sample_rate=250,      # Hz (ECG standard)
        window_seconds=5      # ML window size
    ):
        self.sample_rate = sample_rate
        self.window_seconds = window_seconds
        self.samples_per_window = sample_rate * window_seconds

        self.i2c = busio.I2C(board.SCL, board.SDA)
        self.ads = ADS.ADS1115(self.i2c)
        self.ads.gain = gain

        self.chan = AnalogIn(self.ads, channel)

    # ---------------- RAW ECG COLLECTION ----------------

    def collect_window(self):
        """
        Collects one ECG window (raw waveform)

        Returns:
            np.array of shape (N,)
        """
        ecg = np.zeros(self.samples_per_window, dtype=np.float32)
        interval = 1.0 / self.sample_rate

        for i in range(self.samples_per_window):
            ecg[i] = self.chan.voltage
            time.sleep(interval)

        return ecg

    # ---------------- FEATURE EXTRACTION ----------------

    def extract_features(self, ecg_signal):
        """
        Extract ECG features for ML
        (No peak detection yet – stable + simple)
        """

        features = {}

        # Basic stats
        features["ecg_mean"] = float(np.mean(ecg_signal))
        features["ecg_std"] = float(np.std(ecg_signal))
        features["ecg_min"] = float(np.min(ecg_signal))
        features["ecg_max"] = float(np.max(ecg_signal))
        features["ecg_range"] = features["ecg_max"] - features["ecg_min"]

        # Signal energy
        features["ecg_energy"] = float(np.sum(ecg_signal ** 2))

        # Signal entropy (simple)
        hist, _ = np.histogram(ecg_signal, bins=50, density=True)
        hist = hist[hist > 0]
        features["ecg_entropy"] = float(-np.sum(hist * np.log(hist)))

        return features

    # ---------------- ONE-SHOT ML READY ----------------

    def read_features(self):
        """
        Collects ECG window + returns ML features
        """
        raw = self.collect_window()
        return self.extract_features(raw)

