# CX7000 conveyor with CX7028 digital I/O

**English** · [Bahasa Indonesia](README.id.md) · [PLC examples](../../)

This is the [six-rung ARM conveyor](../03-cx7000-conveyor/) with a separate offline onboard configuration. The project targets **TwinCAT OS (ARMV7-M)**. Its four digital slots expose eight inputs and four outputs. Five inputs and three outputs are linked. `RunReq` stays internal.

## Repeat the offline check

1. Use the [Beckhoff backend](../../../backends/beckhoff/) with XAE 3.1.4026.27 and the installed CX7028-0000-0121 OnboardIo description. Open a copy of [Conveyor.sln](native/Conveyor.sln) offline, or copy the six [pinned files](source-files.json) from `native/` into a fresh workspace subdirectory named `cold/`, preserving relative paths and `.beckhoff-mcp.json`.
2. Call `beckhoff_export_pou` with `{"path":"cold/Conveyor.sln","include_xml":true}`. Compare the saved declarations, task and [native variable links](native-links.xml) against [signals.csv](signals.csv). Then call `beckhoff_build` with `{"path":"cold/Conveyor.sln"}`. Require both `ok` and `io_mapping_verified`.
3. To regenerate, send [request.json](request.json) to `beckhoff_validate`, then send that object with `"path":"fresh/Conveyor.sln"` to `beckhoff_write_ladder` with writes enabled. No separate scan or manual linking is needed. Validation alone cannot establish native links.

## Digital channel map

| Slot | XAE module | Mode | Inputs | Outputs |
| --- | --- | --- | --- | --- |
| 1 | 1 | DIO_2x | DI1 StartPB, DI2 StopNC | DO1 Horn, DO2 Motor |
| 2 | 3 | DIO_2x | DI3 EStopHealthy, DI4 PartSensor | DO3 BatchLamp, DO4 unused |
| 3 | 5 | DI_2x | DI5 CountReset, DI6 unused | — |
| 4 | 7 | DI_2x | DI7 and DI8 unused | — |

IEC addresses in the CSV refer to PLC process-image bits, not electrical terminal numbers. The ESI has empty positions between active modules. Only revision 0121 is accepted. The installed editor returned 0121 even when an exploratory creation request specified 0118.

## Evidence and limits

[Native evidence](native-evidence.json) records write/save/reopen, export from a source-only copy and rebuild. The two builds reported 0 errors, 0 warnings and 0 failed projects. All three reads matched six rungs, eleven declarations, eight links and a 10 ms cyclic call to MAIN. The portable copy omits the workstation AMS Net ID, icons, generated TMC, libraries and IDE caches. It is not a deployed configuration.

No scan, activation, download, simulation or hardware test. `EStopHealthy` represents a training status signal, not an emergency-stop implementation. A held start request can restart the sequence. Do not use this as a wiring diagram or safety design.
