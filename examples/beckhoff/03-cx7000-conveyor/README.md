# CX7000 conveyor: offline ARMV7-M ladder

**English** · [Bahasa Indonesia](README.id.md) · [PLC examples](../../)

[Open the native solution](native/Conveyor.sln) on a copy, or regenerate it from [request.json](request.json). The six rungs use the same logic as the [RT x64 example](../01-twincat-rt-x64-conveyor/). The difference is the compiler target, not the wiring.

## Reproduction prompt

> Use the Beckhoff MCP backend and target `cx7000`. Create a fresh offline conveyor solution. Seal in StartPB only while StopNC and EStopHealthy are true and the batch is incomplete. Sound Horn for three seconds before commanding Motor. Count the rising edges of `Motor AND PartSensor`, reset the count with CountReset, and light BatchLamp at ten. Inhibit the run request on the next scan. Bind MAIN to the 10 ms cyclic PlcTask. Save, reopen, compile and compare the exported logic, declarations and task call. Do not activate, connect or download.

## Repeat the native check

1. Configure the [offline backend](../../../backends/beckhoff/). Use a dedicated workspace and enable writes only for creation. Pass the JSON object to `beckhoff_validate`, then to `beckhoff_write_ladder` with `"path": "arm/Conveyor.sln"` added. Keep `"target": "cx7000"` in both calls.
2. Copy just the files in [source-files.json](source-files.json) from `native/` into a new `cold/` workspace directory, retaining relative paths and `.beckhoff-mcp.json`. Do not copy `.vs`, libraries or compiler caches.
3. Call `beckhoff_export_pou` and `beckhoff_build` with `{"path":"cold/Conveyor.sln"}`. Both infer the target from the marker. Check the active platform and the Engineering configuration in the build log. A list of platforms in a solution is not proof of which one compiled.

## Observed on 2026-12-13

On XAE 3.1.4026.27 the cold copy initially opened as `TwinCAT OS (x64)`. The backend selected **TwinCAT OS (ARMV7-M)** before export. Write and rebuild each reported **0 errors, 0 warnings, 0 failed projects**. Three independent hosts returned matching six-rung logic, eleven declarations (nine BOOLs, TON and CTU) and a 10 ms task call. See the [sanitized native receipt](native-evidence.json).

The [signals](signals.csv) have no terminal addresses. No CX7028 slot configuration, simulation, hardware connection, or runtime test was performed. A held StartPB can restart the sequence when permissives return. This training program is not a safety controller or a commissioning procedure.
