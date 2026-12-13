# VisionAid Stage 3 prototype: build, bring-up and test guide

**Hardware:**
- PYNQ-Z2 FPGA board (the safety island);
- Raspberry Pi 5 with the Pi Camera (the AI path);
- HC-SR04 ultrasonic sensors;
- coin vibration motors;
- a buzzer.

**Backup:** Arduino UNO Q (`firmware/unoq_safety_island/`). Use it only if the PYNQ bring-up fails.

**Deadline:** 13 Dec 2026, 23:59.
- **Submit:** the Stage 3 deck on the official template, plus a video of at most 2 min 30 s.

> **Ground rules (same as Stage 2):**
> - Every number in the deck is **measured on this hardware**, and says how it was measured.
> - Anything not yet measured stays a *target* or *simulated*.
> - Keep every log file. The scripts write them into `design/pi/results/` and `design/pi/logs/`.

---

## 0. Parts checklist

Tick off what you have. The "buy" column covers the cheap parts, available at any electronics shop or Robu/Robocraze.

| Part | Qty | Needed for | Have? / buy |
|---|---|---|---|
| PYNQ-Z2 + micro-USB cable (+ 8 GB+ SD card with the PYNQ image, for stand-alone start) | 1 | safety island | have |
| Raspberry Pi 5 (4/8 GB) + official 27 W USB-C supply + 32 GB SD + active cooler | 1 | AI path | have |
| Pi Camera (Module 3 or any CSI camera) + **Pi 5 camera cable (22-pin to 15-pin)** | 1 | AI path | have / check the cable: the Pi 5 needs the narrow one |
| HC-SR04 ultrasonic | **3** (left, right, head) | obstacle sensing | have: count them |
| Coin / ERM vibration motor, 3 V | 2 | haptics | buy if missing (~₹40 each) |
| NPN transistor BC547 / 2N2222 (or logic-level MOSFET, e.g. AO3400 / IRLZ44N) | 3 | motor + buzzer drivers | ~₹5 each |
| 1N4148 / 1N4007 diode | 2 | motor flyback | ~₹2 each |
| Active buzzer, 5 V | 1 | alerts | ~₹20 |
| Resistors: 1 kΩ ×6, 2.2 kΩ ×3 (or 2 kΩ) | | echo dividers + transistor base | ~₹20 |
| Push buttons | 3 | READ / MODE / QUIET | ~₹10 |
| Jumper wires (F-F, M-F), breadboard or perfboard | | wiring | |
| MPU-6050 IMU (optional) | 1 | sway compensation for the drop-off detector | ~₹150 |
| TF-Luna LiDAR (optional) | 1 | drop-off detection | ~₹1,800. Without it, the prototype has **no drop-off alert**: say so in the deck. |
| Bluetooth bone-conduction headset (or any BT earphone for testing) | 1 | speech | |
| Power bank, 20 W+ USB-C PD, 2 outputs | 1 | wearable demo | Pi 5 needs 5 V/3 A+, PYNQ-Z2 needs ~0.5–1 A |
| USB power meter (optional) | 1 | measured power and runtime | ~₹300 |
| Logic analyser, 8 ch, 24 MHz (optional) | 1 | exact echo→motor latency | ~₹700 |

Missing the LiDAR or a third ultrasonic sensor? Rebuild the bitstream with only what you have (step 2).

---

## 1. Wiring

> ⚠️ **PYNQ-Z2 I/O pins are 3.3 V only. A 5 V signal on any pin can kill the FPGA.**
> - The HC-SR04 ECHO output is 5 V, so it **must** go through the divider below.
> - **Never join the 3.3 V or 5 V pins of the Pi and the PYNQ together. Join only GND.**

### 1a. HC-SR04 ×3 → PYNQ-Z2 Arduino header

Each sensor connects like this:

