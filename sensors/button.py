import RPi.GPIO as GPIO
import time

class Button:
    def __init__(self, pin=15):  # BCM 15 == BOARD 10
        self.pin = pin
        GPIO.setup(self.pin, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

    def wait_for_press(self):
        print("🔘 Waiting for button press...")
        while GPIO.input(self.pin) == GPIO.LOW:
            time.sleep(0.05)
        time.sleep(0.2)  # debounce
        print("✅ Button pressed")

    def cleanup(self):
        GPIO.cleanup(self.pin)

