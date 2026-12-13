# DVP28SV3 with Delta DIADesigner

`delta_dia_` is separate from `delta_` (WPLSoft). Use an English Windows desktop with DIADesigner **1.15.0.334** at its standard installation path, a US keyboard layout and an existing Windows Python environment with pywinauto 0.6.9 (UIA) and pywin32. No driver, PLC, COMMGR connection, administrator elevation or second account is required for this offline workflow. The profile names the engineering family, not a verified physical order code.

## Local setup

1. Create a private, nonsynchronized Windows directory such as `C:\SV3\jobs`. Use simple ASCII paths, no junctions or network shares. Set `SV3_WORKSPACE`, `GUI_PYTHON` and `MULTIPLC_DIR` for a private copy of [config.example.json](../../config.example.json). Enable `diadesigner`. For the first launch omit both template options **and their values**. `list_targets` and `validate` need no editor. Add `--allow-write` only for attended jobs, including native readback.
2. Close DIADesigner, minimize COMMGR, unlock the desktop and obtain the operator's explicit handover. **Do not use this PC, keyboard, mouse, screen sharing controls or engineering software during a job.** Leave it idle for at least three seconds. Set `hands_off: true` only after handover. A fresh process must own the foreground. This is not an input lock. Avoid parallel desktop jobs. Normal editor side effects such as recent-project entries are possible.
3. Call `delta_dia_new_template` with `{"path":"Seed01","hands_off":true}`. It uses New Project → Standard Project → DVP-S III → DVP28SV3 (parameter 01.08.30) → Add Program, without drawing a rung or importing a project. It never overwrites a folder. The expected result is `Agent_DVP28SV3_Digital/Agent_DVP28SV3_Digital.diade`, one `PLC_DVP28SV3`, an empty `MAIN_Digital` LD program assigned to `Freewheeling (0)` and no local declarations. A clean copy is reopened to check the canvas, declarations and task. The empty template is **not** a compiled program.
4. Inspect the template. Pin its returned `template` directory and `sha256` as `SV3_TEMPLATE` and `SV3_TEMPLATE_SHA256` in trusted launch settings, restore the two options and restart the router. The tool does not change this trust decision. To verify a pin from `backends/diadesigner`, run `python -m diadesigner_mcp --fingerprint C:\SV3\jobs\Seed01\Agent_DVP28SV3_Digital`. Only `.diade` and the device's `.adedt`, `.dpnt`, `.mt`, `.plc`, `.prog` files are copied. No decoding, prior builds, backups or distributed vendor template.

## Calls and limits

Use [request.json](../../examples/diadesigner/01-dvp28sv3-conveyor/request.json) for `delta_dia_validate`, then pass the same arguments with `path: "Batch01"` and `hands_off: true` to `delta_dia_write_ladder`. The path is a single new directory name under the configured workspace. Writing clones the template; there is no arbitrary existing-project editor. Explicit `overwrite: true` moves a previously verified, unchanged job to `Batch01.bak` first. Existing backups are never replaced. A failure can leave a backup, partial destination or an editor awaiting attention. Do not retry a timeout blindly. Inspect the directory and dialog; never kill unrelated processes.

Use 1–16 networks, each with 1–6 contact positions then one output. Each position is a `NO` or `NC` contact, or two or three parallel legs containing one contact each. For example, a series contact followed by `{"branch":[[{"kind":"NO","args":["X10"]}],[{"kind":"NC","args":["M100"]}]]}` creates a separate IL block joined by `ANB`. No nested branches or multi-contact legs.

- Onboard X0–X17 and Y0–Y13 use **octal** numbering. There is no X8 or Y9. `X10` exports as `X0.8` and `Y13` as `Y0.11`. No expansion I/O.
- M0–M8191, T0–T511 and C0–C511 use decimal numbering. Check retention settings before reuse. `OUT` and `SET` target M/Y; `RST` targets M/Y/C. A SET/RST pair may produce duplicate-coil warnings; review each writer and scan order.
- `TMR` (100 ms) and `TMRH` (1 ms) target T; `CNT` targets C. Use `K1`–`K32767` in JSON and IL, but **decimal digits only** in the editor. See the [Delta programming manual](https://dl.waterse.ir/kasebi/perm/delta/manual/PLC/DELTA_IA-PLC_DVP-ES3-EX3-SV3-SX3_PM_EN_20240911.pdf), device table and instructions 1001–1002.

These bounds do not imply exhaustive hardware testing. Comments stay in the request; no symbol or alias writer. Native errors, extra networks, changed order or task, and unmatched operands prevent acceptance.

`delta_dia_compile` and `delta_dia_read_program` both require `path` and `hands_off`. Both rebuild and inspect a new local copy, not a cached listing. Inspect the recorded counts, task, local declarations and `il`. Each check directory retains the synthetic project and native **Programming → Export Programs to Text** output. The exported listing can be plaintext; protect the workspace. Never treat a successful `validate`, an editor screenshot, or a saved file alone as a successful build or runtime test. No simulation or live PLC tool is exposed.

See the [example catalog](../../examples/diadesigner/) and [native validation and simulator isolation notes](../../docs/operations/diadesigner-sv3.md).
