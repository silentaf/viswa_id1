# 13 Dec 2026 (deadline day, 23:59): status

- **No hardware is built yet.** The team has no HC-SR04s confirmed. In hand: UNO Q, USB webcam, mic, an IR sensor, an ultrasonic sensor (model and count unconfirmed). PYNQ-Z2 / Pi 5 were not mentioned today.
- **Deck on the official template:**
  - Built by `ppt/build_stage3_template_deck.js` → `ppt/VisionAid_Stage3_Template_Deck.pptx/.pdf`.
  - 12 pages in the template order.
  - Variant switch: `manual.safety_island_board` (`"UNO Q"` now, or `"PYNQ-Z2"`).
  - New manual fields: test_location, brackets_printed, video_url, bench_video_url, milestones, unit_cost_100_inr, ip_plan, post_award_intent.
  - The old `build_stage3_deck.js` (Stage 2 style) is superseded.
- **UNO Q single-board build:**
  - Firmware `LINK_BRIDGE=1` (RouterBridge, `va_status` / `va_hb` / `va_cmd`).
  - `firmware/unoq_visionaid_app/` (relay `main.py`, TCP 5555, `make_app.sh`, README with wiring + run steps).
  - Laptop AI: `live.py --serial tcp:<board-ip>`.
  - Tested on the laptop only:
    - both builds compile;
    - against `tools/fake_unoq_relay.py`: 289 frames, 0 bad, AI-offline 0.75 s after the app stopped.
  - Not yet run on the board. VitalGuard still needs the user's OK before it is paused.
- **Extension email draft:** `EXTENSION_EMAIL_DRAFT.md` (not sent).

---

# STAGE 3 (prototype), started 6 Dec 2026. Deadline 13 Dec 2026, 23:59.

**Submit:** a deck on the official Stage 3 template, plus a video of at most 2:30, through the Stage 3 form. The template is not in the repo yet; it comes from the 5 Nov email.

**Hardware in hand:** PYNQ-Z2 (safety island), Pi 5 + Pi Camera (AI path), HC-SR04s (count TBC). The Arduino UNO Q is the backup only.

**Done (laptop, not yet on hardware):**
- `design/fpga/pynq_z2/`:
  - same RTL, MMCM 125 → 27 MHz;
  - timing met, WNS +29.5 ns; bitstream built;
  - board-level xsim passes (echo → motor 117 ns).
- `design/pi/visionaid_pi/live.py`: real-time Pi app.
  - Laptop test (sim bytes + webcam): 2000 frames, 0 bad; object named median 75 ms.
- `design/pi/tools/`: monitor, range, latency and summary scripts.
- `firmware/unoq_safety_island/`: backup firmware; host tests pass.
- `hardware/BRINGUP.md`: wiring, tests T1–T8, video shot list. **Start there.**

**Done on the night of 6 Dec (no components needed):**
- **Deck draft:** `ppt/build_stage3_deck.js` → `ppt/VisionAid_Stage3_Prototype_Deck.pptx`, 17 slides in the Stage 2 style.
  - The numbers come from `ppt/stage3_results.json`, made by `design/pi/tools/collect_results.py`.
  - Anything not yet measured shows as a red `[Tn - to measure]` tag.
- **Video script:** `ppt/VIDEO_SCRIPT.md` (2:20 timed, with a shot checklist).
- **Wiring diagram:** `hardware/wiring_pynqz2.png`.
- **Sensor brackets:** STL/STEP in `design/cad/outputs/stage3_brackets/` (25° / 15° / 35°, checked from the geometry).
- **UNO Q test rig:** `firmware/unoq_test_rig/` + `design/pi/tools/hil_test.py`.
  - Expected result from the RTL simulation: 0 mm error from 300 to 2900 mm (`design/fpga/sim/hil_expected.log`).
- **Laptop reference run:** `design/pi/results/laptop_live/`.
- **Blocked by permissions:** arduino-cli download (so neither firmware has been compiled yet; use Arduino App Lab), and git commit/push (waiting for the user).
- **Waiting on the user:** the official Stage 3 template (its content goes onto that template once it arrives).

