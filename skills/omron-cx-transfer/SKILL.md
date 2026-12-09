---
name: omron-cx-transfer
description: Use when an agent must download (Transfer To PLC), compare, or change the operating mode of an Omron PLC through CX-Programmer on Windows, or when CX-Programmer reports "Another application has locked access to the PLC" during automation.
provides: omron-cx-programmer-transfer
version: 1.0.0
license: Apache-2.0
---

# Omron CX-Programmer transfer

Runs `tools/omron-cx-transfer/cx_transfer.py` from the multi-plc-agent repository. The runner drives one CX-Programmer instance in the background: it posts menu commands (`PostMessage WM_COMMAND`), clicks dialog buttons with `BM_CLICK` and reads every dialog before it presses anything. The mouse and keyboard are never touched, so the operator's screen and pointer stay free.

This is a separate opt-in tool. The multi-plc-agent MCP router does not expose live-PLC tools and must not be changed to do so.

## The access-lock error

`pywinauto`'s `menu_select()` sends a synchronous `SendMessage(WM_COMMAND)` right after `set_focus()`. On CX-Programmer 9.75 with an online CP2E, Transfer and Compare triggered this way failed 4 of 4 times with *"Another application has locked access to the PLC. Cannot complete the operation."* The lock persisted for at least 50 s. In the same session, a posted `WM_COMMAND` and a real menu click both opened the dialog normally (3 of 3). No other program held the PLC.

- Never call `menu_select()`, `MenuItem.select()` or `click()` on CX-Programmer PLC menus. Use the runner, or `PostMessage(main, WM_COMMAND, item_id, 0)`.
- If the lock still appears, stop. Check for another open CX-Programmer, CX-Designer, CX-Integrator or simulator session before blaming the PLC. Do not restart services or reset the PLC.

## Install (once per Windows PC)

Requirements: Windows 10/11, licensed CX-One with CX-Programmer 9.x, the PLC USB driver ("OMRON SYSMAC PLC Device" in Device Manager), Python 3.10+ (via `uv` or the `py` launcher), and the Windows OCR language pack for English (United States).

```powershell
powershell -ExecutionPolicy Bypass -File tools\omron-cx-transfer\install.ps1
```

The installer creates `%LOCALAPPDATA%\multi-plc-agent\omron-cx-transfer\venv` with hash-pinned `pywinauto` 0.6.9, `pywin32` 312, `comtypes` 1.4.17 and `six` 1.17.0. It reports the CX-Programmer version and whether OCR is available. It changes no system settings. On machines that use sysinv, run `inv check pip pywinauto pywin32 comtypes six --target venv:<that path>` first.

Optional: Windows-MCP lets an agent *see* the desktop (screenshots). Use it for viewing and recovery only. The runner does not need it, and real mouse clicks are no longer required.

## Configure (one file per PLC project)

Copy `tools/omron-cx-transfer/transfer.example.json` to a private location outside Git and fill in:

| Key | Meaning |
| --- | --- |
| `project`, `sha256` | Saved, compiled `.cxp` and its SHA-256. The runner refuses a different file. |
| `project_tree_name`, `plc_name` | Names in the CX-Programmer project tree, e.g. `OmronTeachingExample` / `ExamplePLC`. |
| `cpu`, `connection` | Expected *actual* CPU from PLC Information (`CP2E E`) and the connect prompt's port (`USB`). |
| `include` | `program-only` (default) or `program-and-comments`. PLC Settings are never transferred. |
| `after_download` | `program`, `monitor` or `run`. Anything other than `program` needs `allow_mode_change: true`. |
| `allow_download`, `allow_mode_change` | Both default to `false`. Set them only for a target the operator has authorized. |
| `input_idle_seconds` | Keyboard/mouse must be idle this long before download and mode changes (default 3). |

## Workflow

1. **Authorize.** Get explicit operator approval naming the PLC, the project, Program(s)-only scope and any mode change. Confirm a backup of the existing PLC program exists. Physical machines need a safe state: no persons in the hazard zone and outputs safe to stop and restart.
2. **Hands-off rule.** Tell the operator: *do not use the mouse, keyboard or CX-Programmer on this PC until the agent reports the run finished.* The runner checks idle time and aborts before download or mode change if input happened within `input_idle_seconds`. It also refuses to start while another CX-Programmer is open, and it keeps the PC awake during the run.
3. **Compile first.** Use the Omron MCP backend: write, compile with 0 errors, save, reopen, and match the read-back. Only then hash the `.cxp`.
4. **Check.** `python cx_transfer.py check --config <json>`. This reads only: the config, the hash, running CX-Programmer instances and the input idle time.
5. **Compare first** (optional, read-only): `python cx_transfer.py compare --config <json>`.
6. **Dry run**: `python cx_transfer.py download --dry-run --config <json>`. It goes online, verifies the CPU, sets the Include list, then presses Cancel.
7. **Start evidence capture** (for example a webcam) before any step that can start the program.
8. **Download**: `python cx_transfer.py download --config <json>`. Steps: online → CPU identity → Program(s) only → OK → "affect the state" Yes → switch to PROGRAM Yes → "Download successful" OK → answer the return-to-mode prompt with `after_download` → Compare (must be successful) → final mode.
9. **Review.** Read `journal.jsonl` and the dialog snapshots in `%LOCALAPPDATA%\multi-plc-agent\omron-cx-transfer\runs\<timestamp>`. Report compile, compare, mode and physical observation as separate evidence levels.

Exit codes: `0` done, `2` refused (config, hash, identity, permission), `3` stopped on an unexpected state (dialog left open for the operator), `4` access-lock message, `5` operator input detected, `6` compare mismatch.

## Hard rules

- Never transfer PLC Settings, I/O tables, memory areas or "Transfer All". The runner OCR-checks that rows 0/1 read `Program(s)`/`Settings` and stops if the layout differs.
- Never press a button in an unrecognized dialog. The runner stops with exit 3 and leaves the dialog open; a human decides.
- Never attach to a CX-Programmer the operator opened, and never kill CX-Programmer by process name.
- Never download to a PLC whose actual CPU differs from `cpu`, or whose connect prompt names another device or port.
- Compile success and transfer success are not proof of correct machine behavior. Verify outputs separately (camera, monitoring, I/O check).
- On an exhausted model quota or a lost session mid-run, do not re-run the download blindly. First read the journal and the PLC mode.

## Adaptation rules

- Verified on CX-Programmer 9.75 (9.7.5.6) with a CP2E-E20DR-A over USB. On other CPU families, first run `compare` and `download --dry-run`. If the Include list or dialog texts differ, add the observed texts to `transfer_logic.py` with a test before downloading.
- The Include-list reader depends on the Windows classic checkbox colors and 96 DPI. If it stops with a layout error, capture the dialog and extend the tests. Do not loosen the check.

## Verification

- [ ] `check` exits 0 and no other CX-Programmer is running
- [ ] `compare` or `download --dry-run` exits 0 with `include_set` = `[true, false, false, false, false]` (download) or `[true]` (compare)
- [ ] Download run exits 0; the journal contains `download_ok`, `compare_ok` and the final `mode`
- [ ] Physical/visual evidence is recorded separately and does not rely on compile or compare
