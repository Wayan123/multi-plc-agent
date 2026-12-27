# Cross-vendor teaching example validation — 2026-11-03

The catalog now lives in `examples/`. The five Siemens receipts use the current repository-relative path under `$REPO` in sanitized import messages. Only those path labels and their file hashes changed; the recorded imports and compiler results are historical, not new runs.

## Acceptance and scope

The original 2026-11-03 run recorded native engineering acceptance for 23 new examples in [the canonical catalog](../../examples/README.md#available-catalog). Every checked catalog cell has original source, an actual vendor compilation result and saved native readback. This is not a claim of simulation, sensor communication, commissioning or physical hardware. No new backend, installation, VM or second Windows account was required. Existing dialects were reused; CODESYS/TwinCAT still share multiplc.iec_ld.

The operator explicitly selected capability-adapted scope. New-target XY-MD02, analog combinations lacking a verified channel/instruction fixture and the original task-unbound Sysmac probe were left unchecked, not generated as fake examples. Existing Omron cases and consumer pins were not changed.

## Observed native results

| Tool / target | New cases | Observed native result | Saved readback basis |
| --- | --- | --- | --- |
| Outseal Studio 3.6 Beta5, Nano V5 / Mega V3 | 01, 02, 07 | Test: 0 errors; fresh HEX observed; no separate warning-count claim | Reopened native project main/initial instructions, aliases and board |
| Haiwell Happy 2.2.13.240603, AT16S0T/P | 01, 02, 07 | 0 errors / 0 warnings | Complete saved IL; cold reopen and compile for all three |
| Delta WPLSoft 2.52, SS2 | 01, 02, 07 | 0 grammar errors; warning count unavailable | Native IL and aliases after fresh open/compile |
| Machine Expert - Basic, TM221M16R/G | 01, 02, 07 | No error status, LD conversion saved; no separate warning-count claim | Complete persisted IL; raw UI-only verdict kept separate |
| CODESYS V3.5 SP21, Control Win x64 | 01, 02, 07 | Fresh build: 0 errors / 0 warnings | Reopened native project, exported LD; generated MainTask calls PLC_PRG |
| TwinCAT XAE 4026.27 / PLC 7.1.3, RT x64 | 01, 02, 07 | 0 errors / 0 warnings / 0 failed projects | Fresh owned native hosts, LD/declarations and MAIN/10 ms PlcTask |
| TIA Portal V20, CPU 1212C V4.7 | 01, 02, 07 | Fresh-open software compile: 0 errors / 0 warnings | Actual LAD FC readback, SCL helper/cycle and independently exported OB1 call |
| TIA Portal V20, CPU 1212C V4.2 + SM1231 AI4 + SM1232 AQ2 | 03, 04 | Fresh-open software: 0 errors / 0 warnings; hardware: 0 errors / 1 protection-level warning | Saved SCL cycle, native OB1 export and discovered module I/O addresses |

Per-case native-evidence.json preserves the detailed sanitized results. Counts from one stage are never substituted for another stage. Source-files.json pins the exact delivered source, native artifact/readback, instructions, signals and receipt. Original private failed probes are not redistributed as ready examples.

## Failures, recoveries and limits

- **Outseal cold startup:** initial metroWindow lookup failed. An explicitly owned prestarted host was observed UIA-ready; all three actual compilations/readbacks then passed. No production driver fix or general cold-start reliability claim was made. The owned host was closed without saving unrelated state.
- **Haiwell traffic timeout:** a local router configuration used timeout instead of the supported timeout_s, leaving a 600 s default. The 52-rung writer outlived its reply. It was not killed or duplicated. After the owned worker naturally finished, native export matched all 168 expected IL instructions. The original GUI was closed without saving, then the files were cold reopened and compiled/read back again. All passed. Reproduction uses timeout_s=1200. A lost RPC reply itself is not a successful write receipt.
- **Schneider readback:** UI aliases differ from physical operand spelling; the digital cases resolve against actual saved symbols. The large traffic editor virtualizes rows, so the raw UI-only match remains false. Complete independently read native saved-file IL matches; no false UI pass was manufactured.
- **TIA V20 documents:** the accepted pattern is LAD FCs plus SCL timer/cycle helpers, as in the existing repository demonstration. S7_Version SD metadata and comments within SD NETWORKs caused real import failures; removing only the rejected template material produced native success. Pure-LAD timer FB probes were not delivered.
- **TIA duplicate coils:** on 2026-12-27, TIA V20 (CPU 1212C V4.7, offline) compiled one LAD block with two `Coil` instructions on the same bit, and another with `Coil` and `S_Coil`, with 0 errors and 0 warnings. A clean compile is therefore not evidence against duplicate coils. The router checks for them separately.
- **TIA OB1 reader defect:** DescribeBlockLogic labels an FC-call-only LAD network empty. An actual vendor SD export independently shows the CallCase/AnalogCycle call. The exported document, not the misleading empty summary, establishes the call chain. This tool discrepancy was reported.
- **TIA module verifier defect:** PlugDeviceItem returned VerifyFailed after actual successful module insertion; the rack tree and module I/O addresses independently confirmed it. No duplicate insertion was attempted. GetDevicePlugLocations also omitted occupied entries although slots ceased being free. This discrepancy was reported.
- **TIA analog fixture:** an initial V4.7 hardware compile failed because confidential-configuration password/certificate setup was absent. The passing replacement is explicitly configured V4.2, not a claimed firmware observation from a controller. Its one unconfigured-protection warning is retained. Neither fixture is a deployment recipe. Electrical channel measurement ranges/diagnostics were not independently validated.
- **Sysmac:** real XML import, native 0/0 build and matching saved five-rung LD were observed, after exact native UIA model selection bypassed a failed existing combo lookup. The saved task had no program assignment. That probe did not qualify for publication. See the [later acceptance](#sysmac-studio-task-assignment).

## Behavior and safety boundary

Digital examples require a released start before arming, with no held-start restart after a permissive loss. Traffic uses eight phase timers, captures transitions before writes, and provides fourteen separately addressed lamp commands. Corrupt simultaneous phases suppress green/yellow in the scan model; this is not evidence of liveness recovery or physical fail-safety. Only the Outseal Mega V3 fixture has fourteen output addresses; other new traffic examples explicitly use logical/internal signals.

Siemens analog scaling uses signed DINT intermediates, clamping and integer division toward zero. Numeric raw +/-27648 and EU +/-1000 are explicit example assumptions. Verify real electrical range, wiring, quality flags, polarity and protection before equipment use.

No PLC connection/download/upload, force operation, runtime activation, package installation or production safety-setting change was performed for these examples. No new native GIF, continuous video, vendor-simulator trace or physical measurement is claimed. HMI-AI/Content Studio receive no new runtime permissions or guessed live bindings; signals.csv is read-only metadata.

## Local regression and consumer checks

- `python3 -m pytest tests backends -q`: 265 passed, 3 skipped, 24 subtests passed.
- `examples/omron/check_sync.py` with the existing HMI-AI and Content Studio indices and HMI bindings: seven canonical Omron examples, two consumer indices and read-only HMI bindings passed. No sibling consumer files or existing canonical hashes were changed.
- Dependencies, runtime interfaces and backend implementation code were not changed by this example batch. Native runs above are the smoke evidence; model tests do not replace them.

## Sysmac Studio task assignment

**2026-12-13, English Sysmac Studio 1.47.0.64008, NX1P2-1040DT.** [Case 01](../../examples/sysmac/01-digital-interlock/) adds one accepted case beyond the original 23. In the old project, the primary task contained an empty `Programs` element even though the ladder and build passed. A separate clean trial showed that importing an extra POU left only the default Program0 assigned. In [Omron W501, §4-2-3](https://assets.omron.eu/downloads/latest/manual/en/w501_nj_nx-series_cpu_unit_software_users_manual_en.pdf), assignment, execution order and initial status are distinct settings.

The backend now selects the exact family and model (1040DT, not 1040DT1) and checks the saved controller settings. The index subtype alone read NJ501 even on this NX1P2. A fresh project directory, its solution ID and its title bind the readback; never pick the newest project containing Program0. On the first diagnostic run a collapsed tree prevented navigation. Targeted tree key messages opened Task Settings without global input. The subsequent router runs completed without manual assignment.

The writer uses **Configurations and Setup → Task Settings → Program Assignment Settings**. After save, close and reopen, both the native task tree and the saved association must agree. Require one non-debug entry in the base PrimaryTask, matching program name, instance, POU tracking ID, sequence and startup Run. These file structures are observations on this version, not a vendor interchange format. No stored project files are patched.

- [Case 01 receipt](../../examples/sysmac/01-digital-interlock/native-evidence.json): `sysmac_write_program`, `sysmac_read_program` and `sysmac_build` through the router matched five rungs and position 1. Build and rebuild: 0 errors, 0 warnings.
- A separate six-rung Conveyor was appended and replaced with explicit overwrite. Both builds returned 0 errors and 0 warnings. After reopening, Program0 remained first, Conveyor second, and only the revised conveyor comment changed in the readback. Attempts without overwrite, with another project name, to reorder Program0, and to replace an existing backup were rejected.
- Use one fresh session. A write can replace the final assigned program only, with a new backup under `MultiPlcBackups` beside the Sysmac `Solution` directory. Only the blank Program0 of a newly created project is exempt. The backend leaves the project open for review. The test operator closed the owned hosts after verification.

`sysmac_build` reports compiler diagnostics only. No simulation, physical mapping, online monitoring, transfer or controller mode change occurred. No `.smc2` or vendor IEC export is claimed.

## Mitsubishi GX Works2 FX3U

**2026-12-13, English 1.580.0.1.** [Cases 01, 02 and 07](../../examples/mitsubishi/) add three entries to the matrix. Through the router, GXWorks Agent 0.3.3 supplied indexed FX3U knowledge, Direct generation contexts and saved Ladder candidates. The installed source fork lacked the runtime index. `create_program_candidate.ladder` accepts the compact program object, not the surrounding model response. The `ask` policy left MCP editor import pending. No blanket access was enabled. The GUI steps below were performed separately on fresh projects.

- Used Edit → Read from CSV File for MAIN, Compile → Rebuild All and Tool → Check Program with all five checks. Each reported “Checking program completed. No error found.” This is not a compiler warning count. The native compiler adapter was not used.
- An attempted comment CSV import left case 01 with zero stored comments. Entering the labels in Global Device Comment and saving again restored all nine. The other two projects used that grid directly. All three were closed and reopened.
- The [fork at f4a0f07](https://github.com/Wayan123/gxworks-agent/commit/f4a0f07) rejected the English session export header at `validate_program_csv`. `mitsubishi_inspect_gxw_project` on each saved file succeeded. `get_current_program_info`, `read_network` for every network and `get_diagnostics` used the resulting immutable references. The ordered instructions from the generated CSV, reopened editor export and disk matched, including END: 25, 24 and 166. All 9, 8 and 52 device labels matched. Only case 07 produced `LATCH_WITHOUT_RESET` (informational, M10).
- GX Simulator2 ran each reopened MAIN separately. The release gateway returned `MX_COMPONENT_UNAVAILABLE`; the source fork did not locate the gateway. The evidence is GUI sampling, not an MCP trace. The motor cases used only simulator X inputs. Case 07 sampled M11–M18, not all lamp outputs. The owned editor and simulators were closed. No PLC connection or vendor installation was made.

Raw GXW archives are local only: the editor embedded workstation paths. Distribute the synthetic English MAIN exports and filtered saved-file inspection data, not the private archives or desktop captures.
