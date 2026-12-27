# Changelog

All notable changes to this project. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/) as described in [RELEASING.md](RELEASING.md).

## [Unreleased]

### Added
- Run the Linux checks of a commit on your own instabox sandbox with `scripts/instabox-ci.sh`.
- Add a [read-only CP2E six-lamp signal map and scan trace](examples/omron/cp2e-e20dr-a-six-lamps-ping-pong/) for comparison with the Weintek offline trainer. No PLC transport or change to the ladder.
- Add a [DVP-ES2 batch example](examples/delta/08-es2-batch-progress/) and template to WPLSoft 2.52. ES2 and SS2 writes support segment comments, edge contacts, signed comparisons, MOV/ADD/SUB/MUL and guarded DIV. Native readback checks model, instructions, requested device comments and segment placement. Rebuilding a populated project requires `overwrite: true` and keeps a unique backup.
- Add a [TM221C24R batch example](examples/schneider/08-batch-progress/) and a second Machine Expert - Basic template. M221 now supports word comparisons, assignment, arithmetic with guarded division and down-counting. Counter presets use the native 0–9999 range. LD conversion checks saved expressions and presets when expected rungs are supplied.
- Import [Haiwell Happy LD blocks](backends/haiwell/) into new AT16S0T/P projects with `method: "hwb"` and `--workspace`. Includes nested branches, TON time bases, saved block and IL checks, and offline compilation. The keyboard writer now requires `overwrite: true` and never replaces an existing backup. Close Happy before running either writer.
- Publish the [compile evidence and saved project](backends/haiwell/nested-timers.native-evidence.json) for the Haiwell nested-timer request: 16 IL lines read back, 0 errors and 0 warnings on 2026-12-13. No simulator or hardware result.
- Configure [CX7028-0000-0121 digital I/O](examples/beckhoff/04-cx7028-digital-conveyor/) on CX7000 offline. The optional `cx7028` profile checks the saved module layout, process data and variable links. No hardware access.
- Add a disabled-by-default [DIADesigner backend](backends/diadesigner/) for attended offline DVP28SV3 LD work. The [seven-network conveyor](examples/diadesigner/01-dvp28sv3-conveyor/) compiled and rebuilt from a fresh copy in English 1.15.0.334 with zero errors and warnings. Its active task, empty local declaration table and 23 exported IL lines matched. Requires a trusted local empty template. No simulator, hardware or live PLC access.
- Create the empty DVP28SV3 template from the native catalog with `delta_dia_new_template`. Add onboard octal I/O, wider M/T/C ranges, mixed NO/NC branches, SET, RST on M/Y and TMRH, with [three more offline examples](examples/diadesigner/). [Simulator preflight](docs/operations/diadesigner-sv3.md) did not include program execution.
- Add an opt-in [Omron CX-Programmer transfer runner](tools/omron-cx-transfer/) and the [`omron-cx-transfer` skill](skills/omron-cx-transfer/SKILL.md). The runner compares, downloads and changes mode in the background through posted menu commands. It transfers Program(s) only, checks the CPU identity and project hash, stops on unknown dialogs, and aborts if keyboard or mouse input happens before a download or mode change. It is not exposed through the MCP router. On CP2E-E20DR-A with CX-Programmer 9.75, a full download, return to RUN and Compare with PLC passed in one run. pywinauto `menu_select()` reproducibly caused "Another application has locked access to the PLC"; the runner does not use it.
- Consolidate the PLC catalog under [`examples/`](examples/) with English defaults and Indonesian editions. Update external Omron consumer roots and review SHA-256 pins for the renamed English prompts and updated guides.
- Add `target: "cx7000"` to the Beckhoff backend. The [ARMV7-M conveyor](examples/beckhoff/03-cx7000-conveyor/) passed native compilation and saved readback. RT x64 remains the default. No hardware or runtime support is implied.
- Add an [Omron CP2E-E20DR-A six-pilot-lamp example](examples/omron/cp2e-e20dr-a-six-lamps/): offline MCP authoring, native compile and saved read-back, successful comparison with the physical PLC, and a webcam clip of three bench cycles. The operator downloaded the program in CX-Programmer, outside MCP.
- Add a separate [six-lamp ping-pong example](examples/omron/cp2e-e20dr-a-six-lamps-ping-pong/) for the CP2E-E20DR-A trainer. On each start it makes five round trips without doubling the endpoint lamps, then leaves all outputs off.
- Add [28 extended Omron CPU-profile LD examples](examples/omron/cpu-probes/extended/): CP1H X/XA, CP2E-N, CP1L M/L/L10 and Ethernet EM/EL, CJ2M CPU11–15/31–35 and CJ2H CPU64–68 with/without EIP. All were authored through MCP, natively compiled, saved/reopened/recompiled and independently read back from saved CXP with 0 errors / 2 retained intentional SET/RSET warnings each. Includes ready projects, English rung/scenario sources, exact compiler logs, source pins and 28 reviewed two-step GIFs. The limited Python model passes 56 scenarios / 784 assertions and rejects a missing-reset mutant. CX-Simulator attempts on two profiles are blocked before transfer by an unknown CX-Server communication error; no vendor-runtime or physical-hardware pass is claimed. External backend corrections remain local, not redistributed.
- Add a reproducible Beckhoff/Open Industry conveyor pilot: eight agent-authored native LD rungs, matching independent saved readback and 0 native errors / 0 warnings. The same nine physical scenarios / 54 checks passed on OIP IEC/Jolt, real OpenPLC v4.3.2 over Modbus TCP (37,945 requests, zero exceptions) and licensed Beckhoff Usermode 1.27.1 over actual ADS. Includes source/active-boot identity, native tag/cargo traces, an E-stop mutant and a scope-labelled internal-simulation GIF; full MP4 stays local. Preserve the initial native timing miss and timer/host-clock probe; no deterministic timing, CX7000/ARM or physical-hardware result is claimed.
- Add 23 capability-adapted teaching examples across Siemens, Outseal, Haiwell, Delta WPLSoft, Schneider M221, CODESYS and Beckhoff: cases 01/02/07 on each backend, plus Siemens four-channel analog input/two-output and DINT scaling cases. Includes native source/readback, sanitized actual compiler receipts, read-only signal contracts, SHA-256 pins and an English availability matrix with unsupported combinations unchecked. Adds deterministic digital scan-model tests; these are not vendor simulations or physical-PLC tests.
- Original Beckhoff TwinCAT stdio backend (`beckhoff_`) using the public Automation Interface, with guarded workspace/overwrite, native compiler diagnostics and independent LD/declaration/task readback. The six-rung TwinCAT RT x64 conveyor passed router write, save/reopen, fresh-host export and rebuild with 0 errors / 0 warnings. Includes native source, sanitized receipts and a reviewed two-step GIF; CX7000, simulation and hardware remain unverified.
- Reproducible Delta DVP-SS2/WPLSoft conveyor example through the existing MCP backend: seven rungs, native project/save/reopen/recompile, identical saved IL and aliases, zero grammar errors, source pins and reviewed native LD/IL step GIF. This is not DVP28SV3/DIADesigner support; the driver exposes no separate warning count.
- Seven original [Omron CPU instruction probes](examples/omron/cpu-probes/) for CP1H X/XA, CP2E N, CP1L M/L/L10 and CJ2M-CPU31, with explicit variant profiles, ready native CXP projects, decoded CXT references, exact compiler output and privacy-reviewed native step GIFs. Each passed CX-Programmer 9.75 compile (0 errors/0 warnings), save/reopen/recompile and fresh saved-CXP MCP instruction read-back. No simulator/hardware result is claimed; the locally corrected external implementation is not bundled.
- Revised the educational CP1H traffic light to use separate outputs for all 12 vehicle lamps and two pedestrian lamps, while retaining paired opposite-direction phases; rebuilt through MCP and compiled in CX-Programmer.
- Educational CP1H-X40DT-D four-approach traffic light with a dedicated pedestrian phase, startup/all-red clearance, original LD and offline scenarios. MCP read-back matches; CX-Programmer9.75 compile 0 errors/0 warnings. Not tested on hardware or CX-Simulator; not a certified traffic controller.
- Six original [Omron teaching cases](examples/omron/): CP1H X/XA digital I/O, XA built-in analog, signed analog scaling, XY-MD02 Modbus for both CP1H models, and CP2E-N30DT-D Modbus. Includes full case prompts, signal contracts, seven CXT/CXP projects created through the installed Omron MCP backend, identical instruction read-back, and CX-Programmer9.75 compile evidence (all 0 errors/0 warnings). No physical PLC or CX-Simulator test is claimed.
- Standalone limited-mnemonic scenario runner, source/evidence hashes, guarded MCP rebuild command and fail-closed checks for optional local Content Studio/HMI-AI references. HMI bindings are read-only logical references, not a native HMI project; six tutorials remain unscheduled backlog.
- Sponsor button (`.github/FUNDING.yml`: Ko-fi plus the maintainer's links) and a **Support the project** section in both READMEs.

### Changed
- Extend the original Omron MCP seed loader with explicit installed CP1L-E/CJ2M/CJ2H CPU capacities and bank counts; expand the limited educational scan evaluator with binary/high-speed timers, counters, falling edges, reset-dominant latches, inverted outputs, XOR and bank-qualified memory. Preserve the original seven probes and canonical HMI/Content Studio references.
- Embed the existing compact OIP conveyor simulation GIF directly in README without duplicating its binary; retain local-only MP4s and document the distinction between Git file limits and metered GitHub storage. Clarify that the operator closed the lab runtime after the completed tests, not during a failing scenario.
- List every available teaching example and each Omron CPU instruction probe directly under README's Ready-to-use examples, grouped by vendor with individual links, targets and topics.
- Verify TwinCAT RT x64 offline engineering with the installed XAE/PLC SDK and three explicitly approved standard-library packages. DIADesigner SV3 project/device/POU/task creation and native export are observed, but its LD write/readback seam and CX7000 hardware configuration remain unverified.
- Share the proven CODESYS/TwinCAT PLCopen LD codec in `multiplc.iec_ld`; source-only CODESYS launches now use the root package or checkout `PYTHONPATH`.
- Check DCO against the pull request head rather than GitHub's synthetic merge commit.
- README (English and Indonesian): update the support checklist from actual native acceptance. Human-prose status consistency is reviewed alongside evidence rather than tested through exact README wording.

### Fixed
- Sysmac Studio now assigns imported programs to PrimaryTask and checks the saved task and ladder after reopening the project. Start with the editor closed and keep the same MCP session. Replacing an existing program requires explicit overwrite and a backup. See the [NX1P2 interlock](examples/sysmac/01-digital-interlock/).
- `delta_validate`, `haiwell_validate` and both `write_ladder` tools now reject duplicate coils: a second `OUT`, timer or counter instruction on the same device, or `OUT` mixed with `SET`/`RST`. Each finding names both rungs. `SET`/`RST` pairs and timer or counter resets stay valid. Programs that relied on a duplicate coil must write the device once.
- The Schneider, Sysmac Studio, CODESYS, TwinCAT and DIADesigner `validate` and write tools now apply the same duplicate-coil check. Schneider also checks several outputs in one rung and `OUTN`. CODESYS and TwinCAT treat two variables mapped to the same address as one coil. DIADesigner projects written earlier can still be compiled and read.
- `outseal_validate` and `outseal_write_project` now reject duplicate coils instead of only warning about `OUT`. The check covers `OUTN`, timers, counters, `OUT` or `OUTN` mixed with `OUTL`/`OUTU` or the flip instructions `FOR`/`FOF`, and outputs inside branches. `OUTL`, `OUTU`, `FOR` and `FOF` may share a bit; `CTU` with `CTD` on one counter, resets and start-up rungs in Initial stay valid.
- `omron_commit_project` now refuses to save a CX-Programmer project with duplicate coils. The router reads the unsaved rungs of every program first, because the external backend accepts them. Symbols and addresses of the same bit count as one coil. The check covers `OUT`, `OUTNOT`, `KEEP`, `DIFU`/`DIFD`, timers and counters, and `OUT` mixed with `SET`/`RSET`. `SET`/`RSET` pairs, `CNR` and temporary relays (`TR`) stay valid. Block and indirect writes are not compared. A project that already contains a duplicate coil must be corrected before it can be saved through the router. `omron_validate_project` still returns the backend's own result.
- The router now checks GX Works2 ladder for duplicate coils, because GXWorks Agent saves such versions and does not check timers, counters or `OUT` mixed with `SET`/`RST` before an import. `mitsubishi_import_current_program_to_gxworks2` refuses them. `mitsubishi_create_program_candidate`, `mitsubishi_patch_program`, `mitsubishi_edit_gxw_project` and `mitsubishi_get_project_artifacts` list them in `data.duplicate_coils`; the version itself is still saved as a draft. `SET`/`RST` pairs, timer and counter resets, and one coil in different `STL` steps stay valid. Block, range and index-modified writes are not compared.
- The router now checks TIA Portal ladder for duplicate coils, because TIA Portal V20 compiles them with 0 errors and 0 warnings. `siemens_ImportFromDocuments`, `siemens_ImportBlocksFromDocuments` and `siemens_ScaffoldProject` refuse `.s7dcl` files that write a coil, timer or counter twice, or mix a coil with set/reset on one operand; calls through `siemens_CallTool` are checked too. `siemens_CompileAndDiagnosePlc` and `siemens_CompileSoftware` list duplicates across all blocks in `duplicate_coils`; this also covers XML imports and blocks that were already in the project, which are not refused. Set/reset pairs, temporary variables and local names in different blocks stay valid. SCL assignments, block and indexed writes, know-how-protected blocks, and two tags that share an address are not compared.
- Withhold Siemens `GoOffline` by default, including through `CallTool`. Forward client cancellations and request cancellation on timeout without retrying writes. A timeout does not guarantee that the vendor stopped the operation.
- Isolate backends with conflicting tool names, incompatible MCP handshakes or incomplete tool discovery. Apply one startup timeout across all pages, reject malformed replies instead of reporting success, and keep the router available after invalid client messages. `--check` now fails if no backend is enabled.
- Refuse OpenPLC first-account bootstrap in the conveyor runner even when the upstream login helper attempts it, and defer stop cleanup until authentication succeeds. A bounded blocked-write red/green probe and a real existing-account compile/transfer smoke verify the guard.
- Separate the pilot's physical photoeye edge from its motor permissive after reproducing duplicate counting across stop/restart (count 2 instead of 1 with an unchanged TRUE sensor). Preserve the original six-rung engineering fixture and document its measured contract-equivalent simulation limitation.
- Stop/reset the dedicated ADS lab inputs and verify inactive motor/horn/run request plus counter zero before closing the runtime runner. A real native regression first reproduced Motor/RunReq TRUE with count 3 after exit, then passed after the cleanup fix; transport or cleanup failure is not suppressed.
- The original Omron MCP example client's tool selector no longer collides with a tool payload's `name` field. Binary timer/counter probe seeds now explicitly select the native Binary resource mode and use the initial-seed `TIMX`/`CNTX` spelling; templates with a mismatched mode are rejected before writing. Native failure/correction evidence and local CPU validation findings are documented in [the CPU validation record](docs/operations/omron-cpu-validation.md); external backend changes are not bundled.
- Correct the Omron workflow documentation: simulator/physical PLC tests are separate evidence levels, not prerequisites for commits, GIFs or publication. Runner-specific GUI preconditions are not project-wide release gates; real compiler diagnostics remain necessary for new native-verified support claims.

## [0.5.0] - 2026-10-28

### Added
- `--client all` registers the router in every AI client installed on this PC; `--client list` shows which are installed.
- `--scope project --project <folder>` writes the entry into a project's own config (`.vscode/mcp.json`, `.cursor/mcp.json`, `.mcp.json`, `.codex/config.toml`, `.devin/mcp_config.json`, `.zcode/config.json`, `.agents/mcp_config.json`, `.gemini/settings.json`, `.github/mcp.json`).
- `--client status` reports where `multi-plc` is registered and exits with 1 when an entry points at a Python that no longer exists.
- Monthly workflow `client-docs` checks the vendors' MCP config pages (`multiplc/client_sources.json`) and opens an issue when one changes.

### Changed
- `--client vscode` now writes the VS Code user profile (`%APPDATA%\Code\User\mcp.json`) by default; the workspace file needs `--scope project`.
- Claude Desktop installed from the Microsoft Store is detected and gets its packaged config file.

### Fixed
- Entries written from a source checkout failed to start (`No module named multiplc`) because clients launch servers from their own folder. The entry now sets `cwd` or, where the client has no `cwd`, `PYTHONPATH` to the checkout.

## [0.4.0] - 2026-10-28

### Added
- `--client <name>` prints the MCP registration for VS Code, GitHub Copilot CLI, OpenAI Codex, Cursor, Devin, ZCode, Claude Desktop, Claude Code, Google Antigravity and Gemini CLI. `--client-write` merges it into the client's file, keeps the other settings and saves a `.bak`. A 15-minute tool timeout is set where the client supports one. See [docs/clients.md](docs/clients.md).
- Backend contract test: every in-repo backend starts over stdio, answers `initialize` and `tools/list` with valid schemas, offers no online, download or upload tools, and refuses writes without `--allow-write`.
- CI on Windows as well as Linux, a 2 MB file-size and no-video guard, and Dependabot for GitHub Actions. The DCO check skips Dependabot's PRs.
- Indonesian translations in `*.id.md`; the English files are the default.

### Changed
- Demo videos moved out of the repository and the GitHub releases; see [docs/media.md](docs/media.md).
- The package version is read from `multiplc.__version__`, so the `--version` output, the MCP `serverInfo` and the package metadata agree. Earlier releases reported `0.1.0` at runtime.

### Fixed
- CODESYS and Machine Expert - Basic readers no longer test an XML element's truth value. Python is changing that behaviour (DeprecationWarning in 3.12+), which would have misread an empty element.

## [0.3.0] - 2026-10-28

### Added
- CODESYS V3.5, Sysmac Studio 1.47, Machine Expert - Basic 1.3 and WPLSoft 2.52 backends, each verified through the router with read-back.
- CONTRIBUTING (DCO sign-off), CODE_OF_CONDUCT, SECURITY, issue and PR templates, CI tests with a DCO check, NOTICE.

### Fixed
- In-repo backends write UTF-8 to stdout; the Windows code page broke non-ASCII replies.

## [0.2.0] - 2026-10-28

### Added
- Outseal Studio 3.6 and Haiwell Happy 2.2.13 backends.

## [0.1.0] - 2026-10-27

### Added
- Router that exposes GX Works2, TIA Portal and CX-Programmer MCP servers as one server, withholds online/download tools by default, and reports backend status through `list_plc_backends`.

[Unreleased]: https://github.com/Wayan123/multi-plc-agent/compare/v0.5.0...HEAD
[0.5.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Wayan123/multi-plc-agent/releases/tag/v0.1.0
