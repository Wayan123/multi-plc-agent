# Delta WPLSoft offline validation

**2026-12-13.** English WPLSoft 2.52.0.0 on Windows, 120 system DPI (125%), routed through `delta_`. No installation, simulator, PLC operation or physical I/O. WPLSoft returned `Diagram is complete!` and `Compiling is complete!`. It did not report a warning count.

| Fresh project | Rungs | Saved IL lines including END | Device comments | Segment rows (zero-based) | Grammar errors: write / reopen |
| --- | ---: | ---: | ---: | --- | --- |
| [ES2 batch](../../examples/delta/08-es2-batch-progress/native-evidence.json) | 9 | 28 | 12 | 0, 2, 4, 6, 8, 11, 13, 15, 17 | 0 / 0 |
| [SS2 conveyor request](../../examples/delta/01-dvp-ss2-conveyor/request.json), regenerated | 7 | 22 | 11 | 0, 3, 5, 7, 9, 11, 13 | 0 / 0 |
| SS2 signed arithmetic probe | 5 | 11 | 2 | 0, 2, 4, 6, 8 | 0 / 0 |

All three fresh projects matched the selected model, expected IL, aliases, segment text and segment placement. The original SS2 example files are unchanged. The arithmetic probe used `LDP M4 → MOV K-12 D0`, `LDF M4 → ADD D0 K20 D1`, `LD>= D1 K1 → SUB D1 K1 D2`, `LD< D2 K10 → MUL D2 K5 D10` and `LD<> D1 K0 → DIV D10 D1 D4998`. The remainder occupies D4999, the last SS2 register.

## Repeat the check

1. Use English WPLSoft 2.52 on an unlocked, reserved desktop. Close any existing WPLSoft process normally. Do not use the keyboard, mouse or IDE during the job. Use a trusted local workspace, Windows Python with pywin32 and pywinauto, and `--allow-write` only for authoring. The driver accepts 100% and 125% system scaling. This run tested 125% only.
2. Select a real template with `delta_list_templates` and pass that model to `delta_validate`. Use `delta_new_project` with a fresh `.dvp` and matching `template`. Do not substitute the SS2 template for ES2 or either for DIADesigner. The ES2 template was saved from File → New → PLC → ES2; vendor preset comment texts were removed.
3. Call `delta_write_ladder`. New writes stage the native save, use the compiled instruction steps to place segments, then compile from the edited ladder and save again. Check `written`, `saved`, `model_matches`, `il_matches`, `aliases_match`, `rung_comments_written` for a commented request and `segment_compile`. A populated target requires explicit `overwrite: true`; this rebuilds from the blank target template, discarding previous project customizations. Keep the unique backup.
4. Call `delta_compile` for a fresh editor session and `delta_read_il` on the final file. Compare with the request rather than treating successful file creation as proof. Use the [ES2 instructions](../../examples/delta/08-es2-batch-progress/) for the expected values. Repeating a write need not produce identical bytes: compare decoded logic and comments, not a prior run's hash.

## Constraints and failure modes

- Contacts `LDP` and `LDF` lower to the appropriate load, series or parallel instruction. Compare `EQ/NE/GT/GE/LT/LE` with `[Dn, Dn or K]`. `MOV` takes `[source, destination]`; `ADD/SUB/MUL/DIV` take `[left, right, destination]`. A math note labels the destination. Use printable ASCII text up to 60 characters, without `$&` or file section delimiters.
- The supported word subset uses signed K constants from −32768 to 32767 and D0–999 plus D2000–4999 (SS2) or D2000–9999 (ES2). Keep both result registers in range for MUL/DIV. Reject a zero constant divisor; for a register divisor require a top-level `NE`, `GT` or `LT` contact against `K0` in series. A parallel path may bypass a guard. This does not prove absence of overflow or establish machine safety. See [Delta programming manual, APIs 12 and 20–23](https://www.mouser.com/pdfDocs/DELTA_IA-PLC_DVP-ES2-EX2-SS2-SA2-SX2-SE-TP_PM_EN_20220412-2.pdf) and WPLSoft help, APIs 90–95 and LD#/AND#/OR#.
- Write each device from one rung. `delta_validate` rejects a second `OUT`, `TMR` or `CNT` on the same device and `OUT` mixed with `SET`/`RST`, because a later rung overrides an earlier one in the same scan. `SET`/`RST` pairs, `RST` on timers and counters, and repeated writes to D registers are accepted. This check was added after the native runs above and does not change the generated IL.
- At 125% a fixed menu offset selected Save instead of Save As. Require a fresh file and matching title. A blank internal name omits the bracketed suffix. Result messages may replace, not append to, the previous line.
- Reusing the same staging filename across projects produced four blank segment rows on a later SS2 save. The writer rejected that project. Unique stems for every pass were followed by three consecutive matching readbacks. The observed binary layout is specific to 2.52. Stop on missing step maps, unrecognized dialogs or mismatched readback; never edit a personal project to work around a failure.
