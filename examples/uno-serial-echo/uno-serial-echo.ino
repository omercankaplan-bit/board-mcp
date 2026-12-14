// Echo incoming serial lines on an Arduino Uno at 9600 baud.
void setup() {
  Serial.begin(9600);
  Serial.setTimeout(100);
  Serial.println("uno-serial-echo: ready");
}

void loop() {
  if (Serial.available() > 0) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length() > 0) {
      Serial.print("echo: ");
      Serial.println(line);
    }
  }
}
