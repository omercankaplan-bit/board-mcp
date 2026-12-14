// Blink the onboard LED on an RP2040 board and log state over USB serial.
#ifndef LED_BUILTIN
#define LED_BUILTIN 25
#endif

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
}

void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  Serial.println("rp2040-blink: ON");
  delay(500);

  digitalWrite(LED_BUILTIN, LOW);
  Serial.println("rp2040-blink: OFF");
  delay(500);
}
