// VisionAid sensor diagnostic: D2 = TRIG (output), D3 = ECHO (input only, never driven).
// Once a second prints: pings sent, how many echoes D3 saw, last echo width and distance, D3 idle level.
#include <Arduino_RouterBridge.h>
const uint8_t TRIG = 2, ECHO = 3;
uint32_t a0_max = 0;
uint32_t pings = 0, seen = 0, last_w = 0, idle_high = 0, idle_n = 0, t_print = 0;
void setup() {
  Bridge.begin(); Monitor.begin();
  pinMode(TRIG, OUTPUT); digitalWrite(TRIG, LOW);
  pinMode(ECHO, INPUT);
}
void loop() {
  for (int i = 0; i < 50; i++) { idle_n++; if (digitalRead(ECHO)) idle_high++; delayMicroseconds(100); }
  digitalWrite(TRIG, HIGH); delayMicroseconds(12); digitalWrite(TRIG, LOW); pings++;
  uint32_t t0 = micros(), rise = 0, fall = 0;
  while (micros() - t0 < 40000) {
    uint32_t a = analogRead(A0); if (a > a0_max) a0_max = a;
    bool h = digitalRead(ECHO);
    if (h && !rise) rise = micros();
    if (!h && rise) { fall = micros(); break; }
  }
  if (rise) { seen++; last_w = (fall ? fall : micros()) - rise; }
  delay(60);
  if (millis() - t_print >= 1000) {
    t_print = millis();
    Monitor.print("DIAG pings="); Monitor.print(pings); Monitor.print(" echoes_seen="); Monitor.print(seen);
    Monitor.print(" last_width_us="); Monitor.print(last_w); Monitor.print(" approx_cm="); Monitor.print(last_w / 58);
    Monitor.print(" D3_idle_high%="); Monitor.print(idle_n ? (100 * idle_high / idle_n) : 0);
    Monitor.print(" A0_peak_mV="); Monitor.println(a0_max * 3300 / 1023);
    a0_max = 0;
    pings = seen = idle_high = idle_n = 0;
  }
}
