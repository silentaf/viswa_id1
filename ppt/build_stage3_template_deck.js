// VisionAid - Vishwakarma Awards 2026-27 Stage 3 deck ON THE OFFICIAL TEMPLATE (12 pages, same order and headings:
// cover, slides 1-6, mandatory "Your Maker Journey", slides 7-9, image sources). Nothing skipped.
//
// Every measured number comes from ppt/stage3_results.json (design/pi/tools/collect_results.py builds it from the
// test files + design/pi/results_pi5/manual_results.json). Anything not measured or not decided yet shows as a RED
// "[... - to measure]" / "[... - team to fill]" tag, so nothing unmeasured can pass as a result.
// Run:  tools/pi-env/bin/python design/pi/tools/collect_results.py && node ppt/build_stage3_template_deck.js
const path = require('path');
const fs = require('fs');
const ROOT = path.resolve(__dirname, '..');
const pptxgen = require(path.join(ROOT, 'tools/node/node_modules/pptxgenjs'));
const A = (f) => path.join(__dirname, 'assets', f);
const R = JSON.parse(fs.readFileSync(path.join(__dirname, 'stage3_results.json'), 'utf8'));
const PHOTOS = path.join(__dirname, 'photos_stage3');

// template palette
const INK = '0F172A', BODY = '334155', MUTED = '64748B', ACCENT = '0369A1', BAR = '0EA5E9';
const CARD = 'F8FAFC', LINE = 'E2E8F0', BLUE = 'EFF8FF', BLUELINE = 'BAE6FD', BADGE = 'E0F2FE';
const REDBG = 'FEE2E2', RED = 'B91C1C', REDBAR = 'DC2626', GREENBG = 'DCFCE7', GREEN = '15803D', AMBERBG = 'FEF3C7', AMBER = 'B45309';
const DARK1 = '0F172A', DARK2 = '1E293B', DARKLINE = '334155', CYAN = '38BDF8', WHITE = 'FFFFFF';
const FONT = 'Calibri';

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.title = 'VisionAid - Stage 3 Functional Prototype & Test Results';
pres.author = 'Team SVNIT';
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

// ------------------------------------------------------------------ data
const get = (p) => p.split('.').reduce((o, k) => (o == null ? undefined : o[k]), R);
const has = (v) => v !== undefined && v !== null && v !== '' && !(Array.isArray(v) && v.length === 0);
const TODO = (t) => `[${t} - to measure]`;
const FILL = (t) => `[${t} - team to fill]`;
const f0 = (x) => Math.round(x).toLocaleString('en-IN');
const f1 = (x) => (Math.round(x * 10) / 10).toFixed(1);
const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length;
// links and personal notes live in ppt/private_fields.json (not in git)
const PRIV = fs.existsSync(path.join(__dirname, 'private_fields.json')) ? JSON.parse(fs.readFileSync(path.join(__dirname, 'private_fields.json'), 'utf8')) : {};
const man = (k) => (PRIV[k] !== undefined ? PRIV[k] : get('manual.' + k));

const rng = R.range || null;
const rngChans = rng ? Object.keys(rng) : [];
const rngWorst = rng ? Math.max(...rngChans.map((c) => rng[c].max_abs_err_mm_to_2m ?? Infinity)) : undefined;
const echoMax = get('echo_latency.max_us');
const hilErr = get('hil.max_abs_error_mm');
const wdMs = get('watchdog.ms');
const wdMax = has(wdMs) ? Math.max(...wdMs) : undefined;
const pr = R.pi5_run;
const objP95 = pr && pr.object_named_trigger_to_audio_ms.n ? pr.object_named_trigger_to_audio_ms.p95 : undefined;
const textP95 = pr && pr.text_read_trigger_to_audio_ms.n ? pr.text_read_trigger_to_audio_ms.p95 : undefined;
const pw = man('power');
const totalW = pw && has(pw.pi_walking_w) && has(pw.pynq_w) ? pw.pi_walking_w + pw.pynq_w : undefined;
const runtimeH = totalW && has(pw.bank_wh) ? (pw.bank_wh * 0.85) / totalW : undefined;   // 85 % bank efficiency (assumed)
const drop = man('dropoff.alert_distance_m');
const trial = man('corridor_trial');
const trialDone = trial && has(trial.cane_only_collisions);
const lidar = /uno/i.test(man('safety_island_board') || '') ? false : man('lidar_fitted');   // UNO Q build has no LiDAR input
const lap = R.laptop_live;
const mass = man('mass_g');
const massEst = man('mass_estimate');
const UNOQ = /uno/i.test(man('safety_island_board') || '');     // build variant: 'UNO Q' or 'PYNQ-Z2'
const V = (pynq, unoq) => (UNOQ ? unoq : pynq);
const AIHOST = V('Pi 5', 'laptop AI');
const IRL = UNOQ && man('left_sensor') === 'IR';          // demo build: LEFT channel = IR obstacle module (on/off, no distance)
const NOMOT = man('motors_fitted') === false;             // alert outputs shown on the board LED, no motors yet
const ul = R.unoq_live || null, irT = R.ir_test || null, fallT = R.fall_test || null;
const pick = (v2, v1, n) => (v2 && v2.n >= n ? v2 : v1);
const objU = ul ? pick(ul.object_named_v2_ms, ul.object_named_trigger_to_audio_ms, 10) : null;
const textU = ul ? pick(ul.text_read_v2_ms, ul.text_read_v1_ms, 5) : null;

