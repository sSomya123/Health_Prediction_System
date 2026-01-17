from RPLCD.i2c import CharLCD
import time


class LCDDisplay:
    def __init__(self, address=0x27, cols=16, rows=2):
        self.lcd = CharLCD(
            i2c_expander='PCF8574',
            address=address,
            port=1,
            cols=cols,
            rows=rows,
            charmap='A00',
            auto_linebreaks=True
        )
        self.lcd.clear()

    def show(self, line1, line2=""):
        self.lcd.clear()
        self.lcd.write_string(line1[:16])
        if line2:
            self.lcd.cursor_pos = (1, 0)
            self.lcd.write_string(line2[:16])

    def close(self):
        self.lcd.clear()

