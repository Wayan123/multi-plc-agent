# DVP28SV3 engineering and simulator boundaries

## Offline engineering, 2026-12-13

English DIADesigner 1.15.0.334 on Windows. The [backend setup](../../backends/diadesigner/README.md) describes the required handover, local workspace and pin. The operator must leave the PC idle until the job finishes. Use one job at a time. If the launcher stays behind COMMGR, stop and inspect the desktop. Do not steal focus or start a second copy. An earlier launch timed out behind COMMGR; a second attempt was refused while the old process exited. New Project enters Advance automatically, unlike opening an existing file. Waiting for the Add Device control rather than clicking the hidden Advance button resolved a third stopped attempt.

`delta_dia_new_template` created a Standard Project with parameter version 01.08.30 from the product catalog. A fresh copy of its six source files opened with an empty local variable table and both `Freewheeling (0)` and `MAIN_Digital` checked. The wizard did not insert instructions. No build or IL match is claimed for an empty POU. A template digest identifies one local creation, not a universal vendor checksum. Keep the source local; do not redistribute the editor, its libraries or its installer.

For programs, require the **original build** and **rebuild from saved source** separately. Rebuild in a different directory and process without any compiler cache. Inspect active task rows and local declarations, and compare the complete text export including `TKS K0` and `END`. Compare instruction order and operands, ignoring only whitespace. See the [example inputs and receipts](../../examples/diadesigner/). An IL match does not establish timing or runtime behavior.

The [eight-network boundary probe](diadesigner-sv3-bounds.json) exercised X17, Y13, M8191, T511, C511, SET/RST, TMRH, mixed contacts and a non-leading branch. All 24 IL lines matched. Both builds reported zero errors and two duplicate-coil warnings for M400, deliberately written by SET and RST. This is an offline diagnostic, not a runtime example.

One batch was refused by the three-second idle guard before creating its first job. The first sequencer job built and rebuilt without diagnostics but lost foreground ownership before text export. It was not accepted. The check copy was closed without saving and the original left untouched. A fresh job, not a blind overwrite, is required after inspecting such a failure.

The new sequencer job passed independently. All three examples used the same newly created source template. Each build and clean rebuild reported **0 errors, 0 warnings**. The saved traffic light matched 33 IL lines across 12 networks, the interlock 30 across 5 networks and the sequencer 33 across 10 networks. Each receipt records the exact source and export fingerprints.

## COMMGR preflight, not a successful simulation

COMMGR 2.15.0.11 initially had no driver. With separate operator approval a new profile `SV3Lab` was saved as **Simulator → DVP → SV3/SX3**, port 10002. The routing tree reported START, and the matching local process was `DVPSimulator_SV3.exe` launched by COMMGR. Its TCP listener bound to `0.0.0.0:10002`, not just loopback. Two enabled inbound Allow rules applied to the executable on Private and Public profiles with remote address Any. This does not prove external reachability, but isolation was not established. The driver was stopped; the tree reported STOP. The saved profile remains. No firewall change, Connect, download, mode change, I/O forcing or program execution took place. The router exposes no live or simulator operations.

### Future isolated test (separate authorization required)

1. Obtain permission for an isolated test host or operator-managed inbound restrictions. Verify effective restrictions for all interfaces and profiles **before** starting the simulator. Do not relax firewall rules or use a serial, USB, Ethernet or forwarded route. If isolation cannot be demonstrated, keep the driver stopped.
2. On a disposable copy of a verified example, confirm the exact profile, virtual CPU family, local simulator process, port owner and absence of non-local peers. Confirm the DIADesigner Communication Settings driver by name and that forwarding is disabled. Stop on an unexpected driver, ambiguous CPU or physical destination.
3. Only within the approved virtual scope, load the matching test program into that virtual CPU. Verify correspondence before RUN. Start with cleared memory and all requests off. Exercise the scenario in the example README, recording inputs, outputs, timer transitions and scan observations. Keep observations separate from Python scenario expectations.
4. End monitoring, disconnect, stop only the owned simulator driver, and confirm STOP and removal of its listener. Preserve the observations separately from engineering receipts. Never use this procedure to commission hardware.

Delta's [COMMGR example](https://www.deltaww.com/en-US/service-support/faq/343) describes driver creation and selection for another family, and its [simulator notes](https://www.deltaww.com/en-US/service-support/faq/332) explain timing limitations. Neither is evidence of SV3 program execution.
