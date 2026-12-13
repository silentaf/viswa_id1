// VisionAid Stage 3 add-ons on the safety island's I2C bus (Wire = the UNO Q header pins SDA / SCL), all at 3.3 V:
//   MPU6050 (0x68)  accelerometer -> fall detection, decided on the MCU (free fall -> impact -> lying still)
//   MAX30102 / MAX30100 (0x57, part id 0x15 / 0x11) pulse oximeter -> heart rate + SpO2 on demand (finger on the sensor). WELLBEING ADD-ON:
//                   uncalibrated textbook estimate (SpO2 = 110 - 25 R), NOT a medical device, not validated.
//   SSD1306 (0x3C)  128x64 OLED -> the device's own status screen (works with the laptop off)
// Every part is optional: one that does not answer at start-up is switched off and reported as absent.
// The pure logic (FallDetector, PulseOx) has no Arduino calls so the host tests can run it.
#pragma once
#include <stdint.h>
#include <string.h>
#include <math.h>

namespace vx {

struct FallDetector {                 // ~100 samples/s of |a| in g
    enum { IDLE, FREEFALL, WAIT_IMPACT, SETTLE } st = IDLE;
    uint32_t t = 0; float dev_sum = 0; uint16_t n = 0; float g_peak = 0;
    static constexpr float FF_G = 0.6f, IMPACT_G = 1.6f, STILL_DEV = 0.15f;
    static constexpr uint32_t FF_MS = 80, IMPACT_WIN_MS = 500, SETTLE_MS = 300, STILL_MS = 1500;
    bool update(float g, uint32_t ms) {          // true once per confirmed fall
        switch (st) {
        case IDLE:
            if (g < FF_G) { st = FREEFALL; t = ms; }
            break;
        case FREEFALL:
            if (g >= FF_G) {
                if (ms - t < FF_MS) { st = IDLE; break; }
                st = WAIT_IMPACT; t = ms; g_peak = g;
                if (g > IMPACT_G) { st = SETTLE; t = ms; dev_sum = 0; n = 0; }
            }
            break;
        case WAIT_IMPACT:
            if (g > g_peak) g_peak = g;
            if (g > IMPACT_G) { st = SETTLE; t = ms; dev_sum = 0; n = 0; }
            else if (ms - t > IMPACT_WIN_MS) st = IDLE;
            break;
        case SETTLE:
            if (g > g_peak) g_peak = g;
            if (ms - t < SETTLE_MS) break;
            dev_sum += fabsf(g - 1.0f); n++;
            if (ms - t >= SETTLE_MS + STILL_MS) {
                bool still = n && dev_sum / n < STILL_DEV;
                st = IDLE;
                return still;
            }
            break;
        }
        return false;
    }
};

struct PulseOx {                      // 25 samples/s of raw red / IR counts (18-bit)
    uint32_t finger_ir = 50000;                     // MAX30102 18-bit counts; set lower for the 16-bit MAX30100
    float dc = 0, h1 = 0, h2 = 0, h3 = 0, amp = 0;
    bool started = false, armed = false, finger = false;
    uint32_t last_beat = 0, maxi = 0, mini = 0xFFFFFFFF, maxr = 0, minr = 0xFFFFFFFF;
    uint16_t iv[5] = {0}; uint8_t n_iv = 0, i_iv = 0;
    float sp[4] = {0}; uint8_t n_sp = 0, i_sp = 0;
    uint8_t beats = 0;
    void reset() { started = armed = false; n_iv = i_iv = n_sp = i_sp = 0; beats = 0; amp = 0; last_beat = 0;
                   maxi = maxr = 0; mini = minr = 0xFFFFFFFF; }
    void update(uint32_t red, uint32_t ir, uint32_t ms) {
        finger = ir > finger_ir;
        if (!finger) { reset(); return; }
        if (!started) { dc = ir; h1 = h2 = h3 = 0; started = true; last_beat = ms; return; }
        dc += (ir - dc) * 0.04f;
        float ac = ir - dc, s = (ac + h1 + h2 + h3) * 0.25f;
        h3 = h2; h2 = h1; h1 = ac;
        if (ir > maxi) maxi = ir; if (ir < mini) mini = ir;
        if (red > maxr) maxr = red; if (red < minr) minr = red;
        float hy = amp * 0.15f; if (hy < 20) hy = 20;
        if (s > hy) armed = true;
        else if (armed && s < -hy) {                  // one pulse cycle completed
            armed = false;
            uint32_t d = ms - last_beat; last_beat = ms;
            float ai = (float)(maxi - mini), ar = (float)(maxr - minr);
            amp = amp ? amp * 0.8f + ai * 0.2f : ai;
            if (d >= 330 && d <= 1500 && maxi && maxr && ai > 0 && ar > 0) {
                iv[i_iv] = d; i_iv = (i_iv + 1) % 5; if (n_iv < 5) n_iv++;
                float R = (ar / ((maxr + minr) * 0.5f)) / (ai / ((maxi + mini) * 0.5f));
                float v = 110.0f - 25.0f * R;
                if (v > 100) v = 100; if (v < 70) v = 70;
                sp[i_sp] = v; i_sp = (i_sp + 1) % 4; if (n_sp < 4) n_sp++;
                if (beats < 255) beats++;
            }
            maxi = maxr = 0; mini = minr = 0xFFFFFFFF;
        }
        if (ms - last_beat > 3000) reset();           // no pulse for 3 s: start over
    }
    int hr() const {                                  // bpm, 0 = not yet (needs 4 good beats)
        if (n_iv < 4) return 0;
        uint16_t a[5]; memcpy(a, iv, sizeof a);
        for (uint8_t i = 0; i < n_iv; i++) for (uint8_t j = i + 1; j < n_iv; j++) if (a[j] < a[i]) { uint16_t x = a[i]; a[i] = a[j]; a[j] = x; }
        return (int)(60000.0f / a[n_iv / 2] + 0.5f);
    }
    int spo2() const {
        if (n_sp < 4 || !hr()) return 0;
        float s = 0; for (uint8_t i = 0; i < n_sp; i++) s += sp[i];
        return (int)(s / n_sp + 0.5f);
    }
};

}  // namespace vx

