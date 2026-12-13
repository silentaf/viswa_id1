"""Draws the Stage 3 prototype wiring diagram (PYNQ-Z2 safety island + Raspberry Pi 5) from the pin tables
in BRINGUP.md / design/fpga/pynq_z2/visionaid_pynqz2.xdc.  Output: hardware/wiring_pynqz2.png (+ copy in ppt/assets).
Run: tools/pi-env/bin/python hardware/make_wiring_diagram.py
"""
import os
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.patches import FancyBboxPatch         # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NAVY, SLATE, GREEN, RED, INK, MUTED, CARD = '#25325F', '#5B6BA8', '#3F6E12', '#B3261E', '#1F2937', '#5F6B7A', '#F3F5FA'

fig, ax = plt.subplots(figsize=(16, 9), dpi=150)
ax.set_xlim(0, 16)
ax.set_ylim(0, 9)
ax.axis('off')


def box(x, y, w, h, title, fc, tc='white', fs=12, sub=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc=fc, ec=fc))
    ax.text(x + w / 2, y + h - 0.28, title, ha='center', va='top', color=tc, fontsize=fs, weight='bold')
    if sub:
        ax.text(x + w / 2, y + h - 0.62, sub, ha='center', va='top', color=tc, fontsize=fs - 3)


def pin_rows(x, y0, rows, w, align='left', color=INK, off=0.62, step=0.36):
    for i, (pin, label) in enumerate(rows):
        y = y0 - i * step
        ax.text(x, y, pin, ha=align, va='center', fontsize=10, weight='bold', color=color, family='DejaVu Sans Mono')
        ax.text(x + (off if align == 'left' else -off), y, label, ha=align, va='center', fontsize=9.5, color=INK)


def wire(x1, y1, x2, y2, color=SLATE, label=None, lw=1.6):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='-|>', color=color, lw=lw,
                                                                    shrinkA=0, shrinkB=0))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.11, label, ha='center', va='bottom', fontsize=8.5, color=color)


# ---------------- PYNQ-Z2 (centre)
box(5.2, 0.55, 5.0, 7.9, 'PYNQ-Z2  -  FPGA safety island', NAVY, fs=14, sub='Zynq-7020 logic · 27 MHz · Stage 2 RTL')
ax.add_patch(FancyBboxPatch((5.4, 2.45), 2.25, 5.1, boxstyle='round,pad=0.02,rounding_size=0.08', fc='white', ec='white'))
ax.text(6.52, 7.38, 'Arduino hdr · 3.3 V', ha='center', fontsize=10, weight='bold', color=NAVY)
ard = [('D0', 'LiDAR TX →'), ('D1', 'LiDAR RX ←'), ('D2', 'trig L'), ('D3', 'echo L'), ('D4', 'trig R'), ('D5', 'echo R'),
       ('D6', 'trig H'), ('D7', 'echo H'), ('D8', 'motor L'), ('D9', 'motor R'), ('D10', 'buzzer'),
       ('D11', 'READ'), ('D12', 'MODE'), ('D13', 'QUIET')]
pin_rows(5.55, 7.05, ard, 2.2, step=0.335)
ax.add_patch(FancyBboxPatch((7.85, 5.55), 2.15, 2.0, boxstyle='round,pad=0.02,rounding_size=0.08', fc='white', ec='white'))
ax.text(8.92, 7.38, 'Pmod JB  →  Pi 5', ha='center', fontsize=10, weight='bold', color=NAVY)
pin_rows(9.85, 7.05, [('JB1', '← Pi TX'), ('JB2', 'Pi RX →'), ('JB3', '← heartbeat'), ('JB4', 'FAULT_N →'), ('JB5', 'GND')], 2.0,
         align='right')
ax.add_patch(FancyBboxPatch((7.85, 3.0), 2.15, 2.25, boxstyle='round,pad=0.02,rounding_size=0.08', fc='white', ec='white'))
ax.text(8.92, 5.08, 'Pmod JA  test points', ha='center', fontsize=10, weight='bold', color=NAVY)
pin_rows(9.85, 4.75, [('JA1', 'echo L'), ('JA2', 'motor L on'), ('JA3', 'motor R on'), ('JA4', 'buzzer'), ('JA5', 'GND')], 2.0,
         align='right')
