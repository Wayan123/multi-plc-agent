# 07 · Four-way traffic lights with a pedestrian phase

**English** · [Bahasa Indonesia](README.id.md) · [Offline procedure](../README.md)

With cleared memory, the controller starts at all red. M11–M18 select eight phases: all red (2 s), north/south green (10 s), north/south yellow (3 s), all red (2 s), east/west green (10 s), east/west yellow (3 s), all red (2 s), pedestrian green (5 s). T0–T7 use 100 ms ticks. M19–M34 capture hold and advance conditions before the phase writes. M35–M39 permit a movement only for a single valid phase. The fourteen lamps are internal M100–M113, not wired outputs.

M10 is set once to mark initialization. The static checker reported `LATCH_WITHOUT_RESET` as information. Restart the exercise with cleared state. In the scan model overlapping stages inhibited green and yellow; this does not demonstrate recovery or traffic safety.

GX Simulator2 showed M18 → M11 → M12 → M13 → M14 → M15 → M16 → M17 → M18 over 132 screen samples. Capture started mid-phase. The timestamps do not measure a full period, scan times or the fourteen lamp states. GX Works2 reported 182 steps. All 41 saved networks, 166 instructions including END and 52 comments matched.

[Ladder input](request.json) · [MAIN export](native/MAIN.csv) · [Saved readback](native/readback.json) · [Signals](signals.csv) · [Verification receipt](native-evidence.json) · [SHA-256](source-files.json)