#ifdef ARDUINO
#include <Wire.h>
static const char XF_CHARS[] = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ:.-%/!?+=()<>";
static const uint8_t XF_GLYPH[][5] = {
    {0x00,0x00,0x00,0x00,0x00},
    {0x3E,0x51,0x49,0x45,0x3E},
    {0x00,0x42,0x7F,0x40,0x00},
    {0x42,0x61,0x51,0x49,0x46},
    {0x21,0x41,0x45,0x4B,0x31},
    {0x18,0x14,0x12,0x7F,0x10},
    {0x27,0x45,0x45,0x45,0x39},
    {0x3C,0x4A,0x49,0x49,0x30},
    {0x01,0x71,0x09,0x05,0x03},
    {0x36,0x49,0x49,0x49,0x36},
    {0x06,0x49,0x49,0x29,0x1E},
    {0x7E,0x09,0x09,0x09,0x7E},
    {0x7F,0x49,0x49,0x49,0x36},
    {0x3E,0x41,0x41,0x41,0x22},
    {0x7F,0x41,0x41,0x22,0x1C},
    {0x7F,0x49,0x49,0x49,0x41},
    {0x7F,0x09,0x09,0x09,0x01},
    {0x3E,0x41,0x49,0x49,0x7A},
    {0x7F,0x08,0x08,0x08,0x7F},
    {0x00,0x41,0x7F,0x41,0x00},
    {0x20,0x40,0x41,0x3F,0x01},
    {0x7F,0x08,0x14,0x22,0x41},
    {0x7F,0x40,0x40,0x40,0x40},
    {0x7F,0x02,0x0C,0x02,0x7F},
    {0x7F,0x04,0x08,0x10,0x7F},
    {0x3E,0x41,0x41,0x41,0x3E},
    {0x7F,0x09,0x09,0x09,0x06},
    {0x3E,0x41,0x51,0x21,0x5E},
    {0x7F,0x09,0x19,0x29,0x46},
    {0x46,0x49,0x49,0x49,0x31},
    {0x01,0x01,0x7F,0x01,0x01},
    {0x3F,0x40,0x40,0x40,0x3F},
    {0x1F,0x20,0x40,0x20,0x1F},
    {0x3F,0x40,0x38,0x40,0x3F},
    {0x63,0x14,0x08,0x14,0x63},
    {0x03,0x04,0x78,0x04,0x03},
    {0x61,0x51,0x49,0x45,0x43},
    {0x00,0x36,0x36,0x00,0x00},
    {0x00,0x60,0x60,0x00,0x00},
    {0x08,0x08,0x08,0x08,0x08},
    {0x23,0x13,0x08,0x64,0x62},
    {0x20,0x10,0x08,0x04,0x02},
    {0x00,0x00,0x5F,0x00,0x00},
    {0x02,0x01,0x51,0x09,0x06},
    {0x08,0x08,0x3E,0x08,0x08},
    {0x14,0x14,0x14,0x14,0x14},
    {0x00,0x1C,0x22,0x41,0x00},
    {0x00,0x41,0x22,0x1C,0x00},
    {0x08,0x14,0x22,0x41,0x00},
    {0x00,0x41,0x22,0x14,0x08}};

