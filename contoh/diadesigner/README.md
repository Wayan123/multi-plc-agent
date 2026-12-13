# DVP28SV3 ladder examples

These are offline DIADesigner programs, not WPLSoft projects. Start with cleared, non-retained example state. Do not wire these demonstrations to a machine.

| Example | What to inspect |
|---|---|
| [Conveyor](01-dvp28sv3-conveyor/) | Seal-in, delay, warning and batch count |
| [Traffic light](02-traffic-light/) | Two independent clearances and red on disable |
| [Motor interlock](03-motor-interlock/) | Forward/reverse exclusion, neutral scan, no held restart |
| [Sequencer](04-sequencer/) | Three parallel starts, millisecond timers and abort |

## Reproduce from source

1. Follow the [backend setup](../../backends/diadesigner/README.md) on an operator-released Windows PC. Create a new template once with `delta_dia_new_template`. Inspect it, pin the source directory and SHA-256 in local settings, then restart the router.
2. Call `delta_dia_validate` with the chosen `request.json`. This is a static check only. Add a fresh `path` and `hands_off: true` to that request for `delta_dia_write_ladder`. Leave the PC untouched until the editor exits. Do not connect to a controller.
3. Inspect both builds, active task, empty local table and exact vendor listing in the result. Each `program.il` is the normalized text export from a new copy of the **saved** source, not input for import. `signals.csv` maps editor devices to export operands. Explanatory comments remain in the request, not in the native ladder.
4. For a separate recheck, use `delta_dia_read_program` with the same path and a new handover. Keep native projects local. Source fingerprints may vary across independent project creations.

The [scan scenarios](../../backends/diadesigner/tests/test_examples.py) for examples 02–04 inject elapsed time into a Python model. They are neither DIADesigner simulation nor physical I/O tests. See [simulator isolation and evidence limits](../../docs/operations/diadesigner-sv3.md).
