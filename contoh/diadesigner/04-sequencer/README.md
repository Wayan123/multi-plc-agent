# Three-station, one-cycle sequencer — DVP28SV3

Enable `X17` with all three start buttons released. After one idle scan, press any one of `X10`, `X11` or `X12`. The three parallel legs feed `M200`. From cleared state, expect one pass through `Y11` (750 ms), `Y12` (500 ms) and `Y13` (250 ms), then all off. These are nominal `TMRH` intervals, not measured pulse widths.

Repeat from each station. Hold a start through completion: the sequence must not loop. Release all stations while idle before a fresh press. Drop `X17` during a step: outputs should turn off and the next accepted cycle should start at step one. `X17` exports as `X0.15` and `Y13` as `Y0.11`. Check the output commands with indicators only.

[Request](request.json) · [Signals](signals.csv) · [Native IL](program.il) · [Receipt](native-evidence.json) · [Offline reproduction](../README.md)