namespace vx {

static bool i2c_w(uint8_t a, uint8_t r, uint8_t v) { Wire.beginTransmission(a); Wire.write(r); Wire.write(v); return Wire.endTransmission() == 0; }
static bool i2c_r(uint8_t a, uint8_t r, uint8_t *b, uint8_t n) {
    Wire.beginTransmission(a); Wire.write(r);
    if (Wire.endTransmission(false) != 0) return false;
    if (Wire.requestFrom(a, n) != n) return false;
    for (uint8_t i = 0; i < n; i++) b[i] = Wire.read();
    return true;
}
static bool i2c_here(uint8_t a) { Wire.beginTransmission(a); return Wire.endTransmission() == 0; }

// ---- OLED: framebuffer + one page (128 bytes) sent per call, only when it changed, so the safety loop never
//      waits more than ~3 ms for the screen
static const uint8_t OLED_INIT[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8,
                                    0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0x2E, 0xAF};
struct Oled {
    uint8_t addr = 0, fb[1024], sent[1024]; uint8_t page = 0, chunk = 0, init_i = 0xFF; bool ok = false, busy = false;
    uint32_t pages_sent = 0;
    void cmd(uint8_t c) { Wire.beginTransmission(addr); Wire.write(0x00); Wire.write(c); Wire.endTransmission(); }
    bool begin() {
        addr = i2c_here(0x3C) ? 0x3C : (i2c_here(0x3D) ? 0x3D : 0);
        if (!addr) return ok = false;
        for (uint8_t c : OLED_INIT) cmd(c);
        memset(fb, 0, sizeof fb); memset(sent, 0xFF, sizeof sent); busy = false; init_i = 0xFF;
        return ok = true;
    }
    void refresh() {                                     // re-send the setup (minus 'display off') and repaint, spread over
        if (!ok || busy || init_i != 0xFF) return;       // calls: recovers a display that lost power on a loose wire
        init_i = 1; memset(sent, 0xFF, sizeof sent);
    }
    void clear() { memset(fb, 0, sizeof fb); }
    void ch(int x, int pg, char c, uint8_t sc = 1) {
        if (c >= 'a' && c <= 'z') c -= 32;
        const char *p = strchr(XF_CHARS, c); if (!p || !c) p = XF_CHARS;
        const uint8_t *g = XF_GLYPH[p - XF_CHARS];
        for (int col = 0; col < 5; col++)
            for (int sx = 0; sx < sc; sx++) {
                int X = x + col * sc + sx; if (X < 0 || X > 127) continue;
                if (sc == 1) { fb[pg * 128 + X] = g[col]; continue; }
                for (int bit = 0; bit < 7; bit++)            // 2x: each source row -> 2 rows over two pages
                    if (g[col] & (1 << bit))
                        for (int sy = 0; sy < 2; sy++) { int Y = pg * 8 + bit * 2 + sy; if (Y < 64) fb[(Y / 8) * 128 + X] |= 1 << (Y % 8); }
            }
    }
    void str(int x, int pg, const char *s, uint8_t sc = 1) { for (; *s; s++, x += 6 * sc) ch(x, pg, *s, sc); }
    void invert_page(int pg) { for (int i = 0; i < 128; i++) fb[pg * 128 + i] ^= 0xFF; }
    void flush_some() {                                  // call often: sends at most ONE 16-byte chunk (~0.5 ms on I2C)
        if (!ok) return;
        if (init_i < sizeof OLED_INIT) { cmd(OLED_INIT[init_i++]); return; }
        init_i = 0xFF;
        if (!busy) {                                     // pick the next page that changed, set the window once
            uint8_t k = 0;
            for (; k < 8; k++) if (memcmp(fb + ((page + k) % 8) * 128, sent + ((page + k) % 8) * 128, 128)) break;
            if (k == 8) return;
            page = (page + k) % 8; chunk = 0; busy = true;
            cmd(0x21); cmd(0); cmd(127); cmd(0x22); cmd(page); cmd(7);
            return;
        }
        Wire.beginTransmission(addr); Wire.write(0x40);
        for (int j = 0; j < 16; j++) Wire.write(fb[page * 128 + chunk * 16 + j]);
        Wire.endTransmission();
        if (++chunk == 8) { memcpy(sent + page * 128, fb + page * 128, 128); page = (page + 1) % 8; busy = false; pages_sent++; }
    }
};

struct Extras {
    bool imu_ok = false, ox_ok = false;
    uint8_t ox_id = 0; uint32_t last_ir = 0, last_red = 0, ox_acc_ir = 0, ox_acc_red = 0; uint8_t ox_acc_n = 0;
    char scan[48] = "";       // start-up I2C scan, for the bench monitor
    Oled oled; FallDetector fall; PulseOx ox;
    // g_lo / g_hi: lowest / highest |a| since the last send to the AI side
    float g = 1.0f, g_max_1s = 0, pitch = 0, roll = 0, g_lo = 9, g_hi = 0; uint32_t t_imu = 0, t_ox = 0, t_draw = 0, t_flush = 0, t_oled_re = 0;
    uint32_t ox_polls = 0, ox_samples = 0;
    uint8_t imu_err = 0, ox_err = 0, ox_mode_rb = 0, ox_cfg_rb = 0, ox_wr = 0, ox_rd = 0; uint32_t ox_fails = 0, t_ox_data = 0;
    bool ox_stalled(uint32_t ms) const { return ox_ok && ox_id == 0x11 && ms - t_ox_data > 5000; }   // found, no samples
    uint8_t imu_zero = 0;   // imu_zero: reads of exactly 0,0,0 (MPU6050 re-powered = asleep)
    uint16_t falls = 0, sos_count = 0; uint32_t fall_until = 0, t_retry = 0, t_fall = 0, t_sos = 0;
    // after a fall: 1 = 'are you OK?' (20 s to press a button), 2 = SOS (no answer: Morse S-O-S until a button press)
    uint8_t sos = 0; static const uint32_t SOS_AFTER_MS = 20000;
    void im_ok() { sos = 0; fall_until = 0; }
    int sos_left_s(uint32_t ms) const { return sos == 1 ? (int)((SOS_AFTER_MS - (ms - t_fall) + 999) / 1000) : 0; }

