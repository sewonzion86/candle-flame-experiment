#include <Wire.h>

uint8_t addr = 0;
uint16_t dig_T1, dig_P1;
int16_t  dig_T2, dig_T3, dig_P2, dig_P3, dig_P4, dig_P5, dig_P6, dig_P7, dig_P8, dig_P9;
int32_t  t_fine;

void write8(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(addr); Wire.write(reg); Wire.write(val); Wire.endTransmission();
}

void readN(uint8_t reg, uint8_t *buf, uint8_t n) {
  Wire.beginTransmission(addr); Wire.write(reg); Wire.endTransmission(false);
  Wire.requestFrom(addr, n);
  for (uint8_t i = 0; i < n && Wire.available(); i++) buf[i] = Wire.read();
}

void i2cScan() {
  Serial.println(F("# I2C scan:"));
  uint8_t found = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.print(F("#   device at 0x")); Serial.println(a, HEX);
      if (a == 0x76 || a == 0x77) addr = a;
      found++;
    }
  }
  if (!found) Serial.println(F("#   nothing found -- check SDA=A4, SCL=A5, power, GND"));
}

int32_t compT(int32_t adc_T) {
  int32_t v1 = ((((adc_T >> 3) - ((int32_t)dig_T1 << 1))) * ((int32_t)dig_T2)) >> 11;
  int32_t v2 = (((((adc_T >> 4) - ((int32_t)dig_T1)) * ((adc_T >> 4) - ((int32_t)dig_T1))) >> 12) * ((int32_t)dig_T3)) >> 14;
  t_fine = v1 + v2;
  return (t_fine * 5 + 128) >> 8;
}

uint32_t compP(int32_t adc_P) {
  int64_t v1 = ((int64_t)t_fine) - 128000;
  int64_t v2 = v1 * v1 * (int64_t)dig_P6;
  v2 = v2 + ((v1 * (int64_t)dig_P5) << 17);
  v2 = v2 + (((int64_t)dig_P4) << 35);
  v1 = ((v1 * v1 * (int64_t)dig_P3) >> 8) + ((v1 * (int64_t)dig_P2) << 12);
  v1 = ((((int64_t)1) << 47) + v1) * ((int64_t)dig_P1) >> 33;
  if (v1 == 0) return 0;
  int64_t p = 1048576 - adc_P;
  p = (((p << 31) - v2) * 3125) / v1;
  v1 = (((int64_t)dig_P9) * (p >> 13) * (p >> 13)) >> 25;
  v2 = (((int64_t)dig_P8) * p) >> 19;
  p = ((p + v1 + v2) >> 8) + (((int64_t)dig_P7) << 4);
  return (uint32_t)p;
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  delay(100);
  Serial.println(F("# BMP280 test"));
  i2cScan();
  if (!addr) { Serial.println(F("# No BMP280 at 0x76/0x77. Halting.")); while (1); }

  uint8_t id; readN(0xD0, &id, 1);
  Serial.print(F("# using 0x")); Serial.print(addr, HEX);
  Serial.print(F(", chip ID 0x")); Serial.print(id, HEX);
  if (id == 0x58) Serial.println(F(" = BMP280"));
  else if (id == 0x60) Serial.println(F(" = BME280 (also has humidity)"));
  else if (id == 0x56 || id == 0x57) Serial.println(F(" = BMP280 sample"));
  else Serial.println(F(" = UNKNOWN (maybe not a BMP280)"));

  write8(0xE0, 0xB6); delay(10);
  uint8_t c[24]; readN(0x88, c, 24);
  dig_T1 = c[1] << 8 | c[0];  dig_T2 = c[3] << 8 | c[2];  dig_T3 = c[5] << 8 | c[4];
  dig_P1 = c[7] << 8 | c[6];  dig_P2 = c[9] << 8 | c[8];  dig_P3 = c[11] << 8 | c[10];
  dig_P4 = c[13] << 8 | c[12]; dig_P5 = c[15] << 8 | c[14]; dig_P6 = c[17] << 8 | c[16];
  dig_P7 = c[19] << 8 | c[18]; dig_P8 = c[21] << 8 | c[20]; dig_P9 = c[23] << 8 | c[22];

  write8(0xF5, 0x08);
  write8(0xF4, 0x57);
  delay(100);
  Serial.println(F("t_ms,T_C,P_Pa"));
}

void loop() {
  uint8_t d[6]; readN(0xF7, d, 6);
  int32_t adcP = ((uint32_t)d[0] << 12) | ((uint32_t)d[1] << 4) | (d[2] >> 4);
  int32_t adcT = ((uint32_t)d[3] << 12) | ((uint32_t)d[4] << 4) | (d[5] >> 4);
  float T = compT(adcT) / 100.0;
  float P = compP(adcP) / 256.0;
  Serial.print(millis()); Serial.print(',');
  Serial.print(T, 2);     Serial.print(',');
  Serial.println(P, 1);
  delay(200);
}
