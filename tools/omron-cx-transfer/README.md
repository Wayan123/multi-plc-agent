# Omron CX-Programmer transfer runner

Opt-in Windows tool that compares, downloads (Transfer To PLC) or changes the operating mode of an Omron PLC through CX-Programmer. It sits outside the MCP router. The router still exposes no live-PLC tools.

The runner works in the background. It posts menu commands, clicks dialog buttons by message and names every dialog before pressing anything. It does not use the mouse or keyboard. An unrecognized dialog stops the run and stays open for the operator.

Procedure, rules and exit codes: [`skills/omron-cx-transfer/SKILL.md`](../../skills/omron-cx-transfer/SKILL.md).

```powershell
powershell -ExecutionPolicy Bypass -File tools\omron-cx-transfer\install.ps1
$py = "$env:LOCALAPPDATA\multi-plc-agent\omron-cx-transfer\venv\Scripts\python.exe"
& $py tools\omron-cx-transfer\cx_transfer.py check    --config C:\private\transfer.json
& $py tools\omron-cx-transfer\cx_transfer.py compare  --config C:\private\transfer.json
& $py tools\omron-cx-transfer\cx_transfer.py download --config C:\private\transfer.json --dry-run
& $py tools\omron-cx-transfer\cx_transfer.py download --config C:\private\transfer.json
```

Downloads need `"allow_download": true` in the config. Leaving the PLC in any mode other than PROGRAM needs `"allow_mode_change": true`. Keep the config outside Git.

## Verified scope

CX-Programmer 9.75 (9.7.5.6), CP2E-E20DR-A (actual CPU `CP2E E`) over USB, Windows 11, 96 DPI, 2026-12-09. Program(s)-only download, return to RUN and Compare with PLC passed in one run. Other CPUs, ports and display scalings are untested; start with `compare` and `--dry-run` on them.

`pywinauto`'s `menu_select()` reproducibly produced *"Another application has locked access to the PLC"* on that setup, while posted commands did not. The runner avoids it by design.

## Tests

`python -m pytest tools -q` covers the configuration gates, dialog classification from observed CX-Programmer texts, and the Include-list reader against a real captured dialog. The tests need neither Windows nor a PLC.