    void init_imu() { imu_ok = false; for (uint8_t k = 0; k < 3 && !imu_ok; k++)
        imu_ok = i2c_here(0x68) && i2c_w(0x68, 0x6B, 0x00) && i2c_w(0x68, 0x1C, 0x10); }   // wake, +-8 g
    void init_ox() { ox_ok = false; for (uint8_t k = 0; k < 3 && !ox_ok; k++) init_ox_once(); }
    void init_ox_once() {
        if (i2c_here(0x57)) {
            uint8_t id = 0; i2c_r(0x57, 0xFF, &id, 1); ox_id = id;
            if (id == 0x11) {                                                                      // MAX30100
                ox_ok = i2c_w(0x57, 0x06, 0x40);
                for (uint8_t k = 0; k < 20; k++) { uint8_t m = 0x40; delay(5); if (i2c_r(0x57, 0x06, &m, 1) && !(m & 0x40)) break; }
                ox_ok = ox_ok && i2c_w(0x57, 0x02, 0) && i2c_w(0x57, 0x03, 0) && i2c_w(0x57, 0x04, 0) &&
                        i2c_w(0x57, 0x07, 0x43) && i2c_w(0x57, 0x09, 0x88) && i2c_w(0x57, 0x06, 0x03);
                // hi-res, 50 samples/s, 1600 us (16-bit); red 27 mA / IR 27 mA; SpO2 mode
                ox.finger_ir = 15000; t_ox_data = millis();
                i2c_r(0x57, 0x06, &ox_mode_rb, 1); i2c_r(0x57, 0x07, &ox_cfg_rb, 1);     // read back, for the bench monitor
            }
            if (id == 0x15) ox_ok = i2c_w(0x57, 0x09, 0x40);                                    // MAX30102 reset
            delay(10);
            if (id == 0x15) ox_ok = ox_ok && i2c_w(0x57, 0x08, 0x5F) && i2c_w(0x57, 0x0A, 0x27) && i2c_w(0x57, 0x0C, 0x24) &&
                    i2c_w(0x57, 0x0D, 0x24) && i2c_w(0x57, 0x04, 0) && i2c_w(0x57, 0x05, 0) && i2c_w(0x57, 0x06, 0) &&
                    i2c_w(0x57, 0x09, 0x03);  // avg 4, rollover; 100 Hz / 411 us / 4096 nA; ~7 mA LEDs; SpO2 mode
        }
    }
    void rescan() { scan[0] = 0;
        for (uint8_t a = 0x08, n = 0; a < 0x78; a++)
            if (i2c_here(a) && n < 9) { snprintf(scan + strlen(scan), sizeof scan - strlen(scan), "%s%02X", n++ ? " " : "", a); }
    }
    void begin() {
        Wire.begin(); Wire.setClock(400000);
        rescan(); init_imu(); init_ox();
        oled.begin();
    }
    bool fall_alarm(uint32_t ms) const {
        if (sos == 1) return (ms / 150) % 2;                                   // fast beeps while waiting for an answer
        if (sos == 2) {                                                        // Morse S-O-S, 150 ms dot, repeating
            static const char P[] = "1010100011101110111000101010000000";       // ...  ---  ...  (pause)
            return P[((ms - t_sos) / 150) % (sizeof P - 1)] == '1';
        }
        return false;
    }

