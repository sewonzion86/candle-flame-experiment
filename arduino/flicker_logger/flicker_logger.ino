const uint8_t PIN = A0;
const uint32_t PERIOD_US = 1000;
void setup() {
  Serial.begin(115200);
  delay(50);
  Serial.println(F("# flicker_logger A0 1000Hz"));
}
void loop() {
  static uint32_t next = micros();
  static uint16_t n = 0;
  if ((int32_t)(micros() - next) < 0) return;
  next += PERIOD_US;
  Serial.println(analogRead(PIN));
  if (++n >= 1000) { n = 0; Serial.print('T'); Serial.println(millis()); }
}
