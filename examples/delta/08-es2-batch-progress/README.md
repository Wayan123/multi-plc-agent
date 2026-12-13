# 08 — Five-part batch on a Delta DVP-ES2

[Bahasa Indonesia](README.id.md)

Open [ES2Batch.dvp](native/ES2Batch.dvp) offline in English WPLSoft 2.52. The example uses internal relays and registers only. It assigns no physical inputs or outputs. [request.json](request.json) is the authoring source; [signals.csv](signals.csv) is a read-only reference, not an HMI binding.

## Read the ladder

Start with `M0` low. The reset condition `M1` sets `D1` to five and clears the count `D0`. After reset, each rising edge of `M0` increments the count until it reaches the target. A falling edge copies the count to `D5000`, an ES2 address outside the SS2 range. Reset does not clear this snapshot; it remains the value at the last falling edge.

A parallel comparison flags a negative count or a count above target in `M2`. The remaining quantity is `D2`. `MUL D0 K100 D4` places the product in `D5:D4`; the five-part limit keeps the product within a signed word. With `D1 > 0`, `DIV D4 D1 D6` places integer percent in `D6` and remainder in `D7`. The expected numeric sequence after reset is 0, 20, 40, 60, 80, 100 percent. `M3` indicates a complete nonzero batch. Disabled math rungs retain their last results. These are design expectations, not measured runtime behavior.

## Reproduce through MCP

1. Close WPLSoft and reserve the unlocked Windows desktop, mouse and keyboard. Use the `delta` backend, Windows Python with pywinauto and pywin32, and explicit `--allow-write`. Use a fresh project path in a trusted local folder.
2. Call `delta_validate` with the full request. Call `delta_new_project` with `template: "ES2"` and the path, then `delta_write_ladder` with the path and the same request. Require `written`, `saved`, `model_matches`, `il_matches`, `aliases_match` and `rung_comments_written`.
3. Call `delta_compile` in a fresh editor, then `delta_read_il` on the saved file. Compare the IL, device comments and segment texts with the request. Segment rows are zero-based: the two-leg comparison occupies two rows, so the following comment is at row 11, not 10.

See [native evidence](native-evidence.json) and [SHA-256 pins](source-files.json). WPLSoft reports grammar errors, not a separate warning count. No simulation, PLC transfer, wiring or physical I/O test. This is not a DIADesigner project.
