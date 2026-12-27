# Roadmap

A status is recorded only after it has been run on real software. "Planned" means the named target/scope has not yet met native acceptance, even when a backend already supports a different target.

## GX Works3 (Mitsubishi iQ-F / iQ-R): blocked on the development machine

GX Works3 **1.055H** is installed on the development machine, but [Project] > [New] fails every time (6 of 6 tries, FX5U and R00): "Unable to execute the operation because memory is insufficient or system is unstable", then "R6025 – pure virtual function call". Install logs show an aborted GX Works3/GX Works2 uninstall shortly before the first crash; the faulting component is not confirmed. A repair or reinstall is needed before the write path below can be run. The existing `.gx3` files are FX3U compatible-mode projects and can't serve as an FX5U template. Window-message command IDs that open New (`0x9000`) and Open (`0x9001`) without the foreground are known. The research below comes from the GX Works3 Operating Manual SH-081215ENG-AQ and from read-only checks of the installed resource DLLs. The full notes are in [docs/gxworks3-research.md](docs/gxworks3-research.md).

| Path | Works on 1.055? | Evidence | Plan |
| --- | --- | --- | --- |
| Ladder editor **[Edit] → [Import File]** (listed-instruction CSV) + device comment CSV import | Yes. Added in 1.030G; labels/inline ST/FB in 1.040S, undefined FB/FUN in 1.055H | Manual §6.3 p.386–395, §6.8 p.499–500. Strings in `LadderEditor_RC2.dll` and `CommentEditor_RC2.dll` | **Primary.** This replaces GX Works2 "Read from CSV File" (manual Appendix 14, p.1221). gxworks-agent already writes the same 7-column UTF-16 CSV |
| Open I/F COM server `GXW3Call.dll` (`CreateNewProject`, `ImportProjectXml`, `BuildProject`, `SaveProject`) | Registered locally, `GetOpenIFVersion` = 13 | Type library read with pywin32. Not documented publicly | Later. The calling protocol and licence are unknown, and the managed wrapper is not installed |
| **Open Other Format File** on a `.gxw` produced by gxworks-agent | FX3U/UC/G/GC → FX5U/UC only | Manual §3.2 p.118–121, handbook JY997D66201 §5.4 | Fallback / cross-check. Parameters reset, needs admin rights |
| Writing `.gx3` files directly | No | OLE compound file with Jet DB streams, undocumented | Not planned |

### First milestone

The milestone is complete when the agent writes an FX5U MAIN program (start/stop self-hold plus a timer, with device comments) and the backend does the following:

1. Imports the program into a new GX Works3 1.055 project through [Edit] → [Import File].
2. Imports the comment CSV.
3. Runs Convert with **0 errors**.
4. Exports the program back to CSV, with no differences from the file it imported.
5. Saves the project as `.gx3`.

GX Works3 will be listed as supported only once that run passes.

### Questions to answer hands-on first

1. What header and module-type lines does 1.055 write when exporting an FX5U program?
2. Does it accept a GX Works2-style CSV?
3. Can pywinauto/UIA reach the Codejock command bars, or are keyboard accelerators needed?
4. What changes are needed to lower ladder to FX5: SM/SD devices instead of M8000/D8000, and the FX5 forms of timers and counters?

## Installed engineering tools: digital I/O priorities

The development workstation has **TwinCAT XAE Shell 64-bit 9.0.2.0** and **DIADesigner 1.15.0.334**. On 2026-11-03 the user approved choosing the easiest installed-software-compatible target: TwinCAT RT x64 offline engineering now has a real verified MCP backend. DVP28SV3 offline LD passed on 2026-12-13. The [CX7000 ARMV7-M conveyor](examples/beckhoff/03-cx7000-conveyor/) passed offline compiler and source-only readback checks on the same date. Installation alone is not support evidence.

