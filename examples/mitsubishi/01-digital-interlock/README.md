# 01 · Guarded start with a warning horn

**English** · [Bahasa Indonesia](README.id.md) · [Offline procedure](../README.md)

Set virtual StopHealthy (X1), EStopHealthy (X2) and GuardHealthy (X3) high. X0 is Start. If X0 is held while enabling the permissives, neither output may start. Release X0 to arm M0, then press it to seal M1. Y1 sounds while T0 counts to K30 (3 seconds at 100 ms per tick). Y0 turns on after the delay, with Y1 off.

In GX Simulator2 we dropped X3 while the motor was on. Both outputs went off. Restoring X3 with X0 held beyond the preset did not restart the motor. A fresh release and press started the horn again. Dropping X1 stopped it. This exercise uses simulated healthy bits, not a safety circuit.

GX Works2 reported 27 steps. Both saved networks, 25 instructions including END and nine comments matched.

[Ladder input](request.json) · [MAIN export](native/MAIN.csv) · [Saved readback](native/readback.json) · [Signals](signals.csv) · [Verification receipt](native-evidence.json) · [SHA-256](source-files.json)
