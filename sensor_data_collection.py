import RPi.GPIO as GPIO
GPIO.setwarnings(False)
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
import pandas as pd

# ===================== PROJECT IMPORTS =====================
from sensors.ds18b20 import DS18B20
from sensors.heartrate_monitor import HeartRateMonitor
from sensors.buzzer import Buzzer
from sensors.button import Button
from alerts import trigger_alert
from email_report import send_health_report

# ===================== CONSTANTS =====================
DATASET_PATH = "data/Health_Risk_Dataset.csv"

# ===================== HARDWARE =====================
button = Button(pin=15)
buzzer = Buzzer(pin=18)

atexit.register(button.cleanup)
atexit.register(buzzer.cleanup)

# ===================== HELPERS =====================
def generate_patient_id():
    return f"P{random.randint(100000, 999999)}"

def calculate_o2_scale(spo2):
    if spo2 >= 95: return 0
    if spo2 >= 90: return 1
    if spo2 >= 85: return 2
    return 3

def wait_for_button(title, instructions):
    print("\n" + "=" * 50)
    print(title)
    print("=" * 50)
    for line in instructions:
        print("•", line)

    buzzer.double_beep()
    button.wait_for_press()
    buzzer.beep()

def countdown(n=3):
    for i in range(n, 0, -1):
        print(f"Starting in {i}...")
        time.sleep(1)

# ===================== COLLECTION =====================
def collect_hr_spo2(sensor, duration=15, warmup=4):
    print("\n[MAX30102] Measuring heart rate & SpO₂")
    hr_vals, spo2_vals = [], []

    sensor.start()
    time.sleep(warmup)

    start = time.time()
    while time.time() - start < duration:
        spo2, hr = sensor.read()
        if hr: hr_vals.append(hr)
        if spo2: spo2_vals.append(spo2)
        time.sleep(0.5)

    if not hr_vals or not spo2_vals:
        return None, None

    return (
        int(statistics.mean(hr_vals)),
        round(statistics.mean(spo2_vals), 1)
    )

def collect_temperature(sensor, duration=10):
    print("\n[DS18B20] Measuring temperature")
    values = []
    start = time.time()

    while time.time() - start < duration:
        temp = sensor.read()
        if temp and 20 <= temp <= 45:
            values.append(temp)
        time.sleep(1)

    return round(statistics.mean(values), 2) if values else None

# ===================== ML =====================
def predict_risk_level(spo2, hr, temp):
    try:
        model = joblib.load("model/health_risk_model.pkl")
        scaler = joblib.load("model/scaler.pkl")
        le = joblib.load("model/label_encoder.pkl")
    except Exception:
        return "Unknown"

    df = pd.DataFrame(
        [[spo2, hr, temp]],
        columns=["Oxygen_Saturation", "Heart_Rate", "Temperature"]
    )
    X = scaler.transform(df)
    return le.inverse_transform(model.predict(X))[0]

# ===================== MAIN =====================
def main():
    print("\nHEALTH MONITOR SERVICE STARTED")
    print("=" * 50)
    print("• Press button to begin health measurement")

    button.wait_for_press()

    temp_sensor = DS18B20()
    hr_sensor = HeartRateMonitor()

    wait_for_button(
        "MAX30102 MEASUREMENT",
        ["Place finger properly", "Do not move"]
    )
    countdown()
    hr, spo2 = collect_hr_spo2(hr_sensor)
    buzzer.beep()

    if hr is None:
        sys.exit(1)

    wait_for_button(
        "DS18B20 MEASUREMENT",
        ["Place sensor properly"]
    )
    countdown()
    temp = collect_temperature(temp_sensor)
    buzzer.beep()

    if temp is None:
        sys.exit(1)

    risk = predict_risk_level(spo2, hr, temp)

    row = [
        generate_patient_id(),
        spo2,
        calculate_o2_scale(spo2),
        hr,
        temp,
        risk
    ]

    os.makedirs("data", exist_ok=True)
    with open(DATASET_PATH, "a", newline="") as f:
        writer = csv.writer(f)
        if f.tell() == 0:
            writer.writerow([
                "Patient_ID",
                "Oxygen_Saturation",
                "O2_Scale",
                "Heart_Rate",
                "Temperature",
                "Risk_Level"
            ])
        writer.writerow(row)

    trigger_alert(buzzer, None, risk, "Health Risk")
    send_health_report({
        "patient_id": row[0],
        "spo2": spo2,
        "heart_rate": hr,
        "temperature": temp,
        "risk_level": risk
    })

    print("✅ Measurement complete")

if __name__ == "__main__":
    main()
