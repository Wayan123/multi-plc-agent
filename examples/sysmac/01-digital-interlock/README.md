# Sysmac Studio: digital interlock and warning horn

**English** · [Bahasa Indonesia](README.id.md) · [Catalog](../../README.md#available-catalog)

This five-rung exercise uses local variables on an NX1P2-1040DT. Release Start with all three permissives healthy, then press it. The horn is commanded for three seconds before the motor command. Losing a permissive drops the run request and requires a fresh start. These are ladder design requirements, not measurements from a simulator or a machine. `EStopHealthy` and `GuardHealthy` are training inputs, not safety functions.

## Reproduce offline

1. Close Sysmac Studio. Enable only the `sysmac` backend with a Windows Python containing pywinauto and pywin32, an English Sysmac Studio 1.47 installation and `--allow-write`. Leave the desktop to the backend until the calls finish. Use one MCP session throughout.
2. Send `program`, `variables` and `rungs` from [request.json](request.json) to `sysmac_validate`. [Program0.xml](Program0.xml) is the generated IEC 61131-10 import, **not** a complete project or a vendor export. Importing it alone does not configure scheduling.
3. Send the full request to `sysmac_write_program`. A new project starts with a blank Program0. The writer replaces this placeholder, assigns the imported POU to PrimaryTask, saves, closes, reopens and builds the controller offline. Check `ok`, `saved_closed_reopened`, `logic_matches` and `task_bound` together.
4. Call `sysmac_read_program` with `{"program":"Program0"}` and `sysmac_build` with `{}`. Compare the five rungs and the assignment against [native-evidence.json](native-evidence.json). In **Configurations and Setup → Task Settings → Program Assignment Settings**, check that Program0 is first under PrimaryTask with initial status Run. This is not a change to the controller operating mode.

The editor stays open for review. Close it yourself before starting another session. Custom tasks, physical [signal](signals.csv) mapping, runtime behavior and hardware were not tested. See the [verification notes](../../../docs/operations/cross-vendor-examples.md#sysmac-studio-task-assignment) and [file hashes](source-files.json).