ax.text(7.7, 1.65, 'BTN0 READ · BTN1 MODE · BTN2 QUIET · BTN3 reset\n'
                   'LD0/1 motors · LD2 drop · LD3 fault\nLD4 red = AI offline · LD5 green 1 Hz = alive',
        ha='center', va='center', fontsize=9.5, color='white')
ax.text(7.7, 0.75, 'Power: micro-USB (5 V) from the power bank', ha='center', fontsize=9.5, color='#CADCFC')

# ---------------- left: sensors and outputs
box(0.3, 6.15, 3.6, 2.1, '3 × HC-SR04 ultrasonic', SLATE, sub='L 15° left · R 15° right · H 25° up\nVCC 5 V · TRIG ← D2 / D4 / D6')
ax.text(2.1, 6.62, 'ECHO (5 V) → 1 kΩ → D3 / D5 / D7\n+ 2.2 kΩ from pin to GND', ha='center', va='center', fontsize=9.5, color='white', weight='bold')
wire(3.92, 7.2, 5.5, 6.0, SLATE)
box(0.3, 4.55, 3.6, 1.45, 'TF-Luna LiDAR (optional)', SLATE, sub='floor, 35° down · 5 V\nTXD → D0 · RXD ← D1')
wire(3.92, 5.25, 5.5, 7.05, SLATE)
box(0.3, 2.55, 3.6, 1.7, '2 × coin motors + buzzer', GREEN, sub='NPN (BC547) per output, 1 kΩ base\nmotors 3V3 + flyback diode\nbuzzer 5 V')
wire(5.5, 4.35, 3.92, 3.4, GREEN)
box(0.3, 0.55, 3.6, 1.7, '3 strap buttons', SLATE, sub='READ D11 · MODE D12 · QUIET D13\nto GND (internal pull-ups)')
wire(3.92, 1.4, 5.5, 2.7, SLATE)

# ---------------- right: Pi 5
box(12.0, 2.3, 3.7, 6.15, 'Raspberry Pi 5  -  AI path', '#36456F', fs=14, sub='YOLO · OCR · Piper TTS (EN/HI) · logs')
pi = [('pin 8', 'GPIO14 TX → JB1'), ('pin 10', 'GPIO15 RX ← JB2'), ('pin 11', 'GPIO17 heartbeat → JB3'),
      ('pin 13', 'GPIO27 ← JB4 FAULT_N'), ('pin 6', 'GND — JB5')]
ax.add_patch(FancyBboxPatch((12.15, 5.15), 3.4, 2.35, boxstyle='round,pad=0.02,rounding_size=0.08', fc='white', ec='white'))
pin_rows(12.25, 7.25, pi, 3.3, off=0.95)
ax.text(12.25, 5.35, 'join only GND, never 3V3 / 5V', fontsize=9, color=RED, weight='bold')
ax.add_patch(FancyBboxPatch((12.15, 2.5), 3.4, 2.45, boxstyle='round,pad=0.02,rounding_size=0.08', fc='white', ec='white'))
pin_rows(12.25, 4.7, [('CSI 0', 'Pi Camera'), ('pin 3,5', 'MPU-6050 SDA, SCL'), ('pin 1,9', 'MPU-6050 3V3, GND'),
                      ('BT', 'bone-conduction headset'), ('pin 15', 'test JA1 (16: JA2, 18: JA4)')], 3.3, off=0.95)
wire(10.2, 6.9, 12.0, 6.9, NAVY, 'status 50/s', lw=2.2)
wire(12.0, 6.35, 10.2, 6.35, NAVY, 'cmd + heartbeat', lw=2.2)
wire(10.2, 3.9, 12.0, 3.4, MUTED, 'tests only')
box(12.0, 0.55, 3.7, 1.45, 'Power bank (USB-C PD)', '#8A94A6', sub='Pi 5: 5 V / 3 A+\nPYNQ-Z2: second port')

fig.text(0.5, 0.03, 'VisionAid Stage 3 prototype wiring, drawn from visionaid_pynqz2.xdc.  All PYNQ-Z2 I/O is 3.3 V: '
         'every HC-SR04 echo line goes through the divider.', ha='center', fontsize=10, color=MUTED)
out = os.path.join(HERE, 'wiring_pynqz2.png')
fig.savefig(out, bbox_inches='tight', facecolor='white')
shutil.copy(out, os.path.join(HERE, '..', 'ppt', 'assets', 'wiring_pynqz2.png'))
print('saved', out)