- **UNO Q test on the real board, 7 Dec ~02:20 IST, BENCH=1, nothing wired: PASSED.**
  - Result: all 3 channels FAULT → CHECK-DEVICE, AI-offline, 49–50 status frames/s.
  - Log: `design/pi/results_pi5/unoq_bench_level1_20261207.log`.
  - Bench app: `firmware/unoq_bench_app/`; it runs the real backup firmware with `BENCH` 1 or 2.
  - Both UNO Q sketches compile with App Lab's arduino-cli (`~/.local/share/arduino_applab_workspace/resources/arduino/arduino-cli/`).
  - **Board sharing:** the board (192.168.0.53 on 7 Dec; find it by MAC 14:b5:cd:10:68:c1) also runs the user's VitalGuard project.
    - Pause VitalGuard only with the user's OK, and always restart it afterwards. That was done on 7 Dec.
  - **Still to do on the UNO Q:** BENCH=2 distance check, which needs a jumper wire from A2 to D3.

**11 Dec 2026 (morning): PYNQ-Z2 bring-up step 3a PASSED.**
- Bitstream loaded over USB-JTAG (`DONE=1`); **LD5 green blinks 1 Hz (confirmed by the user)**. Log: `design/pi/results_pi5/pynq_program_20261211.log`.
- Volatile: reload after every power-off with `vivado -mode batch -source design/fpga/pynq_z2/program_pynqz2.tcl` (~20 s).
- **ESP32 also on hand:** original ESP32 (CP210x, `/dev/ttyUSB0`, MAC EC:90:2E:C5:54:94), boots fine. Not in the plan yet. Possible uses: a USB bridge for the Pmod JB status frames (so B1 can run without the Pi), or the test rig. The ESP32 Arduino core is NOT installed (only downloaded to `~/.arduino15/staging`).
- **UNO Q test-rig wiring, checked against both datasheets** (UNO Q ABX00162 datasheet; PYNQ-Z2 Reference Manual v1.0). Both are 3.3 V, so no divider. 4 male-to-male jumpers:
  - UNO Q D2 → PYNQ AR2 (J4 pin 3, U13);
  - UNO Q D3 → PYNQ AR3 (J4 pin 4, V13);
  - UNO Q D4 → PYNQ Pmod JA **physical pin 2** (manual name "JA1_N", Y19), or the same signal on PYNQ Raspberry Pi header pin 10;
  - GND → GND (J7 pins 2 or 3, or Pmod JA pin 5).
  - UNO Q D3 (PB0) is only 3.6 V-tolerant: never put a 5 V echo on it.
- **Not wired yet.** The user still has to say OK to pause VitalGuard before the test-rig sketch is flashed.

**Next:**
1. Inventory; wiring.
2. ~~Load the bitstream.~~ Done on 11 Dec (reload after a power cycle).
3. Run B1–B8, then T1–T8; keep the logs.
4. Make the deck on the template from the measured numbers.
5. Film the video.

---

# VisionAid: Session Notes (where we are, as of 9 Oct 2026)

**Goal:** Vishwakarma Awards 2026–27 **Stage 2** submission. This is a design-specification PPT on the official template, submitted via the Design Stage Form.
- **Deadline:** 25 Oct 2026, 23:59.
- **Our own target:** submit on 24 Oct.

**Repo:** https://github.com/silentaf/viswa_id1. Push after every change.

## Status right now

