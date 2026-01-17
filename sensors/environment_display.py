import threading
import time


class EnvironmentDisplayThread(threading.Thread):
    def __init__(self, lcd, mq135, bmp180, update_interval=3):
        super().__init__(daemon=True)
        self.lcd = lcd
        self.mq135 = mq135
        self.bmp180 = bmp180
        self.update_interval = update_interval
        self._running = True

    def run(self):
        while self._running:
            try:
                # ---------- MQ135 ----------
                try:
                    aqi_data = self.mq135.read_aqi()
                    if aqi_data and aqi_data.get("ready"):
                        aqi_text = f"AQI:{aqi_data['aqi']:>3}"
                    else:
                        aqi_text = "AQI:Warm"
                except Exception:
                    aqi_text = "AQI:Err"

                # ---------- BMP180 ----------
                try:
                    temp = self.bmp180.read_temperature()
                    pres = self.bmp180.read_pressure()

                    temp_text = f"T:{temp:>4.1f}C" if temp is not None else "T:Err"
                    pres_text = f"P:{int(pres/100):>4}hPa" if pres is not None else "P:Err"
                except Exception:
                    temp_text = "T:Err"
                    pres_text = "P:Err"

                # ---------- LCD OUTPUT ----------
                self.lcd.write_line(0, f"{aqi_text} {temp_text}")
                self.lcd.write_line(1, pres_text)

            except Exception:
                # Absolute fallback
                try:
                    self.lcd.write_line(0, "ENV SENSOR ERR")
                    self.lcd.write_line(1, "Check wiring")
                except Exception:
                    pass

            time.sleep(self.update_interval)

    def stop(self):
        self._running = False

