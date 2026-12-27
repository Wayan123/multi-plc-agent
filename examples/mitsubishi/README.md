# Mitsubishi FX3U · GX Works2

**English** · [Bahasa Indonesia](README.id.md)

These examples use English GX Works2 1.580.0.1, an unlabeled FX3U/FX3UC Simple Project and Ladder `MAIN`. They start with cleared example state. Do not use them for safety functions, real traffic or equipment control.

| Example | Editor steps | Saved instructions including END | Device comments | GX Simulator2 observation |
| --- | ---: | ---: | ---: | --- |
| [01 · Interlock](01-digital-interlock/) | 27 | 25 | 9 | Guard loss and held-start recovery |
| [02 · Timed start/stop](02-digital-start-stop/) | 26 | 24 | 8 | Loss of X2 and held-start recovery |
| [07 · Traffic and pedestrian](07-traffic-light/) | 182 | 166 | 52 | M11–M18 cycled back to the initial observed phase |

## Rebuild a case offline

1. Work in a new project. In **Project → New** choose **FXCPU → FX3U/FX3UC → Simple Project → Ladder**, with **Use Label** off. Never import over a personal project: reading a program CSV replaces the current editor contents. Leave the PC idle during GUI automation.
2. With blank MAIN active, choose **Edit → Read from CSV File** and select the case's `native/MAIN.csv`. This is the English UTF-16 tab-separated program export from the reopened editor. Do not resave it in a spreadsheet. It does not include device comments. Enter names from `request.json` → `device_comments` in **Global Device Comment**. In this version a separate comments CSV import appeared to finish but left an empty table.
3. Return to MAIN, use **Compile → Rebuild All**, then **Tool → Check Program** with all five checks for MAIN. Save under a new `.gxw` name, close and reopen it. The editor reported “No error found” for all three. Separate compiler counts were not available.
4. Use `mitsubishi_inspect_gxw_project` on the saved file. Select MAIN if prompted. Save the returned `data` object, not the entire tool envelope, as a private JSON file. From the repository root, compare it against the case's editor export and expected comments:

```sh
python3 examples/mitsubishi/verify.py examples/mitsubishi/01-digital-interlock /path/to/inspection.json
```

The verifier reads files only. It compares ordered instructions including END, treats the next row of `OUT T0` as its preset and normalizes X/Y number padding. It rejects missing comments and incomplete parses. `native/readback.json` is a filtered inspection of the original saved project. Passing that file checks the published evidence, not a new build. Original GXW files contain workstation paths and are not distributed.

## Generate through the router

Call `list_plc_backends` first. Use the `mitsubishi_` prefix. With a local GXWorks Agent runtime that has the FX3U knowledge index, `create_project` with `plc_model=FX3U` and `target_mode=ladder`, then `get_generation_context` with the complete case requirement and `workflow=direct_generation`. Follow any paged delivery to completion. For the tested 0.3.3 release, pass the contents of `request.json` directly as `create_program_candidate.ladder` with `program_name=MAIN` and the fresh `generation_context_id`. Do not wrap the program in `result`. Run `validate_current_program` and get the managed CSV via `get_project_artifacts`. If a reply contains `duplicate_coils`, correct them before using the file. Use that program file instead of the reference export in step 2. Keep approvals enabled. An import proposal is not an executed import.

The [shared generator](../teaching_cases.py) produces these inputs with `request_for('mitsubishi', number)`. GXWorks Agent merges some adjoining branches. Input rows, saved networks, instructions and editor steps count different things. See the [validation notes](../../docs/operations/cross-vendor-examples.md#mitsubishi-gx-works2-fx3u) for the 1.580E snapshot limitation and recovery.

## Simulation only

Use **Debug → Start/Stop Simulation** in an isolated project with no other simulation running. Confirm the FX simulator, RUN and `Monitor Executing MAIN (Read Only)` before changing virtual inputs. Stop simulation when finished. If identity is uncertain, do not change values. No hardware connection, MX Component trace, scan-exact timing or live I/O binding is claimed. `signals.csv` is a read-only logical map.