```
HC-SR04 VCC ── PYNQ 5V (Arduino header power pins)
HC-SR04 GND ── PYNQ GND
HC-SR04 TRIG ── PYNQ D2 / D4 / D6         (3.3 V trigger works with HC-SR04)
HC-SR04 ECHO ──[1 kΩ]──┬── PYNQ D3 / D5 / D7
                        └─[2.2 kΩ]── GND   (5 V → 3.4 V)
```

| Sensor (position on the chest) | TRIG | ECHO (via divider) |
|---|---|---|
| LEFT (aimed 15° left) | D2 | D3 |
| RIGHT (aimed 15° right) | D4 | D5 |
| HEAD (aimed 25° up) | D6 | D7 |

### 1b. Motors and buzzer (one NPN driver each)

```
PYNQ D8 ──[1 kΩ]── base   BC547      motor L:  3V3 ──┬── motor ──┬── collector
                          emitter ── GND             └─ diode ───┘  (cathode band to 3V3)
```

| Output | Pin | Load supply |
|---|---|---|
| Motor LEFT | D8 | PYNQ 3V3 (coin motors are rated 3 V; the FPGA output is PWM-limited to 91 %) |
| Motor RIGHT | D9 | PYNQ 3V3 |
| Buzzer (active, 5 V) | D10 | PYNQ 5V. No diode needed. |

### 1c. Buttons (each between the pin and GND; the FPGA has internal pull-ups)

| Button | Pin | Also on the board |
|---|---|---|
| READ (read text aloud) | D11 | BTN0 |
| MODE (English ↔ Hindi) | D12 | BTN1 |
| QUIET (mutes the "info" level only) | D13 | BTN2 |
| Reset of the safety island | none | BTN3 |

### 1d. TF-Luna LiDAR (optional)

| TF-Luna pin | Connect to |
|---|---|
| 1 (+5 V) | 5V |
| 4 (GND) | GND |
| 3 (TXD) | PYNQ **D0** |
| 2 (RXD) | PYNQ D1 |
| 5 | leave unconnected (UART mode) |

Mount it pointing 35° down.

### 1e. Raspberry Pi 5 ↔ PYNQ-Z2 (Pmod **JB**, top row)

Pmod pin 1 is marked on the board silkscreen. The top row is pins 1–6; pin 5 = GND, pin 6 = 3V3 (**do not connect pin 6**).

| Pi 5 header pin | Signal | Direction | PYNQ Pmod JB pin |
|---|---|---|---|
| 8 (GPIO14 TXD) | commands | Pi → FPGA | JB1 |
| 10 (GPIO15 RXD) | status frames, 50 per second | FPGA → Pi | JB2 |
| 11 (GPIO17) | heartbeat | Pi → FPGA | JB3 |
| 13 (GPIO27) | FAULT_N (low = fault) | FPGA → Pi | JB4 |
| 6 (GND) | ground | none | JB5 |

### 1f. Test points (Pmod **JA**) → Pi, only for the latency tests

| PYNQ Pmod JA pin | Signal | Pi 5 header pin |
|---|---|---|
| JA1 | echo LEFT | 15 (GPIO22) |
| JA2 | motor LEFT on | 16 (GPIO23) |
| JA4 | buzzer | 18 (GPIO24) |
| JA5 (GND) | ground | 20 (GND) |

### 1g. Pi accessories

- **Camera:** CSI port CAM/DISP 0.
- **IMU MPU-6050:**

  | MPU-6050 pin | Pi 5 header pin |
  |---|---|
  | VCC | 1 (3V3) |
  | GND | 9 |
  | SDA | 3 |
  | SCL | 5 |

  Mount it on the chest pod with its X axis pointing forward (or use `--imu-axis y`).
- **Headset:** pair it once with `bluetoothctl` (`scan on`, `pair XX:..`, `trust XX:..`, `connect XX:..`).

---

## 2. Build the FPGA bitstream (laptop)

The bitstream for 3 ultrasonic sensors + LiDAR is already built: `design/fpga/pynq_z2/out/visionaid_pynqz2.bit`. If you have fewer sensors, rebuild (about 2 min):

