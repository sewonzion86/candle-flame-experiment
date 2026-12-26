#include <Wire.h>
const uint8_t ADDR = 0x76;
const uint16_t PERIOD_MS = 20;
uint16_t dig_T1, dig_P1;
int16_t dig_T2, dig_T3, dig_P2, dig_P3, dig_P4, dig_P5, dig_P6, dig_P7, dig_P8, dig_P9;
int32_t t_fine;
void write8(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(ADDR); Wire.write(reg); Wire.write(val); Wire.endTransmission();
}
void readN(uint8_t reg, uint8_t *buf, uint8_t n) {
  Wire.beginTransmission(ADDR); Wire.write(reg); Wire.endTransmission(false);
  Wire.requestFrom(ADDR, n);
  for (uint8_t i = 0; i < n && Wire.available(); i++) buf[i] = Wire.read();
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
  Wire.setClock(400000);
  delay(50);
  uint8_t id = 0; readN(0xD0, &id, 1);
  if (id != 0x58) {
    Serial.print(F("# ERROR: BMP280 not found at 0x76 (chip id 0x")); Serial.print(id, HEX);
    Serial.println(F("). Check wiring incl. CSB->3V3."));
    while (1);
  }
  write8(0xE0, 0xB6); delay(10);
  uint8_t c[24]; readN(0x88, c, 24);
  dig_T1 = c[1] << 8 | c[0]; dig_T2 = c[3] << 8 | c[2]; dig_T3 = c[5] << 8 | c[4];
  dig_P1 = c[7] << 8 | c[6]; dig_P2 = c[9] << 8 | c[8]; dig_P3 = c[11] << 8 | c[10];
  dig_P4 = c[13] << 8 | c[12]; dig_P5 = c[15] << 8 | c[14]; dig_P6 = c[17] << 8 | c[16];
  dig_P7 = c[19] << 8 | c[18]; dig_P8 = c[21] << 8 | c[20]; dig_P9 = c[23] << 8 | c[22];
  write8(0xF5, 0x00);
  write8(0xF4, 0x2F);
  delay(50);
  Serial.println(F("# plume_logger ready, 50 Hz"));
  Serial.println(F("t_ms,P_Pa,T_C"));
}
void loop() {
  static uint32_t next = millis();
  if ((int32_t)(millis() - next) < 0) return;
  next += PERIOD_MS;
  uint8_t d[6]; readN(0xF7, d, 6);
  int32_t adcP = ((uint32_t)d[0] << 12) | ((uint32_t)d[1] << 4) | (d[2] >> 4);
  int32_t adcT = ((uint32_t)d[3] << 12) | ((uint32_t)d[4] << 4) | (d[5] >> 4);
  float T = compT(adcT) / 100.0;
  float P = compP(adcP) / 256.0;
  Serial.print(millis());
  Serial.print(',');
  Serial.print(P, 1);
  Serial.print(',');
  Serial.println(T, 2);
}