**9 Oct: full numbers audit done.** Every deck figure was re-checked against the logs/reports, the citations against their sources, and prices against live listings. Fixes: BOM ₹33,945 (₹3,945 over; Pi 5 / Tang Nano / TF-Luna out of stock), runtime 4.3 h (assumes ~50 % AI duty), latency 136 ns waveform vs ≤ 214 ns testbench bound, Manduchi survey stats, OrCam US$4,250, detection-chart labels. New evidence files: `design/cad/outputs/interference_check_44mm.txt`, `design/electronics/outputs/DRC_ERC_parity_recheck.txt`, `design/pi/results/ocr_word_order_check.txt`. Slide 11 now has the full FPGA/Vivado utilisation table. **New slide 13: pothole detector fine-tuned** (YOLO11n, public CC BY 4.0 data; held-out test P 0.64 / R 0.30 / mAP50 0.37; 26 ms laptop CPU) - `design/pi/training/`, env `tools/train-env` (torch cu128 + ultralytics). Deck = 21 slides. Option open: retrain on a larger dataset (full Roboflow set needs the user's free account). **Next:** user fills IDs + photos, then exports the PDF.

### Done

| Area | Files | Key result |
|---|---|---|
| Plan + corrected proposal | `IMPLEMENTATION_PLAN.md`, `VisionAid_Proposal_v2.md` | 15 changes from Stage 1, with reasons |
| Electronics (KiCad 9) | `design/electronics/` | Carrier board 85×56 mm, ERC 0, DRC 0, parity 0, Gerbers, STEP; Tang Nano 9K 3D model in `3d/` |
| FPGA (Verilog) | `design/fpga/` | Simulation **all pass**; echo → motor 136 ns (waveform), ≤ 214 ns (testbench bound); **real P&R on GW1NR-9: Fmax 67.9 MHz, LUT 17 %, FF 8 %, bitstream `impl/visionaid.fs`**; Vivado xc7z020: WNS +30.2 ns |
| FPGA ↔ Pi cross-check | `design/fpga/tb`, `design/pi` | Python-built command accepted by the Verilog FPGA; Python decodes 192/192 frames |
| Pi software (AI path) | `design/pi/` | YOLOv5n 28 ms/frame, mAP50 0.41 (person: precision 0.85, recall 0.54 overall, 0.82 for people > 96 px); OCR 1.9 % character error; Piper TTS in English and Hindi; end to end 211 ms. **All measured on the laptop (i7-14650HX), NOT a Pi 5.** Event-triggered AI; IMU floor baseline. |
| Analyses | `design/analysis/` | Drop-off warned 1.86 m ahead; sway: 25 false alarms → 0 with IMU; waist-height gap under 1 m (fix: forward sensors −10°, CAD v2); battery 3.1 / **4.3** (~50 % AI duty, assumed) / 7.2 h |
| CAD (FreeCAD) | `design/cad/` | Parametric pod 112×84×48 mm; 0 mm³ interference; FEA v2 worst safety factor 8.7 (all runs ≥ 8.6); 1.5 mm finger-root fillet |
| BOM | `design/bom/VisionAid_BOM_Power.xlsx` | ₹33,945 at 9 Oct quotes, **₹3,945 over the grant**. Pi 5 must be ≤ ₹10,555 to fit; re-quote at order time. |
| Screenshots | `docs/screenshots/` | FreeCAD tree/sketch, KiCad DRC/ERC/3D, GTKWave |
| **PPT** | `ppt/VisionAid_Stage2_Design_Deck.pptx` (20 slides, editable), built by `node ppt/build_deck.js` | Validated and checked visually |

### Pending from the user

1. Application ID + Team ID (slide 1, shown in red).
2. Photos: ID-badge work photo + faculty-guide review (slide 14 placeholders).
3. Their own edits in KiCad/FreeCAD + regular commits until 24 Oct (authenticity).
4. PPT feedback, then export the final PDF (the user does this at the end).

### Open technical items (Stage 3, not now)

- Pi 5 real timings, power and thermal.
- Measure the Tang Nano header spacing with calipers before ordering the PCB.
- CAD v2: forward sensors −10°, weight reduction.
- RISC-V (PicoRV32) + tiny SNN: research extension only.

## How to run things (no root needed; tools live in `tools/`, which is not in git)

- **KiCad:** `tools/kicad.sh kicad design/electronics/VisionAid_Carrier.kicad_pro`. libkicommon is patched so 3D plugins load via `/tmp/vakicad_lib_x86_64gn`.
- **FreeCAD:** `tools/freecad.sh gui|cmd|offscreen <script>`.
- **EDA:** `tools/eda.sh iverilog|vvp|gtkwave|yosys|nextpnr-himbaechel-gowin`.
- **FPGA:**
  - `design/fpga/run_sim.sh` (~10 min)
  - `design/fpga/run_impl.sh` (P&R + bitstream)
  - Vivado: `/opt/Xilinx/2026.1/2026.1/Vivado/bin/vivado -mode batch -source design/fpga/vivado/vivado_crosscheck.tcl`
- **Pi software:**
  - `tools/pi-env/bin/python design/pi/bench.py`
  - `eval_detection.py`
  - `python -m visionaid_pi.app --replay ...`
  - Models live in `/tmp/visionaid-tools/models` (= `tools/models`).
- **Deck:** `node ppt/build_deck.js` (pptxgenjs in `tools/node`). Validate with the pptx skill's `validate.py`, using `tools/freecad-env/bin/python`.
- **Virtual display for GUI screenshots:** `tools/vshot.sh start|grab|xdo|windows` (Xvfb :99).

## User preferences

- Strictly no shortcuts and no faked numbers; label everything as simulated, calculated, measured or cited.
- Work only inside this `submission` folder.
- Keep the PPT editable (PPTX); the PDF comes at the end.
- Keep GitHub updated.