    // returns true on a NEW confirmed fall
    bool poll(uint32_t ms) {
        bool new_fall = false;
        if (sos == 1 && ms - t_fall >= SOS_AFTER_MS) { sos = 2; t_sos = ms; sos_count++; new_fall = true; }   // no answer: SOS
        if (ms - t_retry >= 3000 && (!imu_ok || !ox_ok || !oled.ok)) {   // a module that dropped off / was plugged late
            t_retry = ms;                                 // (no full bus scan here: it would stall the safety loop)
            if (!imu_ok) init_imu();
            if (!ox_ok) init_ox();
            if (!oled.ok) oled.begin();
        }
        if (imu_ok && ms - t_imu >= 10) {                // 100 Hz
            t_imu = ms; uint8_t b[6];
            if (!i2c_r(0x68, 0x3B, b, 6)) { if (++imu_err > 20) { imu_ok = false; imu_err = 0; } }
            else if (!(b[0] | b[1] | b[2] | b[3] | b[4] | b[5])) {   // all-zero: re-powered, asleep -> wake it
                if (++imu_zero >= 50) { imu_zero = 0; init_imu(); }
            }
            else { imu_err = 0; imu_zero = 0;
                float x = (int16_t)(b[0] << 8 | b[1]) / 4096.0f, y = (int16_t)(b[2] << 8 | b[3]) / 4096.0f,
                      z = (int16_t)(b[4] << 8 | b[5]) / 4096.0f;
                g = sqrtf(x * x + y * y + z * z); if (g > g_max_1s) g_max_1s = g;
                if (g < g_lo) g_lo = g; if (g > g_hi) g_hi = g;
                pitch = atan2f(-x, sqrtf(y * y + z * z)) * 57.2958f; roll = atan2f(y, z) * 57.2958f;
                if (fall.update(g, ms) && sos == 0) { new_fall = true; falls++; fall_until = ms + 10000; sos = 1; t_fall = ms; }
            }
        }
        if (ox_ok && ox_id == 0x11 && ms - t_ox >= 20) {  // MAX30100: 16-deep FIFO of 4-byte samples (IR, red), 50/s;
            // ONE sample per call (6 short I2C reads, ~0.6 ms) so the safety loop is never held up for long
            t_ox = ms; uint8_t p[3];
            bool okp = i2c_r(0x57, 0x02, p, 1) && i2c_r(0x57, 0x03, p + 1, 1) && i2c_r(0x57, 0x04, p + 2, 1);
            if (!okp) { ox_fails++; if (++ox_err > 25) { ox_ok = false; ox_err = 0; } }
            else {
                ox_err = 0; ox_wr = p[0]; ox_rd = p[2];
                uint8_t n = (p[0] - p[2]) & 15;
                if (p[1]) n = 16;                         // overflowed: FIFO full (write ptr == read ptr)
                ox_polls++; ox_samples += n; if (n) t_ox_data = ms;
                if (n > 1) n = 1;
                for (uint8_t i = 0; i < n; i++) {
                    uint8_t d[4]; bool okd = true;
                    for (uint8_t b = 0; b < 4 && okd; b++) okd = i2c_r(0x57, 0x05, d + b, 1);   // FIFO pops per byte
                    if (!okd) break;
                    ox_acc_ir += (uint32_t)d[0] << 8 | d[1]; ox_acc_red += (uint32_t)d[2] << 8 | d[3];
                    if (++ox_acc_n == 2) {                // pairs averaged -> 25 samples/s, as the pulse logic expects
                        last_ir = ox_acc_ir / 2; last_red = ox_acc_red / 2;
                        ox.update(last_red, last_ir, ms);
                        ox_acc_ir = ox_acc_red = 0; ox_acc_n = 0;
                    }
                }
            }
        }
        if (ox_ok && ox_id == 0x15 && ms - t_ox >= 40) { // MAX30102: drain the FIFO (25 samples/s after averaging)
            t_ox = ms; uint8_t p[3];
            if (i2c_r(0x57, 0x04, p, 3)) {
                uint8_t n = (p[0] - p[2]) & 31;
                if (p[1]) n = 32;
                for (uint8_t i = 0; i < n && i < 8; i++) {
                    uint8_t d[6];
                    if (!i2c_r(0x57, 0x07, d, 6)) break;
                    uint32_t red = ((uint32_t)d[0] << 16 | d[1] << 8 | d[2]) & 0x3FFFF, ir = ((uint32_t)d[3] << 16 | d[4] << 8 | d[5]) & 0x3FFFF;
                    last_ir = ir; last_red = red;
                    ox.update(red, ir, ms - (n - 1 - i) * 40);
                }
            }
        }
        if (ms - t_flush >= 3) { t_flush = ms; oled.flush_some(); }
        if (ms - t_oled_re >= 5000) { t_oled_re = ms; oled.refresh(); }
        return new_fall;
    }

