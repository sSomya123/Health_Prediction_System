#!/usr/bin/env python3

# ===================== GPIO SAFE INIT =====================
import RPi.GPIO as GPIO
GPIO.setwarnings(False)
if GPIO.getmode() is None:
    GPIO.setmode(GPIO.BCM)

# ===================== STANDARD IMPORTS =====================
import csv
import os
import random
import time
import statistics
import sys
import atexit
import joblib
import numpy as np
import pandas as pd

# ===================== PROJECT IMPORTS =====================
from sensors.ds18b20 import DS18B20
from sensors.heartrate_monitor import HeartRateMonitor
from sensors.buzzer import Buzzer
from sensors.button import Button
from sensors.environment_display import EnvironmentDisplayThread
from sensors.lcd_display import LCDDisplay
from sensors.mq135 import MQ135
from sensors.bmp180 import BMP180
from alerts import trigger_alert
from email_report import send_health_report

# ===================== CONSTANTS =====================
DATASET_PATH = "data/Health_Risk_Dataset.csv"

# ===================== HARDWARE OBJECTS =====================
button = Button(pin=15)      # BCM
buzzer = Buzzer(pin=18)      # BCM

lcd = LCDDisplay(address=0x27)
mq135 = MQ135(channel=0)
bmp180 = BMP180()

env_display = EnvironmentDisplayThread(
    lcd=lcd,
    mq135=mq135,
    bmp180=bmp180,
    update_interval=3
)

# ===================== CLEANUP =====================
atexit.register(button.cleanup)
atexit.register(buzzer.cleanup)
atexit.register(env_display.stop)
atexit.register(lcd.close)

# ===================== HELPERS =====================
def generate_patient_id():
    return f"P{random.randint(100000, 999999)}"

def calculate_o2_scale(spo2):
    if spo2 >= 95: return 0
    if spo2 >= 90: return 1
    if spo2 >= 85: return 2
    return 3

def evaluate_alerts(spo2, heart_rate, aqi, risk_level):
    alerts = []
    if spo2 < 85:
        alerts.append(("CRITICAL", "Low SpO2"))
    elif spo2 < 90:
        alerts.append(("WARNING", "SpO2 dropping"))

    if heart_rate > 140 or heart_rate < 40:
        alerts.append(("CRITICAL", "Abnormal HR"))
    elif heart_rate > 120:
        alerts.append(("WARNING", "High HR"))

    if aqi > 300:
        alerts.append(("CRITICAL", "Severe Air"))
    elif aqi > 200:
        alerts.append(("WARNING", "Poor Air"))

    if risk_level == "Critical":
        alerts.append(("CRITICAL", "Health Risk"))

    return alerts

def wait_for_button(title, instructions):
    print("\n" + "=" * 50)
    print(title)
    print("=" * 50)
    for line in instructions:
        print("•", line)

    buzzer.double_beep()
    button.wait_for_press()
    buzzer.beep()

def countdown(seconds=3):
    for i in range(seconds, 0, -1):
        time.sleep(1)

# ===================== SENSOR COLLECTION =====================
def collect_hr_spo2(sensor, duration=15, warmup=4):
    hr_vals, spo2_vals = [], []
    sensor.start()
    time.sleep(warmup)

    start = time.time()
    while time.time() - start < duration:
        spo2, hr = sensor.read()
        if hr: hr_vals.append(int(hr))
        if spo2: spo2_vals.append(float(spo2))
        time.sleep(0.5)

    if not hr_vals or not spo2_vals:
        return None, None

    return (
        int(statistics.mean(hr_vals)),
        float(round(statistics.mean(spo2_vals), 1))
    )

def collect_temperature(sensor, duration=10):
    values = []
    start = time.time()
    while time.time() - start < duration:
        t = sensor.read()
        if t and 20 <= t <= 45:
            values.append(t)
        time.sleep(1)
    return round(statistics.mean(values), 2) if values else None

# ===================== ML =====================
def predict_risk_level(spo2, heart_rate, temperature):
    model = joblib.load("model/health_risk_model.pkl")
    scaler = joblib.load("model/scaler.pkl")
    encoder = joblib.load("model/label_encoder.pkl")

    df = pd.DataFrame(
        [[spo2, heart_rate, temperature]],
        columns=["Oxygen_Saturation", "Heart_Rate", "Temperature"]
    )
    pred = model.predict(scaler.transform(df))
    return encoder.inverse_transform(pred)[0]

# ===================== MAIN LOOP =====================
def main():
    print("Health Monitor Service Started")
    buzzer.double_beep()
    env_display.start()

    try:
        temp_sensor = DS18B20()
        hr_sensor = HeartRateMonitor()
    except Exception as e:
        print("Sensor init failed:", e)
        sys.exit(1)

    while True:
        wait_for_button(
            "START MEASUREMENT",
            ["Press button to begin health measurement"]
        )

        heart_rate, spo2 = collect_hr_spo2(hr_sensor)
        if heart_rate is None:
            buzzer.long_beep()
            continue

        temperature = collect_temperature(temp_sensor)
        if temperature is None:
            buzzer.long_beep()
            continue

        risk = predict_risk_level(spo2, heart_rate, temperature)

        aqi_data = mq135.read_aqi()
        aqi = aqi_data["aqi"] if aqi_data and aqi_data.get("ready") else 0

        alerts = evaluate_alerts(spo2, heart_rate, aqi, risk)
        for level, msg in alerts:
            trigger_alert(buzzer, lcd, level, msg)

        row = [
            generate_patient_id(),
            spo2,
            calculate_o2_scale(spo2),
            heart_rate,
            temperature,
            risk
        ]

        os.makedirs("data", exist_ok=True)
        new_file = not os.path.exists(DATASET_PATH)
        with open(DATASET_PATH, "a", newline="") as f:
            w = csv.writer(f)
            if new_file:
                w.writerow([
                    "Patient_ID", "Oxygen_Saturation", "O2_Scale",
                    "Heart_Rate", "Temperature", "Risk_Level"
                ])
            w.writerow(row)

        send_health_report({
            "patient_id": row[0],
            "spo2": spo2,
            "heart_rate": heart_rate,
            "temperature": temperature,
            "aqi": aqi,
            "risk_level": risk
        })

        buzzer.double_beep()

# ===================== ENTRY =====================
if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        with open("/tmp/health_monitor_crash.log", "a") as f:
            f.write(str(e) + "\n")
        raise


