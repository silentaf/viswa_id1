// VisionAid hardware-in-the-loop TEST RIG on the Arduino UNO Q (STM32U585 side). Not part of the product.
//
// It pretends to be the LEFT HC-SR04: when the FPGA's trigger pulse ends, it waits 450 us (like a real
// HC-SR04) and returns an echo pulse of EXACTLY known width, so the distance the FPGA reports can be checked
// against a known value with no acoustic error (T1e). It also times, with its own clock, how long the FPGA
// takes from the end of the echo to the motor test point rising (T2, second independent instrument).
//
// Wiring (both boards are 3.3 V logic: no divider needed; disconnect the real LEFT sensor first):
//   UNO Q D2  <- PYNQ D2  (trig L)           UNO Q D3 -> PYNQ D3  (echo L)
//   UNO Q D4  <- PYNQ Pmod JA2 (motor L on)  UNO Q GND -- PYNQ GND
// The Pi stays connected as usual and logs the status frames:  python tools/hil_test.py
//
// Sequence: each distance in DIST_MM is held for HOLD_MS, starting with 'nothing in range' (40 ms echo)
// so every step from 'clear' into a closer zone makes the motor turn on at the echo's falling edge.
// The Monitor (Arduino App Lab serial monitor) prints one line per step with the measured latency.
#include <Arduino_RouterBridge.h>

static const uint8_t PIN_TRIG = 2, PIN_ECHO = 3, PIN_MOTOR = 4;
static const uint16_t DIST_MM[] = {0, 300, 0, 500, 0, 800, 0, 1000, 0, 1500, 0, 2000, 0, 2500, 0, 2900};  // 0 = no echo in range
static const uint8_t N = sizeof(DIST_MM) / sizeof(DIST_MM[0]);
static const uint32_t HOLD_MS = 3000;

volatile uint32_t t_motor = 0;
volatile bool motor_edge = false;
void motor_isr() { if (!motor_edge) { t_motor = micros(); motor_edge = true; } }

uint32_t echo_us_for(uint16_t mm) {            // inverse of the FPGA conversion: mm = us * 0.1715
    return mm == 0 ? 40000UL : (uint32_t)((mm / 0.1715f) + 0.5f);
}

void setup() {
    pinMode(PIN_TRIG, INPUT);
    pinMode(PIN_ECHO, OUTPUT);
    digitalWrite(PIN_ECHO, LOW);
    pinMode(PIN_MOTOR, INPUT);
    attachInterrupt(digitalPinToInterrupt(PIN_MOTOR), motor_isr, RISING);
    Monitor.begin();
    delay(2000);
    Monitor.println("VisionAid HIL rig: step,dist_mm,echo_us,latency_us(echo fall->motor on, only for clear->near steps)");
}

uint8_t step = 0;
uint32_t step_t0 = 0;
float lat_sum = 0, lat_max = 0;
uint16_t lat_n = 0;

void loop() {
    uint32_t now_ms = millis();
    if (now_ms - step_t0 >= HOLD_MS) {
        step = (step + 1) % N;
        step_t0 = now_ms;
        if (step == 0 && lat_n) {
            Monitor.print("SUMMARY latency_us mean="); Monitor.print(lat_sum / lat_n, 1);
            Monitor.print(" max="); Monitor.print(lat_max, 1); Monitor.print(" n="); Monitor.println(lat_n);
        }
    }
    // wait for the FPGA trigger pulse to end (falling edge)
    if (digitalRead(PIN_TRIG) == HIGH) {
        while (digitalRead(PIN_TRIG) == HIGH) {}
        uint16_t mm = DIST_MM[step];
        uint32_t w = echo_us_for(mm);
        delayMicroseconds(450);
        bool motor_was_on = digitalRead(PIN_MOTOR);
        noInterrupts(); motor_edge = false; interrupts();
        digitalWrite(PIN_ECHO, HIGH);
        uint32_t t0 = micros();
        while (micros() - t0 < w) {}
        digitalWrite(PIN_ECHO, LOW);
        uint32_t t_fall = micros();
        delay(2);                                        // the FPGA answers in well under a microsecond
        bool first_near = mm != 0 && step > 0 && DIST_MM[step - 1] == 0 && !motor_was_on;
        Monitor.print(step); Monitor.print(','); Monitor.print(mm); Monitor.print(','); Monitor.print(w); Monitor.print(',');
        if (motor_edge && first_near && mm < 3000) {
            float lat = (float)(t_motor - t_fall);
            lat_sum += lat; lat_n++; if (lat > lat_max) lat_max = lat;
            Monitor.println(lat, 1);
        } else {
            Monitor.println("-");
        }
    }
}
