#define LINK_BRIDGE 1   // set by make_app.sh
#define SENSOR_MASK 3
#define BENCH 1
#define IR_MASK 3   // IR obstacle modules (on/off): 1 = LEFT, 3 = LEFT + RIGHT
#define EXTRAS 1    // I2C add-ons: fall detection, pulse oximeter, OLED
// VisionAid safety island - BACKUP firmware for the Arduino UNO Q (STM32U585 microcontroller side).
// Use only if the PYNQ-Z2 FPGA bring-up fails. Same pins roles, same Pi protocol, same decisions
// (island_logic.h is a port of the verified RTL). Differences vs the FPGA, stated honestly:
//   * decisions are made in a software loop (microsecond-level, measured with tools/latency_probe.py),
//     not in dedicated logic with a fixed ~200 ns bound;
//   * no floor LiDAR (the UNO Q's only free header UART, Serial1 on D0/D1, is used for the Pi link),
//     so no drop-off alert on the backup.
// Serial1 also prints a Zephyr boot banner after reset; the Pi's parser skips it (sync byte + checksum).
//
// Wiring (UNO Q header, 3.3 V logic: put a 1k/2k divider on every HC-SR04 ECHO):
//   D2/D3 trig/echo LEFT   D4/D5 trig/echo RIGHT   D6/D7 trig/echo HEAD
//   D9 motor L (PWM, via transistor)   D10 motor R (PWM, via transistor)   D8 buzzer (via transistor)
//   D11 READ btn, D12 MODE btn, D13 QUIET btn (to GND)   A0 <- Pi GPIO17 heartbeat
//   D0 (RX) <- Pi GPIO14 TX    D1 (TX) -> Pi GPIO15 RX    A1 -> Pi GPIO27 (FAULT_N)    GND <-> Pi GND
#include "island_logic.h"
// ---- EXTRAS 1: Stage 3 add-ons on I2C (extras.h): MPU6050 fall detection (decided here, on the MCU), MAX30102
//   heart rate / SpO2 (wellbeing add-on, uncalibrated, not medical), SSD1306 OLED status screen. Each part is optional.
#ifndef EXTRAS
#define EXTRAS 0
#endif
#if EXTRAS
#include "extras.h"
vx::Extras xtra;
uint32_t t_extra_tx = 0;
#endif

// ---- BENCH options, for testing the board on its own (leave 0 in the product build)
//   1: once a second, print a status line to the App Lab serial monitor; onboard LED = buzzer OR motor L
//   2: as 1, and the board also makes its own LEFT echo on A2 with an exactly known width.
//      Put ONE jumper wire from A2 to D3 (nothing else connected). Distances step through
//      300 ... 2900 mm and 'nothing in range', 3 s each; every reading is checked against what was sent.
#ifndef BENCH
#define BENCH 0
#endif
// ---- LINK_BRIDGE 1: single-board build. The AI side talks to this MCU through the UNO Q's own Linux processor
//   (Arduino RouterBridge) instead of Serial1 + GPIO wires to a Pi: status frames go out as "va_status" notifications
//   (hex, every 50 ms), the heartbeat comes in as "va_hb", Pi commands as "va_cmd". Safety logic is unchanged and
//   never waits for the Linux side; if the heartbeat stops, the watchdog declares 'AI offline' exactly as before.
// ---- SENSOR_MASK: which ultrasonic channels are fitted (bit0 LEFT D2/D3, bit1 RIGHT D4/D5, bit2 HEAD D6/D7).
//   An unfitted channel is never triggered and never raises a fault (it reads 'nothing in range').
#ifndef SENSOR_MASK
#define SENSOR_MASK 7
#endif
#ifndef LINK_BRIDGE
#define LINK_BRIDGE 0
#endif
#if BENCH || LINK_BRIDGE
#include <Arduino_RouterBridge.h>
#define STR2(x) #x
#define STR1(x) STR2(x)
#define BENCH_STR STR1(BENCH)
#endif