```bash
cd design/fpga/pynq_z2
VIV=/opt/Xilinx/2026.1/2026.1/Vivado/bin/vivado
$VIV -mode batch -source build_pynqz2.tcl -tclargs 111 1   # L R H ultrasonic + LiDAR (default)
$VIV -mode batch -source build_pynqz2.tcl -tclargs 111 0   # 3 ultrasonic, NO LiDAR
$VIV -mode batch -source build_pynqz2.tcl -tclargs 011 0   # LEFT + RIGHT only, no LiDAR
```

The first argument is the HEAD, RIGHT, LEFT bits. A channel that is not fitted can never raise the "check device" fault.

Each build writes these to `out/`:
- the timing report (must say *All user specified timing constraints are met*);
- the utilisation and power reports;
- `build_info.txt`.

## 3. Load the bitstream into the PYNQ-Z2

**3a. From the laptop over USB-JTAG** (quickest; use this for the bench tests):
1. Connect the micro-USB cable to the PROG/UART port and switch the board on.
2. Run:
   ```bash
   $VIV -mode batch -source program_pynqz2.tcl
   ```
3. **Check:** LD5 blinks green at 1 Hz. That means the 125 MHz clock is running, the MMCM has locked and the island is alive.

If LD5 does not blink with the boot jumper on JTAG, the board clock may need the board booted:
1. Put the PYNQ image SD card in.
2. Set the boot jumper to SD.
3. Power on, wait about 1 min, and program again.

**3b. Stand-alone at power-up** (for the wearable demo, no laptop):
1. Boot the PYNQ image from SD.
2. Copy the bitstream across: `scp out/visionaid_pynqz2.bit xilinx@pynq:/home/xilinx/`
3. Add this to `/boot/boot.py` (PYNQ runs it at every start-up):
   ```python
   from pynq import Bitstream
   Bitstream('/home/xilinx/visionaid_pynqz2.bit').download()
   ```
   On images without that API, use this instead:
   ```python
   import subprocess
   subprocess.run(['fpgautil', '-b', '/home/xilinx/visionaid_pynqz2.bit'])
   ```
4. Power-cycle and check that LD5 blinks.

**What you should see right after loading (no Pi connected yet):**
- LD4 red on: "AI offline", because there is no heartbeat yet, plus 2 chirps from the buzzer.
- Any sensor not connected → LD3 on + 3 beeps every 5 s (sensor fault).
- A hand within 1 m of the LEFT sensor → LD0 + left motor continuous; 1–2 m → 5 Hz pulses; 2–3 m → 2 Hz.

**Record a 10 s phone video of this.** It shows the safety island working **with no Pi at all**, which is the core claim.

---

## 4. Raspberry Pi 5 setup (once)

1. Flash **Raspberry Pi OS 64-bit** with Raspberry Pi Imager. Set the username, Wi-Fi and SSH there.
2. Copy this repository to `~/visionaid`, and the models from the laptop:
   ```bash
   # on the laptop
   rsync -av --exclude tools "<repo>/" pi@<pi-ip>:~/visionaid/
   scp tools/models/* pi@<pi-ip>:~/visionaid/design/pi/models/
   ```
3. Run the setup script, then reboot:
   ```bash
   cd ~/visionaid/design/pi && bash setup_pi5.sh && sudo reboot
   ```
4. Check the camera with `rpicam-hello -t 3000`.
5. Check the IMU with `i2cdetect -y 1`; it should show `68`.

## 5. Bring-up tests (in this order; each one takes a few minutes)

