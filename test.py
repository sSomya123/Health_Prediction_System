from sensors.heartrate_monitor import HeartRateMonitor
import time

hr = HeartRateMonitor()

while True:
    spo2, bpm = hr.read()
    if spo2 is None:
        print("❌ Finger not detected / bad signal")
    else:
        print(f"✅ SpO2: {spo2}% | HR: {bpm} bpm")
    time.sleep(1)

