# 08 — Five-unit batch progress

**TM221C24R · EcoStruxure Machine Expert - Basic 1.3** · [Bahasa Indonesia](README.id.md)

This example calculates a percentage from a down-counter, not from an analog input. Inspect the [ladder](native/BatchProgress.smbp) offline. The [signals](signals.csv) describe the example only; no wiring or live binding is assumed.

## Expected sequence

Start with `UNIT_PULSE` low. Assert `LOAD_BATCH` for at least one scan, then release it with the pulse still low. The first two rungs load a target of five and set `%C1.V` to its preset. Do not interpret retained values before loading. Each subsequent rising edge decrements the counter. A sustained high is not another pulse.

| Pulses since load | Remaining | Completed | Progress | Batch done |
| --- | ---: | ---: | ---: | --- |
| 0 | 5 | 0 | 0% | Off |
| 1 | 4 | 1 | 20% | Off |
| 4 | 1 | 4 | 80% | Off |
| 5 or more | 0 | 5 | 100% | On |

`%C1.D` indicates preset equality, **not zero**. The series condition `%C1.V > 0` prevents a sixth pulse from wrapping to 9999. The arithmetic rungs subtract remaining units from the target, multiply by 100 and divide only if the target is nonzero. `UNIT_NUMBER` is completed + 1 while work remains and holds the last value at completion. Reload to start another batch.

## Reproduce on a fresh path

1. Call `schneider_new_project` with `template: "TM221C24R"` and a new `.smbp` path. The default TM221M16R/G lacks the addresses used here.
2. Add that path to [request.json](request.json) for `schneider_validate` and `schneider_write_program`. Use the project's manual allocation, not the CPU maximum. Writing replaces the first POU and keeps a `.bak`.
3. Call `schneider_compile` with the same `path`, `rungs` and `to_ladder: true`. Require successful compilation before and after conversion, seven saved LD rungs and matching IL, expressions and counter preset. A UI-only text comparison is a different check.
4. Reopen the saved file and compile without conversion. Check `schneider_read_program` against the request. See [native receipts](native-evidence.json) and [file hashes](source-files.json).

Word operations take the destination first. `MOVE` takes one source; `ADD`, `SUB`, `MUL` and `DIV` take a word followed by a word or signed decimal literal. `EQ`, `NE`, `LT`, `LE`, `GT` and `GE` act as contacts. Use `%MWn` for writable words and `%Cn.V` for read-only counter values. A variable divisor requires a series `NE`, `GT` or `LT` against zero outside branches. Operand checks cannot rule out runtime overflow; review `%S18` for other ranges.

The sequence is a design expectation, not a simulation or hardware result. No download, live I/O or functional safety verification. See Schneider's [Generic Functions Library Guide](https://www.se.com/us/en/download/document/EIO0000003289/) (comparison, arithmetic and counter sections).
