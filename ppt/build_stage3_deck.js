// VisionAid - Vishwakarma Awards 2026-27 Stage 3 (prototype) deck - DRAFT in the Stage 2 deck style.
// When the official Stage 3 template arrives, the slide content moves onto it; the numbers stay data-driven.
//
// Every measured number comes from ppt/stage3_results.json (made by design/pi/tools/collect_results.py from the
// test outputs). Anything not measured yet is shown as a RED "[Tn - to measure]" tag, so nothing unmeasured can be
// mistaken for a result. Labels: measured (hardware) / measured (laptop) / simulated / calculated / cited / target.
// Run: node ppt/build_stage3_deck.js      (after: tools/pi-env/bin/python design/pi/tools/collect_results.py)
const path = require('path');
const fs = require('fs');
const ROOT = path.resolve(__dirname, '..');
const pptxgen = require(path.join(ROOT, 'tools/node/node_modules/pptxgenjs'));
const A = (f) => path.join(__dirname, 'assets', f);
const R = JSON.parse(fs.readFileSync(process.env.STAGE3_RESULTS || path.join(__dirname, 'stage3_results.json'), 'utf8'));
const PHOTOS = path.join(__dirname, 'photos_stage3');          // drop real photos here (see PHOTO_SLOTS below)

const NAVY = '25325F', SLATE = '5B6BA8', INK = '1F2937', MUTED = '5F6B7A';
const CARD = 'F3F5FA', CARDLINE = 'DFE4EE', GREEN = 'EEF6E4', GREENLINE = 'C9E3A8', RED = 'B3261E', WHITE = 'FFFFFF';
const DKGREEN = '3F6E12', AMBER = '8A5A00', AMBERBG = 'FFF4DC', AMBERLINE = 'F0D9A6';
const FONT = 'Calibri';

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.title = 'VisionAid - Stage 3 Prototype';
pres.author = 'Team SVNIT';
pres.company = 'Team SVNIT';
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

// ------------------------------------------------------------------ data helpers
const get = (p) => p.split('.').reduce((o, k) => (o == null ? undefined : o[k]), R);
const has = (v) => v !== undefined && v !== null && !(Array.isArray(v) && v.length === 0);
const TODO = (t) => `[${t} - to measure]`;
const f0 = (x) => Math.round(x).toLocaleString('en-IN');
const f1 = (x) => (Math.round(x * 10) / 10).toFixed(1);
function M(p, fmt, test) { const v = get(p); return has(v) ? fmt(v) : TODO(test); }
const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length;
function status(ok) { return ok === undefined ? 'pending' : (ok ? 'MET' : 'NOT MET'); }

// range: worst |error| to 2 m over all fitted channels
const rng = R.range || null;
const rngChans = rng ? Object.keys(rng) : [];
const rngWorst = rng ? Math.max(...rngChans.map((c) => rng[c].max_abs_err_mm_to_2m ?? Infinity)) : undefined;
const rngSd = rng ? Math.max(...rngChans.map((c) => rng[c].max_sd_mm ?? 0)) : undefined;
const echoMax = get('echo_latency.max_us');
const hilErr = get('hil.max_abs_error_mm');
const wdMs = get('watchdog.ms');
const wdMax = has(wdMs) ? Math.max(...wdMs) : undefined;
const pr = R.pi5_run;
const objP95 = pr && pr.object_named_trigger_to_audio_ms.n ? pr.object_named_trigger_to_audio_ms.p95 : undefined;
const textP95 = pr && pr.text_read_trigger_to_audio_ms.n ? pr.text_read_trigger_to_audio_ms.p95 : undefined;
const pw = get('manual.power');
const totalW = pw && has(pw.pi_walking_w) && has(pw.pynq_w) ? pw.pi_walking_w + pw.pynq_w : undefined;
const runtimeH = totalW && has(pw.bank_wh) ? (pw.bank_wh * 0.85) / totalW : undefined;      // 85 % bank efficiency (assumed)
const drop = get('manual.dropoff.alert_distance_m');
const trial = get('manual.corridor_trial');
const lap = R.laptop_live;

// ------------------------------------------------------------------ layout helpers (same look as the Stage 2 deck)
function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }

pres.defineSlideMaster({
  title: 'CONTENT',
  background: { color: WHITE },
  objects: [
    { image: { path: A('logo_vishwakarma.png'), x: 0.35, y: 6.95, w: 1.42, h: 0.44 } },
    { image: { path: A('logo_makerbhavan.png'), x: 12.12, y: 6.93, w: 0.98, h: 0.44 } },
    { placeholder: { options: { name: 'title', type: 'title', x: 0.45, y: 0.28, w: 10.6, h: 0.62, fontFace: FONT,
      fontSize: 28, bold: true, color: NAVY, valign: 'middle', align: 'left', margin: 0 }, text: '' } },
  ],
  slideNumber: { x: 12.45, y: 0.35, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 10, color: MUTED, align: 'right' },
});