static const uint8_t TRIG[3] = {2, 4, 6}, ECHO[3] = {3, 5, 7};
static const uint8_t MOT_L = 9, MOT_R = 10, BUZZ = 8;
#ifndef IR_LEFT
#define IR_LEFT 0                                    // 1 = LEFT channel is an IR obstacle module (OUT -> D3, active LOW)
#endif
#ifndef IR_MASK                                      // IR obstacle modules in place of ultrasonics: on/off only, NO distance
#define IR_MASK (IR_LEFT ? 1 : 0)                    // bit0 LEFT (OUT -> D3), bit1 RIGHT (OUT -> D5)
#endif
#if IR_MASK
volatile uint32_t ir_edge_us[2] = {0, 0}; volatile bool ir_edge[2] = {false, false};   // OUT edge time, for edge -> motor
volatile uint32_t isr_out_us_max = 0, isr_out_n = 0;     // IR edge -> alert output, set inside the interrupt (fast path)
uint32_t ir_onsets[2] = {0, 0}, ir_clear_since[2] = {0, 0}; bool ir_prev[2] = {false, false};
static inline void ir_fast(uint8_t pin_echo, uint8_t i) {
    uint32_t t = micros(); ir_edge_us[i] = t; ir_edge[i] = true;
    if (!digitalRead(pin_echo)) {                        // obstacle: alert output on now, the loop takes over next pass
#if BENCH
        digitalWrite(LED_BUILTIN, HIGH);
#endif
        uint32_t d = micros() - t; if (d > isr_out_us_max) isr_out_us_max = d; isr_out_n++;
    }
}
void ir_isr0() { ir_fast(3, 0); }
void ir_isr1() { ir_fast(5, 1); }
static const uint16_t IR_MM = 300;                   // reported as 'inside the nearest zone' while the module sees
#endif                                               // an obstacle (module range set by its pot, ~2-30 cm)
static const uint8_t BTN_READ = 11, BTN_MODE = 12, BTN_QUIET = 13, PIN_HB = A0, PIN_FAULT_N = A1;
static const uint32_t SLOT_US = 33000, RISE_TO_US = 5000, MAX_ECHO_US = 30000;
static const uint8_t DUTY = 232;                     // same PWM limit as the FPGA (3 V coin motors)

va::Zone zone[3];
va::Haptic hap_l, hap_r;
va::Watchdog wd;
va::Buzzer buzzer;
va::PiLink pilink;
uint16_t dist[3] = {va::NO_ECHO, va::NO_ECHO, va::NO_ECHO};
uint8_t miss[3] = {0, 0, 0};
bool fault[3] = {false, false, false};

// ---- ultrasonic sequencer: one sensor per 33 ms slot, echo timed in the pin-change interrupt
volatile uint32_t rise_us = 0, fall_us = 0;
volatile bool got_rise = false, got_fall = false;
uint8_t ch = 0;
uint32_t slot_t0 = 0;
bool slot_done = false;

void echo_isr() {
    uint32_t now = micros();
    if (digitalRead(ECHO[ch])) { rise_us = now; got_rise = true; }
    else if (got_rise) { fall_us = now; got_fall = true; }
}

#if BENCH >= 2
static const uint8_t PIN_FAKE_ECHO = A2;
static const uint16_t BENCH_MM[] = {300, 0, 500, 0, 800, 0, 1000, 0, 1500, 0, 2000, 0, 2500, 0, 2900, 0};  // 0 = nothing in range
static const uint8_t BENCH_N = sizeof(BENCH_MM) / sizeof(BENCH_MM[0]);
uint8_t bench_step = 0;
uint32_t bench_t0 = 0;
uint16_t bench_sent_us = 0;
// like an HC-SR04: echo rises ~450 us after the trigger and lasts (distance / 0.1715) us; 'nothing in range' is
// sent as 31 ms (> the 30 ms limit) so it fits in the 33 ms slot. Busy-waits: bench mode only.
void fake_echo() {
    uint16_t mm = BENCH_MM[bench_step];
    uint32_t w = mm ? (uint32_t)(mm / 0.1715f + 0.5f) : 31000UL;
    bench_sent_us = (uint16_t)(w > 65535 ? 65535 : w);
    delayMicroseconds(450);
    digitalWrite(PIN_FAKE_ECHO, HIGH);
    uint32_t t0 = micros();
    while (micros() - t0 < w) {}
    digitalWrite(PIN_FAKE_ECHO, LOW);
}
#endif

