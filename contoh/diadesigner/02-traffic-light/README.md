# Two-way traffic light — DVP28SV3

Use this as a bench indicator exercise, **not** a road signal controller. With `X0` off, both red commands are on. Enable `X0` from a cleared state. Expected phases:

| Phase | Nominal time | Active outputs |
|---|---:|---|
| Clearance before A | 2 s | Y2, Y5 |
| A green | 5 s | Y0, Y5 |
| A amber | 2 s | Y1, Y5 |
| Clearance before B | 2 s | Y2, Y5 |
| B green | 5 s | Y2, Y3 |
| B amber | 2 s | Y2, Y4 |

`T15` breaks the timer chain on the next scan. Allow for reset scans and timer resolution; these are not measured durations. Check two cycles and drop `X0` during green. Expect both reds, no simultaneous greens, and a full clearance on re-enable. This example does not diagnose stuck lamps or failed outputs.

[Request](request.json) · [Signals](signals.csv) · [Native IL](program.il) · [Receipt](native-evidence.json) · [Offline reproduction](../README.md)
