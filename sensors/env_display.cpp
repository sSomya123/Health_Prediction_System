#include <pigpiod_if2.h>
#include <iostream>
#include <unistd.h>
#include <cmath>
#include <signal.h>
#include <string>

// ================= I2C ADDRESSES =================
#define BMP180_ADDR  0x77
#define ADS1115_ADDR 0x48
#define LCD_ADDR     0x27

// ================= LCD DEFINITIONS =================
#define LCD_BACKLIGHT 0x08
#define LCD_ENABLE    0x04
#define LCD_RS        0x01

static volatile bool running = true;
static uint8_t lcd_state = LCD_BACKLIGHT;
static int pi = -1;

// ================= SIGNAL HANDLER =================
void handleSignal(int sig) {
    running = false;
}

// ================= LCD LOW LEVEL =================
void lcdPulse(int h, uint8_t data) {
    i2c_write_byte(pi, h, data | LCD_ENABLE);
    time_sleep(0.000001);
    i2c_write_byte(pi, h, data & ~LCD_ENABLE);
    time_sleep(0.00005);
}

void lcdWrite4Bits(int h, uint8_t data) {
    i2c_write_byte(pi, h, data | lcd_state);
    lcdPulse(h, data | lcd_state);
}

void lcdSend(int h, uint8_t value, bool rs) {
    uint8_t high = (value & 0xF0) | (rs ? LCD_RS : 0);
    uint8_t low  = ((value << 4) & 0xF0) | (rs ? LCD_RS : 0);
    lcdWrite4Bits(h, high);
    lcdWrite4Bits(h, low);
}

void lcdCmd(int h, uint8_t cmd) {
    lcdSend(h, cmd, false);
}

void lcdChar(int h, char c) {
    lcdSend(h, c, true);
}

void lcdInit(int h) {
    time_sleep(0.05);
    lcdCmd(h, 0x33);
    lcdCmd(h, 0x32);
    lcdCmd(h, 0x28);
    lcdCmd(h, 0x0C);
    lcdCmd(h, 0x06);
    lcdCmd(h, 0x01);
    time_sleep(0.002);
}

void lcdPrint(int h, int line, const std::string &text) {
    lcdCmd(h, line == 0 ? 0x80 : 0xC0);
    for (char c : text) lcdChar(h, c);
}

// ================= BMP180 (DISPLAY ONLY) =================
double readBMP180Temp(int h) {
    i2c_write_byte_data(pi, h, 0xF4, 0x2E);
    time_sleep(0.005);
    int msb = i2c_read_byte_data(pi, h, 0xF6);
    int lsb = i2c_read_byte_data(pi, h, 0xF7);
    int ut = (msb << 8) | lsb;
    return ut / 340.0 + 35.0;
}

double readBMP180Pressure(int h) {
    i2c_write_byte_data(pi, h, 0xF4, 0x34);
    time_sleep(0.005);
    int msb = i2c_read_byte_data(pi, h, 0xF6);
    int lsb = i2c_read_byte_data(pi, h, 0xF7);
    return ((msb << 8) | lsb);
}

// ================= ADS1115 + MQ135 =================
double readADSVoltage(int h) {
    i2c_write_word_data(pi, h, 0x01, 0x8583);
    time_sleep(0.008);
    int raw = i2c_read_word_data(pi, h, 0x00);
    raw = (raw >> 8) | ((raw & 0xFF) << 8);
    return raw * 4.096 / 32768.0;
}

int voltageToAQI(double v) {
    if (v <= 1.1) return (v / 1.1) * 50;
    if (v <= 1.4) return 50 + (v - 1.1) / 0.3 * 50;
    if (v <= 1.8) return 100 + (v - 1.4) / 0.4 * 100;
    if (v <= 2.2) return 200 + (v - 1.8) / 0.4 * 100;
    if (v <= 2.7) return 300 + (v - 2.2) / 0.5 * 100;
    return 500;
}

// ================= MAIN =================
int main() {
    signal(SIGINT, handleSignal);

    pi = pigpio_start(NULL, NULL);
    if (pi < 0) {
        std::cerr << "❌ pigpio daemon not running\n";
        return 1;
    }

    int bmp = i2c_open(pi, 1, BMP180_ADDR, 0);
    int ads = i2c_open(pi, 1, ADS1115_ADDR, 0);
    int lcd = i2c_open(pi, 1, LCD_ADDR, 0);

    if (bmp < 0 || ads < 0 || lcd < 0) {
        std::cerr << "❌ I2C open failed\n";
        pigpio_stop(pi);
        return 1;
    }

    lcdInit(lcd);

    while (running) {
        double temp = readBMP180Temp(bmp);
        double pres = readBMP180Pressure(bmp);
        double volt = readADSVoltage(ads);
        int aqi = voltageToAQI(volt);

        char line1[17], line2[17];
        snprintf(line1, 16, "AQI:%3d T:%2.1f", aqi, temp);
        snprintf(line2, 16, "P:%4.0fhPa", pres / 100.0);

        lcdPrint(lcd, 0, line1);
        lcdPrint(lcd, 1, line2);

        sleep(1);
    }

    lcdCmd(lcd, 0x01);
    i2c_close(pi, bmp);
    i2c_close(pi, ads);
    i2c_close(pi, lcd);
    pigpio_stop(pi);

    return 0;
}

