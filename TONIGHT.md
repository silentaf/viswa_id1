# VisionAid Stage 3: tonight's run sheet (deadline 14 Dec, 08:00)

All commands run from `submission/`. The UNO Q is on USB and on Wi-Fi at 192.168.0.59.

## 1. Wire (board unplugged)

| Part | UNO Q pin |
|---|---|
| Ultrasonic VCC / GND / TRIG | 5V / GND / D2 |
| Ultrasonic ECHO | ECHO → 1 kΩ → D3, and D3 → 2.2 kΩ → GND |
| LED "left alert" (in place of the motor) | D9 → 220 Ω–1 kΩ → LED (long leg) → GND |
| LED "buzzer" | D8 → resistor → LED → GND |
| "READ" / "MODE" button (a jumper wire is fine) | touch D11 / D12 to GND |

## 2. Load and check

```bash
SENSORS=1 firmware/unoq_visionaid_app/load_board.sh      # 1 = left sensor only (3 = left+right, 7 = all)
firmware/unoq_visionaid_app/board_monitor.sh             # live board status, 1 line/s; Ctrl-C to stop
```

As your hand moves closer, `L=` should go down and the D9 LED should pulse faster. Under 1 m it stays on.

## 3. Measure (writes the deck's numbers automatically)

**T1 range accuracy:** a flat book or cardboard, square to the sensor, distance by tape. Press Enter at each distance.

```bash
tools/pi-env/bin/python design/pi/tools/range_test.py --port tcp:192.168.0.59 --channel left \
    --distances 300 500 1000 1500 2000 2500 3000 --outdir design/pi/results_pi5
```

**T2 echo → alert time:** shown on `board_monitor.sh` as `echo->motor_us max=… mean=…`. Run the monitor for 60 s with a hand in front of the sensor.

**T4 AI timing + dashboard recording (for the video):**

```bash
design/pi/run_demo.sh            # window: camera + boxes + sensor bars + spoken phrases; q to stop
```

Walk towards the sensor; a person within 3 m gets named. Touch D11 to GND for READ (hold up a printed sign), and D12 to GND for Hindi. Let it run 5–10 min.

**Weigh** the board + sensor + power bank, and type the grams into `design/pi/results_pi5/manual_results.json` (`mass_g`).

## 4. Film (phone, landscape, 1080p)

Put the clips in `video/clips/` with these names:

| File | Shot | Max |
|---|---|---|
| `01_problem` | re-enactment: cane sweeps the floor, sign at head height | 12 s |
| `02_prototype` | slow pan over the prototype, parts close up | 15 s |
| `03_safety` | **laptop app OFF**: hand approaches, LED pulses faster, continuous < 1 m | 25 s |
| `04_fault` | pull the ECHO wire → buzzer LED flashes "check device" | 10 s |
| `05_ai` | the dashboard MP4 from `video/clips/dashboard_*.mp4` (rename it), or a phone video of the screen | 35 s |
| `06_ai_offline` | press q in the dashboard mid-demo → AI-offline flash, the left LED still reacts to the hand | 15 s |
| `07_team` | all three of you with the prototype + ID cards | 8 s |

Build the video (adds title cards and checks it is ≤ 2:30):

```bash
tools/pi-env/bin/python video/make_video.py      # → video/VisionAid_Stage3_Video.mp4
```

## 5. Photos for the deck → `ppt/photos_stage3/`

`bench_test.jpg`, `build_wiring.jpg`, `build_circuit.jpg`, `team_lab.jpg` (with ID cards), `video_thumb.jpg`

## 6. Send Claude

- the video link (YouTube unlisted, or a public Drive link);
- the 30–60 s unedited bench clip link;
- lab name;
- the grams;
- Slide 9 decisions: 100-unit cost, IP plan, post-award plans.

Claude then rebuilds the deck and exports the PDF.