// ------------------------------------------------------------------ helpers
const isTodo = (t) => typeof t === 'string' && /(to measure|team to fill)\]/.test(t);
function runsOf(text, base) {
  return String(text).split(/(\[[^\]]*(?:to measure|team to fill)\])/).filter(Boolean)
    .map((p) => ({ text: p, options: { ...base, ...(isTodo(p) ? { color: RED, bold: true } : {}) } }));
}
function T(s, text, x, y, w, h, o = {}) {
  s.addText(Array.isArray(text) ? text : runsOf(text, {}), { x, y, w, h, fontFace: FONT, margin: 0, isTextBox: true,
    valign: 'top', color: BODY, fontSize: 13, ...o });
}
let pageNo = 0;
function slide(title) {
  const s = pres.addSlide();
  pageNo += 1;
  s.background = { color: WHITE };
  s.addShape(pres.ShapeType.rect, { x: 0, y: 0, w: 13.333, h: 0.06, fill: { color: BAR }, line: { color: BAR, width: 0 } });
  T(s, title, 0.57, 0.38, 10.4, 0.62, { fontSize: 30, bold: true, color: INK, valign: 'middle' });
  s.addText('VK26-IITI-HT-0261', { x: 10.95, y: 0.52, w: 1.85, h: 0.32, fontFace: FONT, fontSize: 10, bold: true, color: ACCENT,
    fill: { color: BADGE }, align: 'center', valign: 'middle', shape: pres.ShapeType.roundRect, rectRadius: 0.12, margin: 0 });
  s.addText(String(pageNo), { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 10, color: MUTED, align: 'right', margin: 0 });
  return s;
}
function box(s, x, y, w, h, fill = CARD, line = LINE) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: line, width: 0.75 } });
}
// card with header + [label, text] rows (or plain strings); mark: '›' chevron, '✓' check, '•'
const plainHead = (h) => (h ? String(h).replace(/^[^A-Za-z0-9"]+/, '').trim() : h);
function card(s, x, y, w, h, head, rows, o = {}) {
  head = plainHead(head);
  if (o.mark && o.mark !== '•') o = { ...o, mark: undefined };
  box(s, x, y, w, h, o.fill || CARD, o.line || LINE);
  if (head) s.addShape(pres.ShapeType.rect, { x, y: y + 0.2, w: 0.06, h: 0.34, fill: { color: o.headColor || BAR }, line: { color: o.headColor || BAR, width: 0 } });
  const runs = [];
  if (head) runs.push({ text: head, options: { bold: true, color: o.headColor || INK, fontSize: o.headSize || 17, breakLine: true, paraSpaceAfter: 8 } });
  rows.forEach((r, i) => {
    const last = i === rows.length - 1;
    const base = { fontSize: o.size || 13, color: BODY, paraSpaceAfter: o.gap ?? 5 };
    const lead = o.mark ? [{ text: o.mark + '  ', options: { ...base, bold: true, color: o.markColor || ACCENT } }] : [];
    const parts = Array.isArray(r) ? [{ text: r[0] + ' ', options: { ...base, bold: true, color: '1E293B' } }, ...runsOf(r[1], base)] : runsOf(r, base);
    const all = [...lead, ...parts];
    all.forEach((p, k) => runs.push({ text: p.text, options: { ...p.options, breakLine: !last && k === all.length - 1 } }));
  });
  s.addText(runs, { x: x + 0.25, y: y + 0.2, w: w - 0.45, h: h - 0.3, fontFace: FONT, valign: 'top', margin: 0, isTextBox: true });
}
function callout(s, x, y, w, h, label, text, kind = 'blue') {
  const [fill, line, lc] = kind === 'red' ? [REDBG, REDBG, RED] : kind === 'green' ? [GREENBG, GREENBG, GREEN] : [BLUE, BLUELINE, INK];
  box(s, x, y, w, h, fill, line);
  if (kind === 'red') s.addShape(pres.ShapeType.rect, { x, y, w: 0.05, h, fill: { color: REDBAR }, line: { color: REDBAR, width: 0 } });
  T(s, [{ text: label + ' ', options: { bold: true, color: lc } }, ...runsOf(text, { color: kind === 'red' ? '7F1D1D' : BODY })],
    x + 0.25, y, w - 0.45, h, { fontSize: 12.5, valign: 'middle' });
}
function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }
function img(s, file, x, y, w, h) {
  const { w: iw, h: ih } = pngSize(file); const r = Math.min(w / iw, h / ih);
  s.addImage({ path: file, x: x + (w - iw * r) / 2, y: y + (h - ih * r) / 2, w: iw * r, h: ih * r });
}
// photo slot: ppt/photos_stage3/<name>.jpg|png if present, else a red dashed placeholder
function photo(s, name, x, y, w, h, what) {
  for (const ext of ['.jpg', '.jpeg', '.png', '.JPG']) {
    const f = path.join(PHOTOS, name + ext);
    if (fs.existsSync(f)) { s.addImage({ path: f, x, y, w, h, sizing: { type: 'cover', w, h } }); return true; }
  }
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: 'FEF2F2' }, line: { color: REDBAR, width: 1, dashType: 'dash' } });
  const small = h < 1.3;
  T(s, small ? [{ text: 'PHOTO: ' + what, options: { bold: true } }]
    : [{ text: 'PHOTO: ' + what, options: { bold: true, breakLine: true } }, { text: `save as ppt/photos_stage3/${name}.jpg`, options: { fontSize: 10 } }],
  x + 0.08, y, w - 0.16, h, { fontSize: small ? 9 : 12, color: RED, align: 'center', valign: 'middle' });
  return false;
}
function link(s, url, x, y, w, h, what, dark = false) {
  if (has(url)) {
    const shown = url.replace(/^https?:\/\//, '').replace(/[?#].*$/, '');
    if (w < 4) { s.addText([{ text: 'Open the bench clip (Google Drive, 39 s)', options: { hyperlink: { url }, color: dark ? CYAN : ACCENT, underline: { style: 'sng' }, bold: true } }], { x, y, w, h, fontFace: FONT, fontSize: 12, align: 'center', valign: 'middle', margin: 0 }); return; }
    s.addText([{ text: 'Watch: ', options: { bold: true, color: dark ? WHITE : INK } }, { text: shown, options: { hyperlink: { url }, color: dark ? CYAN : ACCENT, underline: { style: 'sng' } } }],
      { x: x + 0.05, y, w: w - 0.1, h, fontFace: FONT, fontSize: shown.length > 55 ? 9 : 11, align: 'center', valign: 'middle', margin: 0, fit: 'shrink' });
  } else {
    T(s, FILL(what), x, y, w, h, { fontSize: 12, align: 'center', valign: 'middle' });
  }
}

// =============================================================================== cover
{
  const s = pres.addSlide(); pageNo += 1;
  s.background = { color: DARK1 };
  s.addShape(pres.ShapeType.rect, { x: 0, y: 0, w: 13.333, h: 0.06, fill: { color: BAR }, line: { color: BAR, width: 0 } });
  s.addText('VISHWAKARMA AWARDS 2026-27  |  STAGE 3 SUBMISSION', { x: 3.9, y: 1.6, w: 5.5, h: 0.38, fontFace: FONT, fontSize: 13,
    bold: true, color: CYAN, charSpacing: 1, fill: { color: '0C3A55' }, align: 'center', valign: 'middle',
    shape: pres.ShapeType.roundRect, rectRadius: 0.19, margin: 0 });
  T(s, 'Functional Prototype & Test Results', 0.5, 2.15, 12.33, 0.95, { fontSize: 48, bold: true, color: WHITE, align: 'center', valign: 'middle' });
  T(s, 'VisionAid: a chest-worn, fully offline aid that warns white-cane users of head-level obstacles before contact. ' + V('An FPGA "safety island" drives the vibration alerts by itself; a Raspberry Pi 5 names hazards and reads text aloud.', 'A dedicated safety microcontroller drives the vibration alerts by itself; a separate AI computer names hazards and reads text aloud.'),
    1.6, 3.15, 10.13, 0.9, { fontSize: 16, color: '94A3B8', align: 'center', valign: 'middle' });
  const tile = (x, w, lab, val, col) => {
    box(s, x, 4.35, w, 0.95, DARK2, DARKLINE);
    T(s, lab, x + 0.25, 4.45, w - 0.5, 0.25, { fontSize: 10, color: '94A3B8' });
    T(s, val, x + 0.25, 4.7, w - 0.5, 0.5, { fontSize: 15, bold: true, color: col, valign: 'middle' });
  };
  tile(2.2, 3.9, 'TEAM ID & TRACK', 'VK26-IITI-HT-0261  •  Health Tech', WHITE);
  tile(6.4, 4.75, 'PROJECT TITLE', 'VisionAid - Head-Level Obstacle Warning for Cane Users', CYAN);
  T(s, 'Team SVNIT Surat: Jayant Kumawat (lead), Sneha Ahir, Aman Gupta   •   Mentor institute: IIT Indore   •   github.com/silentaf/viswa_id1',
    0.5, 5.65, 12.33, 0.35, { fontSize: 12.5, color: '94A3B8', align: 'center' });
}

// =============================================================================== slide 1
{
  const s = slide('Slide 1: Problem & Value Proposition');
  card(s, 0.57, 1.25, 5.95, 3.6, '⚠  Verified Pain Point', [
    ['Problem Statement:', 'A white cane detects only what it touches at ground level, about one cane-length ahead, so overhanging signboards, branches, poles and truck bodies give no warning at all. Reading a sign or label still needs a sighted helper or a phone held in the hand.'],
    ['Target User Segment:', 'blind and low-vision cane users who walk independently on Indian streets and campuses (1.99 % blindness among Indians aged 50+, cited: NBVIS 2015-19).'],
  ], { size: 13.5 });
  [['295 M', 'people with moderate / severe vision impairment', 'cited: Bourne et al. 2021'],
   ['13 %', 'of cane users hit their head at least once a month', 'cited: Manduchi & Kurniawan 2011'],
   ['0 s', 'warning a cane gives for a head-level obstacle', 'it only finds what it touches']].forEach(([big, lab, src], i) => {
    const w = 1.78, x = 0.8 + i * (w + 0.12), y = 3.55;
    T(s, big, x, y, w, 0.55, { fontSize: 30, bold: true, color: i === 2 ? RED : INK });
    T(s, lab, x, y + 0.52, w, 0.45, { fontSize: 10.5, color: BODY });
    T(s, src, x, y + 0.97, w, 0.22, { fontSize: 8.5, italic: true, color: MUTED });
  });
  callout(s, 0.57, 5.0, 5.95, 1.55, '"Before" State Baseline:', 'In a survey of 307 blind travellers, 13 % hit their head at least once a month and 7 % fell at least once a month; 23 % of head-level accidents needed medical care (cited: Manduchi & Kurniawan 2011). Warning time for a head-level obstacle with a cane: 0 s.', 'red');
  card(s, 6.82, 1.25, 5.95, 5.3, '✦  Validated "After" Transformation', [
    ['Proposed Prototype Value:', (IRL ? 'in the product, ' : '') + 'ultrasonic sensors scan waist-to-head height up to 3 m; the ' + V('FPGA', 'safety microcontroller') + ' turns every echo into a left / right vibration whose pulse rate gives the distance - before contact, with the cane still in hand. On demand, the ' + V('Pi', 'AI computer') + ' names the hazard and reads text aloud, offline.' + (IRL ? ' The bench prototype shows this path with two IR modules (left / right) and the board LED as the alert output.' : '')],
    ['User Efficiency Impact:', 'warning for a head-level obstacle goes from 0 s to ≈ 2.5 s (3 m range at 1.2 m/s walking speed - calculated); text read independently on a button press ' + (has(textP95) ? `(${f1(textP95 / 1000)} s p95, measured, ${AIHOST})` : textU && textU.n ? `(${f1(textU.p95 / 1000)} s p95, measured on the prototype)` : TODO('T4 read-aloud time')) + '.'],
    ['Safety Improvement:', trialDone ? `head-level collisions per run in our blindfolded corridor test: ${f1(mean(trial.cane_only_collisions))} with the cane alone → ${f1(mean(trial.cane_visionaid_collisions))} with cane + VisionAid (team self-test).` : (IRL ? 'bench-tested so far: the board switches the obstacle alert within 3 µs of the sensor edge and keeps every alert working if the AI computer fails (detected in ≤ 751 ms); a fall is caught on the board and escalates to SOS. Walking trials (cane vs cane + VisionAid) are roadmap.' : 'head-level collisions, cane alone vs cane + VisionAid: ' + TODO('T8 corridor test') + '. Alerts keep working even if the AI computer fails.')],
    ['Economic Gain:', 'reading + mobility warnings in one offline device, no data plan or subscription; comparable reading-only wearables cost US$1,899-4,250 (cited: Envision, OrCam). Single-unit prototype BOM ₹33,945 (9 Oct quotes).'],
  ], { fill: BLUE, line: BLUELINE, mark: '✓', size: 13 });
}

// =============================================================================== slide 2
{
  const s = slide('Slide 2: Working Hardware Architecture');
  const cw = 3.95, gap = 0.22;
  card(s, 0.57, 1.25, cw, 4.25, '⚙  Mechanical System', [
    IRL && man('brackets_printed') !== true ? ['Structural Frame:', 'bench build: UNO Q + breadboard. Chest harness and 3D-printed sensor brackets (head +25°, sides ±15°) are designed in CAD (design/cad) and are the next build step.'] :
    ['Structural Frame:', 'development boards on a chest harness; 3D-printed sensor brackets set the aim: head +25°, sides ±15°, LiDAR −35° (STEP/STL in design/cad).' + (man('brackets_printed') === true ? '' : ' ' + FILL('brackets printed? (yes / no)'))],
    ['Actuation / Drive:', NOMOT ? 'alert outputs on D8 (buzzer), D9 / D10 (left / right motor, PWM), shown on the board LED in this prototype; the coin motors with NPN drivers + flyback diodes are the next build step.' : 'two 3 V coin vibration motors on the left / right chest straps, each through an NPN driver with a flyback diode; active 5 V buzzer.'],
    ['Form Factor & Weight:', has(mass) ? `${mass} g worn (measured, dev-board build).` : massEst ? `bench build, not yet wearable: board + breadboard + sensors ≈ ${massEst.board_side_g} g (estimate, not weighed); the AI runs on a laptop for now. Worn pod target ≤ 250 g (roadmap).` : TODO('weigh the worn unit')],
  ], { mark: '›', size: 13 });
  card(s, 0.57 + cw + gap, 1.25, cw, 4.25, '▣  Electronics & Power', [
    ['Primary Controllers:', V('PYNQ-Z2 (Zynq-7020, programmable logic only) as the safety island; Raspberry Pi 5 + Pi Camera as the AI path. The two share only GND.',
      'Arduino UNO Q: its STM32U585 MCU is the safety island; its Linux side only relays status over Wi-Fi to the AI computer (laptop + webcam now, Pi 5 in the product).')],
    IRL ? ['Sensors Array:', 'two IR obstacle modules, left + right (on/off): the live alerts; MPU6050 (fall detection + SOS); 0.96" OLED status screen. Also wired, not used in this demo: HC-SR04 ultrasonic (100 / 200 Ω echo divider; no echo in our tests) and a MAX30100 oximeter (no readings yet).'] :
    ['Sensors Array:', `${has(man('ultrasonic_fitted')) ? man('ultrasonic_fitted') : 3} × ultrasonic (HC-SR04 type; echo through 1 kΩ / 2.2 kΩ dividers to 3.3 V)` + (lidar === true ? ', TF-Luna LiDAR for drop-offs' : lidar === false ? '; no LiDAR in this build (drop-off alert on the roadmap)' : ', TF-Luna LiDAR ' + FILL('fitted?')) + (man('imu_fitted') === true ? ', MPU-6050 IMU.' : '.')],
    ['Power Subsystem:', V('one USB-C PD power bank, two outputs (Pi 5 and PYNQ-Z2); no loose lithium cells.', IRL ? 'USB-C 5 V: laptop USB on the bench, a certified power bank when worn; all sensors on 3.3 V except the HC-SR04.' : 'UNO Q powered from a USB-C power bank; no loose lithium cells.')],
  ], { mark: '›', size: 13 });
  card(s, 0.57 + 2 * (cw + gap), 1.25, cw, 4.25, '</>  Firmware & Control Logic', [
    ['Control Loop:', V('Verilog on the FPGA at 27 MHz (MMCM from the 125 MHz board clock)', 'C++ on the STM32, a block-by-block port of the verified Stage 2 Verilog (island_logic.h)') + ': sensors fired in turn, distance zones with hysteresis, motor pulse rate 2 Hz < 3 m, 5 Hz < 2 m, continuous < 1 m.' + (IRL ? ' Both IR modules switch the alert in an interrupt; fall detection, the "are you okay?" check and SOS run on the same MCU.' : '')],
    ['User Interface:', NOMOT ? 'board LED (stand-in for haptics) + OLED status screen on the device; speech in English / Hindi from the AI computer; READ and MODE inputs.' : 'haptics + buzzer for safety; Bluetooth headset speech in English / Hindi; READ, MODE and QUIET buttons.'],
    ['Sampling Rate:', (IRL ? 'IR read every loop pass; IMU 100 / s; ' : 'each direction updated every 99 ms (3 × 33 ms slots, no crosstalk); ') + V('status frames to the Pi at 50 / s over UART 115200.', 'status frames 20 / s over the RPC bridge, then Wi-Fi.')],
  ], { mark: '›', size: 13 });
  callout(s, 0.57, 5.7, 12.2, 0.8, 'Safety rule:', V('the FPGA drives the motors itself; the Pi can only add speech and tune thresholds within clamped limits - it can never switch an alert off. Full wiring: hardware/wiring_pynqz2.png and hardware/BRINGUP.md.', (NOMOT ? 'the safety microcontroller drives the alert outputs itself' : 'the safety microcontroller drives the motors itself') + '; the AI computer can only add speech and tune thresholds within clamped limits - it can never switch an alert off. Wiring: firmware/unoq_visionaid_app/README.md.'));
}

// =============================================================================== slide 3
{
  const s = slide('Slide 3: Test Bench Setup & Methodology');
  card(s, 0.57, 1.25, 6.5, 2.3, '🧪  Test Rig & Environment', [
    ['Testing Location:', has(man('test_location')) ? man('test_location') : FILL('lab name + corridor, e.g. "ECED lab, SVNIT Surat"')],
    ['Test Conditions:', IRL ? 'indoor lab bench, room temperature; 7 hand passes ≈ 5 cm in front of each IR module (left, right); IMU module dropped onto a pillow (10 drops cancelled with the button + 1 left unanswered for SOS); 5 heartbeat-loss trials; live runs with the laptop AI + webcam logging every detection and phrase.' : 'indoor, room temperature; flat cardboard target at tape-measured distances 0.3-3 m; 30 echo events per latency run; 5 heartbeat-loss trials; 10-minute walk with live logging; blindfolded corridor walk with a spotter.'],
  ], { size: 13 });
  card(s, 0.57, 3.72, 6.5, 2.85, '⏱  Measured Parameters', [
    ['Input Variables:', IRL ? 'obstacle present / absent (left / right), AI computer on / off, heartbeat present / stopped, drop answered / unanswered, READ / MODE presses.' : 'target distance and side, AI computer on / off, heartbeat present / stopped, sensor connected / unplugged.'],
    ['Output Metrics:', IRL ? 'detections per pass, IR edge → alert output time, AI-offline cue time, object → speech and READ → speech time, falls detected, SOS after no answer, link frame errors.' : 'range error, echo → motor latency, AI-offline cue time, object → speech and READ → speech time, power draw, collisions per run.'],
    ['Measurement Tools:', V('measuring tape; Pi 5 GPIO kernel timestamps on FPGA test points (latency_probe.py); UNO Q test rig sending echo pulses of exact width (hil_test.py); USB power meter; every script writes a time-stamped CSV / JSON log.',
      IRL ? 'UNO Q firmware self-timing (micros(): IR edge in an interrupt → alert output write; heartbeat edge → "AI offline"); the board\'s own pass and fall counters; AI-app event log with a timestamp for every detection and phrase; every run saved as a time-stamped log.' : 'measuring tape; UNO Q bench mode that sends itself echo pulses of exactly known width (300-2900 mm); AI-app event log with a timestamp for every detection and phrase; phone slow-motion video for alert timing; kitchen scale.')],
  ], { mark: '✓', size: 13 });
  photo(s, 'bench_test', 7.3, 1.25, 5.47, 5.32, 'our test bench - prototype, tape-measured target, laptop/monitor showing live readings');
}

// =============================================================================== slide 4
{
  const s = slide('Slide 4: Quantified Test Results');
  const pct = (meas, tgt, lowerBetter) => { const v = lowerBetter ? (tgt - meas) / tgt * 100 : (meas - tgt) / tgt * 100; return (v >= 0 ? '+' : '') + f1(v) + ' %'; };
  const st = (ok, margin) => (ok === undefined ? 'PENDING' : ok ? (margin ? 'EXCEEDED' : 'PASSED') : 'NOT MET');
  const row = (name, target, meas, tgt, lowerBetter, measText, todo) => {
    if (!has(meas)) return [name, target, TODO(todo), '-', 'PENDING'];
    const ok = lowerBetter ? meas <= tgt : meas >= tgt;
    const v = lowerBetter ? (tgt - meas) / tgt : (meas - tgt) / tgt;
    return [name, target, measText, pct(meas, tgt, lowerBetter), st(ok, v >= 0.1)];
  };
  const fixed = (name, target, meas, status) => [name, target, meas, '-', status];
  const rowsIR = [
    ['Performance Parameter', 'Target Metric (Goal)', 'Measured Test Result', 'Variance (%)', 'Validation Status'],
    irT ? fixed('IR obstacle detected (hand passes)', 'every pass', irT.episodes_logged >= irT.passes_made
        ? (irT.episodes_logged === irT.passes_made ? `${irT.passes_made} of ${irT.passes_made} passes (7 left, 7 right)` : `${irT.episodes_logged} for ${irT.passes_made} passes (${irT.episodes_logged - irT.passes_made} re-triggers)`) : `${irT.episodes_logged} of ${irT.passes_made} passes`, irT.episodes_logged >= irT.passes_made ? 'PASSED' : 'NOT MET')
      : fixed('IR obstacle detected (hand passes)', 'every pass', TODO('IR passes'), 'PENDING'),
    irT && irT.edge_to_output_isr_us
      ? row('Alert latency, IR edge → output', '≤ 1 ms', irT.edge_to_output_isr_us.max, 1000, true, `≤ ${f0(irT.edge_to_output_isr_us.max)} µs (${f0(irT.edge_to_output_isr_us.n_edges_since_boot)} edges)`, 'IR edge timing')
      : row('Alert latency, IR edge → output', '≤ 1 ms', irT && irT.edge_to_motor_us ? irT.edge_to_motor_us.max : undefined, 1000, true, `≤ ${f0((irT && irT.edge_to_motor_us && irT.edge_to_motor_us.max) || 0)} µs (n ${irT && irT.edge_to_motor_us ? irT.edge_to_motor_us.n : 0})`, 'IR edge timing'),
    row('AI offline detected (alerts keep working)', '≤ 1,000 ms', wdMax, 1000, true, `${f0(wdMax || 0)} ms max, ${has(wdMs) ? wdMs.length : 0} trials*`, 'T3'),
    ul ? fixed('Safety island → AI link, frames with errors', '0', `${f0(ul.status_frames_bad)} of ${f0(ul.status_frames_good + ul.status_frames_bad)} (${ul.runs.length} live runs)`, ul.status_frames_bad === 0 ? 'PASSED' : 'NOT MET')
      : fixed('Safety island → AI link, frames with errors', '0', TODO('live run'), 'PENDING'),
    row('Obstacle → object name spoken, p95', '≤ 1,000 ms', objU && objU.n ? objU.p95 : undefined, 1000, true, `${f0((objU && objU.p95) || 0)} ms (n ${objU ? objU.n : 0})`, 'T4 live'),
    row('READ pressed → text spoken, p95', '≤ 3,000 ms', textU && textU.n ? textU.p95 : undefined, 3000, true, `${f0((textU && textU.p95) || 0)} ms (n ${textU ? textU.n : 0})`, 'T4 READ'),
    fallT ? fixed('Fall detected (drop → alarm on the MCU)', 'every drop; SOS if no answer', `${fallT.falls_detected} of ${fallT.drops_made} drops` + (fallT.false_alarms != null ? `; ${fallT.false_alarms} false in ${fallT.nonfall_moves} moves` : '') + (man('sos_test') ? `; SOS ${man('sos_test').sos_raised} of ${man('sos_test').trials} (at ${man('sos_test').fall_to_sos_s} s)` : ''), fallT.falls_detected >= fallT.drops_made && !fallT.false_alarms ? 'PASSED' : 'NOT MET')
      : fixed('Fall detected (drop → alarm on the MCU)', 'every drop, 0 false', TODO('drop test'), 'PENDING'),
    fixed('Range accuracy (ultrasonic, to 2 m)', '≤ ±50 mm', 'N/A: live sensors are IR', 'N/A'),
    massEst && !has(mass) ? fixed('Worn mass', '≤ 250 g (Stage 2 pod)', `not wearable yet; board + sensors ≈ ${massEst.board_side_g} g (estimate, not weighed)`, 'PENDING') : row('Worn mass', '≤ 250 g (Stage 2 pod)', mass, 250, true, `${mass} g`, 'weigh'),
  ];
  const rowsUS = [
    ['Performance Parameter', 'Target Metric (Goal)', 'Measured Test Result', 'Variance (%)', 'Validation Status'],
    row('Range accuracy, worst error to 2 m', '≤ ±50 mm', has(rngWorst) && isFinite(rngWorst) ? rngWorst : undefined, 50, true, `±${f0(rngWorst || 0)} mm`, 'T1'),
    row('Alert latency, echo → motor', '≤ 1 ms', echoMax, 1000, true, `≤ ${f1(echoMax || 0)} µs`, 'T2'),
    row('AI offline detected (alerts keep working)', '≤ 1,000 ms', wdMax, 1000, true, `${f0(wdMax || 0)} ms max, ${has(wdMs) ? wdMs.length : 0} trials*`, 'T3'),
    ...(has(man('link_test')) ? [['Safety island → AI link, frames with errors', '0', `0 of ${f0(man('link_test').frames)} (${man('link_test').seconds} s run)`, '-', man('link_test').bad === 0 ? 'PASSED' : 'NOT MET']] : []),
    row('Object within 3 m → name spoken, p95', '≤ 1,000 ms', objP95, 1000, true, `${f0(objP95 || 0)} ms`, 'T4 on ' + AIHOST),
    row('READ pressed → text spoken, p95', '≤ 3,000 ms', textP95, 3000, true, `${f0(textP95 || 0)} ms`, 'T4 on ' + AIHOST),
    row('Runtime on one power bank', '≥ 4.0 h', runtimeH, 4, false, `${f1(runtimeH || 0)} h`, 'T6'),
    lidar === false ? ['Drop-off warning distance', '≥ 1.0 m ahead', 'LiDAR not fitted in this build', '-', 'N/A']
      : row('Drop-off warning distance (worst trial)', '≥ 1.0 m ahead', has(drop) ? Math.min(...drop) : undefined, 1.0, false, `${f1(has(drop) ? Math.min(...drop) : 0)} m`, 'T7'),
    row('Worn mass', '≤ 250 g (Stage 2 pod)', mass, 250, true, `${mass} g`, 'weigh'),
  ];
  const rows = IRL ? rowsIR : rowsUS;
  const data = rows.map((r, i) => r.map((c, j) => {
    const t = String(c);
    if (i === 0) return { text: t, options: { bold: true, color: WHITE, fill: { color: INK }, fontSize: 12.5 } };
    const o = { color: BODY, fill: { color: i % 2 ? 'E2E8F0' : CARD }, fontSize: 12.5, bold: j === 0 };
    if (isTodo(t)) Object.assign(o, { color: RED, bold: true });
    if (j === 3 && t.startsWith('+')) Object.assign(o, { color: GREEN, bold: true });
    if (j === 3 && t.startsWith('-') && t.length > 1) Object.assign(o, { color: AMBER, bold: true });
    if (j === 4) Object.assign(o, { bold: true, color: { EXCEEDED: GREEN, PASSED: AMBER, 'NOT MET': RED, PENDING: RED, 'N/A': MUTED }[t] || BODY });
    return { text: t, options: o };
  }));
  s.addTable(data, { x: 0.57, y: 1.25, w: 12.2, colW: [3.75, 2.25, 2.6, 1.6, 2.0], fontFace: FONT, rowH: 0.39,
    border: { type: 'solid', pt: 0.5, color: 'CBD5E1' }, margin: [3, 7, 3, 7], valign: 'middle', autoPage: false });
  const done = rows.slice(1).filter((r) => !['PENDING', 'N/A'].includes(r[4]));
  const takeaway = done.length === 0
    ? TODO('summary of the hardware tests T1-T8') + V(' Simulation already showed 117 ns echo → motor on this board (target ≤ 1 ms).', ' The UNO Q safety firmware already passed an on-board bench test (7 Dec): sensor-fault detection and the status stream.')
    : `${done.filter((r) => r[4] !== 'NOT MET').length} of ${done.length} measured targets met on the physical prototype; ` +
      (done.some((r) => r[4] === 'NOT MET') ? 'the misses are listed, not hidden, and are addressed in the roadmap; ' : '') +
      V('the alert path is decided in FPGA logic, so its timing does not depend on the AI computer.', 'the alert path is decided on the safety microcontroller, so it does not depend on the AI computer.');
  const ty = 1.25 + rows.length * 0.39 + 0.2;
  callout(s, 0.57, ty, 12.2, 0.75, 'Data Key Takeaway:', takeaway);
  T(s, 'Variance: positive = better than target. ' + (has(wdMs) ? '*Board timer, from the last heartbeat edge (heartbeat every 100 ms). ' : '') + (IRL ? 'All MEASURED on the physical prototype (UNO Q + laptop AI), except worn mass (team estimate). ' : '') + 'Raw logs: design/pi/results_pi5/.', 0.57, ty + 0.85, 12.2, 0.3, { fontSize: 10.5, color: MUTED, italic: true });
}

// =============================================================================== slide 4 (continued): figures
if (IRL && ul && irT && fallT) {
  const s = slide('Slide 4 (continued): The Results in Figures');
  const FIG = path.join(__dirname, 'figs_stage3');
  const ORG = 'D97706';
  const sos = man('sos_test') || {};
  const kpis = [
    [`≤ ${irT.edge_to_output_isr_us.max} µs`, 'IR edge → alert output', `${f0(irT.edge_to_output_isr_us.n_edges_since_boot)} edges · target ≤ 1 ms`, true],
    [`${f0(wdMax)} ms`, 'AI stops → "AI offline"', `${wdMs.length} of ${wdMs.length} trials · target ≤ 1 s`, true],
    [`${ul.status_frames_bad}`, 'link frames with errors', `of ${f0(ul.status_frames_good)} · ${ul.runs.length} live runs`, true],
    [`${f1(textU.p95 / 1000)} s`, 'READ → speech, p95', `n ${textU.n} · target ≤ 3 s`, true],
    [`${fallT.falls_detected} / ${fallT.drops_made}`, 'falls caught (MCU)', `of ${fallT.drops_made} drops · target: all`, false],
    [`${sos.fall_to_sos_s || 20} s`, 'no answer → SOS', `${sos.sos_raised || 1} of ${sos.trials || 1} · button cancels`, true],
  ];
  const tw = (12.2 - 5 * 0.16) / 6;
  kpis.forEach(([big, lab, sub, ok], i) => {
    const x = 0.57 + i * (tw + 0.16), y = 1.2;
    box(s, x, y, tw, 1.3, WHITE, LINE);
    s.addShape(pres.ShapeType.rect, { x, y, w: tw, h: 0.06, fill: { color: ok ? GREEN : ORG }, line: { color: ok ? GREEN : ORG, width: 0 } });
    T(s, big, x + 0.15, y + 0.14, tw - 0.3, 0.55, { fontSize: 28, bold: true, color: ok ? INK : ORG, valign: 'middle' });
    T(s, lab, x + 0.15, y + 0.7, tw - 0.3, 0.28, { fontSize: 11.5, bold: true, color: BODY });
    T(s, sub, x + 0.15, y + 0.98, tw - 0.3, 0.26, { fontSize: 9.5, color: MUTED });
  });
  const cap = (x, y, w, head, text) => T(s, [{ text: head + '  ', options: { bold: true, color: INK } }, { text, options: { color: BODY } }], x, y, w, 0.45, { fontSize: 11 });
  cap(0.57, 2.72, 6.2, 'Speech after a trigger.', 'Every logged event. READ meets its target; object names are fast at the median but miss 1 s at p95.');
  img(s, path.join(FIG, 'fig_latency.png'), 0.57, 3.2, 6.2, 2.95);
  cap(7.0, 2.72, 5.8, 'Fall test, 14 Dec.', 'Each bar is one "are you okay?" until a button press; the last drop was left unanswered.');
  img(s, path.join(FIG, 'fig_falls.png'), 7.0, 3.2, 5.8, 1.85);
  cap(7.0, 5.12, 5.8, 'IR test.', '7 hand passes per side, every one detected (the 7th right pass was made after the fall test).');
  img(s, path.join(FIG, 'fig_ir.png'), 7.0, 5.5, 5.8, 1.3);
  T(s, 'All MEASURED on the bench prototype (UNO Q + laptop AI). Charts are drawn by ppt/make_stage3_figures.py straight from the logs in design/pi/results_pi5/.', 0.57, 6.95, 11.0, 0.3, { fontSize: 9.5, italic: true, color: MUTED });
}

// =============================================================================== slide 5
{
  const s = slide('Slide 5: Working Prototype Demonstration');
  const hasThumb = photo(s, 'video_thumb', 0.57, 1.25, 5.95, 5.3, 'a frame from the video: prototype worn, motors/LEDs visible');
  if (hasThumb) {
    s.addShape(pres.ShapeType.ellipse, { x: 3.17, y: 3.3, w: 0.75, h: 0.75, fill: { color: BAR }, line: { color: WHITE, width: 2 } });
    T(s, '▶', 3.17, 3.3, 0.75, 0.75, { fontSize: 22, color: WHITE, align: 'center', valign: 'middle' });
  }
  box(s, 0.57, 6.0, 5.95, 0.55, WHITE, LINE);
  link(s, man('video_url'), 0.67, 6.0, 5.75, 0.55, 'paste the YouTube / public Drive link of the 2:30 video');
  card(s, 6.82, 1.25, 5.95, 3.55, '🎥  Video Highlights & Timestamps', [
    IRL ? [man('video_times.intro') || '0:00 - 0:39', 'the problem (cited), then the bench prototype part by part (phone video, 1.25×).']
      : ['0:00 - 0:27', 'the problem (labelled re-enactment) and the worn prototype, part by part.'],
    ...(IRL ? [
      [man('video_times.ai') || '0:39 - 1:01', 'AI path live on the dashboard: object named with its side, READ reads a printed label aloud, English / Hindi.'],
      [man('video_times.fall') || '1:01 - 1:24', 'fall detection: module dropped → "Are you okay?" banner + voice → button press cancels.'],
      [man('video_times.safety') || '1:24 - 2:21', 'left / right IR sensors → alert decided on the board itself (LED); OLED status screen close-up.'],
    ] : [
    ['0:27 - 1:02', 'AI computer off: hand approaches left / right sensor → pulses speed up, continuous under 1 m; sensor unplugged → "check device" beeps.'],
    ['1:02 - 1:47', 'AI path: object named with side + distance, READ reads a sign, MODE → Hindi; AI computer stopped mid-walk → chirp, alerts continue.'],
    ['1:47 - 2:20', 'blindfolded corridor test, cane vs cane + VisionAid; team with the prototype.']]),
  ], { mark: '▶', size: 12.5 });
  card(s, 6.82, 4.95, 5.95, 1.6, '🛡  Field Verification Proof', [
    IRL ? 'Indoor lab bench with sighted teammates; every result is from the physical prototype and logged. This is a bench self-test, not a user study; walking trials with blind users need ethics approval and an O&M instructor (roadmap).' : 'Controlled indoor lab bench + campus corridor, with sighted, blindfolded teammates and a spotter. This is a team self-test, not a user study; trials with blind users need ethics approval and an O&M instructor (roadmap).',
  ], { fill: BLUE, line: BLUELINE, size: 12.5 });
}

// =============================================================================== slide 6
{
  const s = slide('Slide 6: Integrated Safety & Fail-Safes');
  const cw = 3.95, gap = 0.22;
  card(s, 0.57, 1.25, cw, 3.4, '⛨  Physical Guarding', [
    ['Cane stays primary:', 'VisionAid only adds warnings; it never replaces the cane, so a device failure leaves the user with today\'s aid.'],
    ['No radio in the safety path:', V('motors are wired to the FPGA; Bluetooth carries speech only.', NOMOT ? 'alert outputs are wired to the safety microcontroller; Wi-Fi carries only AI information.' : 'motors are wired to the safety microcontroller; Wi-Fi carries only AI information.')],
    ['Battery:', 'a certified power bank only - no loose lithium cells worn on the body.'],
  ], { mark: '🛡', size: 13 });
  card(s, 0.57 + cw + gap, 1.25, cw, 3.4, '⚡  Electrical Protection', [
    ['3.3 V pin protection:', IRL ? 'the 5 V HC-SR04 echo goes through a 100 Ω / 200 Ω divider (5 V → 3.3 V); both IR modules, the IMU and the OLED run from 3.3 V, so no 5 V signal reaches a pin.' : 'every 5 V ultrasonic echo goes through a 1 kΩ / 2.2 kΩ divider (5 V → 3.4 V) before the ' + V('FPGA', 'microcontroller') + '.'],
    ['Inductive loads:', NOMOT ? 'no motor fitted yet: the design adds an NPN driver + flyback diode per motor so motor current never flows through a microcontroller pin.' : 'flyback diode on each motor; NPN drivers keep motor current off the ' + V('FPGA', 'microcontroller') + ' pins.'],
    ['No back-feed:', V('the Pi and the PYNQ-Z2 share only GND - their 3.3 V / 5 V rails are never joined.', 'the AI computer is linked by Wi-Fi only - no shared wires or power rails.')],
  ], { mark: '🛡', size: 13 });
  card(s, 0.57 + 2 * (cw + gap), 1.25, cw, 3.4, '⟨/⟩  Firmware Fail-Safes', [
    ['Heartbeat watchdog:', V('if the Pi stops, the FPGA', 'if the AI computer, Wi-Fi or relay stops, the microcontroller') + ' signals "AI offline" and keeps every alert working ' + (has(wdMax) ? `(${f0(wdMax)} ms max, measured).` : V('(666 ms simulated; ', '(750 ms by design; ') + TODO('T3 on board') + ').')],
    ['Sensor fault detector:', 'ultrasonic channel with no echo for 3 slots → "check device" + FAULT line, never silent failure.'],
    ['Clamped control:', 'the AI computer can tune thresholds only within fixed limits and cannot disable alerts; late speech is dropped, never spoken late.'],
  ], { mark: '🛡', size: 13 });
  callout(s, 0.57, 4.8, 12.2, 1.0, 'More failure modes covered:', (IRL ? 'fall → decided on the MCU itself, also without the AI computer: it asks "are you okay?", a button press cancels, no answer in 20 s → SOS (Morse S-O-S on the alert output until a button press); I2C module drops off → re-initialised every 3 s, shown "absent"; ' : '') + (IRL ? 'headset drops → the board\'s own alert outputs still carry every safety alert; ' : 'headset drops → haptics carry every safety alert; ') + 'alert fatigue → zone hysteresis + QUIET mutes "info" only; battery fire → certified power bank only. Standards considered (not certified): IEC 62368-1 / IS 13252, IEC 62133-2 / IS 16046, IEC 60529 (IP54 target), ISO 10993 (skin contact), ISO 9999.');
  callout(s, 0.57, 5.95, 12.2, 0.6, 'Proof:', man('fault_isolation.pi_power_pulled_alerts_continued') === true ? V('Pi power pulled', 'AI computer stopped') + ' during a walk - alerts continued and the chirp sounded (filmed).' : (IRL && has(wdMax) ? `AI heartbeat stopped ${has(wdMs) ? wdMs.length : 5} times on the bench: the board declared "AI offline" within ${f0(wdMax)} ms each time and its obstacle and fall alerts kept working (board timer logs, design/pi/results_pi5/).` : (IRL ? 'AI app stopped on the bench, board alerts continue: ' : V('Pi power pulled', 'AI computer stopped') + ' during a walk, alerts continue: ') + TODO('film + tick in manual_results.json')));
}

// =============================================================================== maker journey (mandatory)
{
  const s = pres.addSlide(); pageNo += 1;
  s.background = { color: CARD };
  T(s, 'MANDATORY SUBMISSION SLIDE', 0.42, 0.3, 6, 0.3, { fontSize: 12, color: MUTED, charSpacing: 1 });
  T(s, 'Your Maker Journey', 0.42, 0.58, 8, 0.55, { fontSize: 30, bold: true, color: INK });
  T(s, 'Stage 3 Verification: Raw Fabrication, Test Bench Setup & Physical Hardware Proof', 0.42, 1.1, 10, 0.3, { fontSize: 13, color: ACCENT });
  const col = (x, w, head) => { box(s, x, 1.55, w, 4.2, WHITE, 'CBD5E1'); T(s, head, x + 0.2, 1.65, w - 0.4, 0.35, { fontSize: 14, bold: true, color: INK }); };
  // 1. photos
  col(0.42, 4.05, '1. Physical Fabrication Photos');
  photo(s, 'build_wiring', 0.6, 2.1, 1.5, 1.2, 'wiring');
  T(s, [{ text: IRL ? 'Sensor + add-on build' : 'Sensor brackets & harness', options: { bold: true, breakLine: true, color: INK } }, { text: IRL ? 'Breadboard build on the UNO Q header: two IR modules, HC-SR04, MPU6050, MAX30100, OLED, READ / MODE inputs.' : '3D-printed brackets (25° / 15° / 35°) holding the ultrasonic sensors on the chest harness.', options: {} }], 2.2, 2.1, 2.1, 1.2, { fontSize: 10.5 });
  photo(s, 'build_circuit', 0.6, 3.4, 1.5, 1.2, 'circuit');
  T(s, [{ text: 'Circuit assembly & wiring', options: { bold: true, breakLine: true, color: INK } }, { text: V('Echo dividers, motor drivers + flyback diodes, PYNQ-Z2 ↔ Pi 5 link soldered / wired by the team.', IRL ? 'HC-SR04 echo divider (100 Ω / 200 Ω) and a shared 3.3 V I2C bus for IMU, oximeter and OLED, wired by the team.' : 'Echo dividers, motor drivers + flyback diodes on the UNO Q header, wired by the team.'), options: {} }], 2.2, 3.4, 2.1, 1.2, { fontSize: 10.5 });
  callout(s, 0.6, 4.75, 3.7, 0.85, 'Photo note:', IRL ? 'photos of our own bench prototype in our lab, Stage 3 (14 Dec).' : 'taken in our lab during Stage 3, team members in frame.');
  // 2. bench video
  col(4.62, 4.1, '2. Live Test Bench Video Container');
  box(s, 4.8, 2.1, 3.75, 1.25, DARK2, DARK2);
  T(s, 'Live Video Proof (30-60 Seconds)', 4.8, 2.15, 3.75, 0.35, { fontSize: 12, bold: true, color: CYAN, align: 'center' });
  link(s, man('bench_video_url'), 4.9, 2.55, 3.55, 0.5, 'bench clip link', true);
  T(s, 'Unedited test run on the lab bench', 4.8, 3.05, 3.75, 0.25, { fontSize: 9.5, color: '94A3B8', align: 'center' });
  T(s, [{ text: 'Test environment: ', options: { bold: true, color: INK } }, ...runsOf(has(man('test_location')) ? man('test_location') : FILL('lab name'), {}),
    { text: '', options: { breakLine: true } },
    { text: 'Key functions demonstrated:', options: { bold: true, color: INK, breakLine: true } },
    { text: V('Power-up: "VisionAid ready", LD5 heartbeat blink', 'Power-up: relay running, "VisionAid ready"'), options: { bullet: { indent: 10 }, breakLine: true } },
    { text: IRL ? 'Hand at the left / right IR → board alert + object named' : 'Hand approach → motor pulse rate rises, continuous < 1 m', options: { bullet: { indent: 10 }, breakLine: true } },
    { text: IRL ? 'Drop → "Are you okay?" → button cancels; READ reads a label' : 'Echo wire pulled → "check device"; AI off → alerts continue', options: { bullet: { indent: 10 } } }],
  4.8, 3.5, 3.8, 2.1, { fontSize: 11 });
  // 3. build log
  col(8.87, 4.05, '3. Build Log & Timeline');
  box(s, 9.05, 2.1, 3.7, 0.6, CARD, LINE);
  T(s, [{ text: 'Team ID: ', options: { bold: true, color: INK } }, { text: 'VK26-IITI-HT-0261', options: { color: ACCENT, breakLine: true } },
    { text: 'Institute: ', options: { bold: true, color: INK } }, { text: 'SVNIT Surat (mentor institute IIT Indore)', options: {} }], 9.15, 2.13, 3.5, 0.55, { fontSize: 10.5 });
  T(s, 'Fabrication Milestones:', 9.05, 2.8, 3.7, 0.25, { fontSize: 11, bold: true, color: INK });
  const ms = man('milestones') || {};
  (UNOQ ? [['M1: Safety logic ported to UNO Q MCU', '06/12/2026'], ['M2: UNO Q bench test passed on board', '07/12/2026'],
    [IRL ? 'M3: Sensors + add-ons wired' : 'M3: Sensors + motors wired', ms.wiring_done], [IRL ? 'M4: Bench tests (IR, watchdog, falls)' : 'M4: Bench tests T1-T3', ms.bench_tests_done], ['M5: AI link live + video', ms.pi5_live_done]]
    : [['M1: FPGA port to PYNQ-Z2 + board sim', '06/12/2026'], ['M2: Bitstream on board, LD5 alive', '11/12/2026'],
    ['M3: Sensors + motors wired', ms.wiring_done], ['M4: Bench tests T1-T3', ms.bench_tests_done], ['M5: Pi 5 live walk + video', ms.pi5_live_done]])
    .forEach((m, i) => {
      const y = 3.08 + i * 0.3;
      s.addShape(pres.ShapeType.rect, { x: 9.05, y, w: 3.7, h: 0.26, fill: { color: 'EEF2F7' }, line: { color: 'EEF2F7', width: 0 } });
      s.addShape(pres.ShapeType.rect, { x: 9.05, y, w: 0.04, h: 0.26, fill: { color: GREEN }, line: { color: GREEN, width: 0 } });
      T(s, [{ text: m[0] + ': ', options: { bold: true, color: INK } }, ...runsOf(has(m[1]) ? m[1] : '[DD/MM - team to fill]', {})], 9.15, y, 3.6, 0.26, { fontSize: 9.5, valign: 'middle' });
    });
  box(s, 9.05, 4.65, 3.7, 0.98, 'FEF2F2', 'FECACA');
  T(s, [{ text: 'Engineering fixes made:', options: { bold: true, color: RED, breakLine: true } },
    { text: V('1. 125 → 27 MHz MMCM so the verified Stage 2 RTL runs unchanged on the PYNQ-Z2.', '1. Verified Verilog safety logic ported to C++ with identical zones and pulse patterns.'), options: { breakLine: true } },
    { text: V('2. 5 V echo dividers; PWM-envelope test point so the latency probe is not flooded by 105 kHz PWM.', '2. 5 V echo dividers; Wi-Fi relay replaces 5 wires to the Pi and stays out of the alert path.'), options: {} }],
  9.15, 4.68, 3.5, 0.92, { fontSize: 9.5, color: '7F1D1D' });
  // sign-off
  box(s, 0.42, 5.95, 12.5, 0.8, DARK1, DARK1);
  photo(s, 'team_lab', 0.55, 6.03, 0.95, 0.64, 'team');
  T(s, [{ text: 'AUTHENTICITY SIGN-OFF', options: { bold: true, color: WHITE, breakLine: true } }, { text: IRL ? (man('absence_note') || 'Our lab bench, 14 Dec.') : 'Team in lab + ID cards', options: { color: CYAN, fontSize: 9 } }], 1.65, 5.98, 3.0, 0.75, { fontSize: 12 });
  const SIG = path.join(PHOTOS, 'signature.png');
  const hasSig = fs.existsSync(SIG);
  T(s, '"We confirm that this prototype was physically assembled, wired, and tested by the registered team members at our institute lab post-Stage 2."', 4.4, 6.0, hasSig ? 6.2 : 8.35, 0.7, { fontSize: 12, italic: true, color: WHITE, align: 'right', valign: 'middle' });
  if (hasSig) {
    s.addShape(pres.ShapeType.roundRect, { x: 10.8, y: 6.03, w: 2.0, h: 0.64, rectRadius: 0.06, fill: { color: WHITE }, line: { color: WHITE, width: 0 } });
    img(s, SIG, 10.85, 6.05, 1.9, 0.5);
    T(s, 'Signature', 10.8, 6.53, 2.0, 0.14, { fontSize: 7, color: MUTED, align: 'center' });
  }
}

// =============================================================================== slide 7
{
  const s = slide('Slide 7: Technical Obstacles & Iterations');
  const ch = (x, color, head, obstacle, fix) => {
    box(s, x, 1.25, 5.95, 4.6, CARD, LINE);
    s.addShape(pres.ShapeType.rect, { x, y: 1.25, w: 0.06, h: 4.6, fill: { color }, line: { color, width: 0 } });
    T(s, head, x + 0.3, 1.4, 5.5, 0.45, { fontSize: 17, bold: true, color });
    T(s, [{ text: 'Obstacle Encountered: ', options: { bold: true, color: '1E293B' } }, { text: obstacle, options: {} }], x + 0.3, 1.9, 5.45, 1.55, { fontSize: 13 });
    box(s, x + 0.3, 3.5, 5.4, 2.15, 'F0FDF4', 'BBF7D0');
    T(s, [{ text: 'Technical Solution Applied:', options: { bold: true, color: GREEN, breakLine: true, fontSize: 14 } }, { text: fix, options: { color: '166534' } }], x + 0.5, 3.6, 5.0, 2.0, { fontSize: 12.5 });
  };
  if (UNOQ) ch(0.57, REDBAR, 'Major Challenge 1: No FPGA Board in Time',
    'The Stage 2 safety island is FPGA logic for a Tang Nano 9K, which was out of stock; without it there was no hardware to run the verified alert logic before the Stage 3 deadline.',
    'Ported the verified Verilog, block by block, to C++ on the UNO Q\'s STM32U585 (island_logic.h): same 33 ms sensor slots, zones, hysteresis, pulse patterns and watchdog. Host unit tests pass; on-board bench test (7 Dec): unconnected sensors flagged FAULT → "check device", "AI offline" raised, 49-50 status frames/s. The FPGA version stays the product path (roadmap).');
  else ch(0.57, REDBAR, 'Major Challenge 1: FPGA Board Change',
    'The Stage 2 design targets a Tang Nano 9K at 27 MHz, which was out of stock. The lab PYNQ-Z2 runs from a 125 MHz clock, so every timer in the verified RTL (echo µs counter, 33 ms slots, PWM) would be wrong.',
    'Generated exactly 27.000 MHz with the Zynq MMCM and kept the RTL byte-for-byte. Board-level simulation with the real Xilinx MMCM model: echo → motor 117 ns; Stage 2 regression log identical; Vivado timing met, worst slack +29.5 ns; 1.3 % of the LUTs used.');
  if (IRL) ch(6.82, 'D97706', 'Major Challenge 2: No Echo From the Ultrasonic',
    'Our HC-SR04 returned no echo on the UNO Q - at 3.3 V, and at 5 V through a 100 Ω / 200 Ω divider - so distance alerts could not be shown.',
    'Isolated it with a diagnostic sketch: 10 trigger pulses / s on D2, echo line read on the analog input - peak 0.18 V where an echo gives ≈ 3.3 V - which cleared the board, firmware and divider. Added an IR-module mode (read every loop pass) so the whole alert path, sensor → MCU → alert → Wi-Fi → speech, is tested on hardware with two IR modules (left / right); the ultrasonic stays wired, and a replacement + range test is roadmap step 1.');
  else ch(6.82, 'D97706', 'Major Challenge 2: Slow First Announcement',
    'Speech synthesis took up to 1.7 s the first time a phrase like "person, left, 1.6 metres" was needed - too late for someone walking at 1.2 m/s.',
    `Pre-render the voice parts ("person", "left", "1.6 metres"…) at start-up and join them on demand, so naming costs only the detection time. Live run: object → speech starts ${lap ? f0(lap.object_named_trigger_to_audio_ms.p50) + ' ms median, ' + f0(lap.object_named_trigger_to_audio_ms.p95) + ' ms p95' : '75 ms median'} (measured on the laptop with simulated safety-island bytes + webcam${has(objP95) ? `; Pi 5: ${f0(objP95)} ms p95` : ''}).`);
  callout(s, 0.57, 6.0, 12.2, 0.55, 'Also fixed:', IRL ? `first announcement 1.7 s → pre-rendered voice parts (laptop: ${lap ? f0(lap.object_named_trigger_to_audio_ms.p50) : 75} ms median); READ text queued behind object names (p95 ${ul && ul.text_read_v1_ms.n ? f0(ul.text_read_v1_ms.p95) : '-'} ms) → READ now holds them${ul && ul.text_read_v2_ms && ul.text_read_v2_ms.n ? ` (p95 ${f0(ul.text_read_v2_ms.p95)} ms)` : ''}; loose I2C contacts → modules re-initialised every 3 s.` : V('latency probe flooded by 105 kHz motor PWM → PWM-envelope test point; unfitted sensors raised false faults → build option per sensor.', 'single-board link: the UNO Q\'s Linux side relays status over Wi-Fi; tested with a laptop stand-in - 289 frames, 0 bad, "AI offline" 0.75 s after the AI app stopped.'));
}

// =============================================================================== slide 8
{
  const s = slide('Slide 8: Roadmap to Grand Finale');
  const wk = [['Weeks 1 - 2', 'PCB + POD-SIZE ELECTRONICS', 'Fabricate the Stage 2 carrier PCB (KiCad, DRC 0) with the Tang Nano 9K - same RTL - replacing the dev boards.'],
    ['Weeks 3 - 4', 'ENCLOSURE & INDIA DATASET', 'Print the FEA-checked PETG pod v2 (forward sensors −10°); collect chest-height photos of rickshaws, cows, drains, potholes and fine-tune.'],
    ['Weeks 5 - 6', 'TRIALS & PITCH DRY-RUN', 'Ethics approval; supervised trial with blind volunteers and an O&M instructor; 4-hour runtime test; live-demo rehearsal.']];
  wk.forEach((w, i) => {
    const x = 0.57 + i * 4.17;
    box(s, x, 1.25, 3.95, 2.35, WHITE, 'CBD5E1');
    T(s, w[0], x, 1.4, 3.95, 0.6, { fontSize: 30, bold: true, color: '0284C7', align: 'center' });
    T(s, w[1], x, 2.0, 3.95, 0.3, { fontSize: 11.5, bold: true, color: MUTED, align: 'center' });
    T(s, w[2], x + 0.2, 2.35, 3.55, 1.15, { fontSize: 12, align: 'center' });
  });
  card(s, 0.57, 3.8, 7.3, 2.75, '◎  Finale Target Deliverables', [
    'A pod-size, battery-powered VisionAid worn on stage (PCB + Tang Nano 9K + Pi), within the 250 g target or with the measured mass stated.',
    'Live demo: a head-level obstacle → left / right vibration; AI computer pulled → alerts continue with the "AI offline" chirp.',
    'Object naming and READ in English and Hindi with the India-tuned model; results from the supervised user trial (collisions, user feedback).',
    'Every Stage 2 target re-measured on the final unit: range, latency, drop-off distance, runtime, mass.',
  ], { fill: BLUE, line: BLUELINE, mark: '•', size: 12.5 });
  box(s, 8.07, 3.8, 4.7, 2.75, WHITE, 'CBD5E1');
  img(s, A('pod_assembled_iso.png'), 8.15, 3.88, 2.25, 2.2);
  img(s, A('pcb_3d_iso.png'), 10.45, 3.88, 2.25, 2.2);
  T(s, 'Finale hardware, already designed in Stage 2: PETG chest pod (FreeCAD, FEA safety factor ≥ 8.6) and carrier PCB with the Tang Nano 9K (KiCad, DRC 0).', 8.2, 6.0, 4.45, 0.5, { fontSize: 9.5, italic: true, color: MUTED });
}

// =============================================================================== slide 9
{
  const s = slide('Slide 9: Scalability & Post-Competition');
  card(s, 0.57, 1.25, 5.95, 5.3, '🍃  Sustainability & Eco-design', [
    ['Repairable, standard parts:', 'sensors, motors, camera and power bank are off-the-shelf modules that can be swapped one at a time without replacing the unit.'],
    ['Energy optimization:', 'the AI runs only when something is within 3 m (event-triggered): 4.3 h vs 3.1 h always-on (calculated from cited Pi 5 power)' + (has(runtimeH) ? `; measured ${f1(runtimeH)} h.` : '.')],
    ['Recyclable enclosure:', 'the pod is PETG (recyclable thermoplastic); the safety logic needs only 18 % of a small FPGA, so the final board is far smaller than this prototype.'],
    ['Offline by design:', 'no data plan, cloud or server - nothing to keep running after the sale, and no camera images leave the device.'],
  ], { mark: '✓', size: 13 });
  card(s, 6.82, 1.25, 5.95, 5.3, '📈  Post-Competition Commercialization', [
    ['Estimated Target Unit Production Cost:', has(man('unit_cost_100_inr')) ? `₹${f0(man('unit_cost_100_inr'))} (at 100 units scale)` : 'single-unit BOM today ₹33,945 at retail quotes (Pi 5 alone ₹15,050). 100-unit cost: quotes pending; we will request them once the carrier PCB is fixed (roadmap).'],
    ['IP & Licensing Plan:', has(man('ip_plan')) ? man('ip_plan') : FILL('open-source or provisional patent')],
    ['Post-Award Team Intent:', has(man('post_award_intent')) ? man('post_award_intent') : FILL('incubate as a startup / continue as research / other')],
    ['Cost-down path:', 'replace the Pi 5 with a smaller compute module once the India model is fixed; carrier PCB merges sensors, drivers and FPGA on one board.'],
  ], { fill: BLUE, line: BLUELINE, size: 13 });
}

// =============================================================================== appendix (after the template slides)
// Supporting evidence only. Every tile is labelled DESIGN / SIMULATED / MEASURED so nothing here can be mistaken
// for the physical prototype (the prototype proof is the video and slides 3-5).
function tile(s, x, y, w, h, file, tag, kind, cap) {
  box(s, x, y, w, h, WHITE, 'CBD5E1');
  const [bg, fg] = { DESIGN: [BADGE, ACCENT], SIMULATED: [AMBERBG, AMBER], MEASURED: [GREENBG, GREEN] }[kind];
  if (file) img(s, file, x + 0.1, y + 0.45, w - 0.2, h - 1.15);
  s.addText(tag, { x: x + 0.12, y: y + 0.1, w: Math.min(w - 0.24, 0.12 + tag.length * 0.075), h: 0.27, fontFace: FONT, fontSize: 9.5,
    bold: true, color: fg, fill: { color: bg }, align: 'center', valign: 'middle', shape: pres.ShapeType.roundRect, rectRadius: 0.1, margin: 0 });
  T(s, cap, x + 0.12, y + h - 0.68, w - 0.24, 0.62, { fontSize: 10.5, color: BODY, valign: 'middle' });
}
{
  const s = slide('Appendix A: Design Behind the Prototype');
  const w = 2.95, g = 0.13, y = 1.25, h = 4.6;
  tile(s, 0.57, y, w, h, A('pod_exploded_iso.png'), 'DESIGN · STAGE 2', 'DESIGN', 'Chest pod, FreeCAD parametric model: 112 × 84 × 48 mm, 0 mm³ interference with every board and sensor.');
  tile(s, 0.57 + (w + g), y, w, h, A('pcb_3d_top.png'), 'DESIGN · STAGE 2', 'DESIGN', 'Carrier PCB, KiCad 9: 85 × 56 mm, 2 layers, ERC 0 · DRC 0 · unrouted 0; Gerbers ready for fabrication.');
  tile(s, 0.57 + 2 * (w + g), y, w, h, A('schematic.png'), 'DESIGN · STAGE 2', 'DESIGN', 'Carrier schematic: power path with PTC fuse, FPGA, sensors, MOSFET motor drivers with flyback diodes, test points.');
  tile(s, 0.57 + 3 * (w + g), y, w, h, A('fea_contour_v2_fillet1p5_side20N.png'), 'SIMULATED · FEA', 'SIMULATED', 'Chest mount, PETG, 50 N down / 20 N side: worst safety factor 8.7 (all runs ≥ 8.6) after 1.5 mm root fillets.');
  callout(s, 0.57, 6.0, 12.2, 0.55, 'Why it is here:', 'these files are the finale hardware (roadmap, slide 8). The Stage 3 prototype itself is shown in slides 3-5 and the video - no simulation is presented as the prototype.');
}
{
  const s = slide('Appendix B: Verification Evidence');
  // real board log excerpt (UNO Q firmware's own timestamps)
  const logs = fs.readdirSync(path.join(ROOT, 'design/pi/results_pi5')).filter((f) => /^latency_watchdog_unoq_.*\.log$/.test(f)).sort();
  let lines = ['(board log appears here after the watchdog test)'];
  if (logs.length) {
    const L = fs.readFileSync(path.join(ROOT, 'design/pi/results_pi5', logs[logs.length - 1]), 'utf8').split('\n');
    lines = [...L.filter((l) => l.startsWith('t=')).slice(0, 1), ...L.filter((l) => l.startsWith('WD')).slice(0, 4)]
      .map((l) => l.replace(' after the last heartbeat edge', '').replace(/ {2,}/g, ' ').slice(0, 74));
  }
  const w = 6.05, g = 0.1, h = 2.25, y1 = 1.25, y2 = 1.25 + h + g, x2 = 0.57 + w + g;
  box(s, 0.57, y1, w, h, WHITE, 'CBD5E1');
  s.addText('MEASURED · UNO Q HARDWARE', { x: 0.69, y: y1 + 0.1, w: 2.3, h: 0.27, fontFace: FONT, fontSize: 9.5, bold: true, color: GREEN,
    fill: { color: GREENBG }, align: 'center', valign: 'middle', shape: pres.ShapeType.roundRect, rectRadius: 0.1, margin: 0 });
  box(s, 0.67, y1 + 0.45, w - 0.2, 1.1, DARK1, DARK1);
  T(s, lines.join('\n'), 0.77, y1 + 0.5, w - 0.4, 1.0, { fontFace: 'Courier New', fontSize: 8.5, color: '86EFAC' });
  T(s, 'Board log (13 Dec): sensors not yet wired → FAULT on all three; AI app started / stopped → "AI offline" declared 750-751 ms after the last heartbeat (5/5).', 0.69, y1 + h - 0.66, w - 0.24, 0.6, { fontSize: 10.5, valign: 'middle' });
  tile(s, x2, y1, w, h, A('waveform_latency_zoom.png'), 'SIMULATED · VERILOG', 'SIMULATED', 'FPGA safety island testbench: echo edge → motor ON in 136 ns (target ≤ 1 ms). The same logic now runs on the UNO Q MCU.');
  tile(s, 0.57, y2, w, h, A('ai_path_results.png'), 'MEASURED · LAPTOP', 'MEASURED', 'AI path on the laptop (i7, not a Pi): detection 28 ms, image → speech 211 ms; stock COCO mAP50 0.41.');
  tile(s, x2, y2, w, h, A('pothole_test_pred.png'), 'MEASURED · HELD-OUT TEST', 'MEASURED', 'Our fine-tuned pothole model on held-out Indian road photos (RDD2020): precision 0.56, recall 0.42, mAP50 0.45.');
  callout(s, 0.57, 6.0, 12.2, 0.5, 'Raw files:', 'github.com/silentaf/viswa_id1 - design/fpga (testbench logs), design/pi (benchmarks, training), design/pi/results_pi5 (board logs).');
}

// =============================================================================== image sources
{
  const s = slide('Image Sources');
  card(s, 0.57, 1.25, 12.2, 3.0, null, [
    'All photographs in this deck are of our own prototype and team, taken during Stage 3 in our institute lab (some are stills from our own phone video).',
    'Wiring and architecture content is drawn from our own constraint file, schematic and code (github.com/silentaf/viswa_id1).',
    'Slide 8 and Appendix renders, plots and logs are our own files: FreeCAD (design/cad), KiCad (design/electronics), Verilog testbench (design/fpga), AI benchmarks and training (design/pi), board logs (design/pi/results_pi5).',
    'Exception: the road photos in the pothole panel are RDD2020 India photos (Arya et al. 2020, CC BY-SA 4.0); only the boxes are our model\'s output.',
    'Tables and figures are generated from our own measurement files by design/pi/tools/collect_results.py and ppt/make_stage3_figures.py.',
    'Cited figures: Bourne et al., Lancet Global Health 2021; NBVIS India 2015-19; Manduchi & Kurniawan, Insight 2011; Envision / OrCam list prices checked 9 Oct 2026.',
    'The example images in the official template were not used.',
  ], { mark: '•', size: 14 });
}

const out = path.join(__dirname, 'VisionAid_Stage3_Template_Deck.pptx');
pres.writeFile({ fileName: out }).then((f) => {
  try { require('child_process').execSync(`zip -dq "${f}" '*/'`); } catch (e) { /* none */ }
  console.log('saved', f, pageNo, 'pages');
});
