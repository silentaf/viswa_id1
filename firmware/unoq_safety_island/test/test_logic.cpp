// Host test of island_logic.h (cd test && g++ -std=c++17 -I.. test_logic.cpp && ./a.out). Kept out of the sketch folder: Arduino would link it into the firmware. Cases mirror the Verilog testbench
// and are cross-checked against the Python protocol module (frames are decoded by visionaid_pi.protocol).
#include "island_logic.h"
#include <cstdio>
#include <cstdlib>
int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { printf("FAIL %s\n", msg); fails++; } else printf("ok   %s\n", msg); } while (0)
int main() {
    using namespace va;
    // distance conversion: same numbers as the RTL simulation (1500 mm -> 1499, 2500 -> 2499)
    CHECK(echo_us_to_mm(8746) == 1500 || echo_us_to_mm(8746) == 1499, "8746 us -> ~1500 mm");
    CHECK(echo_us_to_mm(30000) == NO_ECHO, "30 ms echo = nothing in range");
    Thresholds th;
    Zone z;
    z.update(2500, th); CHECK(z.z == 1, "2.5 m -> info");
    z.update(1900, th); CHECK(z.z == 2, "1.9 m -> warn (immediate)");
    z.update(2020, th); CHECK(z.z == 2, "2.02 m stays warn (hysteresis)");
    z.update(2060, th); CHECK(z.z == 1, "2.06 m -> info");
    z.update(900, th);  CHECK(z.z == 3, "0.9 m -> urgent");
    Haptic h;
    CHECK(!h.on(0, 1000), "clear: motor off");
    CHECK(h.on(2, 1003), "escalation: motor ON in the same step");
    CHECK(!h.on(2, 1003 + 100), "warn: off at 100 ms");
    CHECK(h.on(3, 1200), "urgent: continuous");
    Watchdog w;
    w.update(true, 0); CHECK(!w.offline, "heartbeat edge -> online");
    w.update(true, 749); CHECK(!w.offline, "749 ms no edge -> still online");
    w.update(true, 750); CHECK(w.offline, "750 ms no edge -> AI offline");
    PiLink p;
    const uint8_t cmd_low[] = {0x5A, 1, 0x00, 0x64, 0x65};      // urgent = 100 mm -> clamped to 500
    for (uint8_t b : cmd_low) p.rx(b);
    CHECK(p.th.urgent == 500, "urgent threshold clamped >= 500 mm");
    const uint8_t cmd_bad[] = {0x5A, 2, 0x07, 0xD0, 0x00};      // bad checksum ignored
    for (uint8_t b : cmd_bad) p.rx(b);
    CHECK(p.th.warn == 2000, "bad checksum ignored");
    uint16_t d[3] = {1600, 0xFFFF, 900};
    uint8_t f[11];
    PiLink::frame(f, d, 0, 0x24);
    FILE *o = fopen("frame.hex", "w");
    for (int i = 0; i < 11; i++) fprintf(o, "%02x\n", f[i]);
    fclose(o);
    printf("%s (%d failures)\n", fails ? "FAILED" : "ALL TESTS PASSED", fails);
    return fails ? 1 : 0;
}
