# Six pilot lamps on an Omron CP2E-E20DR-A

**English** · [Bahasa Indonesia](README.id.md) · [Omron examples](../README.md)

This ladder example was tested on an isolated CP2E-E20DR-A trainer with six 24 VDC pilot lamps. The Omron MCP backend authored and checked the project **offline**. An operator downloaded it in CX-Programmer. The agent later used the CX-Programmer GUI through Windows-MCP to compare the installed program and run three cycles. The MCP backend itself did not connect to or write to the controller.

![Webcam recording of six pilot lamps switching on in order for three cycles](../../../contoh/omron/cp2e-e20dr-a-six-lamps/media/cp2e-six-lamps.gif)

The 27-second webcam preview includes all three sequences. Waiting time between them was removed. At `00:00`, `00:09`, and `00:18`, each excerpt starts with all six lamps off. They turn on in order and go off again. This is physical footage, not a simulation or a timing measurement.

## Ladder and output map

The first scan commands all six coils OFF. Then lamps 01–06 turn on one at a time using six `TIM` instructions with BCD preset `#0010` (nominally one second per lamp). Timer rungs run in reverse order so the next timer starts on the following scan. Each output has one coil. After lamp 06, all outputs stay OFF until the next first cycle. **Starting execution starts the sequence automatically. There is no Start input or continuous loop.**

| Trainer lamp | CIO output coil |
| --- | --- |
| 01 | `100.00` |
| 02 | `100.01` |
| 03 | `100.02` |
| 04 | `100.03` |
| 05 | `100.04` |
| 06 | `100.05` |

This is the mapping verified on one trainer, not a terminal layout or wiring diagram. Use a dedicated bench with verified output/common wiring and a suitable 24 VDC lamp supply. Do not use this example for production machinery, mains wiring, or safety functions.

## Open, review, and rebuild

1. Open a copy of [CP2E_Six_Lamps.cxp](../../../contoh/omron/cp2e-e20dr-a-six-lamps/mcp/CP2E_Six_Lamps.cxp) offline in licensed CX-Programmer. Check device `CP2E`, CPU `E`, and `Main → Six_Lamp_Sequence`. The editor reports the CPU family profile; `CP2E-E20DR-A` is the physical trainer's model.
2. Review the [authored JSON](../../../contoh/omron/cp2e-e20dr-a-six-lamps/program.json), [mnemonics](../../../contoh/omron/cp2e-e20dr-a-six-lamps/program.il), [saved-CXP read-back](../../../contoh/omron/cp2e-e20dr-a-six-lamps/mcp/CP2E_Six_Lamps.readback.il), and [read-only signal map](../../../contoh/omron/cp2e-e20dr-a-six-lamps/signals.csv). Run **PLC → Compile All PLC Programs** offline. CX-Programmer 9.75 (`9.7.5.6`) reported **0 errors / 0 warnings** before and after save/reopen with Unit Ver. 1.0 selected for the program check.
3. To rebuild, use the [Omron MCP loader](../../../contoh/omron/README.md#rebuilding-through-the-installed-mcp) with the source JSON, a new output path, and an empty `CP2E / E` CXT from CX-Programmer in BCD timer mode (`--template`). The external backend needed a local CP2E-E profile correction, which is **not bundled**. Do not assume the stock draft seed or uncorrected backend supports this target. Opening the supplied CXP does not require the backend. After editing, compile, save/reopen, and read back the result.
4. For an optional hardware check, an authorized operator verifies the isolated trainer has no other loads and backs up its current project. The original test used a manual download and then **Transfer → Compare with PLC → Program(s)**. The webcam was recording before the controller started execution. Each **PROGRAM → RUN** transition started one sequence. The three runs needed no additional download, force, or ladder/parameter changes. Final observed mode: **RUN**.

## Check without a PLC

Run from the repository root with Python 3.10+ and the limited Omron scan model:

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
| Offline MCP write and independent saved-CXP read-back | 12 rungs and 35 instructions match after normalizing the first-cycle alias and timer-number padding |
| Native compile and reopen/recompile | 0 errors / 0 warnings on both runs |
| Python scan model | 81 scans at a 100 ms model step; not CX-Simulator |
| Physical controller | `Compare successful` for **Program(s)**; three sequences visible on one CP2E-E20DR-A trainer |
| CX-Simulator, timing precision, and functional safety | Not tested |

[Verification receipt and SHA-256 pins](../../../contoh/omron/cp2e-e20dr-a-six-lamps/verification.json). The hardware evidence applies only to this trainer and its six lamps. References: [CP2E hardware manual W613](https://assets.omron.eu/downloads/latest/manual/en/w613_cp2e_hardware_users_manual_en.pdf) and [CX-Programmer operation manual W446](https://files.omron.eu/downloads/latest/manual/en/w446_cx-programmer_operation_manual_en.pdf).