void start_slot(uint32_t now) {
    for (uint8_t i = 0; i < 3; i++) if (!(IR_MASK & (1 << i))) detachInterrupt(digitalPinToInterrupt(ECHO[i]));  // IR keeps its own
    got_rise = got_fall = false;
    slot_done = false;
    slot_t0 = now;
    if (!(SENSOR_MASK & (1 << ch))) return;          // not fitted: no ping in this slot
    if (IR_MASK & (1 << ch)) return;                  // IR module: read in loop(), nothing to trigger
    attachInterrupt(digitalPinToInterrupt(ECHO[ch]), echo_isr, CHANGE);
    digitalWrite(TRIG[ch], HIGH);
    delayMicroseconds(10);
    digitalWrite(TRIG[ch], LOW);
#if BENCH >= 2
    if (ch == 0) fake_echo();
#endif
}

struct Debounce {
    uint8_t pin; bool level = false; uint32_t t = 0;
    bool pressed(uint32_t ms) {
        bool down = !digitalRead(pin);
        if (down == level) { t = ms; return false; }
        if (ms - t >= 10) { level = down; t = ms; return down; }
        return false;
    }
};
Debounce b_read{BTN_READ}, b_mode{BTN_MODE}, b_quiet{BTN_QUIET};
bool quiet_btn = false, ev_read = false, ev_mode = false;
uint32_t last_frame_ms = 0;
#if LINK_BRIDGE
static const uint32_t FRAME_MS = 50;                 // 20 frames/s over the bridge (RPC overhead)
volatile bool hb_level = false;                      // toggled by each "va_hb" from the AI side
void on_hb() { hb_level = !hb_level; }
void on_cmd(String hex) {                            // Pi command bytes as hex text
    for (unsigned i = 0; i + 1 < hex.length(); i += 2) {
        char b[3] = {hex[i], hex[i + 1], 0};
        pilink.rx((uint8_t)strtoul(b, nullptr, 16));
    }
}
#else
static const uint32_t FRAME_MS = 20;
#endif

