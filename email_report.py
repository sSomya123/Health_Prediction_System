import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime


SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

SENDER_EMAIL = "technologyindiatechnologyindia@gmail.com"
APP_PASSWORD = "evvf pxlx vgwp pqwx "
RECEIVER_EMAIL = "nobodysomya@gmail.com"


def send_health_report(data):
    try:
        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = RECEIVER_EMAIL
        msg["Subject"] = f"Health Report - {data.get('patient_id', 'Unknown')}"

        body = f"""
Patient ID : {data.get('patient_id', 'N/A')}
SpO2       : {data.get('spo2', 'N/A')}
Heart Rate : {data.get('heart_rate', 'N/A')}
Temperature: {data.get('temperature', 'N/A')}
AQI        : {data.get('aqi', 'N/A')}
Risk Level : {data.get('risk_level', 'N/A')}
"""
        msg.attach(MIMEText(body, "plain"))

        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=10)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        server.quit()

        print("📧 Health report email sent")

    except Exception as e:
        # CRITICAL: never crash the system
        print(f"⚠️ Email send failed: {e}")

