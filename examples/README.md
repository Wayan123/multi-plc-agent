# PLC examples

**English** · [Bahasa Indonesia](README.id.md)

Browse by engineering tool. Each example describes what was verified: native compile and read-back, simulation, or a separate physical test. These are training examples, not production or functional-safety designs.

- [Omron CX-Programmer](omron/): digital I/O, analog scaling, Modbus, traffic lights, and a six-lamp hardware demo.
- [Omron Sysmac Studio](sysmac/01-digital-interlock/): NX1P2 interlock and saved PrimaryTask assignment.
- [Mitsubishi GX Works2](mitsubishi/): FX3U interlock, timed start/stop and traffic lights, with GX Simulator2 observations.
- [Siemens TIA Portal](../README.md#siemens-examples): conveyor, interlocks, analog I/O, and traffic lights.
- [Outseal Studio](../README.md#outseal-examples): conveyor, interlocks, start/stop, and traffic lights.
- [Haiwell Happy](../README.md#haiwell-examples): conveyor, interlocks, start/stop, and traffic lights.
- [Delta WPLSoft](../README.md#delta-examples): SS2 conveyor, interlocks, start/stop, traffic lights and [ES2 batch progress](delta/08-es2-batch-progress/).
- [Delta DIADesigner](diadesigner/): DVP28SV3 conveyor, traffic light, interlock and sequencer.
- [Schneider Machine Expert Basic](../README.md#schneider-examples): conveyor, interlocks, start/stop, traffic lights and [TM221C24R batch progress](schneider/08-batch-progress/) (vendor-specific, outside the seven-case matrix).
- [CODESYS](../README.md#codesys-examples): conveyor, interlocks, start/stop, and traffic lights.
- [Beckhoff TwinCAT](../README.md#beckhoff-examples): [CX7000 ARMV7-M conveyor](beckhoff/03-cx7000-conveyor/), [CX7028 digital mapping](beckhoff/04-cx7028-digital-conveyor/), RT x64 ladder examples and a separate process-simulation pilot.

The [capability matrix](#available-catalog) lists the available cases and gaps. Both languages use the same PLC projects, recordings and verification receipts.

These are original examples authored through the existing PLC MCP backends. The checked entries below have actual vendor compilation and saved native readback evidence. **Checked does not mean simulated, commissioned, safety-certified or tested on a physical PLC.** Each example carries English instructions, a read-only signal map and source/evidence SHA-256 pins.

The user-approved scope is capability-adapted: do not invent four AI/two AO, fourteen physical outputs, a second CPU model or a working Modbus driver to fill a table. Empty/unchecked cells are deliberate, not hidden implementations.

## Available catalog

The original [seven Omron CX-Programmer examples](omron/README.md) remain available, including their separately qualified analog, scaling and XY-MD02 cases.

Separate from those canonical cases, the [28-profile Omron instruction extension](omron/cpu-probes/extended/) provides ready CP1H/CP2E/CP1L/CJ2 native projects, English LD/scenarios, compiler evidence and native step GIFs. Each passed compile/save/reopen/read-back with 0 errors / 2 documented SET/RSET warnings. Python model results are distinct from the two blocked CX-Simulator attempts; no hardware result is claimed. [Every profile is linked individually in the root README](../README.md#extended-cp1lcj2-and-cp1hcp2e-instruction-examples).

The [CP2E-E20DR-A six-pilot-lamp bench example](omron/cp2e-e20dr-a-six-lamps/) is separate from the numbered cases. It has native compile and saved readback, an online program comparison, and video of three runs on one physical training panel. The operator downloaded the program outside MCP.

| Backend / offline target | 01 Interlock + horn | 02 Start/stop + horn | 03 Four AI / two AO | 04 Analog scaling | 05 XY-MD02 | 06 Alternative XY-MD02 | 07 Traffic + pedestrian |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NX1P2-1040DT (sysmac) | [x] [Example 01](sysmac/01-digital-interlock/) | [ ] Not verified | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not verified |
| FX3U (mitsubishi) | [x] [Example 01](mitsubishi/01-digital-interlock/) | [x] [Example 02](mitsubishi/02-digital-start-stop/) | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [x] [Example 07](mitsubishi/07-traffic-light/) |
| CPU 1212C DC/DC/DC (siemens) | [x] [Example 01](siemens/01-digital-interlock/) | [x] [Example 02](siemens/02-digital-start-stop/) | [x] [Example 03](siemens/03-analog-io/) | [x] [Example 04](siemens/04-analog-scaling/) | [ ] Not implemented | [ ] Not implemented | [x] [Example 07](siemens/07-traffic-light/) |
| Outseal Nano V5 / Mega V3 (outseal) | [x] [Example 01](outseal/01-digital-interlock/) | [x] [Example 02](outseal/02-digital-start-stop/) | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [x] [Example 07](outseal/07-traffic-light/) |
| AT16S0T/P (haiwell) | [x] [Example 01](haiwell/01-digital-interlock/) | [x] [Example 02](haiwell/02-digital-start-stop/) | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [x] [Example 07](haiwell/07-traffic-light/) |
| DVP-SS2 (delta) | [x] [Example 01](delta/01-digital-interlock/) | [x] [Example 02](delta/02-digital-start-stop/) | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [x] [Example 07](delta/07-traffic-light/) |
| TM221M16R/G (schneider) | [x] [Example 01](schneider/01-digital-interlock/) | [x] [Example 02](schneider/02-digital-start-stop/) | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [x] [Example 07](schneider/07-traffic-light/) |
| CODESYS Control Win V3 x64 (codesys) | [x] [Example 01](codesys/01-digital-interlock/) | [x] [Example 02](codesys/02-digital-start-stop/) | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [x] [Example 07](codesys/07-traffic-light/) |
| TwinCAT RT (x64) (beckhoff) | [x] [Example 01](beckhoff/01-digital-interlock/) | [x] [Example 02](beckhoff/02-digital-start-stop/) | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [ ] Not implemented | [x] [Example 07](beckhoff/07-traffic-light/) |

**27 native-accepted cases:** three digital/traffic cases on eight backends, two Siemens analog cases and one Sysmac interlock. Case 02 is a different behavior specification, not a claim of a distinct analog-equipped CPU on every backend.

**Delta DVP28SV3 offline LD.** The [DIADesigner catalog](diadesigner/) includes the conveyor, two-way traffic light, forward/reverse interlock and three-step sequencer. All four have native build and saved-program readback evidence. The DVP-SS2 examples use WPLSoft instead.

### Unchecked topics and concrete prerequisites

- [ ] **XY-MD02 cases 05 and 06 on the new target set.** None of the six in-repository backend dialects used here exposes a verified serial Modbus master transaction for this sensor. For Siemens, a real RS-485 module/port configuration, installed native Modbus FB/interface, request-buffer ownership and timeout/error/stale-data contract still need native integration and independent validation. The presence of an RS-485 port or successful boolean-LD build is not proof of that integration. Use the existing [Omron Modbus examples](omron/README.md), not a renamed or mocked serial driver.
- [ ] **Four AI/two AO on Outseal.** The verified Nano/Mega profiles expose two analog inputs, not the requested four-AI/two-AO combination. This does not assert that every future Outseal variant is incapable of analog expansion.
- [ ] **Analog/scaling on Haiwell, Delta SS2 and Schneider M221 in this catalog.** Existing example dialects/fixtures do not provide a verified complete four-AI/two-AO channel configuration and analog instruction path. Select suitable modules/CPU and verify native instructions and data representation first.
- [ ] **Analog/scaling on CODESYS and TwinCAT in this catalog.** Current targets are logical software-PLC fixtures; physical terminal/device mapping, analog representation and quality bits are not configured. The CPU/runtime name alone does not establish analog I/O support.
- [ ] **Sysmac cases 02 and 07.** Case 01 passed on NX1P2-1040DT. Verify the remaining programs and their startup assignments independently before publishing them.
- [ ] **Mitsubishi analog and serial examples.** The FX3U runs cover only 01, 02 and 07. No analog module, sensor transaction or physical output mapping was tested.
- [ ] **Physical CX7000 I/O.** The [CX7028 example](beckhoff/04-cx7028-digital-conveyor/) verifies saved channel links for revision 0121. It does not identify a connected controller or test wiring.

## Conveyor process-simulation pilot

The [Beckhoff + Open Industry conveyor pilot](beckhoff/02-oip-conveyor/) adds a separate measured example: eight native LD rungs with save/reopen, matching independent export and 0 native errors / 0 warnings. The same nine scenarios / 54 checks passed on OIP IEC/Jolt, real OpenPLC v4.3.2 over Modbus TCP and licensed native Beckhoff Usermode Runtime 1.27.1 over ADS. Its MCP CLI recreates the scene and rejects an E-stop-interlock mutant in a separate internal-simulation project. A held-photoeye restart regression exposed and corrected duplicate counting in the new pilot.

The GIF shows **OIP internal IEC/Jolt execution**, not a native-runtime recording. OpenPLC and Beckhoff execution are evidenced separately by transport, tag and physical-cargo traces. The first native transfer smoke missed a timing deadline; a later complete run passed with unchanged controller/task/assertions, so no deterministic usermode timing is promised. ADS runner shutdown was independently red/green tested to clear active commands and reset the counter. The pilot does not test physical I/O, CX7000/ARM or hardware. The pilot is separate from the teaching matrix above.

## Shared behavior specification

### 01 and 02: start/stop and a three-second horn

- Begin with cleared non-retained example state. A StartPB held at initial startup must not start Motor.
- Release StartPB with every permissive healthy to arm the next start. A subsequent StartPB seals RunRequest.
- Horn sounds while RunRequest is true and its 3 s TON is incomplete; Motor is commanded only when the TON completes.
- StopHealthy or EStopHealthy FALSE drops RunRequest, Motor and Horn in the logic scan. Case 01 additionally requires GuardHealthy. Case 02 omits that guard input.
- Restoring a permissive while StartPB remains held must not restart. Release and press again. Status inputs are not safety-rated control functions.

### 07: fourteen independent lamp commands

Each of north, south, east and west has its own red, yellow and green command. A separate red/green pedestrian pair serves one crossing. North/south share timing, as do east/west, but the fourteen output instructions/signals are separate. This example cycles the pedestrian phase automatically; it does not implement a pedestrian push-button request.

| Phase | Nominal duration | Vehicle commands | Pedestrian |
| --- | --- | --- | --- |
| 0 | 2 s | All red | Red |
| 1 | 10 s | North/south green; east/west red | Red |
| 2 | 3 s | North/south yellow; east/west red | Red |
| 3 | 2 s | All red | Red |
| 4 | 10 s | East/west green; north/south red | Red |
| 5 | 3 s | East/west yellow; north/south red | Red |
| 6 | 2 s | All red | Red |
| 7 | 5 s | All red | Green |

All timer/hold/advance conditions are captured before phase bits change, avoiding a stale timer Q cascading through phases in one scan. Only a unique active phase can permit green/yellow; overlapping phases command all vehicle red and pedestrian red. This is not proof of recovery/liveness from corrupt state, physical all-red operation, power-loss behavior or stuck-output detection. Timer resolution and scan quantization differ by vendor.

The Mega V3 Outseal profile supplies fourteen distinct physical output addresses. The other traffic fixtures use fourteen internal/logical commands; they do not claim fourteen terminals on a smaller CPU. Begin with cleared non-retained state. **Educational use only; not a public-road controller or functional-safety design.**

### 03 and 04: Siemens numeric analog examples

CPU 1212C with SM1231 AI4 and SM1232 AQ2. Four signed INT input words, two independent signed output command words and separate input nominal-range flags. Enable FALSE forces both output words to zero. Case 04 uses DINT intermediates for raw -27648..27648 to engineering -1000..1000 and the inverse, with clamping and integer division toward zero. Raw numeric limits are an example contract; electrical channel range, sensor calibration, quality diagnostics and actuator energy must be independently verified.

| Check | Input | Expected numeric result |
| --- | --- | --- |
| Input lower endpoint | -27648 raw | -1000 EU |
| Input midpoint | 0 raw | 0 EU |
| Input upper endpoint | 27648 raw | 1000 EU |
| Input above nominal | 32767 raw | 1000 EU; InRange FALSE |
| Output negative endpoint | -1000 EU, enabled | -27648 raw |
| Output above command limit | 2000 EU, enabled | 27648 raw |
| Disabled output | Any command, disabled | 0 raw |

These are expected arithmetic values, **not measurements from a simulator or PLC**. The native Siemens source and actual saved readback are provided for independent review.

## Reproduce and verify

1. Read the selected example README and its limitations. Use your installed licensed vendor tool and a fresh scratch project; never overwrite the bundled original to try a change.
2. Configure only that backend in multi-plc-agent. Call list_plc_backends first; use the complete request.json or Siemens source documents, not a screenshot or a manually drawn substitute.
3. Validate, author through MCP, compile in the native tool, save/close/reopen and independently read back the actual stored ladder/declarations/task where applicable. Record failed and recovered steps separately.
4. Use signals.csv as a **read-only logical contract** for future HMI-AI/content-studio work. It neither creates an HMI nor establishes live signal correspondence. Analog lists have scale columns: `factor`, or `raw_min`, `raw_max`, `value_min` and `value_max`. In those rows, `unit` is the unit **after** scaling, so do not show the raw PLC value with it. Omron examples 03 to 06 also have `valid_signal`: show the value only while the BOOL signal named there is on. Examples 03 and 04 have `alarm`: `off` marks a value that repeats another one, so that one failed channel raises one alarm. [multi-hmi-agent](https://github.com/Wayan123/multi-hmi-agent/blob/main/examples/nodered/multi-plc/README.md#show-values-in-real-units) reads these columns.
5. Before equipment use, separately perform vendor-simulator behavior tests, then appropriately authorized hardware checks with independent safety hardware. Do not infer those from a compiler result.

Local regression command from the repository root:

```sh
python3 -m pytest tests/test_teaching_cases.py -q
```

The 40 digital tests interpret the lowered requests to check held-start/rearm, interlock loss, phase progression, conflict inhibition and fourteen lamp commands across eight dialects (including Sysmac, where only case 01 has native acceptance here). They are deterministic **model checks, not vendor simulator execution**. Siemens has independent native compile/readback evidence but is not run by that model interpreter.

The [generator](teaching_cases.py) produces original canonical digital cases and existing backend requests; the shared IEC LD codec remains unchanged. No runtime, HMI application, new third-party backend or fake Modbus response service was added. Consumers must review the new paths and hashes in the [Omron rebuild guide](omron/REBUILD.md). New videos/GIFs have not been recorded for these cases.
