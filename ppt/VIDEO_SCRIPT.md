# VisionAid: Stage 3 video script (max 2 min 30 s)

**Total target: 2:20** (10 s of margin). The narration is about 330 words, which is roughly 140 words per minute, a calm speaking pace.

**Who narrates:** one teammate records the voice-over separately, in a quiet room, with the phone held 20 cm away. Record each section as its own clip, so a mistake only costs one section.

**Shooting:**
- Landscape, 1080p.
- Natural device sound on: the buzzer and motor buzz are part of the proof.
- Close-ups for the motors: put a small LED in parallel, or film with the motor touching a paper cup so the vibration is audible.

**Rules:**
- Every number on screen must already be in the deck, from a measurement file.
- Nothing is re-enacted as if it were real, **except** the "problem" scene. It gets the on-screen label "re-enactment".

---

| Time | Picture | Narration (voice-over) | On-screen text |
|---|---|---|---|
| **0:00–0:12** | Re-enactment: a teammate walks with a white cane; the cane sweeps the floor; a low signboard or branch is at head height. Cut just before contact. | "A white cane finds what it touches, on the ground. It never touches a signboard at head height." | *Re-enactment* · "13 % of cane users have a head-level accident every month (Manduchi 2011)" |
| **0:12–0:27** | Slow pan over the worn prototype; then the parts close up. | "This is VisionAid, our working prototype. Three ultrasonic sensors look ahead from waist to head height. An FPGA, the safety island, turns every echo into a vibration. A Raspberry Pi 5 with a camera adds speech." | Labels: *HC-SR04 ×3 · PYNQ-Z2 FPGA · Raspberry Pi 5 + camera · motors* |
| **0:27–0:52** | **The Pi is unplugged (show the cable out).** A hand moves towards the left sensor: 3 m, 2 m, 1 m. Close-up of LD0 / the motor: slow pulses, then fast, then continuous. Then the same on the right. | "First, with the AI computer switched off. As my hand comes closer, the pulses get faster, and under one metre the motor stays on. Left sensor, left motor. Right sensor, right motor. The decision is made in FPGA logic, in under a microsecond, with no software in the path." | "Pi switched OFF" · "2 Hz < 3 m · 5 Hz < 2 m · continuous < 1 m" · "echo → motor: [T2 value] measured" |
| **0:52–1:02** | Pull one sensor's echo wire. Buzzer: 3 beeps. LD3 lights. | "If a sensor fails, the device says so instead of staying silent." | "Sensor unplugged → 'check device'" |
| **1:02–1:32** | Plug the Pi in; "VisionAid ready" heard. A walk down a corridor or campus path; a person approaches; the headset audio is mixed in clearly: "person, ahead, 1.6 metres". Press READ at a printed sign → it is read out. Press MODE → Hindi phrase. | "Now the AI path. When something comes within three metres, the camera names it, using the distance from the FPGA. Press READ, and it reads text aloud. MODE switches to Hindi. Everything runs offline on the Pi; no internet, no cloud." | "Object within 3 m → speech: [T4 p95] ms (Pi 5)" · "OCR read-aloud: [T4] s" |
| **1:32–1:47** | Mid-walk, a teammate pulls the Pi's power. Two chirps. The hand or obstacle comes close: the motors still work. | "And if the AI computer crashes or its battery dies? The FPGA notices within a second, chirps twice, and keeps every warning working." | "Pi power pulled → chirp after [T3] ms · alerts continue" |
| **1:47–2:05** | Corridor test: a blindfolded teammate with a spotter and cardboard obstacles at head height. Cane only (a collision) vs cane + VisionAid (stops / steps aside). | "We tested it ourselves: blindfolded teammates, a spotter, obstacles at head height. With the cane alone: [x] collisions per run. With VisionAid: [y]. These are sighted, blindfolded teammates; trials with blind users come next, with an orientation and mobility instructor." | "Team self-test, not a user study" · "[x] → [y] collisions / run" |
| **2:05–2:20** | The results slide (screen recording) → the team holding the prototype, with ID badges visible. | "Every number you saw was measured, and the raw logs are in our repository. Next: a PCB the size of a pocket, and supervised trials. Team SVNIT: VisionAid." | "github.com/silentaf/viswa_id1" · team names |

---

## Shot checklist (tick when filmed)

- [ ] A1 re-enactment: cane + head-level sign (2 takes)
- [ ] A2 slow pan over the worn prototype + 4 part close-ups
- [ ] A3 Pi unplugged: hand approach, left and right (motor close-up, audio on)
- [ ] A4 echo wire pulled → beeps + LD3
- [ ] A5 "VisionAid ready" + walking, person named (record the headset audio: the Pi can also save it, see below)
- [ ] A6 READ at a printed sign; MODE → Hindi
- [ ] A7 Pi power pulled mid-walk → chirp, motors still work
- [ ] A8 corridor test: one cane-only run, one cane + VisionAid run
- [ ] A9 team photo with ID badges + prototype (this is also the deck's Maker Journey photo)
- [ ] Screen recordings:
  - `fpga_monitor.py` running;
  - `latency_probe.py` output;
  - the deck results slides.

## Getting clean device audio

The speech is played through Bluetooth, which a phone camera won't pick up well. For the video:
1. Plug a wired speaker into the Pi 5's USB (or use HDMI audio) during filming.
2. Alternatively, mix in the WAV files. The Pi keeps them: every phrase spoken is cached in `design/pi/speech_cache/`, and `logs/<run>/events.jsonl` says when each one played. So the audio can be laid onto the footage at the right moment in the edit.
3. Say on screen "device audio mixed in" if you do this.

## Edit

Use any editor (CapCut, Shotcut, DaVinci Resolve):
1. Voice-over track + device sound + on-screen text in the deck's navy / green.
2. Fill in the numbers **only from `ppt/stage3_results.json`** once the tests are done.
3. Export 1080p MP4 and check the length is under 2:30.
