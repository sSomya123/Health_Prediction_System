import threading
import time
import numpy as np

from .max30102 import MAX30102
from .hrcalc import calc_hr_and_spo2


class HeartRateMonitor:
    SAMPLE_SIZE = 100
    LOOP_TIME = 0.01

    def __init__(self):
        self.bpm = None
        self.spo2 = None
        self._running = False
        self._lock = threading.Lock()

    def _run(self):
        sensor = MAX30102()
        ir_data, red_data = [], []
        bpm_buf, spo2_buf = [], []

        while self._running:
            while sensor.get_data_present():
                red, ir = sensor.read_fifo()
                ir_data.append(ir)
                red_data.append(red)

            ir_data = ir_data[-self.SAMPLE_SIZE:]
            red_data = red_data[-self.SAMPLE_SIZE:]

            if len(ir_data) == self.SAMPLE_SIZE:
                bpm, vb, spo2, vs = calc_hr_and_spo2(ir_data, red_data)

                # ---- IGNORE validity flags ----
                if bpm is not None and 30 <= bpm <= 220:
                    bpm_buf.append(bpm)
                    bpm_buf = bpm_buf[-6:]

                if spo2 is not None and 70 <= spo2 <= 100:
                    spo2_buf.append(spo2)
                    spo2_buf = spo2_buf[-6:]

                with self._lock:
                    if bpm_buf:
                        self.bpm = int(np.mean(bpm_buf))
                    if spo2_buf:
                        self.spo2 = round(np.mean(spo2_buf), 1)

            time.sleep(self.LOOP_TIME)

        sensor.shutdown()

    def start(self):
        if not self._running:
            self._running = True
            threading.Thread(target=self._run, daemon=True).start()

    def read(self):
        with self._lock:
            return self.spo2, self.bpm