let slideNo = 0;
function content(title, tag, tagStyle = 'green') {
  const s = pres.addSlide({ masterName: 'CONTENT' });
  slideNo += 1;
  s.addText(title, { placeholder: 'title' });
  if (tag) {
    const [c, f, l] = tagStyle === 'amber' ? [AMBER, AMBERBG, AMBERLINE] : [DKGREEN, GREEN, GREENLINE];
    s.addText(tag, { x: 10.35, y: 0.38, w: 2.0, h: 0.3, fontFace: FONT, fontSize: 9, bold: true, color: c,
      fill: { color: f }, line: { color: l, width: 0.75 }, align: 'center', valign: 'middle',
      shape: pres.ShapeType.roundRect, rectRadius: 0.08, margin: 0, isTextBox: true });
  }
  return s;
}
function img(s, file, x, y, w, h) {
  const { w: iw, h: ih } = pngSize(file);
  const r = Math.min(w / iw, h / ih);
  s.addImage({ path: file, x: x + (w - iw * r) / 2, y: y + (h - ih * r) / 2, w: iw * r, h: ih * r });
}
function caption(s, text, x, y, w) {
  s.addText(text, { x, y, w, h: 0.28, fontFace: FONT, fontSize: 10, italic: true, color: MUTED, align: 'center',
    margin: 0, isTextBox: true });
}
const isTodo = (t) => typeof t === 'string' && t.includes('to measure]');
function runsOf(text, base) {             // colour any "[... - to measure]" part red
  const parts = String(text).split(/(\[[^\]]*to measure\])/).filter(Boolean);
  return parts.map((p) => ({ text: p, options: { ...base, ...(isTodo(p) ? { color: RED, bold: true } : {}) } }));
}
function card(s, x, y, w, h, head, lines, opt = {}) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.06, fill: { color: opt.fill || CARD },
    line: { color: opt.line || CARDLINE, width: 0.75 } });
  const runs = [];
  if (head) runs.push({ text: head, options: { bold: true, color: opt.headColor || NAVY, fontSize: opt.headSize || 15,
    breakLine: true, paraSpaceAfter: 4 } });
  lines.forEach((l, i) => {
    const o = { fontSize: opt.size || 13, color: INK, paraSpaceAfter: 3 };
    if (opt.bullets !== false) o.bullet = { indent: 12 };
    const last = i === lines.length - 1;
    if (Array.isArray(l)) {
      runs.push({ text: l[0], options: { ...o, bold: true } });
      const rest = runsOf(l[1], { ...o, bullet: undefined });
      rest.forEach((r, k) => runs.push({ text: r.text, options: { ...r.options, breakLine: !last && k === rest.length - 1 } }));
    } else {
      const rr = runsOf(l, o);
      rr.forEach((r, k) => runs.push({ text: r.text, options: { ...r.options, ...(k > 0 ? { bullet: undefined } : {}),
        breakLine: !last && k === rr.length - 1 } }));
    }
  });
  s.addText(runs, { x: x + 0.15, y: y + 0.1, w: w - 0.3, h: h - 0.2, fontFace: FONT, valign: 'top', margin: 0,
    isTextBox: true });
}
function note(s, label, text, y = 6.35) {
  s.addShape(pres.ShapeType.roundRect, { x: 0.45, y, w: 12.43, h: 0.46, rectRadius: 0.05, fill: { color: GREEN },
    line: { color: GREENLINE, width: 0.75 } });
  s.addText([{ text: label + ' ', options: { bold: true, color: DKGREEN } }, ...runsOf(text, { color: INK })],
    { x: 0.6, y, w: 12.15, h: 0.46, fontFace: FONT, fontSize: 12, valign: 'middle', margin: 0, isTextBox: true });
}
function table(s, rows, x, y, w, colW, opt = {}) {
  const fsz = opt.size || 11;
  const data = rows.map((r, i) => r.map((c) => {
    const t = String(c);
    let color = INK, bold = false, fill = i % 2 ? WHITE : CARD;
    if (i === 0) return { text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: fsz } };
    if (isTodo(t) || t === 'pending') { color = RED; bold = true; }
    if (t === 'MET') { color = DKGREEN; bold = true; fill = GREEN; }
    if (t === 'NOT MET') { color = RED; bold = true; }
    return { text: t, options: { color, bold, fill: { color: fill }, fontSize: fsz } };
  }));
  s.addTable(data, { x, y, w, colW, fontFace: FONT, border: { type: 'solid', pt: 0.5, color: CARDLINE },
    margin: [3, 5, 3, 5], valign: 'middle', autoPage: false, rowH: opt.rowH });
}
function stat(s, x, y, w, big, small, src) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h: 1.25, rectRadius: 0.06, fill: { color: CARD },
    line: { color: CARDLINE, width: 0.75 } });
  const todo = isTodo(big);
  s.addText(big, { x, y: y + 0.08, w, h: 0.62, fontFace: FONT, fontSize: todo ? 15 : 30, bold: true,
    color: todo ? RED : NAVY, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
  s.addText(small, { x: x + 0.1, y: y + 0.68, w: w - 0.2, h: 0.32, fontFace: FONT, fontSize: 11, bold: true,
    color: INK, align: 'center', margin: 0, isTextBox: true });
  s.addText(src, { x: x + 0.1, y: y + 0.97, w: w - 0.2, h: 0.24, fontFace: FONT, fontSize: 9, italic: true,
    color: MUTED, align: 'center', margin: 0, isTextBox: true });
}
function box(s, x, y, w, h, text, fill, color = WHITE, size = 12, bold = true) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.06, fill: { color: fill }, line: { color: fill, width: 0.75 } });
  s.addText(text, { x: x + 0.05, y, w: w - 0.1, h, fontFace: FONT, fontSize: size, bold, color, align: 'center',
    valign: 'middle', margin: 0, isTextBox: true });
}
function arrow(s, x1, y1, x2, y2, color = SLATE) {
  s.addShape(pres.ShapeType.line, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001,
    h: Math.abs(y2 - y1) || 0.001, flipH: x2 < x1, flipV: y2 < y1, line: { color, width: 1.75, endArrowType: 'triangle' } });
}
// photo slot: uses ppt/photos_stage3/<name>.png|jpg if present, else a red placeholder frame
function photo(s, name, x, y, w, h, what, kind = 'PHOTO') {
  for (const ext of ['.jpg', '.jpeg', '.png']) {
    const f = path.join(PHOTOS, name + ext);
    if (fs.existsSync(f)) {
      if (ext === '.png') img(s, f, x, y, w, h);
      else s.addImage({ path: f, x, y, w, h, sizing: { type: 'contain', w, h } });
      return;
    }
  }
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.06, fill: { color: 'FBEAEA' },
    line: { color: RED, width: 1, dashType: 'dash' } });
  s.addText([{ text: kind + ': ' + what, options: { bold: true, breakLine: kind === 'PHOTO' } },
    ...(kind === 'PHOTO' ? [{ text: `save as ppt/photos_stage3/${name}.jpg`, options: { fontSize: 10 } }] : [])],
  { x: x + 0.15, y, w: w - 0.3, h, fontFace: FONT, fontSize: 13, color: RED, align: 'center', valign: 'middle',
    margin: 0, isTextBox: true });
}

