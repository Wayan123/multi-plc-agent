# DVP28SV3: offline conveyor in DIADesigner

The [original request](request.json) uses direct devices in an otherwise empty LD program. `X0` seals in `M0` while `X1` and `X2` are healthy and `C0` is not done. `TMR T0 30` delays the motor command by three seconds at 100 ms per unit. `Y1` is the warning horn, `Y0` the motor command. `CNT C0 10` counts part pulses on `X3` while `Y0` is commanded. `X4` resets the counter; `Y2` indicates completion. See the [signal list](signals.csv).

The count inhibits the seal-in on the next evaluation. A held start is still a request to restart after reset. `X2` is a simulated status permissive, **not** an emergency-stop implementation. Timer resolution follows instruction 1001 in Delta's [DVP-ES3/EX3/SV3/SX3 Programming Manual](https://dl.waterse.ir/kasebi/perm/delta/manual/PLC/DELTA_IA-PLC_DVP-ES3-EX3-SV3-SX3_PM_EN_20240911.pdf). Actual timing, motion, scan behavior, wiring, transistor type and exact order code have not been tested.

## Reproduce

Use the [local empty-template and hands-off setup](../../../backends/diadesigner/README.md). Suggested agent prompt:

> With an operator-released desktop, validate request.json via delta_dia_validate, then use delta_dia_write_ladder with a fresh path, the same model and rungs and hands_off true. Require the actual compile and fresh rebuild to succeed, the checked Freewheeling (0) and MAIN_Digital rows, no local declarations, and an exact comparison of the complete vendor IL. Call delta_dia_compile and delta_dia_read_program independently on the saved job. Stop on disagreement or unexpected dialogs. Do not connect to a controller or enter simulation.

The [sanitized receipt](native-evidence.json) records the offline Windows run. The [export](program.il) is compiler text, not a writable POU. The native project stays local. The request has explanatory comments but the editor receives only the device logic. This example is not WPLSoft or PLCopen XML.

![Two native steps: reopened ladder before rebuild, then the active task and completed compiler results](native-evidence.gif)

These are two cropped step captures from `read_program`, not continuous footage or a simulation. Only the second frame shows the completed compile.
