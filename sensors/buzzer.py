import RPi.GPIO as GPIO
import time


class Buzzer:
    def __init__(self, pin=18):  # BCM 18
        self.pin = pin
        GPIO.setup(self.pin, GPIO.OUT)
        GPIO.output(self.pin, GPIO.LOW)

    def beep(self, duration=0.2):
        GPIO.output(self.pin, GPIO.HIGH)
        time.sleep(duration)
        GPIO.output(self.pin, GPIO.LOW)

    def double_beep(self):
        self.beep(0.15)
        time.sleep(0.1)
        self.beep(0.15)

    def cleanup(self):
        GPIO.cleanup(self.pin)