// =============================================================================== 1. title
{
  const s = pres.addSlide();
  slideNo += 1;
  s.addImage({ path: A('logo_vishwakarma.png'), x: 0.45, y: 0.35, w: 2.3, h: 0.71 });
  s.addImage({ path: A('logo_makerbhavan.png'), x: 11.4, y: 0.35, w: 1.5, h: 0.67 });
  s.addText('VISHWAKARMA AWARDS 2026-27  ·  STAGE 3 PROTOTYPE DEVELOPMENT', { x: 0.6, y: 1.45, w: 7.4, h: 0.4,
    fontFace: FONT, fontSize: 13, bold: true, color: SLATE, charSpacing: 1, margin: 0, isTextBox: true });
  s.addText('Vishwakarma Application ID: VK26-IITI-HT-0261', { x: 0.6, y: 1.9, w: 7.4, h: 0.45, fontFace: FONT,
    fontSize: 16, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText('VisionAid', { x: 0.6, y: 2.45, w: 7.4, h: 1.0, fontFace: FONT, fontSize: 54, bold: true, color: NAVY,
    margin: 0, isTextBox: true });
  s.addText('A working, chest-worn, fully offline prototype that adds head-level-obstacle warnings to the white cane. An FPGA safety island drives the alerts by itself; an on-device AI computer names hazards and reads text aloud.',
    { x: 0.6, y: 3.45, w: 7.2, h: 1.1, fontFace: FONT, fontSize: 16, color: INK, margin: 0, isTextBox: true });
  const meta = [['Theme: ', 'Health Tech (Assistive Solutions & Inclusive Living)'],
    ['Team SVNIT: ', 'Jayant Kumawat (lead), Sneha Ahir, Aman Gupta - SVNIT Surat'],
    ['Mentor institute: ', 'IIT Indore'], ['Source, logs, test data: ', 'github.com/silentaf/viswa_id1']];
  s.addText(meta.map((m, i) => [{ text: m[0], options: { bold: true, color: NAVY } },
    { text: m[1], options: { color: INK, breakLine: i < meta.length - 1 } }]).flat(),
  { x: 0.6, y: 4.75, w: 7.3, h: 1.5, fontFace: FONT, fontSize: 14, paraSpaceAfter: 4, margin: 0, isTextBox: true });
  photo(s, 'hero_worn', 8.3, 1.45, 4.6, 5.0, 'the prototype worn on the chest (landscape, plain background)');
}

// =============================================================================== 2. problem + answer
{
  const s = content('Problem and What We Built');
  stat(s, 0.45, 1.15, 2.95, '43.3 M', 'people blind worldwide (2020)', 'Cited: Bourne et al., Lancet GH 2021');
  stat(s, 3.6, 1.15, 2.95, '295 M', 'moderate / severe vision impairment', 'Cited: Bourne et al., Lancet GH 2021');
  stat(s, 6.75, 1.15, 2.95, '13 %', 'cane users: head-level accident monthly', 'Cited: Manduchi & Kurniawan 2011 (n = 307)');
  stat(s, 9.9, 1.15, 2.98, '0 s', 'warning a cane gives for head-level objects', 'It never touches them');
  card(s, 0.45, 2.6, 6.1, 3.55, 'The gap', [
    'The white cane senses only what it touches, at ground level, about one cane-length ahead.',
    'Overhanging branches, signboards, poles and truck bodies are never touched, so there is no warning before the collision.',
    'Reading a sign or label still needs a sighted helper or a phone held in the hand.',
    ['Users: ', 'blind and low-vision cane users who walk independently on Indian streets and campuses.'],
  ], { size: 14 });
  card(s, 6.75, 2.6, 6.13, 3.55, 'Our prototype (cane complement, not a replacement)', [
    ['Safety island (FPGA): ', 'three ultrasonic sensors, waist to head height, 0.3-3 m; left / right vibration whose pulse rate tells the distance. Works with the AI computer switched off.'],
    ['AI path (Raspberry Pi 5): ', 'names the hazard ("person, left, 1.6 metres"), reads text on a button press, English and Hindi, fully offline.'],
    ['Fault-safe: ', 'sensor faults beep; if the AI computer stops, the alerts keep working and an "AI offline" chirp sounds.'],
  ], { fill: GREEN, line: GREENLINE, size: 14 });
  note(s, 'Stage 3 goal:', 'turn the Stage 2 design into a working, wearable prototype and measure it against the targets we set in Stage 2.');
}

// =============================================================================== 3. prototype at a glance
{
  const s = content('The Working Prototype - Key Features', 'HARDWARE BUILT');
  photo(s, 'prototype_labelled', 0.45, 1.1, 6.0, 5.05, 'front of the prototype with parts labelled (sensors, PYNQ-Z2, Pi 5, motors)');
  const feats = [
    ['Head-level + side warning', '3 HC-SR04 sensors (head +25°, sides ±15°) fired in turn every 33 ms: no crosstalk.'],
    ['Distance you can feel', 'Left / right coin motors: 2 Hz < 3 m, 5 Hz < 2 m, continuous < 1 m.'],
    ['Alert path in hardware', 'Echo → motor decided in FPGA logic, not software. Simulated 117 ns on this board.'],
    ['Names what is ahead', 'YOLO object detection runs only when something is within 3 m (saves battery).'],
    ['Reads text aloud', 'READ button → OCR → speech. MODE switches English / Hindi. All offline.'],
    ['Fails safe', 'Sensor unplugged → "check device" beeps. Pi stops → chirp, alerts still work.'],
  ];
  feats.forEach((f, i) => {
    const y = 1.1 + i * 0.85;
    s.addShape(pres.ShapeType.ellipse, { x: 6.75, y: y + 0.1, w: 0.5, h: 0.5, fill: { color: i < 3 ? NAVY : SLATE } });
    s.addText(String(i + 1), { x: 6.75, y: y + 0.1, w: 0.5, h: 0.5, fontFace: FONT, fontSize: 16, bold: true,
      color: WHITE, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
    s.addText([{ text: f[0], options: { bold: true, color: NAVY, fontSize: 14, breakLine: true } },
      { text: f[1], options: { color: INK, fontSize: 12 } }],
    { x: 7.4, y, w: 5.48, h: 0.78, fontFace: FONT, valign: 'middle', margin: 0, isTextBox: true });
  });
  note(s, 'Prototype status:', `boards wired and running: ${has(get('manual.ultrasonic_fitted')) ? get('manual.ultrasonic_fitted') + ' ultrasonic sensors' : TODO('parts fitted')}; LiDAR drop-off ${get('manual.lidar_fitted') === true ? 'fitted' : get('manual.lidar_fitted') === false ? 'not fitted in this prototype' : TODO('LiDAR fitted?')}.`);
}

// =============================================================================== 4. architecture as built
{
  const s = content('System Architecture - As Built', 'STAGE 3 PROTOTYPE');
  const sens = ['3 × HC-SR04 ultrasonic\nleft · right · head', 'TF-Luna LiDAR (optional)\nfloor, 35° down', 'READ / MODE / QUIET\nbuttons'];
  sens.forEach((t, i) => box(s, 0.45, 1.25 + i * 1.0, 2.6, 0.8, t, SLATE, WHITE, 11));
  box(s, 4.0, 1.25, 3.4, 2.8, 'FPGA SAFETY ISLAND\nPYNQ-Z2 (Zynq-7020 logic)\n125 MHz → MMCM → 27 MHz\n\necho timing · distance zones\nPWM patterns · watchdog · faults', NAVY, WHITE, 12);
  sens.forEach((t, i) => arrow(s, 3.07, 1.65 + i * 1.0, 3.98, 1.65 + i * 1.0));
  ['Left / right coin motors\n(wired, NPN drivers)', 'Buzzer\n(fault, AI offline, drop-off)'].forEach((t, i) => {
    box(s, 8.35, 1.45 + i * 1.3, 2.6, 0.85, t, DKGREEN, WHITE, 11); arrow(s, 7.42, 1.87 + i * 1.3, 8.33, 1.87 + i * 1.3);
  });
  box(s, 4.0, 4.75, 3.4, 1.3, 'AI PATH - Raspberry Pi 5\nYOLOv5n · pothole YOLO11n · OCR\nPiper speech (EN / HI)', '36456F', WHITE, 12);
  box(s, 0.45, 4.95, 2.6, 0.9, 'Raspberry Pi Camera\n(CSI)', SLATE, WHITE, 11);
  arrow(s, 3.07, 5.4, 3.98, 5.4);
  box(s, 8.35, 4.95, 2.6, 0.9, 'Bluetooth headset\n(speech)', DKGREEN, WHITE, 11);
  arrow(s, 7.42, 5.4, 8.33, 5.4);
  arrow(s, 5.45, 4.07, 5.45, 4.73); arrow(s, 5.95, 4.73, 5.95, 4.07);
  s.addText('UART 115200: status 50 / s\n+ heartbeat + fault line', { x: 6.05, y: 4.12, w: 2.2, h: 0.55, fontFace: FONT,
    fontSize: 10, color: MUTED, margin: 0, isTextBox: true });
  box(s, 11.2, 1.25, 1.68, 4.8, 'TIMING\n\necho → motor\n117 ns (sim.)\n' + (has(echoMax) ? '≤ ' + f1(echoMax) + ' µs (meas.)' : 'T2 pending') +
    '\n\nAI offline cue\n' + (has(wdMax) ? f0(wdMax) + ' ms (meas.)' : '750 ms (design)') +
    '\n\nobject → speech\n' + (has(objP95) ? f0(objP95) + ' ms p95' : 'T4 pending'), 'E8ECF4', NAVY, 11);
  note(s, 'Safety rule (unchanged from Stage 2):', 'the FPGA drives the motors itself; the Pi can only add speech and tune thresholds within clamped limits - it can never switch an alert off.', 6.3);
}

// =============================================================================== 5. design -> prototype
{
  const s = content('From Stage 2 Design to Stage 3 Prototype');
  table(s, [
    ['Stage 2 design', 'Stage 3 prototype', 'Why', 'Effect on the claims'],
    ['Tang Nano 9K FPGA', 'PYNQ-Z2 (Zynq-7020), logic part only', 'Board available in our lab now; Tang Nano out of stock at 9 Oct quotes', 'None: same Verilog, same 27 MHz (MMCM); Stage 2 tests re-run unchanged'],
    ['RCWL-1601 (3.3 V)', 'HC-SR04 (5 V) + 1 kΩ / 2.2 kΩ echo divider', 'In hand; same timing interface', 'Range accuracy measured on these sensors (T1)'],
    ['Custom carrier PCB', 'Hand-wired (breadboard / perfboard)', 'PCB fab + shipping > 1 week', 'Same pin functions; PCB stays the product path'],
    ['PETG chest pod', 'Chest board on a harness', 'PYNQ-Z2 (87 × 122 mm) does not fit the 112 × 84 mm pod', 'Bigger and heavier than the target pod; mass reported honestly'],
    ['TF-Luna LiDAR', get('manual.lidar_fitted') === true ? 'TF-Luna fitted' : 'Optional - build option LIDAR_EN', 'Cost / availability', get('manual.lidar_fitted') === true ? 'Drop-off measured (T7)' : 'Without it: no drop-off alert in this prototype'],
    ['Laptop speed figures', 'Same software on the real Pi 5', 'Stage 2 promise', 'Pi 5 timings replace laptop numbers (T4, T5)'],
  ], 0.45, 1.15, 12.43, [2.2, 3.1, 3.4, 3.73], { size: 12, rowH: 0.6 });
  note(s, 'Design choice:', 'every change keeps the architecture, the RTL and the Pi software identical; only the boards and the mechanical package differ.', 5.95);
}

// =============================================================================== 6. safety island implementation
{
  const s = content('Safety Island on the PYNQ-Z2', 'VIVADO 2026.1');
  table(s, [
    ['Implementation (xc7z020clg400-1)', 'Result', 'Source'],
    ['Timing at 27 MHz', 'met, worst slack +29.5 ns', 'timing_summary.rpt'],
    ['Logic used', '679 LUT (1.3 %) · 612 FF (0.6 %) · 1 DSP · 1 MMCM', 'utilization.rpt'],
    ['On-chip power (estimate)', '0.24 W (Vivado estimate, not measured)', 'power.rpt'],
    ['Clock', '125 MHz board → MMCM → 27.000 MHz', 'board simulation'],
    ['Pins', 'checked against official PYNQ-Z2 constraints', 'visionaid_pynqz2.xdc'],
  ], 0.45, 1.15, 6.3, [2.35, 2.65, 1.3], { size: 12, rowH: 0.48 });
  card(s, 6.95, 1.15, 5.93, 2.95, 'Board-level simulation (real Xilinx MMCM model)', [
    ['Echo falls → motor on: ', '117 ns (target ≤ 1 ms)'],
    ['800 mm echo → status frame: ', 'left = 800 mm, checksum OK'],
    ['HC-SR04 38 ms "no echo" pulse: ', 'read as nothing in range'],
    ['Stage 2 Tang Nano regression: ', 'identical log, all tests pass'],
  ], { size: 13 });
  card(s, 6.95, 4.25, 5.93, 1.9, 'Measured on the board', [
    ['Echo → motor: ', has(echoMax) ? `max ${f1(echoMax)} µs over ${get('echo_latency.n')} events (Pi 5 GPIO timestamps)` : TODO('T2')],
    ['AI offline cue: ', has(wdMax) ? `${f0(mean(wdMs))} ms mean, ${f0(wdMax)} ms max (${wdMs.length} trials)` : TODO('T3')],
  ], { fill: GREEN, line: GREENLINE, size: 13 });
  card(s, 0.45, 4.25, 6.3, 1.9, 'What the wrapper adds (nothing in the alert logic changes)', [
    'MMCM clock, on-board buttons OR-ed with strap buttons, status LEDs (LD5 blinks = alive).',
    'Build option for fitted sensors, so an unfitted sensor never raises a false fault.',
    'Test points on Pmod JA for latency measurement.',
  ], { size: 12 });
  note(s, 'Fault isolation:', 'only the programmable logic is used; the Zynq ARM cores are not in the alert path, and the AI computer is a separate board.');
}

// =============================================================================== 7. wiring
{
  const s = content('Hardware Build and Wiring');
  img(s, A('wiring_pynqz2.png'), 0.45, 1.05, 8.4, 5.15);
  card(s, 9.05, 1.05, 3.83, 5.15, 'Build notes', [
    ['3.3 V logic: ', 'every HC-SR04 echo (5 V) goes through a 1 kΩ / 2.2 kΩ divider.'],
    ['Motors: ', 'NPN driver + flyback diode each; FPGA PWM limits a 3 V motor to 91 %.'],
    ['Link: ', '5 wires to the Pi 5 (TX, RX, heartbeat, fault, GND); only GND is shared.'],
    ['Power: ', 'one USB-C PD power bank, two outputs (Pi 5, PYNQ-Z2).'],
    ['Mass: ', has(get('manual.mass_g')) ? `${get('manual.mass_g')} g worn (measured)` : TODO('weigh')],
  ], { size: 12 });
  note(s, 'Reproducible:', 'pin map generated from the constraint file; bring-up steps and every test script are in the repository (hardware/BRINGUP.md).');
}

// =============================================================================== 8. AI path software
{
  const s = content('AI Path on the Raspberry Pi 5', 'OFFLINE');
  const steps = [['Status 50 / s', 'from the FPGA'], ['Something < 3 m?', 'event trigger'], ['YOLO on newest frame', 'camera thread'],
    ['Pick side + distance', 'FPGA distance'], ['Speak', 'cached voice parts']];
  steps.forEach((st, i) => {
    const x = 0.45 + i * 2.52;
    box(s, x, 1.2, 2.25, 0.62, st[0], i === 4 ? DKGREEN : NAVY, WHITE, 13);
    s.addText(st[1], { x, y: 1.86, w: 2.25, h: 0.35, fontFace: FONT, fontSize: 11, color: MUTED, align: 'center', margin: 0, isTextBox: true });
    if (i < 4) arrow(s, x + 2.27, 1.51, x + 2.5, 1.51);
  });
  card(s, 0.45, 2.45, 6.1, 3.7, 'What we built for Stage 3', [
    ['Real-time app: ', 'UART link, camera, heartbeat, IMU and headset; runs at boot as a service.'],
    ['Priorities: ', 'safety messages cut into text read-out; late messages are dropped, never spoken late.'],
    ['Speech parts cached: ', '"person" + "left" + "1.6 metres" pre-rendered at start-up, so naming costs only detection time (first-phrase delay fell from up to 1.7 s to 75 ms on the laptop).'],
    ['Hindi: ', 'phrases and distances in Hindi words; MODE button switches.'],
    ['Pothole model: ', 'our fine-tuned YOLO11n, checked once a second.'],
    ['Health heartbeat: ', 'stops if the AI hangs > 15 s or the camera freezes → FPGA chirps.'],
  ], { size: 12 });
  table(s, [
    ['Live software, 60 s run', 'Laptop (measured)', 'Pi 5 (measured)'],
    ['Status frames, checksum errors', lap ? `${lap.status_frames}, ${lap.checksum_errors}` : '-', pr ? `${pr.status_frames}, ${pr.checksum_errors}` : TODO('T4')],
    ['Detection time p50 / p95 (ms)', lap ? `${f0(lap.detect_ms.p50)} / ${f0(lap.detect_ms.p95)}` : '-', pr && pr.detect_ms.n ? `${f0(pr.detect_ms.p50)} / ${f0(pr.detect_ms.p95)}` : TODO('T4')],
    ['Object within 3 m → speech starts p50 / p95 (ms)', lap ? `${f0(lap.object_named_trigger_to_audio_ms.p50)} / ${f0(lap.object_named_trigger_to_audio_ms.p95)}` : '-', has(objP95) ? `${f0(pr.object_named_trigger_to_audio_ms.p50)} / ${f0(objP95)}` : TODO('T4')],
    ['READ → text spoken p95 (ms)', 'not run', has(textP95) ? f0(textP95) : TODO('T4')],
    ['Pothole check (ms, p50)', lap && lap.pothole_ms.n ? f0(lap.pothole_ms.p50) : '-', pr && pr.pothole_ms.n ? f0(pr.pothole_ms.p50) : TODO('T4')],
  ], 6.75, 2.45, 6.13, [2.95, 1.55, 1.63], { size: 11, rowH: 0.5 });
  caption(s, 'Laptop run: simulated FPGA bytes + real webcam (i7-14650HX, 4 threads). Pi 5 run: real FPGA + Pi Camera.', 6.75, 5.55, 6.13);
  note(s, 'Honesty rule:', 'laptop and Pi 5 figures are kept in separate columns; only the Pi 5 column counts against the targets.');
}

// =============================================================================== 9. test plan
{
  const s = content('Test Plan - How Each Number Was Measured');
  const st = (ok) => (ok ? 'done' : 'pending');
  table(s, [
    ['#', 'Test', 'Method', 'Target', 'Status'],
    ['T1', 'Range accuracy', 'Flat board at 0.3-3 m, tape-measured; 3 s of readings per distance (range_test.py)', '≤ ±50 mm to 2 m', st(rng)],
    ['T1e', 'FPGA timing, electrical', 'UNO Q test rig returns echo pulses of exactly known width, 300-2900 mm (hil_test.py)', '≤ ±5 mm', st(has(hilErr))],
    ['T2', 'Echo → motor latency', 'Pi 5 GPIO kernel timestamps on test points JA1/JA2, 30 events (latency_probe.py)', '≤ 1 ms', st(has(echoMax))],
    ['T3', 'AI-offline detection', 'Heartbeat stopped, time to buzzer chirp, 5 trials', '≤ 1 s, alerts unaffected', st(has(wdMax))],
    ['T4', 'AI path on the Pi 5', '10 min walk with live logging (summarize_run.py)', 'name ≤ 1 s, text ≤ 3 s', st(pr)],
    ['T5', 'Pi 5 benchmark', 'Stage 2 benchmark re-run on the Pi 5 (bench.py)', 'comparison', st(R.pi5_bench)],
    ['T6', 'Power and runtime', 'USB power meter on each output, idle + walking', '≥ 4 h', st(has(totalW))],
    ['T7', 'Drop-off', 'Walk to a staircase top, 10 trials, tape marks', '≥ 1.0 m ahead', st(has(drop))],
    ['T8', 'Blindfold corridor walk', 'Sighted teammates blindfolded, spotter, 4 obstacles, cane vs cane + VisionAid', 'fewer collisions', st(trial && has(trial.cane_only_collisions))],
  ], 0.45, 1.15, 12.43, [0.5, 2.1, 6.0, 2.13, 1.7], { size: 12, rowH: 0.46 });
  note(s, 'Raw data:', 'every test writes a time-stamped CSV / JSON file; the deck numbers are generated from those files by a script (collect_results.py), not typed in by hand.', 5.95);
}

// =============================================================================== 10. results: safety island
{
  const s = content('Results - Safety Island (measured on hardware)', 'MEASURED');
  if (rng) {
    const ch = rngChans[0];
    const ok = rng[ch].results.filter((r) => r.n);
    const dists = [...new Set(rngChans.flatMap((c) => rng[c].results.filter((r) => r.n).map((r) => r.true_mm)))].sort((x, y) => x - y);
    const labels = dists.map((d) => (d / 1000).toFixed(1) + ' m');
    const series = rngChans.map((c) => ({ name: c + ' sensor', labels, values: dists.map((d) => {
      const m = rng[c].results.find((q) => q.true_mm === d && q.n); return m ? Math.round(m.error_mm) : null; }) }));
    series.push({ name: '+50 mm target', labels, values: dists.map(() => 50) });
    series.push({ name: '-50 mm target', labels, values: dists.map(() => -50) });
    s.addChart(pres.ChartType.line, series, { x: 0.45, y: 1.1, w: 6.4, h: 5.0, showTitle: true,
      title: 'Measured error vs distance (mm, mean of ~30 readings)', titleFontSize: 13, titleColor: NAVY,
      chartColors: [NAVY, DKGREEN, 'C77700', 'C0C6D0', 'C0C6D0'], lineSize: 2, lineDataSymbol: 'circle',
      lineDataSymbolSize: 7, showLegend: true, legendPos: 'b', legendFontSize: 10, valAxisLabelColor: MUTED,
      catAxisLabelColor: MUTED, valAxisMinVal: -100, valAxisMaxVal: 100, valAxisMajorUnit: 25,
      valGridLine: { color: 'E5E7EB', size: 0.5 }, catGridLine: { style: 'none' }, catAxisTitle: 'true distance (tape)',
      showCatAxisTitle: true, valAxisTitle: 'error (mm)', showValAxisTitle: true, catAxisLabelFontSize: 10,
      valAxisLabelFontSize: 10, catAxisTitleFontSize: 10, valAxisTitleFontSize: 10, catAxisTitleColor: MUTED,
      valAxisTitleColor: MUTED });
  } else {
    photo(s, '_none_range', 0.45, 1.1, 6.4, 5.0, 'T1 range chart appears here automatically after range_test.py', 'CHART');
  }
  stat(s, 7.05, 1.1, 2.85, has(rngWorst) && isFinite(rngWorst) ? `±${f0(rngWorst)} mm` : TODO('T1'), 'worst error up to 2 m', 'Target ≤ ±50 mm');
  stat(s, 10.05, 1.1, 2.83, has(rngSd) ? `${f0(rngSd)} mm` : TODO('T1'), 'worst spread (1 sd)', 'Measured, 3 s per point');
  stat(s, 7.05, 2.5, 2.85, has(echoMax) ? `≤ ${f1(echoMax)} µs` : TODO('T2'), 'echo → motor on', 'Target ≤ 1 ms · sim. 117 ns');
  stat(s, 10.05, 2.5, 2.83, has(wdMax) ? `${f0(wdMax)} ms` : TODO('T3'), 'AI offline → chirp (max)', 'Target ≤ 1 s · design 750 ms');
  card(s, 7.05, 3.95, 5.83, 2.15, 'Reading the numbers', [
    'The latency bound includes the Pi 5\'s own timestamp jitter; the FPGA\'s real delay is far smaller (117 ns simulated).',
    ['Electrical check (UNO Q test rig): ', has(hilErr) ? `known echo widths read back within ±${f0(hilErr)} mm, so the range error above is the sensor + mounting, not the FPGA` : TODO('T1e')],
    get('manual.fault_isolation.pi_power_pulled_alerts_continued') === true ? 'Pi power pulled mid-walk: alerts continued (filmed).' : 'Fault isolation (Pi power pulled, alerts continue): ' + TODO('film B5'),
  ], { size: 12 });
  note(s, 'Files:', 'design/pi/results_pi5/range_*.json, latency_echo_*.json, latency_watchdog_*.json (raw readings included).');
}

// =============================================================================== 11. results: AI on Pi 5
{
  const s = content('Results - AI Path on the Raspberry Pi 5', 'MEASURED');
  const pb = R.pi5_bench, lb = R.laptop_bench;
  table(s, [
    ['Measure', 'Stage 2 (laptop)', 'Stage 3 (Pi 5)', 'Target', 'Status'],
    ['YOLOv5n detection, mean (ms)', lb ? f0(lb.detect_mean_ms) : '-', pb ? f0(pb.detect_mean_ms) : TODO('T5'), '-', pb ? 'info' : 'pending'],
    ['OCR per label, mean (ms)', lb ? f0(lb.ocr_mean_ms) : '-', pb ? f0(pb.ocr_mean_ms) : TODO('T5'), '-', pb ? 'info' : 'pending'],
    ['Image → speech audio ready (ms)', lb ? f0(lb.e2e_mean_ms) : '-', pb ? f0(pb.e2e_mean_ms) : TODO('T5'), '-', pb ? 'info' : 'pending'],
    ['Object within 3 m → speech starts, p95 (ms)', lap ? f0(lap.object_named_trigger_to_audio_ms.p95) : '-', has(objP95) ? f0(objP95) : TODO('T4'), '≤ 1,000', status(has(objP95) ? objP95 <= 1000 : undefined)],
    ['READ pressed → text spoken, p95 (ms)', '-', has(textP95) ? f0(textP95) : TODO('T4'), '≤ 3,000', status(has(textP95) ? textP95 <= 3000 : undefined)],
    ['Status frames lost to checksum errors', lap ? String(lap.checksum_errors) : '-', pr ? String(pr.checksum_errors) : TODO('T4'), '0', status(pr ? pr.checksum_errors === 0 : undefined)],
    ['Messages dropped as too late', '-', pr ? String(pr.speech_dropped_late) : TODO('T4'), 'few', pr ? 'info' : 'pending'],
  ], 0.45, 1.15, 12.43, [4.1, 1.95, 2.2, 1.9, 2.28], { size: 12, rowH: 0.5 });
  card(s, 0.45, 5.3, 12.43, 0.85, null, [
    `Objects seen on the walk: ${pr && pr.labels_seen.length ? pr.labels_seen.join(', ') : TODO('T4')}.  Accuracy figures (mAP, OCR error) do not depend on the computer and are carried over from Stage 2.`,
  ], { size: 12, bullets: false });
  note(s, 'Method:', 'the Pi 5 runs the same code as the laptop; logs/<run>/events.jsonl records every detection, OCR and phrase with its timestamps.');
}

// =============================================================================== 12. results: field + power
{
  const s = content('Results - Field Tests and Power', 'MEASURED');
  stat(s, 0.45, 1.1, 2.95, has(totalW) ? `${f1(totalW)} W` : TODO('T6'), 'system power, walking', 'USB meter, Pi 5 + PYNQ-Z2');
  stat(s, 3.6, 1.1, 2.95, has(runtimeH) ? `${f1(runtimeH)} h` : TODO('T6'), 'runtime on our power bank', has(pw && pw.bank_wh) ? `${pw.bank_wh} Wh × 85 % (assumed)` : 'Target ≥ 4 h');
  stat(s, 6.75, 1.1, 2.95, has(drop) ? `${f1(Math.min(...drop))} m` : (get('manual.lidar_fitted') === false ? 'n/a' : TODO('T7')), 'drop-off warned (worst of trials)', 'Target ≥ 1.0 m');
  const tc = trial && has(trial.cane_only_collisions) ? `${f1(mean(trial.cane_only_collisions))} → ${f1(mean(trial.cane_visionaid_collisions))}` : TODO('T8');
  stat(s, 9.9, 1.1, 2.98, tc, 'collisions / run: cane → cane + VisionAid', 'Blindfolded teammates');
  photo(s, 'corridor_trial', 0.45, 2.55, 6.1, 3.6, 'corridor walk: blindfolded teammate + spotter + cardboard obstacle at head height');
  card(s, 6.75, 2.55, 6.13, 3.6, 'How to read this (limits stated)', [
    ['Corridor walk: ', trial && has(trial.participants) ? `${trial.participants} sighted teammates blindfolded, ${trial.runs_each} runs each, ${trial.obstacles} obstacles; a spotter walked alongside.` : TODO('T8 details')],
    'This is a team self-test of the prototype, not a user study: sighted people walk differently from experienced cane users.',
    'Trials with blind volunteers need ethics approval and an O&M instructor - planned next (see roadmap).',
    ['Power: ', 'runtime uses the measured average draw while walking; the AI duty depends on how busy the street is.'],
  ], { size: 12 });
  note(s, 'Files:', 'design/pi/results_pi5/manual_results.json (power readings, trial counts per run, drop-off distances).');
}

// =============================================================================== 13. targets vs achieved
{
  const s = content('Targets (Stage 2) vs Achieved (Stage 3)');
  table(s, [
    ['Parameter', 'Target', 'Stage 2 evidence', 'Stage 3 measured', 'Status'],
    ['Obstacle range accuracy', '≤ ±5 cm to 2 m', 'timer exact (sim.)', has(rngWorst) && isFinite(rngWorst) ? `±${f0(rngWorst)} mm` : TODO('T1'), status(has(rngWorst) && isFinite(rngWorst) ? rngWorst <= 50 : undefined)],
    ['Alert latency, echo → motor', '≤ 1 ms', '214 ns bound (sim.)', has(echoMax) ? `≤ ${f1(echoMax)} µs` : TODO('T2'), status(has(echoMax) ? echoMax <= 1000 : undefined)],
    ['Update period per direction', '≤ 100 ms', '99 ms (design)', '99 ms (same RTL, 27 MHz)', 'MET'],
    ['AI offline detected, alerts unaffected', '≤ 1 s', '666 ms (sim.)', has(wdMax) ? `${f0(wdMax)} ms` : TODO('T3'), status(has(wdMax) ? wdMax <= 1000 : undefined)],
    ['Object name spoken', '≤ 1.0 s', '211 ms (laptop)', has(objP95) ? `${f0(objP95)} ms p95` : TODO('T4'), status(has(objP95) ? objP95 <= 1000 : undefined)],
    ['OCR read-aloud', '≤ 3 s', '1.2-1.4 s OCR (laptop)', has(textP95) ? `${f0(textP95)} ms p95` : TODO('T4'), status(has(textP95) ? textP95 <= 3000 : undefined)],
    ['Drop-off warning', '≥ 1.0 m ahead', '1.86 m (calc.)', has(drop) ? `${f1(Math.min(...drop))} m worst` : (get('manual.lidar_fitted') === false ? 'not fitted' : TODO('T7')), has(drop) ? status(Math.min(...drop) >= 1.0) : (get('manual.lidar_fitted') === false ? 'n/a' : 'pending')],
    ['Runtime', '≥ 4 h', '4.3 h (calc.)', has(runtimeH) ? `${f1(runtimeH)} h` : TODO('T6'), status(has(runtimeH) ? runtimeH >= 4 : undefined)],
    ['Worn mass', '≤ 250 g pod', '≈156 g plastic (est.)', has(get('manual.mass_g')) ? `${get('manual.mass_g')} g (dev boards)` : TODO('weigh'), has(get('manual.mass_g')) ? status(get('manual.mass_g') <= 250) : 'pending'],
  ], 0.45, 1.15, 12.43, [3.2, 1.7, 2.6, 3.05, 1.88], { size: 12, rowH: 0.46 });
  note(s, 'Where we fall short, we say so:', 'a NOT MET target stays in this table; the dev-board build is expected to miss the mass target until the PCB + Tang Nano version.', 5.95);
}

// =============================================================================== 14. maker journey
{
  const s = content('Maker Journey - Building and Testing');
  photo(s, 'build_wiring', 0.45, 1.1, 4.0, 2.45, 'wiring the sensors / dividers (team member with ID badge)');
  photo(s, 'bench_test', 4.67, 1.1, 4.0, 2.45, 'bench test: fpga_monitor on screen, hand in front of sensor');
  photo(s, 'field_walk', 8.88, 1.1, 4.0, 2.45, 'campus walk with the prototype worn');
  const days = [['7 Dec', 'parts issued · bitstream loaded'], ['8-9 Dec', 'wiring · bench tests T1-T3'],
    ['10 Dec', 'Pi 5 live · walk · T4-T8'], ['11 Dec', 'video shoot'], ['12 Dec', 'deck from measured data']];
  days.forEach((d, i) => {
    const x = 0.45 + i * 2.52;
    box(s, x, 3.85, 2.25, 0.55, d[0], i < 2 ? NAVY : SLATE, WHITE, 13);
    s.addText(d[1], { x, y: 4.45, w: 2.25, h: 0.5, fontFace: FONT, fontSize: 11, color: INK, align: 'center', margin: 0, isTextBox: true });
    if (i < 4) arrow(s, x + 2.27, 4.12, x + 2.5, 4.12);
  });
  card(s, 0.45, 5.1, 12.43, 1.05, null, [
    ['Already done before parts arrived (laptop, 6 Dec): ', 'PYNQ-Z2 port + bitstream, board-level simulation, Pi 5 live software tested end-to-end with a webcam, test scripts, UNO Q backup firmware (unit-tested), wiring diagram.'],
  ], { size: 12, bullets: false });
  note(s, 'Repository:', 'github.com/silentaf/viswa_id1 - time-stamped commits, raw logs and every script used to make this deck.');
}

// =============================================================================== 15. challenges
{
  const s = content('Challenges, Limitations and What We Learned');
  card(s, 0.45, 1.1, 6.1, 5.05, 'Challenges we solved', [
    ['Different FPGA board: ', 'kept the verified RTL by generating the same 27 MHz with an MMCM; re-ran the Stage 2 tests unchanged.'],
    ['5 V sensors on 3.3 V logic: ', 'resistor dividers on every echo line.'],
    ['Slow first announcement: ', 'speech synthesis took up to 1.7 s for a new phrase; caching voice parts cut it to ~75 ms (laptop).'],
    ['Edge flood in latency tests: ', 'motor PWM (105 kHz) swamped the GPIO timer; a PWM envelope test point that rises with the motor fixed it.'],
    ['Missing parts: ', 'a build option removes unfitted sensors from fault checks.'],
  ], { size: 15 });
  card(s, 6.75, 1.1, 6.13, 5.05, 'Honest limitations of this prototype', [
    'Dev boards make it bigger and heavier than the Stage 2 pod.',
    get('manual.lidar_fitted') === true ? 'Drop-off detection depends on the Pi calibrating the floor height at start-up.' : 'No LiDAR fitted: no drop-off alert in this prototype.',
    'HC-SR04 beams are wide (~15°); thin poles and soft surfaces reflect poorly.',
    'COCO has no auto-rickshaw or open-drain class; the pothole model is trained on few, mostly non-Indian photos.',
    'Field test with sighted, blindfolded teammates only - not yet with blind users.',
  ], { size: 15, fill: AMBERBG, line: AMBERLINE, headColor: AMBER });
}

// =============================================================================== 16. next steps
{
  const s = content('Next Steps and Cost');
  const steps = [['PCB carrier', 'KiCad board from Stage 2 + Tang Nano 9K: pod-sized'], ['PETG pod', 'print the FEA-checked pod v2'],
    ['India dataset', 'chest-height photos: rickshaw, cow, drain, pothole'], ['Ethics approval', 'with an O&M instructor'],
    ['User trial', 'blind volunteers, supervised']];
  steps.forEach((st, i) => {
    const x = 0.45 + i * 2.52;
    box(s, x, 1.2, 2.25, 0.62, st[0], NAVY, WHITE, 14);
    s.addText(st[1], { x, y: 1.88, w: 2.25, h: 0.6, fontFace: FONT, fontSize: 11, color: MUTED, align: 'center', margin: 0, isTextBox: true });
    if (i < 4) arrow(s, x + 2.27, 1.51, x + 2.5, 1.51);
  });
  card(s, 0.45, 2.8, 6.1, 3.35, 'Prototype cost (this build)', [
    ['Spent on parts: ', has(get('manual.prototype_cost_inr')) ? `₹${f0(get('manual.prototype_cost_inr'))}` : TODO('add receipts')],
    'Lab boards reused: PYNQ-Z2, Raspberry Pi 5 (not bought for this project).',
    'Stage 2 product BOM: ₹33,945 at 9 Oct quotes (Pi 5 + Tang Nano + TF-Luna + PCB).',
  ], { size: 15 });
  card(s, 6.75, 2.8, 6.13, 3.35, 'Why the architecture scales down', [
    'The safety island uses 1.3 % of the Zynq-7020 and 17 % of a ₹1,500-class Tang Nano 9K: the same RTL fits a small FPGA.',
    'The AI path is event-triggered, so a smaller compute board or a phone could take it over later.',
    'Everything runs offline: no data plan, no cloud, no privacy risk.',
  ], { size: 15, fill: GREEN, line: GREENLINE });
}

// =============================================================================== 17. references
{
  const s = content('References and Image Sources');
  card(s, 0.45, 1.1, 7.0, 5.05, 'References', [
    'Bourne R. et al., Lancet Global Health 9(2):e130-e143, 2021.',
    'Manduchi R., Kurniawan S., Mobility-related accidents experienced by people with visual impairment, Insight 4(2), 2011 (307 respondents).',
    'TUL PYNQ-Z2 reference manual; Xilinx PYNQ repository v3.0.1, boards/Pynq-Z2 base.xdc (pin constraints).',
    'AMD Vivado 2026.1 (synthesis, implementation, xsim with UNISIM MMCME2 model).',
    'Raspberry Pi 5, Pi Camera, picamera2 documentation; HC-SR04 datasheet; Benewake TF-Luna datasheet.',
    'YOLOv5n / YOLO11n (Ultralytics), RapidOCR (PP-OCR), Piper TTS (rhasspy); COCO val2017.',
    'Stage 2 design files and results: github.com/silentaf/viswa_id1.',
  ], { size: 14 });
  card(s, 7.65, 1.1, 5.23, 5.05, 'Image sources', [
    'All photos are of our own prototype and team, taken during Stage 3.',
    'Wiring and architecture diagrams are drawn from our own constraint file and code.',
    'Charts are generated from our own measurement files.',
    'Logos: Vishwakarma Awards / Maker Bhavan Foundation (official template).',
  ], { size: 15 });
}

const out = process.env.STAGE3_OUT || path.join(__dirname, 'VisionAid_Stage3_Prototype_Deck.pptx');
pres.writeFile({ fileName: out }).then((f) => {
  try { require('child_process').execSync(`zip -dq "${f}" '*/'`); } catch (e) { /* no folder entries / no zip */ }
  const todo = (fs.readFileSync(f).length, JSON.stringify(R).match(/null/g) || []).length;
  console.log('saved', f, slideNo, 'slides;', todo, 'result fields still empty');
});
