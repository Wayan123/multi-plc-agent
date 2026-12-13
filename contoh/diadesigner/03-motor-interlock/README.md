# Forward/reverse interlock — DVP28SV3

Use two **indicators**, not a motor. `X0` is a healthy permissive. With `X1` and `X2` both released and outputs off, a neutral scan arms `M100`. Press forward (`X1`) or reverse (`X2`) to seal in `Y10` or `Y11`. The parallel contacts follow a series permissive. `Y10` and `Y11` use octal numbering and export as `Y0.8` and `Y0.9`.

Check both directions from cleared memory. Pressing both buttons together must not start either direction. Pressing the opposite button while running must drop the active command, not immediately reverse it. Holding a button across a loss and return of `X0` must not restart the command. Release both buttons before starting again.

One neutral scan is **not** a motor stopping delay. This example has no contactor feedback, mechanical interlock, standstill detection or safety-rated stop. It does not establish safe reversal on a machine.

[Request](request.json) · [Signals](signals.csv) · [Native IL](program.il) · [Receipt](native-evidence.json) · [Offline reproduction](../README.md)
