# Haiwell Happy: offline LD

Use English Happy **V2.2.13.240603**, an unlocked Windows desktop, and Windows Python with pywinauto and pywin32. Close Happy first. Leave the keyboard and mouse idle until the call returns. A busy host is refused; if a dialog is unexpected, inspect it before retrying. No PLC connection is needed.

## Create a new AT16S0T/P project

In the `haiwell` entry of [config.example.json](../../config.example.json), append `"--workspace", "D:\\PLC\\Happy"` to `args`, choosing an existing, private, local NTFS directory. Keep `--allow-write` only for authorized writes. Set `timeout_s` to 240 or more for GUI work. Relative paths resolve under the configured workspace. Do not run other desktop jobs concurrently.

1. Send [nested-timers.json](nested-timers.json) to `haiwell_validate`. Review the expected IL. `M0` is `(X0 AND X1) OR (X2 AND (X3 OR NOT X4))`.
2. Send the same object plus `"path": "NestedTimers.gpc"` to `haiwell_write_ladder`. **Do not call `new_project` first.** The `hwb` method never overwrites files. It generates one unprotected MainLD and imports it through **File > Import > Program** into a blank project without a pre-existing block. Component notes go through a separate comment table.
3. A second Happy process opens the saved file, exports the block, requested comments and IL, then compiles. Require `ok`, `written`, `block_matches`, `components_match` and `il_matches`. Review `error_count`, `warning_count` and `summary` separately. The output appears only after successful verification. Missing counts are not zero. A failed import does not retry using the keyboard.

This request was written and compiled on 2026-12-13 with 0 errors and 0 warnings. See the [native evidence](nested-timers.native-evidence.json) and the [saved project](nested-timers.gpc). It was not simulated or run on a PLC.

The encoder accepts up to 128 rungs, 16 IL instructions per rung including branch joins, and two branch levels. Use NO/NC and one final OUT, SET, RST, TON or CTU. A TON preset is a tick count (1–32767); `time_base` is `10ms`, `100ms` or `1s` (default). T252–T255 have a fixed 1 ms base and are rejected. Write each address from one rung: a second OUT, TON or CTU, or OUT mixed with SET/RST, is rejected as a duplicate coil with either method. SET/RST pairs and RST on timers or counters are accepted. Only the submitted rungs are checked, not other blocks in the project. Network comments are limited to 120 UTF-16 units. For the CSV table use printable ASCII up to 40 characters without commas or double quotes. Address notes override aliases. Neither type of comment accepts `//` or line breaks.

## Edit a project copy by keyboard

The default `method: "keys"` requires an existing `.gpc` copy and `overwrite: true`. `haiwell_new_project` can make one with a blank MainLD. Keep the `.bak` path free. The first branch leg is a single contact, branches cannot nest and TON uses seconds. Run `haiwell_compile` and `haiwell_export_il` on the saved file afterward. This is also the path for operator-created projects targeting other CPUs; verification on AT16S0T/P does not cover those CPUs.

[Haiwell documents independent block exchange](https://www.haiwell.com/news/HaiwellHappy_Feature-en.html) and [multiple main blocks in scan order](https://haiwell.com/faq/540-en.html). This is not an IL text importer or a general `.gpc` editor. Build and saved readback do not prove simulation, timing or hardware behavior.
