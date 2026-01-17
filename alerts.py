import time


def trigger_alert(
    buzzer,
    lcd,
    level,
    message
):
    """
    level: 'WARNING' | 'CRITICAL'
    """

    print(f"\n🚨 {level} ALERT: {message}")

    # LCD
    try:
        lcd.write_line(0, f"{level} ALERT")
        lcd.write_line(1, message[:16])
    except Exception:
        pass

    # Buzzer patterns
    if level == "CRITICAL":
        for _ in range(5):
            buzzer.beep(0.2)
            time.sleep(0.1)
    else:
        for _ in range(2):
            buzzer.beep(0.1)
            time.sleep(0.2)