#if BENCH
uint32_t bench_frames = 0, bench_last_ms = 0, bench_pass = 0, bench_fail = 0;
// self-timing (firmware micros()): echo falling edge -> motor outputs written in the same pass; watchdog transitions
uint32_t lat_t_fall = 0, lat_max_us = 0, lat_sum_us = 0, lat_n = 0;
bool lat_pending = false, wd_was_offline = true;
void print_mm(uint16_t d, bool f) {
    if (f) Monitor.print("FAULT");
    else if (d == va::NO_ECHO) Monitor.print("clear");
    else { Monitor.print(d); Monitor.print("mm"); }
}
void bench_report(uint32_t ms, bool any_fault, bool quiet) {
    if (ms - bench_last_ms < 1000) return;
    bench_last_ms = ms;
    Monitor.print("t="); Monitor.print(ms / 1000); Monitor.print("s  L=");
    if (IR_MASK & 1) Monitor.print(dist[0] == va::NO_ECHO ? "IR-clear" : "IR-OBSTACLE"); else print_mm(dist[0], fault[0]);
    Monitor.print(" (zone "); Monitor.print(zone[0].z); Monitor.print(")  R=");
    if (IR_MASK & 2) Monitor.print(dist[1] == va::NO_ECHO ? "IR-clear" : "IR-OBSTACLE"); else print_mm(dist[1], fault[1]);
    Monitor.print("  H="); print_mm(dist[2], fault[2]);
    Monitor.print("  frames/s="); Monitor.print(bench_frames);
    Monitor.print(any_fault ? "  CHECK-DEVICE" : ""); Monitor.print(wd.offline ? "  AI-offline" : "  AI-ok");
    Monitor.print(quiet ? "  quiet" : "");
#if IR_MASK
    Monitor.print("  IRonsets L="); Monitor.print(ir_onsets[0]); Monitor.print(" R="); Monitor.print(ir_onsets[1]);
    if (isr_out_n) { Monitor.print("  IRedge->output_isr_us max="); Monitor.print(isr_out_us_max); Monitor.print(" n="); Monitor.print(isr_out_n); }
#endif
    if (lat_n) {
        Monitor.print(IR_MASK ? "  IRedge->motor_us max=" : "  echo->motor_us max="); Monitor.print(lat_max_us); Monitor.print(" mean="); Monitor.print(lat_sum_us / lat_n);
        Monitor.print(" n="); Monitor.print(lat_n);
        lat_max_us = lat_sum_us = lat_n = 0;
    }
#if BENCH >= 2
    uint16_t want = BENCH_MM[bench_step];
    int32_t err = (want && dist[0] != va::NO_ECHO) ? (int32_t)dist[0] - want : 0;
    bool ok = want ? (dist[0] != va::NO_ECHO && err >= -3 && err <= 3) : dist[0] == va::NO_ECHO;
    if (fault[0]) ok = false;
    Monitor.print("  | sent "); if (want) { Monitor.print(want); Monitor.print("mm"); } else Monitor.print("clear");
    Monitor.print(" ("); Monitor.print(bench_sent_us); Monitor.print("us) err=");
    Monitor.print(err); Monitor.print(ok ? "mm PASS" : "mm FAIL");
    if (ms - bench_t0 >= 1000) { if (ok) bench_pass++; else bench_fail++; }   // skip the first second of a step
    if (ms - bench_t0 >= 3000) {
        bench_t0 = ms;
        bench_step = (bench_step + 1) % BENCH_N;
        if (bench_step == 0) {
            Monitor.println("");
            Monitor.print("SUMMARY one full cycle: "); Monitor.print(bench_pass); Monitor.print(" pass, ");
            Monitor.print(bench_fail); Monitor.print(bench_fail ? " fail  -> CHECK THE A2-D3 WIRE" : " fail  -> ALL PASS");
            bench_pass = bench_fail = 0;
        }
    }
#endif
#if EXTRAS
    Monitor.print("  | IMU="); Monitor.print(xtra.imu_ok ? "ok" : "absent");
    if (xtra.imu_ok) { Monitor.print(" gmax="); Monitor.print(xtra.g_max_1s, 2); Monitor.print(" falls="); Monitor.print(xtra.falls); Monitor.print(" sos="); Monitor.print(xtra.sos); Monitor.print(" sos_n="); Monitor.print(xtra.sos_count); }
    Monitor.print("  OX="); Monitor.print(xtra.ox_ok ? (xtra.ox_stalled(ms) ? "found-no-samples" : (xtra.ox.finger ? "finger" : "no-finger")) : "absent");
    if (xtra.ox_ok && xtra.ox.finger) { Monitor.print(" HR="); Monitor.print(xtra.ox.hr()); Monitor.print(" SpO2="); Monitor.print(xtra.ox.spo2()); }
    Monitor.print("  OLED="); Monitor.print(xtra.oled.ok ? "ok" : "absent"); Monitor.print(" pages="); Monitor.print(xtra.oled.pages_sent);
    Monitor.print("  i2c=["); Monitor.print(xtra.scan); Monitor.print("] ox_id="); Monitor.print(xtra.ox_id, HEX);
    if (xtra.ox_ok) { Monitor.print(" ir="); Monitor.print(xtra.last_ir); Monitor.print(" red="); Monitor.print(xtra.last_red);
                      Monitor.print(" samples/s="); Monitor.print(xtra.ox_samples); xtra.ox_samples = 0;
                      Monitor.print(" mode="); Monitor.print(xtra.ox_mode_rb, HEX); Monitor.print(" cfg="); Monitor.print(xtra.ox_cfg_rb, HEX);
                      Monitor.print(" wr="); Monitor.print(xtra.ox_wr); Monitor.print(" rd="); Monitor.print(xtra.ox_rd);
                      Monitor.print(" fails="); Monitor.print(xtra.ox_fails); }

    xtra.g_max_1s = 0;
#endif
    Monitor.println("");
    bench_frames = 0;
}
#endif

