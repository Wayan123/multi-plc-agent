# Changelog

All notable changes to this project. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/) as described in [RELEASING.md](RELEASING.md).

## [Unreleased]

## [0.6.1] - 2026-12-28

The signal lists of the analog examples now tell a display how to show each value. The router, the backends and the ladder programs did not change.

### Before you upgrade
- **Check your own programs that read the lists of [Omron 03 to 06](examples/omron/).** In rows with a scale, `unit` is now the unit after scaling. Before, it described the raw value, such as `count` or `0.1 degC`. A program that ignores the new columns can show 3000 V instead of 5 V.
- With [multi-hmi-agent](https://github.com/Wayan123/multi-hmi-agent), use 0.2.0 or later and build the signal pages again. Its alarms need 0.3.0.

The new columns are at the end of each list. The columns before them did not move.

### Added
- **Scale columns** for [Siemens 03](examples/siemens/03-analog-io/) and [04](examples/siemens/04-analog-scaling/), CP1H 03 and 04, and XY-MD02 05 and 06: `factor`, or `raw_min`, `raw_max`, `value_min` and `value_max`. A display can then show °C, %RH, V, mA or percent. The Siemens lists also get a `unit` column. They use percent, because those examples do not fix the channel type.
- **`valid_signal`** for Omron 03 to 06: the bit that must be on before a display shows the value. A failed 4–20 mA channel is then not shown as 4 mA.
- **`alarm`** for Omron 03 and 04: `off` marks a value that repeats another one, so the [alarms of multi-hmi-agent](https://github.com/Wayan123/multi-hmi-agent/blob/main/examples/nodered/multi-plc/README.md#alarms-for-signals) report a failed channel once.

The scales come from the documentation of each example. They were checked by calculation and with simulated values, not with an analog module or sensor.

## [0.6.0] - 2026-12-27

Two new engineering tools (TwinCAT and DIADesigner), stricter ladder checks and native examples for every vendor. "Verified" below means that the vendor's editor compiled the project and the saved logic was read back. It does not mean a simulator or PLC ran it, unless the entry says so.

### Before you upgrade
- **Duplicate coils are now refused.** Programs that write one coil, timer or counter twice must be corrected first. See [Fixed](#fixed-in-060).
- **Replacing a program needs `overwrite: true`** in the Haiwell keyboard writer, WPLSoft and Sysmac Studio. Each replacement keeps a backup.
- Close Haiwell Happy before you write. Start Sysmac Studio writes with the editor closed, and keep the same MCP session.
- Siemens `GoOffline` is no longer exposed, also not through `siemens_CallTool`.
- `multi-plc-agent --check` now fails if no backend is enabled.
- Your `config.json` from 0.5.0 keeps working. To use TwinCAT or DIADesigner, copy the `twincat` or `diadesigner` entry from [`config.example.json`](config.example.json).

### Added
- **Beckhoff TwinCAT** backend (`beckhoff_`) through the public Automation Interface. Verified offline for TwinCAT RT x64, for CX7000 with `target: "cx7000"`, and for [CX7028 digital I/O](examples/beckhoff/04-cx7028-digital-conveyor/) with the `cx7028` profile.
- **Delta DIADesigner** backend (`delta_dia_`) for offline DVP28SV3 ladder, disabled by default. Verified with [four examples](examples/diadesigner/) in English 1.15.0.334. `delta_dia_new_template` creates the empty template it needs.
- **WPLSoft:** DVP-ES2, segment comments, edge contacts, signed comparisons, MOV/ADD/SUB/MUL and guarded DIV, with a [batch example](examples/delta/08-es2-batch-progress/).
- **Machine Expert - Basic:** TM221C24R, word comparisons, assignment, arithmetic with guarded division and down-counting, with a [batch example](examples/schneider/08-batch-progress/).
- **Haiwell Happy:** import of ladder blocks into new AT16S0T/P projects with `method: "hwb"`, including nested branches and TON time bases. See the [setup guide](backends/haiwell/) and the [compile evidence](backends/haiwell/nested-timers.native-evidence.json).
- **GX Works2:** [three FX3U examples](examples/mitsubishi/), verified in the English editor 1.580E.
- **Omron:** [teaching cases for CP1H and CP2E](examples/omron/), including analog scaling, XY-MD02 over Modbus and a traffic light, and [35 CPU instruction probes](examples/omron/cpu-probes/) for CP1H, CP1L, CP2E, CJ2M and CJ2H.
- **CP2E on hardware:** a [six-lamp example](examples/omron/cp2e-e20dr-a-six-lamps/) and a [ping-pong example](examples/omron/cp2e-e20dr-a-six-lamps-ping-pong/) for the CP2E-E20DR-A. The six-lamp program was compared with the physical PLC and filmed on the bench.
- **Omron transfer runner:** an opt-in [tool](tools/omron-cx-transfer/) and [skill](skills/omron-cx-transfer/SKILL.md) that download a program, compare it and change mode through CX-Programmer. It is separate from the MCP router and transfers the program only. A full download, return to RUN and compare passed on a CP2E-E20DR-A.
- **Teaching examples** for Siemens, Outseal, Haiwell, WPLSoft, M221, CODESYS and Beckhoff: interlock, start/stop and traffic light, plus analog input and scaling for Siemens. [The catalog](examples/README.md) lists what is verified for each PLC.
- **Conveyor pilot:** a [Beckhoff conveyor](examples/beckhoff/02-oip-conveyor/) that passed the same nine scenarios in Open Industry Project, OpenPLC over Modbus TCP and TwinCAT Usermode over ADS.
- Most examples have a `signals.csv`, which [multi-hmi-agent](https://github.com/Wayan123/multi-hmi-agent) can turn into a read-only web page.
- `scripts/instabox-ci.sh` runs the Linux checks of a commit on your own instabox sandbox.

### Changed
- The PLC catalog is under [`examples/`](examples/), in English with Indonesian editions.
- CODESYS and TwinCAT share one PLCopen ladder codec, `multiplc.iec_ld`. Both backends find it in this checkout, so they need no `PYTHONPATH`.
- The version of the CODESYS, Haiwell, Machine Expert - Basic, Outseal, Sysmac Studio and WPLSoft backends is now 0.2.0.

### Fixed in 0.6.0
- **Duplicate coils** are refused instead of saved or imported, because several editors compile them without an error. Set/reset pairs, and resets of timers and counters, stay valid. Each finding names both places.
  - WPLSoft, DIADesigner, Haiwell, Machine Expert - Basic, Sysmac Studio, CODESYS, TwinCAT and Outseal check in `validate` and in the write tools.
  - CX-Programmer: `omron_commit_project` refuses to save. A project that already has a duplicate coil must be corrected first.
  - GX Works2: `mitsubishi_import_current_program_to_gxworks2` refuses. Draft tools list the duplicates in `data.duplicate_coils`.
  - TIA Portal: document imports and `siemens_ScaffoldProject` refuse. The compile tools list duplicates across all blocks in `duplicate_coils`, which covers XML imports and existing blocks.
  - Block, range and indexed writes are not compared. Neither are SCL assignments and know-how-protected blocks.
- Sysmac Studio assigns an imported program to PrimaryTask, then reopens the project and checks the saved task and ladder. See the [NX1P2 example](examples/sysmac/01-digital-interlock/).
- The router forwards a client's cancellation to the backend, and requests one after a timeout. It never repeats a write. A timeout does not prove that the vendor tool stopped.
- One faulty backend no longer affects the others. Conflicting tool names, incompatible handshakes, incomplete tool lists and malformed replies are reported in `list_plc_backends`.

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

[Unreleased]: https://github.com/Wayan123/multi-plc-agent/compare/v0.6.1...HEAD
[0.6.1]: https://github.com/Wayan123/multi-plc-agent/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Wayan123/multi-plc-agent/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Wayan123/multi-plc-agent/releases/tag/v0.1.0