    void draw(uint32_t ms, const char *left, const char *right, bool ai_ok) {
        if (!oled.ok || ms - t_draw < 200) return;
        t_draw = ms; char s[24];
        oled.clear();
        oled.str(0, 0, "VISIONAID  UNO Q");
        snprintf(s, sizeof s, "L:%s", left);  oled.str(0, 1, s);
        snprintf(s, sizeof s, "R:%s", right); oled.str(0, 2, s);
        oled.str(0, 3, ai_ok ? "AI LINK: OK" : "AI LINK: OFFLINE");
        if (sos == 2) {
            oled.str(4, 4, "SOS", 2); oled.str(0, 6, "HELP NEEDED"); oled.str(0, 7, "BUTTON = STOP"); if ((ms / 400) % 2) oled.invert_page(6);
        } else if (sos == 1) {
            oled.str(4, 4, "FALL!", 2); snprintf(s, sizeof s, "OK? PRESS BTN %ds", sos_left_s(ms)); oled.str(0, 6, s);
            oled.str(0, 7, "ELSE SOS"); if ((ms / 400) % 2) oled.invert_page(6);
        } else if (ox_ok && ox.finger) {
            int hr = ox.hr(), sp = ox.spo2();
            if (hr) snprintf(s, sizeof s, "HR %d", hr); else snprintf(s, sizeof s, "HR --");
            oled.str(0, 4, s, 2);
            if (sp) snprintf(s, sizeof s, "SPO2 %d%%", sp); else snprintf(s, sizeof s, "SPO2 --");
            oled.str(0, 6, s); oled.str(0, 7, "NOT MEDICAL GRADE");
        } else {
            oled.str(0, 5, !ox_ok ? "OXIMETER: ABSENT" : (ox_stalled(ms) ? "OXIMETER: NO DATA" : "OXIMETER: PUT FINGER"));
            if (imu_ok) snprintf(s, sizeof s, "TILT P%+d R%+d", (int)pitch, (int)roll); else snprintf(s, sizeof s, "IMU: ABSENT");
            oled.str(0, 6, s);
            if (imu_ok) { static const char *ST[] = {"FALL WATCH: ON", "1 FREE FALL", "2 IMPACT?", "3 LYING STILL?"};
                          oled.str(0, 7, ST[fall.st]); }
        }
    }
};

}  // namespace vx
#endif
