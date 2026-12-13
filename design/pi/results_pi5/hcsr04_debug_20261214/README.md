# HC-SR04 bring-up on the UNO Q, 13-14 Dec 2026 (measured; logs in this folder)
- 3.3 V supply, ECHO -> D3: firmware reports LEFT = FAULT (no echo rise within 5 ms, every ping)   mon1.log
- 5 V supply, ECHO via 100 ohm / 200 ohm divider -> D3: same FAULT                              mon4.log
- Diagnostic sketch (firmware/unoq_sensor_diag): 10 pings/s on D2, D3 never HIGH               diag1.log
- Divider midpoint moved to A0 (analog): peak 19-90 mV, later ~190 mV, never the ~3.3 V an echo gives  diag3/diag4/usdiag.log
  (in usdiag.log 'echoes_seen' counts D3, which by then carried the IR module's idle HIGH: ignore it)
- Result: the HC-SR04 channel is wired and driven by the UNO Q but received no echo in any test, so the island
  flags it ("check device"). Obstacle detection in the demo uses an IR obstacle module on the LEFT channel
  (on/off, no distance), firmware IR_LEFT=1. IR raw level check: irdiag.log / irdiag3.log
