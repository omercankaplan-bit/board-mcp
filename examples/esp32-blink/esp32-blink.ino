// Blink the onboard LED on an ESP32 board and log state over USB serial.
#ifndef LED_BUILTIN
#define LED_BUILTIN 2
#endif

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
}

void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  Serial.println("esp32-blink: ON");
  delay(500);

  digitalWrite(LED_BUILTIN, LOW);
  Serial.println("esp32-blink: OFF");
  delay(500);
}
