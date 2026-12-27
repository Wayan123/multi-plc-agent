# multi-plc-agent

**English** · [Bahasa Indonesia](README.id.md)


One MCP server that lets an AI agent write ladder logic in many PLC engineering tools: Mitsubishi GX Works2, Siemens TIA Portal, Omron CX-Programmer and Sysmac Studio, CODESYS, Schneider Machine Expert - Basic, Delta WPLSoft and DIADesigner, Beckhoff TwinCAT, Outseal Studio and Haiwell Happy.

multi-plc-agent starts one MCP server per tool, gives every tool a vendor prefix (`mitsubishi_`, `siemens_`, `omron_`, `sysmac_`, `codesys_`, `schneider_`, `delta_`, `delta_dia_`, `beckhoff_`, `outseal_`, `haiwell_`) and exposes them as one server. Each backend keeps its own approval flow and safety checks. The router adds one shared rule on top: tools that act on a live PLC or delete project content are not exposed. The GX Works2, TIA Portal and CX-Programmer backends are existing third-party projects; the other backends live in [`backends/`](backends).

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).

## Supported software

### Status

A box is checked only after the tool was run on real software: program written, compile/build with 0 errors, and read-back matched. Unchecked boxes are planned; they get checked in the PR that adds and verifies the backend.

**Supported (11 tools, 9 vendors/platforms)**

- [x] Mitsubishi GX Works2 (FX3U)
- [x] Siemens TIA Portal V20 (S7-1200)
- [x] Omron CX-Programmer (CP1E; [original seven CPU probes](examples/omron/cpu-probes/) and [28 extended CP1H/CP2E/CP1L/CJ2 profiles](examples/omron/cpu-probes/extended/); native verified with local backend corrections; [one separate CP2E-E20DR-A bench example](examples/omron/cp2e-e20dr-a-six-lamps/) tested on hardware)
  - [x] CP1L M/L/L10 and CP1L-E EM/EL; CJ2M CPU11–15/31–35; CJ2H CPU64–68 with/without EIP: extended LD, native compile and persisted MCP read-back.
- [x] Omron Sysmac Studio (NX/NJ)
- [x] CODESYS V3.5
- [x] Schneider EcoStruxure Machine Expert - Basic (M221)
- [x] Delta WPLSoft (DVP)
- [x] Delta DIADesigner (DVP28SV3, attended offline LD on Windows)
- [x] Outseal Studio (Nano / Mega)
- [x] Haiwell Happy (C/T/N/H)
- [x] Beckhoff TwinCAT 3 (offline RT x64 and [CX7000 ARMV7-M](examples/beckhoff/03-cx7000-conveyor/); separate x64 OIP/OpenPLC/ADS pilot)

**Planned**

- [ ] Mitsubishi GX Works3 (iQ-F / iQ-R): blocked, GX Works3 crashes on the development machine
- [ ] Siemens TIA Portal V21: backend supports it, not yet run here
- [ ] Omron: broader vendor-runtime scenarios, communications, indirect/FB/interrupt coverage and untested electrical/product variants. CX-Simulator attempts on CP1L M and CJ2M CPU31 currently fail before transfer with a CX-Server communication error.
- [ ] Verify the installed CX7000, electrical wiring and physical I/O behavior on a test bench
- [ ] Delta ISPSoft — separate target, installation and verification pending
- [ ] Schneider EcoStruxure Machine Expert (M241/M251/M262)
- [ ] Rockwell Connected Components Workbench (Micro800)
- [ ] Rockwell Studio 5000 (ControlLogix/CompactLogix)
- [ ] Inovance AutoShop / InoProShop
- [ ] LS Electric XG5000
- [ ] Keyence KV Studio
- [ ] Xinje XDPPro
- [ ] Panasonic FPWIN GR7
- [ ] Schneider Control Expert (M340/M580)
- [ ] ABB Automation Builder
- [ ] B&R Automation Studio

[Planned HMI integrations](docs/superpowers/plans/2026-12-10-hmi-labview-plc.md) use the Omron CP2E six-lamp trainer for read-only monitoring. Neither is a PLC programming backend.

