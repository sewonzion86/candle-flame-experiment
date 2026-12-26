const uint8_t pins[] = {A0, A1, A2, A4, A5, A6, A7};
const char *names[] = {"A0", "A1", "A2", "A4", "A5", "A6", "A7"};
int afterRef(uint8_t pin, bool high) {
  pinMode(A3, OUTPUT); digitalWrite(A3, high);
  analogRead(A3); analogRead(A3);
  return analogRead(pin);
}
void setup() { Serial.begin(115200); delay(50); Serial.println(F("# analog_pin_probe v2")); }
void loop() {
  for (uint8_t i = 0; i < 7; i++) {
    int h = afterRef(pins[i], true), l = afterRef(pins[i], false);
    Serial.print(names[i]); Serial.print(F(": afterHIGH=")); Serial.print(h);
    Serial.print(F(" afterLOW=")); Serial.print(l);
    Serial.print(abs(h - l) > 100 ? F(" FLOATING   ") : F(" connected  "));
  }
  Serial.println();
  pinMode(A3, INPUT);
  delay(400);
}
