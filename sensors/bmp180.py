from smbus2 import SMBus
from RPLCD.i2c import CharLCD
import time
import math

# BMP180 I2C address
BMP180_ADDR = 0x77

# Registers
REG_CONTROL = 0xF4
REG_RESULT = 0xF6
CMD_TEMP = 0x2E
CMD_PRESSURE = 0x34
OSS = 3  # Oversampling setting (0–3)

class BMP180:
    def __init__(self, bus=1):
        self.bus = SMBus(bus)
        self.oss = OSS
        self._read_calibration()

    def _read_s16(self, reg):
        data = self.bus.read_i2c_block_data(BMP180_ADDR, reg, 2)
        result = (data[0] << 8) + data[1]
        if result > 32767:
            result -= 65536
        return result

    def _read_u16(self, reg):
        data = self.bus.read_i2c_block_data(BMP180_ADDR, reg, 2)
        return (data[0] << 8) + data[1]

    def _read_calibration(self):
        self.AC1 = self._read_s16(0xAA)
        self.AC2 = self._read_s16(0xAC)
        self.AC3 = self._read_s16(0xAE)
        self.AC4 = self._read_u16(0xB0)
        self.AC5 = self._read_u16(0xB2)
        self.AC6 = self._read_u16(0xB4)
        self.B1  = self._read_s16(0xB6)
        self.B2  = self._read_s16(0xB8)
        self.MB  = self._read_s16(0xBA)
        self.MC  = self._read_s16(0xBC)
        self.MD  = self._read_s16(0xBE)

    def _read_raw_temperature(self):
        self.bus.write_byte_data(BMP180_ADDR, REG_CONTROL, CMD_TEMP)
        time.sleep(0.005)
        data = self.bus.read_i2c_block_data(BMP180_ADDR, REG_RESULT, 2)
        return (data[0] << 8) + data[1]

    def _read_raw_pressure(self):
        self.bus.write_byte_data(BMP180_ADDR, REG_CONTROL, CMD_PRESSURE + (self.oss << 6))
        time.sleep(0.026)
        msb, lsb, xlsb = self.bus.read_i2c_block_data(BMP180_ADDR, REG_RESULT, 3)
        return ((msb << 16) + (lsb << 8) + xlsb) >> (8 - self.oss)

    def read(self):
        UT = self._read_raw_temperature()
        UP = self._read_raw_pressure()

        # Temperature
        X1 = ((UT - self.AC6) * self.AC5) >> 15
        X2 = (self.MC << 11) // (X1 + self.MD)
        B5 = X1 + X2
        temperature = ((B5 + 8) >> 4) / 10.0

        # Pressure
        B6 = B5 - 4000
        X1 = (self.B2 * ((B6 * B6) >> 12)) >> 11
        X2 = (self.AC2 * B6) >> 11
        X3 = X1 + X2
        B3 = (((self.AC1 * 4 + X3) << self.oss) + 2) >> 2

        X1 = (self.AC3 * B6) >> 13
        X2 = (self.B1 * ((B6 * B6) >> 12)) >> 16
        X3 = ((X1 + X2) + 2) >> 2
        B4 = (self.AC4 * (X3 + 32768)) >> 15

        B7 = (UP - B3) * (50000 >> self.oss)
        if B7 < 0x80000000:
            pressure = (B7 << 1) // B4
        else:
            pressure = (B7 // B4) << 1

        X1 = (pressure >> 8) * (pressure >> 8)
        X1 = (X1 * 3038) >> 16
        X2 = (-7357 * pressure) >> 16
        pressure = pressure + ((X1 + X2 + 3791) >> 4)

        pressure_hpa = pressure / 100.0
        altitude = 44330 * (1 - (pressure / 101325.0) ** (1 / 5.255))

        return temperature, pressure_hpa, altitude


# ---------------- LCD CONFIG ----------------
# Most I2C LCDs use address 0x27 or 0x3F.
# LCD_ADDRESS = 0x27
#
# lcd = CharLCD('PCF8574', LCD_ADDRESS, cols=16, rows=2)
#
# # ---------------- MAIN LOOP ----------------
# if __name__ == "__main__":
#     sensor = BMP180()
#
#     while True:
#         temp, pres, alt = sensor.read()
#
#         lcd.clear()
#         lcd.write_string(f"T:{temp:.1f}C P:{pres:.1f}")
#         lcd.cursor_pos = (1, 0)
#         lcd.write_string(f"Alt:{alt:.1f}m")
#
#         time.sleep(1)