void setup() {
    for (uint8_t i = 0; i < 3; i++) { pinMode(TRIG[i], OUTPUT); pinMode(ECHO[i], INPUT_PULLDOWN); }
    pinMode(MOT_L, OUTPUT); pinMode(MOT_R, OUTPUT); pinMode(BUZZ, OUTPUT); pinMode(PIN_FAULT_N, OUTPUT);
    pinMode(BTN_READ, INPUT_PULLUP); pinMode(BTN_MODE, INPUT_PULLUP); pinMode(BTN_QUIET, INPUT_PULLUP);
    pinMode(PIN_HB, INPUT_PULLDOWN);
#if IR_MASK
    if (IR_MASK & 1) { pinMode(ECHO[0], INPUT_PULLUP); attachInterrupt(digitalPinToInterrupt(ECHO[0]), ir_isr0, CHANGE); }
    if (IR_MASK & 2) { pinMode(ECHO[1], INPUT_PULLUP); attachInterrupt(digitalPinToInterrupt(ECHO[1]), ir_isr1, CHANGE); }
#endif
#if LINK_BRIDGE
    Bridge.begin();
    Bridge.provide_safe("va_hb", on_hb);             // _safe: handlers run in the loop thread, no data races
    Bridge.provide_safe("va_cmd", on_cmd);
#else
    Serial1.begin(115200);
#endif
#if BENCH
    pinMode(LED_BUILTIN, OUTPUT);
    Monitor.begin();
    delay(1500);
    Monitor.println("VisionAid UNO Q safety island - BENCH mode " BENCH_STR);
#endif
#if BENCH >= 2
    pinMode(PIN_FAKE_ECHO, OUTPUT);
    digitalWrite(PIN_FAKE_ECHO, LOW);
    bench_t0 = millis();
#endif
#if EXTRAS
    xtra.begin();
#endif
    start_slot(micros());
}

