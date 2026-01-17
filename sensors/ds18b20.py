import time

class DS18B20:
    def __init__(self, device_id="28-00000037cc98"):
        self.device_file = f"/sys/bus/w1/devices/{device_id}/w1_slave"

    def _read_raw(self):
        try:
            with open(self.device_file, "r") as f:
                return f.readlines()
        except IOError:
            return []

    def read(self, retries=5, delay=0.3):
        for _ in range(retries):
            lines = self._read_raw()

            if len(lines) < 2:
                time.sleep(delay)
                continue

            if not lines[0].strip().endswith("YES"):
                time.sleep(delay)
                continue

            pos = lines[1].find("t=")
            if pos == -1:
                time.sleep(delay)
                continue

            try:
                temp = float(lines[1][pos + 2:]) / 1000.0
            except ValueError:
                time.sleep(delay)
                continue

            if not (0 < temp < 85):
                time.sleep(delay)
                continue

            return round(temp, 2)

        return None
