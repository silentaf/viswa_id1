# UNO Q bench test: the VisionAid backup firmware with no sensors attached

This runs the **real** backup firmware (`../unoq_safety_island`) on the UNO Q in BENCH mode. `make_app.sh` copies it unchanged and adds only `#define BENCH 2` at the top.

**What it proves on the real STM32U585:**
- **Echo timing and distance:** echo-pulse timing → distance → zone → haptic pattern, checked against pulses of exactly known width, from 300 to 2900 mm.
- **Fault detection:** a sensor that never answers is flagged (`FAULT` / `CHECK-DEVICE`, buzzer pattern on the LED).
- **Status frames:** the status-frame rate (expect `frames/s=50`).
- **Watchdog:** `AI-offline` is shown because no Pi heartbeat is present (expected).

**What it does not prove:** acoustics, the Pi link, or latency. The self-echo busy-waits inside the loop, so latency is measured later with `tools/latency_probe.py`.

## Wiring

**One jumper wire, A2 → D3.** Nothing else on the header.

## Run (board at 192.168.0.53, MAC 14:b5:cd:10:68:c1; on the charger)

```bash
./make_app.sh 2                                     # builds build/visionaid-bench
scp -r build/visionaid-bench arduino@192.168.0.53:ArduinoApps/
ssh arduino@192.168.0.53
  sync
  arduino-app-cli app stop user:vitalguard          # the board's default app; it is restarted at the end
  arduino-app-cli app start user:visionaid-bench    # compiles + flashes the MCU (~2-4 min)
  arduino-app-cli monitor                           # watch ~60 s; Ctrl-C to leave
  arduino-app-cli app stop user:visionaid-bench
  arduino-app-cli app start user:vitalguard         # puts the other project back exactly as it was
```

VitalGuard's files and its "default app at boot" setting are not touched.

## Expected monitor output

```
t=12s  L=300mm (zone 3)  R=FAULT  H=FAULT  frames/s=50  CHECK-DEVICE  AI-offline  | sent 300mm (1749us) err=0mm PASS
...
SUMMARY one full cycle: NN pass, 0 fail  -> ALL PASS
```

`R` and `H` show `FAULT` because there are no sensors on D5 and D7. That is the fault detection working.

**Without the jumper,** `L` must also read `FAULT` within about 0.3 s. That is the "sensor unplugged → check device" test.
