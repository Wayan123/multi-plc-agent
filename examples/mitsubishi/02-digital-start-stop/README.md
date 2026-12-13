# 02 · Timed start/stop

**English** · [Bahasa Indonesia](README.id.md) · [Offline procedure](../README.md)

X1 (StopHealthy) and X2 (EStopHealthy) must be high. There is no guard input in this case. Release Start (X0) to arm M0 and press it to latch the run request M1. The non-retentive timer T0 uses K30 at 100 ms per tick. Y1 warns during the delay. After three nominal seconds Y1 drops and Y0 starts.

GX Simulator2 showed both outputs off when X0 was held before enabling X1 and X2. Releasing and pressing X0 produced the warning and motor sequence. Dropping X2 while running cleared the outputs. With X0 still held, restoring X2 did not restart them. The next release and press sounded the horn, and dropping X1 stopped it. X2 is a training signal, not an emergency-stop implementation.

GX Works2 reported 26 steps. Both saved networks, 24 instructions including END and eight comments matched.

[Ladder input](request.json) · [MAIN export](native/MAIN.csv) · [Saved readback](native/readback.json) · [Signals](signals.csv) · [Verification receipt](native-evidence.json) · [SHA-256](source-files.json)
