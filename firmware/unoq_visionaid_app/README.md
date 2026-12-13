# VisionAid on the Arduino UNO Q (single-board build)

The UNO Q has two processors, and the build uses both:

- **Microcontroller (STM32U585): the safety island.** It runs the real firmware (`../unoq_safety_island`, built with `LINK_BRIDGE=1`):
  - ultrasonic in;
  - vibration + buzzer out;
  - fault beeps;
  - the "AI offline" watchdog.
- **Linux side: a relay only (`main.py`).** It forwards the status frames to the AI computer over Wi-Fi (TCP 5555) and passes the heartbeat back.
- **AI computer: the laptop for now.** It runs `design/pi` with the USB webcam:
  - names objects with side + distance;
  - reads text (READ button);
  - speaks in English or Hindi.

**The safety rule is unchanged:** the alerts never wait for the AI. Stop the laptop app, or turn the Wi-Fi off, and the MCU chirps "AI offline" while every vibration alert keeps working.

Tested on the laptop (13 Dec), without the board:
- **Firmware:** the bridge build and the bridge + BENCH build both compile for `arduino:zephyr:unoq`.
- **AI app over TCP:** checked against `design/pi/tools/fake_unoq_relay.py`. Result: 289 frames, 0 bad. The heartbeat was seen, and "AI offline" fired 0.75 s after the app stopped.
- **Still untested:** the real board.

## Wiring (UNO Q pins are 3.3 V)

| Part | UNO Q pin | Notes |
|---|---|---|
| Ultrasonic LEFT TRIG / ECHO | D2 / D3 | **5 V sensor (HC-SR04 type): ECHO → 1 kΩ → D3, and D3 → 2.2 kΩ → GND.** VCC to 5V, GND to GND |
| Ultrasonic RIGHT TRIG / ECHO | D4 / D5 | same divider |
| Ultrasonic HEAD TRIG / ECHO | D6 / D7 | optional; an unconnected sensor shows as FAULT (beeps) |
| Buzzer (active 5 V) | D8 | through an NPN: D8 → 1 kΩ → base, emitter → GND, buzzer between 5V and collector |
| Motor LEFT (3 V coin) | D9 | NPN as above; motor between 3V3 and collector; diode across the motor (band to 3V3) |
| Motor RIGHT | D10 | same |
| READ / MODE / QUIET buttons | D11 / D12 / D13 | each button between the pin and GND |

- **No motors:** use LEDs + 220 Ω resistors on D9 / D10, and say so in the deck.
- **One sensor only:** use LEFT (D2 / D3).

## Run

**1. Build and copy (laptop):**

```bash
cd firmware/unoq_visionaid_app && ./make_app.sh        # or: ./make_app.sh bench  (status lines on the monitor)
scp -r build/visionaid arduino@<board-ip>:ArduinoApps/
```

**2. Start it on the board.** VitalGuard is the board's default app. Stop it first, and restart it when you're done:

```bash
ssh arduino@<board-ip>
  arduino-app-cli app stop user:vitalguard
  arduino-app-cli app start user:visionaid    # compiles + flashes the MCU, starts the relay (~2-4 min)
  arduino-app-cli app logs user:visionaid     # relay: "N status frames, M heartbeats in the last 5 s"
  # when finished:
  arduino-app-cli app stop user:visionaid && arduino-app-cli app start user:vitalguard
```

**3. Start the AI app (laptop, same Wi-Fi):**

```bash
cd design/pi
../../tools/pi-env/bin/python -m visionaid_pi.live --serial tcp:<board-ip> --camera usb0 --no-imu
```

## Demo checklist (also the video shots)

1. **Laptop app off:** move a hand toward the sensor. The pulses get faster, and the motor stays on continuously under 1 m. The buzzer chirps "AI offline", which is expected.
2. **Laptop app on:** "VisionAid ready". A person within 3 m is named, for example "person, ahead, 1.6 metres".
3. **READ** at a printed sign: the text is read aloud. **MODE** switches to Hindi.
4. **Kill the laptop app** mid-demo: chirp within about 1 s, and the vibration alerts continue.
5. **Pull the ECHO wire:** "check device" beeps.
