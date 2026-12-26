void test(const __FlashStringHelper *name, uint8_t pin) {
  analogRead(A2); analogRead(A2);
  pinMode(pin, OUTPUT); digitalWrite(pin, LOW); delay(5);
  pinMode(pin, INPUT);
  delayMicroseconds(50);
  int dig = digitalRead(pin);
  analogRead(pin);
  float v = analogRead(pin) * 5.0 / 1023;
  Serial.print(name); Serial.print(F(": dig=")); Serial.print(dig);
  Serial.print(F(" ")); Serial.print(v, 2); Serial.print(F("V   "));
}
void setup() { Serial.begin(115200); }
void loop() {
  test(F("SDA(A4)"), A4);
  test(F("SCL(A5)"), A5);
  test(F("control A3"), A3);
  Serial.println();
  delay(500);
}
