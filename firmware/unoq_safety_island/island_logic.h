// VisionAid safety-island logic, portable C++ (no Arduino calls), for the Arduino UNO Q BACKUP firmware.
// It is a line-by-line port of the verified FPGA RTL (design/fpga/rtl), so both implementations make the
// same decisions; test_logic.cpp checks them on a PC against the same cases as the Verilog testbench.
//   va_zone     -> Zone       (escalate at once, de-escalate with 50 mm hysteresis)
//   va_haptic   -> Haptic     (urgent continuous, warn 80/200 ms, info 60/500 ms, restart in ON phase)
//   va_watchdog -> Watchdog   (no heartbeat edge for 750 ms -> AI offline)
//   va_pilink   -> PiLink     (11-byte status frame, 5-byte command with clamped limits)
//   buzzer patterns as in visionaid_top.v
#pragma once
#include <stdint.h>

namespace va {

static const uint16_t NO_ECHO = 0xFFFF;

inline uint16_t echo_us_to_mm(uint32_t t_us, uint32_t max_echo_us = 30000) {
    if (t_us >= max_echo_us) return NO_ECHO;
    return (uint16_t)((t_us * 11239UL + 32768UL) >> 16);        // t * 0.1715, rounded (as in RTL)
}

struct Thresholds { uint16_t urgent = 1000, warn = 2000, info = 3000; };

struct Zone {
    uint8_t z = 0;
    static uint8_t raw(uint16_t d, const Thresholds &t) {
        return d < t.urgent ? 3 : d < t.warn ? 2 : d < t.info ? 1 : 0;
    }
    void update(uint16_t d, const Thresholds &t) {
        uint8_t r = raw(d, t);
        uint32_t cur = z == 3 ? t.urgent : z == 2 ? t.warn : t.info;
        if (r >= z) z = r;                                     // closer: react now
        else if (d >= cur + 50) z = r;                         // farther: with hysteresis
    }
};

struct Haptic {
    uint8_t zone_d = 0;
    uint32_t t0 = 0;
    bool on(uint8_t zone, uint32_t ms) {
        if (zone > zone_d) t0 = ms;                            // restart pattern in its ON phase
        zone_d = zone;
        uint32_t t = ms - t0;
        switch (zone) {
            case 3: return true;
            case 2: return (t % 200) < 80;
            case 1: return (t % 500) < 60;
            default: return false;
        }
    }
};

struct Watchdog {
    bool last = false, offline = true;
    uint32_t t_edge = 0;
    void update(bool hb, uint32_t ms) {
        if (hb != last) { last = hb; t_edge = ms; offline = false; }
        else if (ms - t_edge >= 750) offline = true;
    }
};

// buzzer: fault = 3 beeps every 5 s; AI offline = 2 chirps on entry (drop-off not available: no LiDAR on the backup)
struct Buzzer {
    bool ai_d = false;
    uint32_t chirp_start = 0;
    bool chirping = false;
    bool on(bool fault, bool ai_offline, uint32_t ms) {
        if (ai_offline && !ai_d) { chirping = true; chirp_start = ms; }
        ai_d = ai_offline;
        uint32_t bt = ms % 5000;
        bool beep_fault = fault && (bt < 150 || (bt >= 300 && bt < 450) || (bt >= 600 && bt < 750));
        bool beep_ai = false;
        if (chirping) {
            uint32_t e = ms - chirp_start;                     // RTL: chirp counts 600 -> 0
            if (e >= 600) chirping = false;
            else beep_ai = (e < 150) || (e > 300 && e < 450);
        }
        return beep_fault || beep_ai;
    }
};

struct PiLink {
    Thresholds th;
    bool quiet = false;
    uint8_t ci = 0, ca = 0, ch = 0, cl = 0;
    void rx(uint8_t b) {
        switch (ci) {
            case 0: ci = (b == 0x5A) ? 1 : 0; break;
            case 1: ca = b; ci = 2; break;
            case 2: ch = b; ci = 3; break;
            case 3: cl = b; ci = 4; break;
            default: {
                ci = 0;
                if (b != (uint8_t)(ca + ch + cl)) break;
                uint16_t v = ((uint16_t)ch << 8) | cl;
                switch (ca) {
                    case 1: th.urgent = v < 500 ? 500 : v; break;      // the Pi can never disable alerts
                    case 2: th.warn = v < 1000 ? 1000 : v; break;
                    case 3: th.info = v > 4000 ? 4000 : v; break;
                    case 5: quiet = cl & 1; break;
                    default: break;
                }
            }
        }
    }
    // flags: b0..2 fault L/R/H, b3 lidar stale (always 0: no LiDAR on backup), b4 drop (0), b5 READ, b6 MODE, b7 quiet
    static void frame(uint8_t out[11], const uint16_t d[3], uint16_t lidar_cm, uint8_t flags) {
        out[0] = 0xA5;
        uint8_t s = 0;
        for (int i = 0; i < 3; i++) { out[1 + 2 * i] = d[i] >> 8; out[2 + 2 * i] = d[i] & 0xFF; }
        out[7] = lidar_cm >> 8; out[8] = lidar_cm & 0xFF; out[9] = flags;
        for (int i = 1; i <= 9; i++) s += out[i];
        out[10] = s;
    }
};

}  // namespace va
