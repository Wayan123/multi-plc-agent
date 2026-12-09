# Six pilot lamps on an Omron CP2E-E20DR-A

A `multi-plc-agent` ladder example tested on an isolated CP2E-E20DR-A training panel with six 24 VDC pilot lamps. The MCP workflow authored and checked the project **offline**. The operator downloaded it using CX-Programmer. The agent later used the CX-Programmer GUI through Windows-MCP to compare the installed program and run the bench test. The PLC backend itself did not connect to or write to the controller.

![Webcam recording of all six lamps lighting in order on the physical training panel for three cycles](media/cp2e-six-lamps.gif)

The 27-second GIF is cropped webcam footage, not a simulator or a generated animation. It shows all three complete sequences and cuts the waits between them. Each nine-second excerpt starts with the lamps off: `00:00`, `00:09`, and `00:18`. All six lamps were observed in order, then all were off. The preview is not a timing or electrical measurement.

## Ladder and output map

On the first scan, the ladder commands all six coils OFF. Then lamps 01–06 turn on one at a time using six `TIM` instructions (`#0010` BCD, nominally one second per lamp). The timer rungs run in reverse order so the next timer starts on the following scan. One coil writes each output. All six remain OFF after lamp 06 until the next first cycle. **Starting execution starts the sequence automatically; there is no Start input or continuous loop.**

| Trainer lamp | CIO output coil |
| --- | --- |
| 01 | `100.00` |
| 02 | `100.01` |
| 03 | `100.02` |
| 04 | `100.03` |
| 05 | `100.04` |
| 06 | `100.05` |

The numbers above are the confirmed mapping on this trainer, not terminal labels or a wiring diagram. Use a dedicated bench with verified output/common wiring and a suitable 24 VDC lamp supply. This example is not for production machinery, mains wiring, or safety functions.

## Open, review, and rebuild

1. Open a copy of [CP2E_Six_Lamps.cxp](mcp/CP2E_Six_Lamps.cxp) offline in licensed CX-Programmer. Check the editor device `CP2E`, CPU `E`, and `Main → Six_Lamp_Sequence`. The editor reports the family profile; `CP2E-E20DR-A` is the physical trainer's model, not a different editor CPU name.
2. Review the [authored JSON](program.json), [mnemonics](program.il), [saved-CXP read-back](mcp/CP2E_Six_Lamps.readback.il), and [read-only signal map](signals.csv). Run **PLC → Compile All PLC Programs** offline. For this example, CX-Programmer 9.75 (`9.7.5.6`) reported **0 errors / 0 warnings**, before and after save/reopen, with Unit Ver. 1.0 selected for the program check.
3. To rebuild rather than inspect the supplied CXP, use the [Omron MCP loader](../README.md#rebuilding-through-the-installed-mcp) with this `program.json`, a new output path, and a genuine empty CX-Programmer CXT template for `CP2E / E` in BCD timer mode (`--template`). The original MCP build required a local CP2E-E profile correction in the external backend. That correction is **not bundled**; the stock draft seed or an uncorrected backend must not be assumed to support this target. Opening the supplied CXP does not require that backend. After any edit, compile, save/reopen, and read back again.
4. **Optional isolated hardware check:** An authorized bench operator checks that the trainer has no other loads and backs up its current project. The original test used a manual program download in CX-Programmer and then **Transfer → Compare with PLC → Program(s)**. After comparison, recording began before starting execution. Each subsequent **PROGRAM → RUN** transition ran one sequence; the three recorded cycles needed no additional download, force, or change to the ladder or PLC parameters. The final observed mode was RUN.

## Check without a PLC

From the repository root, use Python 3.10+ and the existing limited Omron scan model:

```sh
PYTHONPATH=contoh/omron python3 - <<'PY'
import json
from pathlib import Path
from offline import Machine

source = Path('contoh/omron/cp2e-e20dr-a-six-lamps/program.json')
program = json.loads(source.read_text(encoding='utf-8'))
rungs = [rung for section in program['sections'] for rung in section['rungs']]
lamps = [f'100.{n:02}' for n in range(6)]
machine = Machine()
for scan in range(81):
    machine.scan(rungs, {}, 100)
    expected = [lamps[scan // 10]] if 0 < scan < 60 else []
    observed = [lamp for lamp in lamps if machine.bit(lamp)]
    if observed != expected:
        raise AssertionError((scan, expected, observed))
print('81 scans passed: startup OFF, six outputs in order, then sustained OFF')
PY
```

## What was verified

| Evidence | Result |
| --- | --- |
| Offline MCP write and independent saved-CXP read-back | 12 non-empty rungs and 35 instructions match after normalizing the first-cycle alias and timer-number padding |
| CX-Programmer native compile and reopen/recompile | 0 errors / 0 warnings on both runs |
| Python scan model | 81 scans at a 100 ms model step; not CX-Simulator |
| Physical controller | `Compare successful` for **Program(s)**; three webcam-observed sequences on one CP2E-E20DR-A trainer |
| CX-Simulator, timing precision, and functional safety | Not tested |

[Verification receipt and SHA-256 pins](verification.json). Only this example has this hardware evidence; it does not qualify the other Omron profiles or loads. Vendor references: [CP2E hardware manual W613](https://assets.omron.eu/downloads/latest/manual/en/w613_cp2e_hardware_users_manual_en.pdf) and [CX-Programmer operation manual W446](https://files.omron.eu/downloads/latest/manual/en/w446_cx-programmer_operation_manual_en.pdf).