- [ ] **Haiwell Cloud SCADA Develop**: the operator reported a successful manual display import; not every file has been checked in the editor. Follow the [import guide](https://github.com/Wayan123/multi-hmi-agent/blob/main/examples/haiwell/README.md). Next, compile, reopen and compare the saved screen, then test the lamp sequence in offline simulation. Serial PLC access is on hold.
- [ ] **NI LabVIEW as a PLC HMI**: create a VI that replays the six lamp states offline and flags stale or missing data. On hold until the LabVIEW development environment is available.

### Details

| Vendor | Software | Backend | How it writes | Verified on |
| --- | --- | --- | --- | --- |
| Mitsubishi | GX Works2 1.580 and 1.635 | [Wayan123/gxworks-agent](https://github.com/Wayan123/gxworks-agent) (fork of [Arienax/gxworks-agent](https://github.com/Arienax/gxworks-agent)) | Drives the GX Works2 UI: CSV import of the program and device comments | 1.580.0.1 English UI, FX3U: program and comments imported, Check Program "No error found" |
| Siemens | TIA Portal V20 / V21 | [bulaofen0036-coder/TIA_Portal_Openness_MCP](https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP) v2.7.8 | Official TIA Openness API: LAD as S7DCL text, timers/counters as SCL external source | V20, S7-1200 1212C: FB + FC + OB1 + tags imported, compile 0 errors / 0 warnings |
| Omron | CX-Programmer 9.x, CP1E / CP1H / CP2E / CP1L / CJ2M / CJ2H | [BlackUppsss/Cx-Proggrammer-MCP](https://github.com/BlackUppsss/Cx-Proggrammer-MCP); local CPU corrections not bundled | Edits `.cxt`/`.cxp`; [original examples and guarded MCP loader](examples/omron/REBUILD.md) | 9.75: original seven CPU probes retain 0 errors / 0 warnings. [28 extended profiles](examples/omron/cpu-probes/extended/) each compile with 0 errors / 2 documented SET/RSET warnings, save/reopen/recompile and matching saved-CXP MCP read-back. Their Python model checks are not a vendor simulator, and CX-Simulator was blocked on two attempted profiles. A [separate CP2E-E20DR-A bench example](examples/omron/cp2e-e20dr-a-six-lamps/) passed program comparison and three physical lamp cycles; transfer was outside MCP. |
| Omron | Sysmac Studio 1.47 (NX/NJ) | [`backends/sysmac`](backends/sysmac) | Imports IEC 61131-10 XML, assigns PrimaryTask, saves, reopens, builds and checks the native ladder and task | 1.47.0.64008, NX1P2-1040DT: [five-rung interlock](examples/sysmac/01-digital-interlock/) matched, Program0 first with initial status Run, build and rebuild 0 errors / 0 warnings. Offline only. |
| CODESYS | CODESYS V3.5 SP21 | [`backends/codesys`](backends/codesys) | Official ScriptEngine, headless (`--noUI --runscript`): new project, PLCopen XML LD import, build, export back | 3.5.21.0, Control Win V3 x64: 6 rungs, "Compile complete -- 0 errors, 0 warnings", exported logic matches |
| Schneider | EcoStruxure Machine Expert - Basic 1.3 (M221) | [`backends/schneider`](backends/schneider) | Writes IL to `.smbp`, compiles offline and optionally converts it to LD in the editor | 1.3.0.215: TM221M16R/G (6 rungs) and [TM221C24R](examples/schneider/08-batch-progress/) (7 rungs), "No error", saved logic matches |
| Delta | WPLSoft 2.52 (DVP-ES2/SS2) | [`backends/delta`](backends/delta) | Writes `.dvp` program words and uses WPLSoft for native compilation, segment layout and save | [ES2 batch](examples/delta/08-es2-batch-progress/) and [SS2 conveyor](examples/delta/01-dvp-ss2-conveyor/): fresh reopen/recompile, matching IL, aliases and rung comments on new writes, 0 grammar errors; warning count unavailable; no simulation or hardware |
| Delta | DIADesigner 1.15 (DVP28SV3) | [`backends/diadesigner`](backends/diadesigner/) | `delta_dia_`: pinned local empty LD template, attended editor entry and independent compiler text export | English 1.15.0.334: [7-rung conveyor](examples/diadesigner/01-dvp28sv3-conveyor/), fresh rebuild 0 errors / 0 warnings, active task and 23 IL lines matched. No hardware or simulation claim. |
| Beckhoff | TwinCAT XAE 4026.27 / PLC integration 7.1.3 | [`backends/beckhoff`](backends/beckhoff) | Public Automation Interface: PLCopen LD import, save/reopen, compile and independent export | [RT x64](examples/beckhoff/01-twincat-rt-x64-conveyor/) and [CX7000 ARMV7-M](examples/beckhoff/03-cx7000-conveyor/): 6 rungs, 11 declarations, 10 ms task match; 0 errors / 0 warnings. [CX7028 revision 0121](examples/beckhoff/04-cx7028-digital-conveyor/): eight saved digital links, no physical test. |
| Outseal | Outseal Studio 3.6 (Nano / Mega boards) | [`backends/outseal`](backends/outseal) | Writes the `.plc` project file directly, then runs Studio's Test through UI Automation | V.3.6 Beta5, Nano V5: 7 rungs written, Test 0 errors, hex generated; codec round-trips all 18 bundled examples |
| Haiwell | Haiwell Happy 2.2.13 (C/T/N/H series) | [Backend and setup](backends/haiwell) | Import a generated `.hwb` into a new AT16S0T/P project, or type into an existing project copy | V2.2.13.240603, AT16S0T/P: seven-rung conveyor, matching IL, 0 errors / 0 warnings |
| Mitsubishi | GX Works3 | none yet | Planned: ladder editor [Edit] → [Import File] CSV | Not supported. On the development machine GX Works3 1.055H crashes on [Project] > [New]; see [ROADMAP.md](ROADMAP.md) |

"Verified on" lists only what was actually run. Other CPUs, versions and UI languages may work, but they have not been tested. Planned targets (Delta ISPSoft, Rockwell, Keyence, Inovance, LS and more) are listed in [ROADMAP.md](ROADMAP.md).

## Ready-to-use examples

Choose a vendor: [Omron](#omron-examples) · [Siemens](#siemens-examples) · [Outseal](#outseal-examples) · [Haiwell](#haiwell-examples) · [Delta](#delta-examples) · [Schneider](#schneider-examples) · [CODESYS](#codesys-examples) · [Beckhoff](#beckhoff-examples).

Browse the [examples catalog](examples/) or its [Indonesian edition](examples/README.id.md). The [full capability matrix](examples/README.md#available-catalog) also lists combinations that are unavailable or planned.

These are educational examples. Native compilation, saved readback and offline scenarios do **not** establish vendor-simulator behavior, physical operation or functional safety. Read each example's evidence and limitations before use; fourteen traffic-lamp commands do not automatically mean fourteen physical output terminals.

### Omron examples

The [Omron examples guide](examples/omron/) links the source instructions, CX-Programmer projects, setup details, and reproducible checks:

| Example | PLC | Topic |
| --- | --- | --- |
| [01 — Digital I/O](examples/omron/01-cp1h-x40dt-d/) | CP1H-X40DT-D | Start/stop, interlock and warning horn |
| [02 — Digital I/O](examples/omron/02-cp1h-xa40dt-d/) | CP1H-XA40DT-D | Start/stop and warning horn |
| [03 — Analog I/O](examples/omron/03-cp1h-xa-analog/) | CP1H-XA40DT-D | Four analog inputs and two outputs |
| [04 — Analog scaling](examples/omron/04-analog-scaling/) | CP1H-XA40DT-D | Input and output scaling |
| [05 — XY-MD02 Modbus](examples/omron/05-cp1h-xy-md02/) | CP1H-X40DT-D and CP1H-XA40DT-D | Sensor reads, errors and stale data |
| [06 — XY-MD02 Modbus](examples/omron/06-cp2e-n30dt-d-xy-md02/) | CP2E-N30DT-D | Sensor communication |
| [07 — Traffic light](examples/omron/07-cp1h-x40dt-d-traffic-light/) | CP1H-X40DT-D | Four approaches and a pedestrian phase |
| [Six pilot lamps: physical bench test](examples/omron/cp2e-e20dr-a-six-lamps/) | CP2E-E20DR-A | Six 24 VDC lamps, one startup sequence, three real cycles on video |

#### Omron CPU instruction probes

Additional [seven CPU instruction probes](examples/omron/cpu-probes/) cover CP1H
X/XA, CP2E N, CP1L M/L/L10 and CJ2M-CPU31. Each has a ready native CXP project,
compiler output, source-pinned saved-project MCP read-back and a privacy-reviewed
GIF of two actual native step captures. All compiled with **0 errors / 0 warnings**;
none was run in CX-Simulator or on hardware. Rebuilding through MCP requires the
documented local external-backend corrections; opening the supplied projects does
not. A separate [extended package](examples/omron/cpu-probes/extended/) adds the profiles and instructions below; broader vendor-runtime coverage remains planned.

| Probe source | Representative PLC | Topic |
| --- | --- | --- |
| [CP1H X](examples/omron/cpu-probes/CP1H_X.json) | CP1H-X40DT-D | Binary timers/counters, edges, latch and memory boundaries |
| [CP1H XA](examples/omron/cpu-probes/CP1H_XA.json) | CP1H-XA40DT-D | Binary timers/counters, edges, latch and memory boundaries |
| [CP2E N](examples/omron/cpu-probes/CP2E_N.json) | CP2E-N30DT-D | Binary timers/counters, edges, latch and memory boundaries |
| [CP1L M](examples/omron/cpu-probes/CP1L_M.json) | CP1L-M40DT-D | Instruction probe and allowed DM-segment read |
| [CP1L L](examples/omron/cpu-probes/CP1L_L.json) | CP1L-L20DT-D | Instruction probe and split DM boundaries |
| [CP1L L10](examples/omron/cpu-probes/CP1L_L10.json) | CP1L-L10DT-D | Instruction probe and split DM boundaries |
| [CJ2M CPU31](examples/omron/cpu-probes/CJ2M_CPU31.json) | CJ2M-CPU31 | Instruction probe and extended read-only Auxiliary access |

The [probe guide](examples/omron/cpu-probes/) links each native CXP project, compiler evidence and step GIF. These boundary probes use internal memory and must not be downloaded to equipment.

#### Extended CP1L/CJ2 and CP1H/CP2E instruction examples

All **28 profiles** below were authored through MCP, compiled in CX-Programmer 9.75, saved/reopened/recompiled and read back through a fresh read-only MCP. Each reports **0 errors / 2 warnings**, retained for the intentional ordered `SET`/`RSET` example. CP1L/CJ2 account for 25 profiles, not every commercial SKU. There are 27 rungs per project, or 29 for CJ2 including EM bank boundaries.

| CPU profile / source | Ready native project | Native step GIF |
| --- | --- | --- |
| [CP1H X](examples/omron/cpu-probes/extended/sources/CP1H_X.json) | [CXP](examples/omron/cpu-probes/extended/projects/CP1H_X.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CP1H_X.gif) |
| [CP1H XA](examples/omron/cpu-probes/extended/sources/CP1H_XA.json) | [CXP](examples/omron/cpu-probes/extended/projects/CP1H_XA.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CP1H_XA.gif) |
| [CP2E-N N](examples/omron/cpu-probes/extended/sources/CP2E_N_N.json) | [CXP](examples/omron/cpu-probes/extended/projects/CP2E_N_N.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CP2E_N_N.gif) |
| [CP1L M](examples/omron/cpu-probes/extended/sources/CP1L_M.json) | [CXP](examples/omron/cpu-probes/extended/projects/CP1L_M.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CP1L_M.gif) |
| [CP1L L](examples/omron/cpu-probes/extended/sources/CP1L_L.json) | [CXP](examples/omron/cpu-probes/extended/projects/CP1L_L.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CP1L_L.gif) |
| [CP1L L10](examples/omron/cpu-probes/extended/sources/CP1L_L10.json) | [CXP](examples/omron/cpu-probes/extended/projects/CP1L_L10.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CP1L_L10.gif) |
| [CP1L-E EM](examples/omron/cpu-probes/extended/sources/CP1L_E_EM.json) | [CXP](examples/omron/cpu-probes/extended/projects/CP1L_E_EM.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CP1L_E_EM.gif) |
| [CP1L-E EL](examples/omron/cpu-probes/extended/sources/CP1L_E_EL.json) | [CXP](examples/omron/cpu-probes/extended/projects/CP1L_E_EL.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CP1L_E_EL.gif) |
| [CJ2M CPU11](examples/omron/cpu-probes/extended/sources/CJ2M_CPU11.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU11.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU11.gif) |
| [CJ2M CPU12](examples/omron/cpu-probes/extended/sources/CJ2M_CPU12.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU12.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU12.gif) |
| [CJ2M CPU13](examples/omron/cpu-probes/extended/sources/CJ2M_CPU13.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU13.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU13.gif) |
| [CJ2M CPU14](examples/omron/cpu-probes/extended/sources/CJ2M_CPU14.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU14.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU14.gif) |
| [CJ2M CPU15](examples/omron/cpu-probes/extended/sources/CJ2M_CPU15.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU15.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU15.gif) |
| [CJ2M CPU31](examples/omron/cpu-probes/extended/sources/CJ2M_CPU31.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU31.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU31.gif) |
| [CJ2M CPU32](examples/omron/cpu-probes/extended/sources/CJ2M_CPU32.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU32.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU32.gif) |
| [CJ2M CPU33](examples/omron/cpu-probes/extended/sources/CJ2M_CPU33.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU33.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU33.gif) |
| [CJ2M CPU34](examples/omron/cpu-probes/extended/sources/CJ2M_CPU34.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU34.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU34.gif) |
| [CJ2M CPU35](examples/omron/cpu-probes/extended/sources/CJ2M_CPU35.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2M_CPU35.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2M_CPU35.gif) |
| [CJ2H CPU64](examples/omron/cpu-probes/extended/sources/CJ2H_CPU64.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU64.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU64.gif) |
| [CJ2H CPU65](examples/omron/cpu-probes/extended/sources/CJ2H_CPU65.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU65.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU65.gif) |
| [CJ2H CPU66](examples/omron/cpu-probes/extended/sources/CJ2H_CPU66.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU66.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU66.gif) |
| [CJ2H CPU67](examples/omron/cpu-probes/extended/sources/CJ2H_CPU67.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU67.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU67.gif) |
| [CJ2H CPU68](examples/omron/cpu-probes/extended/sources/CJ2H_CPU68.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU68.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU68.gif) |
| [CJ2H CPU64-EIP](examples/omron/cpu-probes/extended/sources/CJ2H_CPU64_EIP.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU64_EIP.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU64_EIP.gif) |
| [CJ2H CPU65-EIP](examples/omron/cpu-probes/extended/sources/CJ2H_CPU65_EIP.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU65_EIP.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU65_EIP.gif) |
| [CJ2H CPU66-EIP](examples/omron/cpu-probes/extended/sources/CJ2H_CPU66_EIP.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU66_EIP.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU66_EIP.gif) |
| [CJ2H CPU67-EIP](examples/omron/cpu-probes/extended/sources/CJ2H_CPU67_EIP.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU67_EIP.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU67_EIP.gif) |
| [CJ2H CPU68-EIP](examples/omron/cpu-probes/extended/sources/CJ2H_CPU68_EIP.json) | [CXP](examples/omron/cpu-probes/extended/projects/CJ2H_CPU68_EIP.cxp) | [GIF](examples/omron/cpu-probes/extended/media/CJ2H_CPU68_EIP.gif) |

Instructions include binary timers/counters, edge/latch/reset behavior, word logic, byte swap, signed multiword arithmetic and CPU-specific memory boundaries. [Source-pinned evidence](examples/omron/cpu-probes/extended/evidence.json) separates native results from the **56 Python-model scenarios / 784 assertions** and rejected missing-reset mutant. [CX-Simulator attempts](examples/omron/cpu-probes/extended/simulator-result.json) on CP1L M and CJ2M CPU31 stopped before transfer with an actual CX-Server communication error; no vendor-runtime or physical-PLC pass is claimed. Each GIF contains two actual native editor captures, not runtime footage.

### Siemens examples

TIA Portal V20 examples use genuine LAD networks with SCL timer/cycle helpers. Analog cases require the documented SM1231 AI4 and SM1232 AQ2 configuration; electrical ranges remain uncommissioned, and their hardware compile retains one protection-level warning.

| Example | PLC / offline configuration | Topic |
| --- | --- | --- |
| [01 - Digital I/O](examples/siemens/01-digital-interlock/) | S7-1200 CPU 1212C | Start/stop, interlock and warning horn |
| [02 - Digital I/O](examples/siemens/02-digital-start-stop/) | S7-1200 CPU 1212C | Start/stop and warning horn |
| [03 - Analog I/O](examples/siemens/03-analog-io/) | CPU 1212C + SM1231 AI4 + SM1232 AQ2 | Four raw analog inputs and two output commands |
| [04 - Analog scaling](examples/siemens/04-analog-scaling/) | CPU 1212C + SM1231 AI4 + SM1232 AQ2 | Clamped input/output scaling with DINT intermediates |
| [07 - Traffic light](examples/siemens/07-traffic-light/) | S7-1200 CPU 1212C; logical lamp signals | Four approaches and a pedestrian phase |

### Outseal examples

| Example | PLC / offline configuration | Topic |
| --- | --- | --- |
| [01 - Digital I/O](examples/outseal/01-digital-interlock/) | Nano V5 | Start/stop, interlock and warning horn |
| [02 - Digital I/O](examples/outseal/02-digital-start-stop/) | Nano V5 | Start/stop and warning horn |
| [07 - Traffic light](examples/outseal/07-traffic-light/) | Mega V3; fourteen separate output addresses | Four approaches and a pedestrian phase |

### Haiwell examples

| Example | PLC / offline configuration | Topic |
| --- | --- | --- |
| [01 - Digital I/O](examples/haiwell/01-digital-interlock/) | AT16S0T/P | Start/stop, interlock and warning horn |
| [02 - Digital I/O](examples/haiwell/02-digital-start-stop/) | AT16S0T/P | Start/stop and warning horn |
| [07 - Traffic light](examples/haiwell/07-traffic-light/) | AT16S0T/P; internal lamp relays | Four approaches and a pedestrian phase |

### Delta examples

These examples use **WPLSoft DVP-SS2 or DVP-ES2**. Use the same model for `delta_validate(model=...)` and `delta_new_project(template=...)`. SS2 is the default. Close WPLSoft and reserve the unlocked Windows desktop, keyboard and mouse for the entire job. The backend never opens a live PLC connection.

The separate [DVP28SV3 examples](examples/diadesigner/) use the opt-in [DIADesigner backend](backends/diadesigner/). `delta_dia_new_template` creates the empty project in the installed editor. Pin it locally before writing ladder.

| Example | PLC / offline configuration | Topic |
| --- | --- | --- |
| [Conveyor](examples/delta/01-dvp-ss2-conveyor/) | DVP-SS2 | Start/stop, 3 s warning horn and 10-part batch |
| [01 - Digital I/O](examples/delta/01-digital-interlock/) | DVP-SS2 | Start/stop, interlock and warning horn |
| [02 - Digital I/O](examples/delta/02-digital-start-stop/) | DVP-SS2 | Start/stop and warning horn |
| [07 - Traffic light](examples/delta/07-traffic-light/) | DVP-SS2; internal lamp relays | Four approaches and a pedestrian phase |
| [08 - Batch progress](examples/delta/08-es2-batch-progress/) | DVP-ES2; internal devices | Rising/falling edges, comparisons, arithmetic, guarded division and native segment comments |

### Schneider examples

| Example | PLC / offline configuration | Topic |
| --- | --- | --- |
| [01 - Digital I/O](examples/schneider/01-digital-interlock/) | M221 TM221M16R/G | Start/stop, interlock and warning horn |
| [02 - Digital I/O](examples/schneider/02-digital-start-stop/) | M221 TM221M16R/G | Start/stop and warning horn |
| [07 - Traffic light](examples/schneider/07-traffic-light/) | M221 TM221M16R/G; internal lamp bits | Four approaches and a pedestrian phase |
| [08 - Batch progress](examples/schneider/08-batch-progress/) | M221 TM221C24R | Five-unit countdown, comparisons, guarded division and integer percent |

### CODESYS examples

These use the **Control Win V3 x64 software-PLC fixture**. Named signals are logical variables, not a verified physical I/O configuration.

| Example | PLC / offline configuration | Topic |
| --- | --- | --- |
| [01 - Digital I/O](examples/codesys/01-digital-interlock/) | CODESYS Control Win V3 x64 | Start/stop, interlock and warning horn |
| [02 - Digital I/O](examples/codesys/02-digital-start-stop/) | CODESYS Control Win V3 x64 | Start/stop and warning horn |
| [07 - Traffic light](examples/codesys/07-traffic-light/) | CODESYS Control Win V3 x64; logical lamp signals | Four approaches and a pedestrian phase |

### Beckhoff examples

The six-rung conveyor has separate RT x64 and CX7000 ARMV7-M builds. Only the CX7028 example links PLC symbols to onboard channels. This verifies the offline project, not wiring. The original conveyor has a native step GIF. The OIP pilot adds an eight-rung physical-edge controller, native build/readback and an actual internal-simulation GIF. Its same nine scenarios / 54 checks passed on OIP IEC/Jolt, real OpenPLC v4.3.2 over Modbus TCP and native Beckhoff Usermode Runtime 1.27.1 over ADS. The earlier native timing miss is retained; usermode timing is not deterministic. Runtime evidence applies to the pilot, not automatically to every fixture below.

| Example | PLC / offline configuration | Topic |
| --- | --- | --- |
| [Conveyor](examples/beckhoff/01-twincat-rt-x64-conveyor/) | TwinCAT RT x64 | Start/stop, 3 s warning horn and 10-part batch |
| [OIP conveyor pilot](examples/beckhoff/02-oip-conveyor/) | Native TwinCAT x64 + OIP; OpenPLC v4.3.2; Beckhoff Usermode 1.27.1 | Eight LD rungs; 9 scenarios / 54 checks on each engine; actual ADS/cargo traces; E-stop negative control; internal-simulation GIF; no hardware claim |
| [CX7000 conveyor](examples/beckhoff/03-cx7000-conveyor/) | TwinCAT OS (ARMV7-M) | Offline compiler and saved LD verification, no CX7028 mapping |
| [CX7028 digital conveyor](examples/beckhoff/04-cx7028-digital-conveyor/) | CX7000 ARMV7-M + CX7028-0000-0121 | Four digital slots, five inputs and three outputs checked after reopening |
| [01 - Digital I/O](examples/beckhoff/01-digital-interlock/) | TwinCAT RT x64 | Start/stop, interlock and warning horn |
| [02 - Digital I/O](examples/beckhoff/02-digital-start-stop/) | TwinCAT RT x64 | Start/stop and warning horn |
| [07 - Traffic light](examples/beckhoff/07-traffic-light/) | TwinCAT RT x64; logical lamp signals | Four approaches and a pedestrian phase |

## Demo

The agent wrote the same conveyor specification into each tool through this router:

- start/stop with an E-stop
- a 3 s warning horn before the motor starts
- a stop after a batch of 10 products

The original recordings below are continuous runs: the agent's MCP calls appear in the log window, and the result is then checked in the vendor software. Those GIFs play at 1.5× speed; development-machine paths are masked. The separately linked Beckhoff example uses two actual native step captures, not a continuous run or simulation.

### Mitsubishi GX Works2 1.580 (FX3U)

The agent imports 5 rungs and 11 device comments into MAIN, and Check Program reports "No error found".

The [three FX3U teaching examples](examples/mitsubishi/) are separate from this demo. They include the English editor exports, saved-project MCP readbacks and GX Simulator2 observations for interlock, timed start/stop and pedestrian traffic control.

![GX Works2 demo](docs/demo/demo-gxworks2.gif)

### Omron CX-Programmer 9.75 (CP1E-NA)

The agent writes 6 rungs and 9 symbols directly to the `.cxt`/`.cxp` project, which is then opened in CX-Programmer. Compile reports 0 errors and 0 warnings. The desktop is blurred while the agent writes the file, because CX-Programmer is not open yet at that point.

![CX-Programmer demo](docs/demo/demo-cxprogrammer.gif)

### Siemens TIA Portal V20 (S7-1200 1212C)

The agent creates 10 tags, an SCL FB for the timer and counter, a LAD FC and OB1 calls, and compile reports 0 errors and 0 warnings. FC_Conveyor and OB1 are then opened in the editor.

![TIA Portal demo](docs/demo/demo-tiaportal.gif)

### Outseal Studio 3.6 (Outseal PLC Nano V5)

The agent validates 7 rungs for the Nano V5 I/O range, writes the `.plc` file (read back identical), and Outseal Studio's Test reports 0 errors and builds the hex file.

![Outseal Studio demo](docs/demo/demo-outseal.gif)

### Haiwell Happy 2.2.13 (AT16S0T/P)

The agent types 7 rungs with network and component comments into the LD editor, saves, and the IL exported by Haiwell Happy matches the expected IL line for line. Compile reports 0 errors and 0 warnings.

![Haiwell Happy demo](docs/demo/demo-haiwell.gif)

### CODESYS V3.5 SP21 (CODESYS Control Win V3 x64)

CODESYS runs headless while the agent creates the project, imports the LD program as PLCopen XML and builds it: "Compile complete -- 0 errors, 0 warnings", and the exported logic matches the request. The project is then opened in CODESYS to review PLC_PRG. The headless build is shown at 4× speed.

![CODESYS demo](docs/demo/demo-codesys.gif)

Full-length MP4 videos (1080p) are kept on Google Drive, not on GitHub: see [docs/media.md](docs/media.md). Sysmac and Schneider recordings remain pending. The new [Delta](examples/delta/01-dvp-ss2-conveyor/) and [Beckhoff](examples/beckhoff/01-twincat-rt-x64-conveyor/) GIFs are explicitly native step captures, not continuous authoring videos or simulations.

### Open Industry Project — conveyor simulation

![Actual OIP conveyor simulation using the internal IEC and Jolt physics engines; not a Beckhoff runtime recording](examples/beckhoff/02-oip-conveyor/media/oip-internal-conveyor.gif)

Actual 30.8-second desktop recording, published as a 960×540, 5 fps GIF (1.43 MiB). Boxes move through the conveyor, photoeye and destination zone until the ten-part batch completes. The recording uses OIP's internal IEC/Jolt engine; it is not footage of the native Beckhoff runtime. The [complete example](examples/beckhoff/02-oip-conveyor/) provides the native LD, nine scenarios / 54 checks, separate OpenPLC/ADS traces and the rejected E-stop mutant. The MP4 stays local; this preview reuses the example's single GIF rather than adding another binary.


## Install (Windows)

Install each third-party backend you need by following its own README, then:

```powershell
git clone https://github.com/Wayan123/multi-plc-agent.git
cd multi-plc-agent
py -3 -m pip install .
copy config.example.json config.json
```

The router has no dependencies outside the Python standard library (3.10+). The in-repo backends that drive a desktop program need a Windows Python with `pywinauto` and `pywin32` (`py -3 -m pip install pywinauto pywin32`). CODESYS and Beckhoff need no extra Python packages; Beckhoff requires its installed public engineering SDK and standard libraries, detailed in [its setup guide](backends/beckhoff/). The shared IEC codec is installed with the root package; source-only backend launches can instead put this checkout root on `PYTHONPATH`.

Edit `config.json`, or set the variables it refers to:

| Variable | Points to |
| --- | --- |
| `GXWORKS_AGENT_DIR` | gxworks-agent checkout with its `.venv-mcp` |
| `TIA_MCP_DIR` | extracted `TIA_MCP_Delivery_v*` folder |
| `CX_MCP_DIR` | Cx-Proggrammer-MCP checkout with its `.venv` |
| `CX_PROJECT` | the `.cxt` file the Omron CX-Programmer backend edits |
| `MULTIPLC_DIR` | this checkout (for the in-repo backends) |
| `GUI_PYTHON` | Windows `python.exe` with `pywinauto` and `pywin32` |

Set `"enabled": false` on any backend you don't use. Check that every backend starts:

```powershell
multi-plc-agent --config config.json --check
```

The command exits with 0 only if at least one backend is enabled and every enabled backend reports `running`. An empty `backends` result means none were enabled. This checks MCP discovery, not a vendor build or PLC connection.

The router negotiates MCP `2025-06-18` over stdio. Each backend has one `start_timeout_s` budget (default 180 seconds) for initialization and all `tools/list` pages. A bad page or repeated cursor invalidates that backend's entire catalog. If two exposed names collide after prefixing, both backends are isolated. Check `list_plc_backends`, fix the conflicting prefixes or duplicate tool names, then restart.

`timeout_s` (default 600 seconds) limits the wait for a tool reply. On timeout the router requests cancellation and reports an unknown outcome. When a client cancels an in-flight tool call, the router forwards `notifications/cancelled` for that call only and discards late replies. A vendor may finish a write despite cancellation. Check the saved project before retrying; the router never retries automatically.

## Connect an MCP client

The router writes the entry for your client. One entry covers the IDE, CLI and desktop versions of each product: VS Code (GitHub Copilot), GitHub Copilot CLI, OpenAI Codex (CLI, IDE extension, desktop app), Cursor (IDE and CLI), Devin (Desktop and CLI), ZCode, Claude Desktop, Claude Code (CLI and IDE extensions), Google Antigravity (app, IDE and CLI) and Gemini CLI.

```powershell
multi-plc-agent --config config.json --client list                        # which clients are installed
multi-plc-agent --config config.json --client all --client-write          # register in every installed client, keeps a .bak
multi-plc-agent --config config.json --client claude-code                 # print one entry only
multi-plc-agent --config config.json --client cursor --scope project --project C:\work\line1 --client-write
multi-plc-agent --config config.json --client status                      # where it is registered; exit 1 if an entry is stale
```

It sets a 15-minute tool timeout where the client supports one. [docs/clients.md](docs/clients.md) has every client's files, timeout and limits, explains why cloud agents can't be used, and describes the monthly check that the vendors' formats haven't changed. For any other client, adapt this entry:

```json
{
  "mcpServers": {
    "multi-plc": {
      "command": "multi-plc-agent",
      "args": ["--config", "C:\\path\\to\\config.json"]
    }
  }
}
```

Ask the agent to call `list_plc_backends` first. It returns each backend's status, server identity, exposed tool count and the tools that were withheld.

## What is not exposed

| Backend | Withheld by default | Why |
| --- | --- | --- |
| Siemens | `DownloadToPlc`, `GoOnline`, `GoOffline`, `SetWatchTableModifyValue`, every `Delete*`, `ClearExports`, `EnsureOpennessUserGroup`, `Doctor` | PLC connection changes, live writes, deletions, and a group change that runs through UAC |
| Siemens | The same names called through `CallTool` | `CallTool` reaches tools that aren't listed, so the router checks the inner name |
| Omron CX-Programmer | `delete_rung` | Deletion |
| In-repo backends | (nothing to withhold) | They have no tools that go online, download or upload |

To expose a withheld tool on one backend, add `"allow": ["ToolName"]` to it. To withhold more tools, use `"deny"`.

Downloading to a physical Omron PLC is a separate opt-in Windows tool, [`tools/omron-cx-transfer`](tools/omron-cx-transfer/), outside the router. It transfers Program(s) only after a CPU and project-hash check, then compares with the PLC. Don't use the keyboard, mouse or CX-Programmer on that PC while it runs. Procedure: [`omron-cx-transfer` skill](skills/omron-cx-transfer/SKILL.md).

## Per-backend notes

- **GX Works2.** The native compiler adapter and live ST/FBD sessions require 1.635.0.1. With the [1.580 fork](https://github.com/Wayan123/gxworks-agent), build and save unnamed Ladder projects in the editor. On English 1.580E the session snapshot parser rejected the CSV header. Use `mitsubishi_inspect_gxw_project` on the saved file and [verify MAIN and the comments](examples/mitsubishi/). Successful CSV import alone is not sufficient.
- **TIA Portal.** Add your Windows user to the `Siemens TIA Openness` group yourself and sign in again before the first start. Otherwise the server tries to do it through UAC and exits if that fails. TIA Portal asks for Openness access on every connect unless you choose "Yes to all".
- **CX-Programmer.** The backend edits one project file, set by `--project`. Close that project before MCP writes; reopen the saved result rather than overwriting it from a stale editor. The upstream backend began with CP1E. The [extended probes](examples/omron/cpu-probes/extended/) require documented local CPU/EM-bank/multiword corrections, not bundled without a redistribution license. Their native acceptance is not full CPU instruction coverage or a CS-series claim.
- **Sysmac Studio.** Start with Sysmac closed. The first `sysmac_write_program` opens a new non-elevated editor and creates a project. Keep the same MCP session for subsequent writes, `sysmac_build` and `sysmac_read_program`. Use a unique `project_name` or omit it for an automatic name. Replacing an existing POU requires `overwrite: true` and a new backup, except for the blank Program0 in a fresh project. The writer refuses changes that would reorder other programs. Leave the desktop idle during automation. The editor stays open for review. Map I/O separately.
- **CODESYS.** Runs CODESYS headless with your installed profile (`--profile`, default `CODESYS V3.5 SP21`); no window appears. Creates a new `.project` per write (an existing file is replaced only with `overwrite=true`, keeping a `.bak`). Variables are named IEC variables, optionally with `%IX`/`%QX` addresses. About 30 s per write. CODESYS 3.5 SP22+ also offers an official, licensed MCP Server add-on; this backend does not need it.
- **Machine Expert - Basic.** Replaces all rungs of the first POU in a `.smbp`. Choose `TM221M16R` (default, 8 inputs/8 outputs) or `TM221C24R` (14/10); for other M221 models supply an empty project saved by the editor. Use `schneider_instructions` for `%MW` operations, comparisons and counters. Validate against the project path: both templates allocate `%MW0`–`%MW1999`. `to_ladder` saves the conversion. Pass `rungs` to check saved IL, LD expressions and counter presets separately from the displayed IL.
- **WPLSoft.** Use English 2.52 at 100% or 125% scaling. `delta_write_ladder` verifies the saved model, IL, requested device comments and segment placement before replacing the destination. A populated project requires `overwrite: true`: it is rebuilt from its model template, not merged. A unique `.bak` preserves the previous file. Use printable ASCII comments up to 60 characters. `MUL` and `DIV` reserve two successive registers. A register divisor requires an explicit series `NE`, `GT` or `LT` comparison with `K0`; a parallel branch is not a guard.
- **Outseal Studio.** `outseal_write_project` writes the file without the GUI; `outseal_compile` opens it in Outseal Studio and clicks Test. Addresses are checked against the board's I/O count. The backend never uploads to a board.
- **Haiwell Happy.** [Block import](backends/haiwell) (`method: "hwb"`) creates a new AT16S0T/P `.gpc` inside `--workspace`. It supports two branch levels and TON bases of 10 ms, 100 ms and 1 s. Happy reopens the project, exports the saved block and IL, and compiles before the file is published. The default keyboard method requires an existing project copy, `overwrite: true` and a free `.bak` path. Close Happy first and leave the mouse and keyboard idle for either method.

Backends that drive a desktop program run one call at a time. Don't run two GUI backends at once on the same desktop.

## Safety

Generated ladder logic is a draft. Review it and test it in a simulator (GX Simulator2, PLCSIM, CX-Simulator, CODESYS Control Win, the M221 simulator, Haiwell Happy's offline simulator) before it reaches equipment. Emergency stop, guarding, two-hand control and overload protection must be implemented by independent safety hardware, not by AI-generated logic.

## Development

```powershell
py -3 -m pip install pytest
py -3 -m pytest tests backends tools -q
```

The router tests start fake stdio backends. The backend tests check file formats, validation, code generation and read-back comparison. None of them need PLC software. Set `OUTSEAL_SAMPLES` to a folder of Outseal Studio `.plc` files to round-trip them too.

## Contributing

New backends, verification on other versions and translations are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first: commits need a DCO sign-off (`git commit -s`), and vendor manuals, DLLs, sample projects and customer data must never be committed. Report security issues privately ([SECURITY.md](SECURITY.md)).

## Support the project

multi-plc-agent is free and maintained by one developer in Indonesia. Each new backend needs time with the vendor software and real CPUs. If it saves you work, you can support it:

- [Ko-fi: ko-fi.com/wayan123](https://ko-fi.com/wayan123)
- Star the repository and tell other automation engineers about it
- Report a run on a PLC, version or UI language that isn't verified yet

Contact: Wayan Dadang · [wayandadangunsri@gmail.com](mailto:wayandadangunsri@gmail.com) · [wayan123.github.io](https://wayan123.github.io/) · [LinkedIn](https://www.linkedin.com/in/wayan-dadang-801757116/) · [X @wayandadang](https://x.com/wayandadang) · [Medium](https://medium.com/@wayandadangunsri)

## License

Apache-2.0, see [LICENSE](LICENSE). The GX Works2, TIA Portal and CX-Programmer backends are separate projects under their own licenses, see [NOTICE](NOTICE); this repository does not include or redistribute their code. The backends in `backends/` are part of this repository and under its license. The bundled templates are empty projects saved by a contributor, with vendor preset texts removed. Vendor product names are trademarks of their owners; this project is not affiliated with any vendor, and you need your own licensed installation of each tool.