void loop() {
    uint32_t now = micros(), ms = millis();

    // ---- echo handling
    if (!slot_done && !(SENSOR_MASK & (1 << ch))) {
        dist[ch] = va::NO_ECHO; zone[ch].update(dist[ch], pilink.th); fault[ch] = false; slot_done = true;
    }
#if IR_MASK
    for (uint8_t i = 0; i < 2; i++) {
        if (!(IR_MASK & (1 << i)) || !(SENSOR_MASK & (1 << i))) continue;
        bool obst = !digitalRead(ECHO[i]);               // IR: read on every loop pass (microseconds); LOW = obstacle
        if (obst && !ir_prev[i] && ms - ir_clear_since[i] >= 200) ir_onsets[i]++;   // count passes (200 ms debounce)
        if (!obst && ir_prev[i]) ir_clear_since[i] = ms;
        ir_prev[i] = obst;
        dist[i] = obst ? IR_MM : va::NO_ECHO;
        zone[i].update(dist[i], pilink.th); miss[i] = 0; fault[i] = false;
        if (ch == i) slot_done = true;
#if BENCH
        if (ir_edge[i]) {
            noInterrupts(); uint32_t te = ir_edge_us[i]; ir_edge[i] = false; interrupts();
            if (obst) { lat_t_fall = te; lat_pending = true; }  // timed to the motor write below
        }
#endif
    }
#endif
    if (!slot_done) {
        if (got_fall) {
            noInterrupts(); uint32_t dt = fall_us - rise_us; interrupts();
            dist[ch] = va::echo_us_to_mm(dt, MAX_ECHO_US);
            zone[ch].update(dist[ch], pilink.th);
            miss[ch] = 0; fault[ch] = false; slot_done = true;
#if BENCH
            lat_t_fall = fall_us; lat_pending = true;
#endif
        } else if (got_rise && now - rise_us >= MAX_ECHO_US) {
            dist[ch] = va::NO_ECHO; zone[ch].update(dist[ch], pilink.th);
            miss[ch] = 0; fault[ch] = false; slot_done = true;
        } else if (!got_rise && now - slot_t0 >= RISE_TO_US) {
            if (++miss[ch] >= 3) { miss[ch] = 3; fault[ch] = true; }
            slot_done = true;
        }
    }
    if (now - slot_t0 >= SLOT_US) { ch = (ch + 1) % 3; start_slot(now); }

    // ---- buttons, Pi commands, watchdog
    if (b_read.pressed(ms)) ev_read = true;
    if (b_mode.pressed(ms)) ev_mode = true;
    if (b_quiet.pressed(ms)) quiet_btn = !quiet_btn;
#if LINK_BRIDGE
    wd.update(hb_level, ms);
#else
    while (Serial1.available()) pilink.rx(Serial1.read());
    wd.update(digitalRead(PIN_HB), ms);
#endif
    bool quiet = quiet_btn || pilink.quiet;

    // ---- zones -> motors (quiet silences only 'info'; head sensor drives both sides)
    uint8_t q[3];
    for (uint8_t i = 0; i < 3; i++) q[i] = (quiet && zone[i].z == 1) ? 0 : zone[i].z;
    uint8_t zl = q[0] > q[2] ? q[0] : q[2], zr = q[1] > q[2] ? q[1] : q[2];
    bool mot_l_on = hap_l.on(zl, ms);
    analogWrite(MOT_L, mot_l_on ? DUTY : 0);
    analogWrite(MOT_R, hap_r.on(zr, ms) ? DUTY : 0);
#if BENCH
    if (lat_pending) {
        uint32_t l = micros() - lat_t_fall;
        lat_pending = false; lat_n++; lat_sum_us += l; if (l > lat_max_us) lat_max_us = l;
    }
    if (wd.offline != wd_was_offline) {
        wd_was_offline = wd.offline;
        Monitor.print(wd.offline ? "WD AI-OFFLINE declared " : "WD AI-OK, heartbeat back ");
        Monitor.print(ms - wd.t_edge); Monitor.print(" ms after the last heartbeat edge, at t_ms="); Monitor.println(ms);
    }
#endif
    bool any_fault = fault[0] || fault[1] || fault[2];
    digitalWrite(PIN_FAULT_N, any_fault ? LOW : HIGH);
    bool buzz_on = buzzer.on(any_fault, wd.offline, ms);
#if EXTRAS
    bool new_fall = xtra.poll(ms);
    if (xtra.sos && (ev_read || ev_mode)) { xtra.im_ok(); ev_read = ev_mode = false; new_fall = true; }   // 'I am OK' / helper
    buzz_on = buzz_on || xtra.fall_alarm(ms);            // fall: fast beeps until a button press, then SOS; decided here
    {
        char lr[2][20];
        for (uint8_t i = 0; i < 2; i++) {
            char *o = lr[i];
            if (!(SENSOR_MASK & (1 << i))) snprintf(o, 20, "NOT FITTED");
            else if (IR_MASK & (1 << i)) snprintf(o, 20, "%s", dist[i] == va::NO_ECHO ? "IR CLEAR" : "IR OBSTACLE");
            else if (fault[i]) snprintf(o, 20, "CHECK DEVICE");
            else if (dist[i] == va::NO_ECHO) snprintf(o, 20, "CLEAR");
            else snprintf(o, 20, "%u CM", dist[i] / 10);
        }
        xtra.draw(ms, lr[0], lr[1], !wd.offline);
    }
#if LINK_BRIDGE
    if (new_fall || ms - t_extra_tx >= 100) {             // add-on readings to the AI side: 10/s and at once on a fall
        t_extra_tx = ms;
        char x[112];
        snprintf(x, sizeof x, "%u,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d", xtra.falls, xtra.ox.hr(), xtra.ox.spo2(), xtra.ox.finger ? 1 : 0,
                 xtra.imu_ok ? 1 : 0, xtra.ox_ok ? (xtra.ox_stalled(ms) ? 2 : 1) : 0, xtra.oled.ok ? 1 : 0, (int)xtra.pitch, (int)xtra.roll,
                 (int)(xtra.g_lo * 100), (int)(xtra.g_hi * 100), (int)xtra.fall.st, (int)xtra.sos, xtra.sos_left_s(ms));
        xtra.g_lo = 9; xtra.g_hi = 0;
        Bridge.notify("va_extra", String(x));
    }
#endif
#endif
    digitalWrite(BUZZ, buzz_on ? HIGH : LOW);

    // ---- status frame to the Pi every 20 ms
    if (ms - last_frame_ms >= FRAME_MS) {
        last_frame_ms = ms;
        uint8_t f[11];
        uint8_t flags = (fault[0] ? 1 : 0) | (fault[1] ? 2 : 0) | (fault[2] ? 4 : 0) |
                        (ev_read ? 0x20 : 0) | (ev_mode ? 0x40 : 0) | (quiet ? 0x80 : 0);
        va::PiLink::frame(f, dist, 0, flags);
#if LINK_BRIDGE
        static const char HX[] = "0123456789abcdef";
        char hx[23];
        for (uint8_t i = 0; i < 11; i++) { hx[2 * i] = HX[f[i] >> 4]; hx[2 * i + 1] = HX[f[i] & 15]; }
        hx[22] = 0;
        Bridge.notify("va_status", String(hx));
#else
        Serial1.write(f, 11);
#endif
        ev_read = ev_mode = false;
#if BENCH
        bench_frames++;
#endif
    }
#if BENCH
    digitalWrite(LED_BUILTIN, (buzz_on || mot_l_on) ? HIGH : LOW);
    bench_report(ms, any_fault, quiet);
#endif
}