| # | Test | Command / action | Pass when |
|---|---|---|---|
| B1 | UART link | `~/visionaid-venv/bin/python tools/fpga_monitor.py` | ~50 frames/s, `bad 0`, distances change when you move your hand |
| B2 | Every sensor | Hand in front of L, R, H one at a time | Only that channel changes; the matching motor runs |
| B3 | Fault | Pull one ECHO wire | `FAULT-x` flag, LD3, 3 beeps / 5 s; plug it back in → clears |
| B4 | Heartbeat | `bash run_live.sh` | "VisionAid ready." spoken; LD4 red goes **off** |
| B5 | AI offline | Ctrl-C the app (or pull the Pi's power) | 2 chirps within ~0.75 s; **motors still respond to obstacles** |
| B6 | Object naming | Run the app; a person walks up to ~2 m in front | "person, ahead, 2.0 metres" |
| B7 | Reading | Hold a printed sign in front of the camera, press READ | The text is read aloud |
| B8 | Hindi | Press MODE | "हिंदी।"; object names now in Hindi |

## 6. Measurements for the Stage 3 deck (keep every output file)

| Test | Command | Gives the deck |
|---|---|---|
| **T1 range accuracy** | `python tools/range_test.py --channel left` (repeat for right and head). Use a tape and a flat board at 0.3–3 m. | Measured error and spread vs distance (plot is saved) |
| **T2 echo → motor latency** | `python tools/latency_probe.py echo --events 30` (wiring 1f). If you have a logic analyser, also capture JA1 + JA2 and take a screenshot. | Measured latency vs the ≤ 1 ms target (simulated: 136 ns) |
| **T3 watchdog** | Stop the app, then `python tools/latency_probe.py watchdog --trials 5` | Measured "AI offline" detection time (design: 750 ms) |
| **T4 AI timings on the Pi 5** | `bash run_live.sh --pothole --duration 600` while walking around campus; then `python tools/summarize_run.py logs/<run>` | Detection ms, "object enters 3 m → name spoken" latency, OCR read-out time: **real Pi 5 numbers** that replace the laptop numbers |
| **T5 Pi 5 benchmark** | `VISIONAID_MODELS=models ~/visionaid-venv/bin/python bench.py` | Same benchmark as Stage 2, now on the Pi 5 (direct comparison) |
| **T6 power** | USB meter on each power-bank output, 5 min idle + 5 min walking | Measured W → runtime on your bank (replaces the calculated 4.3 h) |
| **T7 drop-off** (LiDAR only) | Walk towards a staircase top 10 times; tape marks on the floor | Distance at which the alert fired (target ≥ 1.0 m) |
| **T8 blindfold walk** (team, with a spotter) | 15 m corridor, 4 cardboard obstacles at head/waist height, 5 runs cane-only vs 5 runs cane + VisionAid | Collisions per run; **label it "team self-test, sighted participants blindfolded", not a user study** |

## 7. Video (≤ 2 min 30 s): shot list

| Time | Shot |
|---|---|
| 0:00–0:15 | The problem: a cane sweeping the floor while the head hits a low branch or signboard (re-enacted). One line of on-screen text: "13 % of blind travellers hit their head at least monthly (Manduchi 2011)". |
| 0:15–0:35 | The prototype on a teammate's chest; name the parts on screen: PYNQ-Z2 safety island, Pi 5 + camera, 3 sensors, 2 motors. |
| 0:35–1:05 | **Safety island alone:** the Pi switched off. A hand comes closer and the motor pulse rate rises (use a close-up, or an LED + sound). Pull a sensor wire → "check device" beeps. |
| 1:05–1:35 | **AI path:** walking, "person, left, 1.6 metres" through the headset; press READ at a sign → it is read aloud; MODE → Hindi. |
| 1:35–1:55 | **Fault isolation:** pull the Pi's power mid-walk → 2 chirps, and the motors still warn. |
| 1:55–2:15 | Measured numbers on screen (from T1–T6). |
| 2:15–2:30 | What is next: PCB carrier + compact board, a user trial with an O&M instructor after ethics approval. Team names. |

Film in landscape with phone audio on, and screen-record the terminal for the numbers.

---

## 8. If the PYNQ-Z2 bring-up fails: UNO Q backup

`firmware/unoq_safety_island/`:
- the same decisions (a port of the RTL, unit-tested on the PC: `cd firmware/unoq_safety_island/test && g++ -std=c++17 -I.. test_logic.cpp && ./a.out`);
- the same Pi protocol, so the Pi software is unchanged;
- no LiDAR.

The wiring is in the comment at the top of the `.ino` file. Open it in Arduino App Lab, or run:

```bash
arduino-cli compile -b arduino:zephyr:unoq
```

If you use it, say so in the deck: "safety island on a microcontroller (backup); FPGA version …".

---

## 9. Sensor brackets (3D print, if a printer is available)

`design/cad/outputs/stage3_brackets/` contains the STL files.
- **Generator:** `design/cad/scripts/build_sensor_brackets.py`.
- **Angle check:** the face angles were measured back from the geometry: 25.0° and 15.0°.

| Part | Qty | Mount |
|---|---|---|
| `bracket_head_pitch25.stl` | 1 | thin edge **down**; the face tilts 25° up |
| `bracket_side_yaw15.stl` | 2 (mirror one in the slicer) | thin edge towards the chest centre; the faces turn 15° outwards |
| `bracket_lidar_pitch35.stl` | 1 (only with a TF-Luna) | thin edge **up**; the beam tilts 35° down |

**Printing:** flat on the back, no supports, PETG or PLA, 4 walls. Print time is about 25 min each.

**Fitting:**
- Stick each sensor on with 3 mm double-sided foam tape; it clears the parts on the back of the HC-SR04.
- Strap or screw the bracket to the chest board through its slotted tabs.

No printer? Cut wedges from foam board at the same angles and check them with a phone protractor app.

## 10. UNO Q test rig (do this right after the PYNQ bring-up, before the field tests)

`firmware/unoq_test_rig/` turns the UNO Q into a **fake LEFT sensor with a perfect echo**. It does two things:
- returns echo pulses of exactly known width, so the FPGA's distance reading can be checked with no acoustic error (**T1e**);
- times the FPGA's echo-fall → motor-on delay with its own clock: a second, independent instrument for **T2**.

**Wiring:** 3.3 V to 3.3 V, so no divider is needed. **Unplug the real LEFT sensor first.**

| UNO Q | PYNQ-Z2 |
|---|---|
| D2 | D2 (trig L) |
| D3 | D3 (echo L) |
| D4 | Pmod JA2 (motor L on) |
| GND | GND |

**Steps:**
1. Flash `unoq_test_rig.ino` from **Arduino App Lab**. If `Monitor` is not found, add the Bridge library in App Lab.
2. Open the App Lab serial monitor. It prints one line per step and a latency `SUMMARY` each cycle.
3. On the Pi, run `python tools/hil_test.py`. It records one 50 s cycle and saves `results/hil_*.json`.
4. **Expected result, from simulation (`design/fpga/sim/hil_expected.log`):** every distance from 300 to 2900 mm read back exactly (0 mm error).

Any real error beyond about ±1 mm means wiring or noise, not the design. Find it before the field tests.

## 11. From test files to the deck (every evening)

```bash
# 1. copy the Pi's results and run summaries to the laptop
rsync -av pi@<pi-ip>:~/visionaid/design/pi/results/ design/pi/results_pi5/
rsync -av pi@<pi-ip>:~/visionaid/design/pi/logs/    design/pi/results_pi5/logs/
#    (on the Pi first: python tools/summarize_run.py logs/<run>  for each walk you want to use)
# 2. hand-noted numbers: edit design/pi/results_pi5/manual_results.json (power, trials, mass, cost)
# 3. photos: save into ppt/photos_stage3/ with these names (jpg):
#    hero_worn, prototype_labelled, build_wiring, bench_test, field_walk, corridor_trial
# 4. rebuild
tools/pi-env/bin/python design/pi/tools/collect_results.py
node ppt/build_stage3_deck.js
```

Anything not measured yet shows as a **red `[Tn - to measure]`** tag in the deck. The deck is finished when the build prints `0 result fields still empty`, or when the only ones left are tests you consciously skipped (say so on the slide).