| Priority | Digital target and evidence | Planned write path | First acceptance check |
| --- | --- | --- | --- |
| 1 | [Delta DVP28SV311S](https://landing.deltaww.com/en-US/products/PLC-Programmable-Logic-Controllers/DVP-SV3): SV3, 24 V DC, 16 DI / 12 PNP transistor DO, Ethernet; [Delta DVP catalog](https://deltaacdrives.com/Accessories/Delta-DVP-Series-PLC-Catalog.pdf), p.10 specifies DIADesigner | Separate DIADesigner backend implemented for offline DVP28SV3 on the English 1.15.0.334 profile. The order code remains a hardware target, not a verified device. | Through the router, generate the shared conveyor from rung JSON, build in DIADesigner, save/reopen and compare vendor-produced read-back, including declarations and task assignment. A manually authored ladder is not backend acceptance |
| 2 | [Beckhoff CX7000](https://www.beckhoff.com/en-us/products/ipc/embedded-pcs/cx7000-arm-r-cortex-r/cx7000.html): ARMV7-M offline LD verified | `target: "cx7000"` selects TwinCAT OS (ARMV7-M). Six rungs, eleven declarations and the 10 ms task matched; write and rebuild each reported 0 errors / 0 warnings / 0 failed projects. | [Native evidence](docs/operations/beckhoff-native-validation.md). [CX7028-0000-0121](examples/beckhoff/04-cx7028-digital-conveyor/) passed offline digital slot and eight-link readback. Actual device identity, wiring and bench tests remain open. |

The CX7000's multifunction I/O also includes analog input capabilities; choosing it here does not imply the hardware is digital-only. Analog work, the DVP20SX311S, and the CX7000 + EL4374 + EL9011 configuration are outside these initial digital-only milestones.

### Verified TwinCAT RT x64 milestone — 2026-11-03

- Original backend [`backends/beckhoff`](backends/beckhoff/), router identity `twincat`, vendor/prefix `beckhoff` / `beckhoff_`.
- Actual `beckhoff_write_ladder`, independent `beckhoff_export_pou` and `beckhoff_build` ran through this router in three fresh owned XAE hosts; all hosts exited.
- Six-rung conveyor, eleven declarations, MAIN -> cyclic PlcTask / 10000 us, explicit TwinCAT RT (x64): native write and fresh rebuild each report **0 errors / 0 warnings / 0 failed projects**; exported logic, declarations and task binding match.
- Native import-in-memory alone was insufficient: a replacement could disappear after reopen. The writer uses a fresh owned project and public native POU cutover, then requires persisted readback. Explicit overwrite preserves the complete prior owned project in an unused sibling `.bak` directory.
- Three exact minimal standard-library packages were installed after sysinv preflight, reviewed feed dry-run and explicit owner authorization. No runtime activation, reboot, connection/download or physical I/O test occurred.
- [Original native example, request, receipts and reviewed native-step GIF](examples/beckhoff/01-twincat-rt-x64-conveyor/). This does not claim CX7000, simulation, ADS/live values or functional safety.

Separate later result (2026-11-04): the [OIP conveyor pilot](examples/beckhoff/02-oip-conveyor/) now runs its eight-rung native program on a dedicated **Usermode Runtime 1.27.1** after an operator-completed official TC1200 trial. The compiled/active boot app matches, and one full native ADS/Jolt wall-clock run passed **9 scenarios / 54 checks**. The initial timing miss is retained because usermode execution is not deterministic. This approved lab runner is separate from the offline MCP backend; no kernel configuration, additional driver or physical I/O was changed. This pilot did not test ARM execution.

**DIADesigner milestone — 2026-12-13.** The [offline backend](backends/diadesigner/) entered the [seven-network conveyor](examples/diadesigner/01-dvp28sv3-conveyor/) through the native instruction dialog on a fresh copy of the agent's empty DVP28SV3 LD project. The router write, independent compile and readback passed with 0 errors / 0 warnings. In fresh processes without previous compiler output, `MAIN_Digital` was active under `Freewheeling (0)`, the local declaration grid was empty, and all 23 lines of **Export Programs to Text** matched. No private `.export` or `.diail` decoding. The backend requires the exact local template profile and an operator-released desktop. No runtime or physical SKU claim.

**DIADesigner expansion.** `delta_dia_new_template` creates the empty project from the installed catalog and reopens a clean copy. Launch settings still pin the template explicitly. The [SV3 catalog](examples/diadesigner/) includes traffic lights, direction interlocking and a one-cycle sequencer. [COMMGR preflight](docs/operations/diadesigner-sv3.md) stopped before connection: the simulator listened on all IPv4 interfaces. Isolated runtime testing is on hold.

**Earlier Delta delivery — 2026-11-03.** The existing `delta_` backend authored the [DVP-SS2 seven-rung example](examples/delta/01-dvp-ss2-conveyor/), saved through WPLSoft 2.52, matched all saved instructions/device aliases and reopened/recompiled with 0 grammar errors. This separate WPLSoft result has no warning count, simulation or hardware claim.



### Historical offline investigation — 2026-11-02

The following observations precede and are superseded by the measured 2026-11-03 outcomes above where they differ.

- **DIADesigner:** the operator's screenshots show `1.15.0`, a scratch project, `DVP-S III > DVP28SV3`, parameter version `01.08.30`, and an opened `MAIN_Digital` LD editor. Windows reports `1.15.0.334`. The installed **DIADesigner User Guide V1.15.0**, revision history, records SV3 support added in `1.3.0`; its compatibility table (printed p.723) explicitly marks DVP-28SV3 supported in V1.15. The older programming manual's `1.30` spelling is not grounds to declare 1.15 incompatible. The user guide documents POU `.export` import/export (pp.219–222), warns that imported POUs are not assigned to tasks, and documents compiled-program text export (p.423), not text import. No original `.export` seed or supported writable exchange has yet been established; the existing scratch `.diade` is not plain XML. Simulation documentation (p.511) lists AS100/AS200/AS300 only; SV3 simulation remains unverified. Exact ordering-code/output variant, native build and saved-program read-back remain unverified. Do not commit the vendor manual.
- **TwinCAT:** Windows reports XAE Shell 64-bit `9.0.2.0`, XAE Integration TcXaeShell64 `2.15.0.0`, and registered `TcXaeShell.DTE.17.0`. The operator's installed-package query confirms `TwinCAT.XAE.PLC.TcXaeShell64` `7.1.3` (component `4026.27.4.0`). The installed standard PLC template references `Tc2_Standard`, `Tc2_System`, and `Tc3_Module`; the package query `list TwinCAT.XAE.PLC.Lib --installed --as-json` returned `[]`, and no Tc2_Standard library was found in the inspected managed-library tree. That initial inventory predates the successful native builds on both platforms. Stable Feed offers `TwinCAT.XAE.PLC.Lib.Tc2_Standard` `3.4.7`. Beckhoff documents the [host ProgID](https://infosys.beckhoff.com/content/1033/tc3_automationinterface/21842697995.html), [PLCopen exchange](https://infosys.beckhoff.com/content/1033/tc3_automationinterface/21841320715.html), and [CX7000 ARMV7-M platform](https://github.com/Beckhoff/TwinCAT-Platform-Matrix). That historical probe did not install packages. The subsequent [native checks](docs/operations/beckhoff-native-validation.md) established project creation and compilation for RT x64 and ARMV7-M.
- **Recorded execution evidence:** the initial session inspection exposed only the primary console account. Later operator screenshots establish manual Delta project/device/POU setup, not agent-executed GUI control. No new backend, native build, matched vendor read-back, simulation, physical PLC test or GIF is verified for either target. A separate Windows account does not isolate system-wide components, services or settings. Record actual outcomes and inspect recording frames for private data; simulation/hardware testing is not a prerequisite for publishing accurately labelled original work.
- **Delta read-only native access:** a live scratch-window probe on 2026-11-02 succeeded with equal Medium integrity (agent/editor RID 8192), no UI actions and exit 0. A targeted Project Explorer traversal completed without truncation; the observed tree contained the scratch project and Add Device but no controller/POU. Native project/device/save selectors exposed Invoke patterns; compile selectors were disabled. Full receipts and the bounded probe script are local under `_scratch/delta-sv3/`. This establishes read access only. Runner-specific write preconditions and any supported offline write API still need method-level verification. The inspected guide did not establish an application-profile switch; its command-line section concerns CARD Utility, not LD authoring. This is not a vendor requirement for a second account or proof that SV3 authoring is impossible.

### Windows account decision

Two Windows accounts are not a vendor prerequisite for these offline milestones. Keep the existing `wayandadang` WSL/agent environment; do not duplicate WSL or require account switching as the default workflow. The separate `wayan-plc` account is optional and does not isolate system-wide installations or services.

Project acceptance is defined by `CONTRIBUTING.md`, not by a mandatory second account, VM, simulator or physical PLC. An agent-driven desktop method must satisfy its own authorized-session, scoped-control and fixture/safety preflight; a scratch path alone does not establish profile isolation. Report a missing runner prerequisite as a limitation of that method, not an observed compiler failure, CPU incompatibility, or prohibition on accurately scoped commits/publication. Operator setup must not replace the missing backend or manual rung entry become the delivery path. Offline work excludes PLC connections, downloads, TwinCAT configuration activation and runtime mode changes.

### Backend delivery contract: DIADesigner and TwinCAT

The deliverable is two engineering backends exposed through the existing router, not a manual ladder tutorial, an HMI dashboard or two new LLM runtimes. Follow `CONTRIBUTING.md` and the existing stdio/rung contracts.

| Seam | DIADesigner SV3 | TwinCAT RT x64 and CX7000 ARMV7-M offline |
| --- | --- | --- |
| Implementation location | `backends/diadesigner/diadesigner_mcp/` | `backends/beckhoff/beckhoff_mcp/` |
| Router identity | Implemented backend `diadesigner`, vendor `delta`, explicit prefix `delta_dia_` to avoid the existing `delta_` WPLSoft tools | Implemented backend `twincat`, vendor `beckhoff`, prefix `beckhoff_` |
| Surfaces | `list_targets`, `validate`, gated `new_template`, `write_ladder` (creates, saves, reopens and verifies), `compile` and `read_program` | Implemented `list_targets`, `validate`, `write_ladder`, `build`, `export_pou`; no live-controller or general COM/shell executor |
| Remaining target prerequisite | Further CPU variants, symbolic programs and additional instruction shapes require independent verification | Other CX7028 revisions and modes, installed device identity and physical I/O tests; digital 0121 verified offline |

The two offline profiles cover only the tested targets. The DIADesigner configuration is disabled by default; WPLSoft callers retain their original `delta_` prefix.

Implementation sequence:

1. Inspect vendor-supported interfaces and the synthetic seed project without driving a personal project or bypassing licensing. Record exact software, device/profile and language support. Do not assume DIADesigner SV3 shares the CODESYS runtime or WPLSoft format.
2. Build the smallest complete backend path: rung JSON validation, generate one LD program, native project write/import, task/declaration verification, vendor build, save/reopen and independent read-back comparison. A generated XML file or self-comparison of input is insufficient.
3. Preserve `--allow-write`, explicit overwrite with backup, actionable failures and no live-controller operations. Run desktop backends serially on a shared desktop. Test consumer-visible invalid addresses/types, unsupported targets, write denial and read-back mismatches; exercise the actual stdio entrypoint and router.
4. Run the repository's shared conveyor through MCP: start/stop seal-in, simulated E-stop status/permissive, three-second warning horn, product counter with reset, stop at ten and batch lamp. Record tool calls, native build diagnostics and matching saved logic. A one-rung scratch test is an interface probe, not full backend acceptance.
5. Publish original examples, reproducible prompts, signal metadata and verification receipts under `examples/`. Check README support boxes only after the real backend run meets `CONTRIBUTING.md`. Keep generated, built, read-back, simulated and physical-tested outcomes separate; record GIFs only from the actual completed workflow.

The earlier [DIADesigner SV3](docs/superpowers/plans/2026-11-02-diadesigner-sv3.md) and [TwinCAT CX7000](docs/superpowers/plans/2026-11-02-twincat-cx7000.md) plans remain historical design context. The user-approved RT x64 target correction and measured outcomes above supersede the original CX7000-first ordering; they do not turn x64 acceptance into ARM/hardware proof.


### HMI-AI integration boundary

[Multi-HMI-Agent](https://github.com/Wayan123/multi-hmi-agent) is a separate project with a read-only default server and a gated Weintek writer. The [CP2E ping-pong trainer](examples/omron/cp2e-e20dr-a-six-lamps-ping-pong/) supplies a pinned read-only map and scan-model trace for offline comparison. This does not connect an HMI to a PLC. Delta PLC support does not imply Delta DOPSoft support, and CX7000 support does not imply a TwinCAT HMI backend.

Reuse the ownership pattern already exercised by the Omron integration: PLC programs, models, addresses, types, units, access permissions and verification evidence stay canonical in multi-plc-agent. HMI stores logical signal references and reviewed source pins, not copied ladder/state machines or independently maintained addresses. Preserve command/status polarity, time units and validity semantics. New bindings remain read-only; do not grant PLC write permissions as a side effect of adding a backend.

The existing `HMI-AI/examples/conveyor/signals.csv` describes the earlier demos; its `delta_wplsoft` column is not an SV3 mapping. Add no SV3/CX7000 addresses until backed by the generated project/read-back. The Omron `check_sync.py` has fixed Omron model/example contracts; it is a reference pattern, not a generic checker for new vendors. Extend integration deliberately once real new manifests exist, without fake hashes, empty example entries, automatic cloning or publishing the local HMI repository.

Analysis smoke evidence (2026-11-02): an actual WPLSoft backend subprocess was discovered and called through `Router`; `delta_validate` returned expected IL without opening vendor software. The actual HMI stdio server exposed only its three read/check tools. The existing cross-project checker passed for seven Omron examples, two consumer indices (HMI-AI and Content Studio), and HMI bindings. These observations establish existing contracts, not SV3/CX7000 build or simulation support.

The [Haiwell SCADA and LabVIEW plan](docs/superpowers/plans/2026-12-10-hmi-labview-plc.md) uses the Omron CP2E six-lamp trainer as its first target. The Haiwell offline export has passed local structural checks. Since that plan was written, the operator has reported a successful manual display import through **Display → Import** ([guide](https://github.com/Wayan123/multi-hmi-agent/blob/main/examples/haiwell/README.md)). This does not cover every file, and compile results, a compared save/reopen and simulation remain unverified. Serial PLC access is on hold, and the LabVIEW track is on hold pending environment verification.



| Other target | Planned write path | First check |
| --- | --- | --- |
| Delta ISPSoft 3.x (DVP-SE/SV2, AS) | Text/PLCopen import if available; otherwise inspect its supported project format | Installation is not confirmed by the Windows uninstall inventory; inspect separately. Do not substitute it for the DVP-SV3 DIADesigner target |
| Schneider EcoStruxure Machine Expert (M241/M251/M262) | CODESYS-based ScriptEngine, same as `backends/codesys` | Profile name and device IDs |
| CODESYS 3.5 SP22+ | Compare with the official CODESYS MCP Server add-on (needs a Professional Developer Edition licence) | Optional |

The CODESYS-based tools reuse is an assumption until each is run.

## Other candidates (not installed)

Ranked by how often they appear in Indonesian and Asian machine building and by whether an official write path exists.

| Target | Note |
| --- | --- |
| Rockwell Connected Components Workbench (Micro800, free) | Check import/export of ladder |
| Rockwell Studio 5000 (ControlLogix/CompactLogix) | `.L5X` XML import/export is official; licence required |
| Inovance AutoShop (H3U/H5U) / InoProShop (AM/AC) | AutoShop: check IL import. InoProShop is CODESYS-based |
| LS Electric XG5000 (XGB/XGK) | Check IL text import/export |
| Keyence KV Studio (KV-8000/KV-X) | Check mnemonic text import |
| Xinje XDPPro, Panasonic FPWIN GR7 | Check IL/mnemonic import |
| Schneider Control Expert (M340/M580) | XEF/ZEF XML import/export; expensive licence |
| ABB Automation Builder, B&R Automation Studio | CODESYS-based (ABB); B&R: check text/ST import |

## Improvements to existing backends

| Target | Note |
| --- | --- |
| Wider Omron CP1H / CP2E coverage, then CP1L, then CJ2 | Original seven probes retain 0 errors / 0 warnings. The [28-profile extension](examples/omron/cpu-probes/extended/) adds CP1L-E EM/EL, CJ2M CPU11–15/31–35 and CJ2H CPU64–68 with/without EIP, plus 27 common instruction rungs / 29 with EM. All pass native compile/save/reopen/recompile and saved-CXP MCP read-back with 0 errors / 2 intentional SET/RSET duplicate-output warnings. Includes 28 native step GIFs, 56 model scenarios / 784 assertions and a rejected reset mutant. CX-Simulator attempts on CP1L M and CJ2M CPU31 fail before transfer with an unknown CX-Server communication error; physical tests, full instruction/indirect/FB/interrupt/communication coverage and untested electrical SKUs remain planned. External local backend corrections are not bundled without a redistribution license. |
| Siemens TIA Portal V21 | Supported by the backend (`runtime/v21`). Not yet run here |
| Sysmac Studio: XML export read-back, `.smc2` export, I/O mapping | [NX1P2 case 01](examples/sysmac/01-digital-interlock/) passed offline PrimaryTask and saved ladder verification after reopen. XML export remains licence-gated. Other models and custom task configurations need their own checks. |
| Machine Expert - Basic: more M221 profiles and simulation | [TM221C24R batch progress](examples/schneider/08-batch-progress/) adds a second template, EQ/NE/GT/GE/LT/LE, MOVE/ADD/SUB/MUL/DIV and CTD. Native LD conversion, compilation and saved readback passed on 1.3.0.215. Other profiles, analog configuration and execution remain separate. |
| WPLSoft: further DVP profiles, wider operations and simulation | The [DVP-ES2 batch](examples/delta/08-es2-batch-progress/) and SS2 runs cover native segment comments, LDP/LDF, six comparisons and 16-bit MOV/ADD/SUB/MUL/DIV. [Offline verification](docs/operations/delta-wplsoft-validation.md) covers save, reopen and readback, not execution. Other CPUs, 32-bit source operations and additional APIs remain unverified. |
| GX Works2: wider FX coverage and automated traces | [FX3U cases 01, 02 and 07](examples/mitsubishi/) passed editor checks and saved-file readback. Simulator2 observations used the GUI. English 1.580E session CSV parsing and MX Component traces remain open. These results do not apply to GX Works3. |
| Haiwell: additional CPU templates and multi-block projects | [AT16S0T/P block import](backends/haiwell/) targets a fresh, single-MainLD project. Other CPU profiles, merging existing projects and simulation require separate verification. |
| Demo recordings for Sysmac, Machine Expert - Basic and WPLSoft | Verified by tool output; recordings pending (CODESYS recorded in v0.3.0) |
| Outseal Studio: upload | Deliberately not exposed: it writes to a board |
