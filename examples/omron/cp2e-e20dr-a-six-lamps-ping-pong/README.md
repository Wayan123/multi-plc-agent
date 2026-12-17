# Six-lamp ping-pong on an Omron CP2E-E20DR-A

**English** · [Bahasa Indonesia](README.id.md) · [Omron examples](../README.md)

This is a separate program for the isolated six-lamp trainer. No change to the original [one-way example](../cp2e-e20dr-a-six-lamps/) is required.

- On entry to RUN, the first scan commands every lamp OFF. The program then starts automatically, with no Start input.
- The sequence starts at lamp 01 and advances through `02 → 03 → 04 → 05 → 06 → 05 → 04 → 03 → 02 → 01` five times. There are 51 lit steps, including the initial lamp 01 and the final return to lamp 01. Neither endpoint is repeated between passes.
- Each step has one lamp on, with a nominal 1 s dwell (`TIM 0000 #0010`, BCD). After the final dwell all lamps stay off until a new first cycle. Nominal dwell is not measured relay timing.

Trainer lamps 01–06 map in order to CIO `100.00`–`100.05`. The ladder keeps one active phase in `W0.00`–`W0.09`, snapshots the previous phase in `W1`, and uses the `W2.00` timer pulse to advance exactly one phase per scan. `CNT 0001 #0005` counts returns to lamp 01. After the fifth return, the next timer pulse clears the final phase without enabling another. The six physical coils each have a single writer.

## Read-only HMI contract

[signals.csv](signals.csv) describes the six BOOL output commands, not feedback. [hmi-contract.json](hmi-contract.json) pins the ladder, saved CXP, original receipt and signal map. `model_masks` contains the changes observed over 701 model scans at 100 ms per scan. Bit 0 represents lamp 01. The first and last masks are dark. The model test below compares every transition and the six ordered OUT coils with these files. A changed hash requires review, not an automatic update.

Use this directory as the absolute `--cp2e-source` for the separate [multi-hmi-agent](https://github.com/Wayan123/multi-hmi-agent) Weintek replay. The HMI can compare local simulation with the model without a PLC connection. This standalone trainer is not part of the numbered `check_sync.py` catalog.

## Review and verify

1. Review [ladder source](program.json). Open a copy of [the CXP](CP2E_Six_Lamps_Ping_Pong.cxp) offline in CX-Programmer. Select `CP2E / E → Main (00) → Six_Lamp_Ping_Pong`. Retain BCD timer/counter mode. The [verification receipt](verification.json) separates editor, model and physical evidence.
2. From the repository root, run `python3 -m pytest tests/test_omron_ping_pong.py -q`. The model checks scan-by-scan output exclusivity, all 51 steps, sustained OFF, and restart both mid-sequence and after completion. This is not CX-Simulator or a physical I/O test.
3. For a physical test, use only the isolated six-lamp bench, confirm the I/O map and a recoverable backup, and obtain explicit authorization for the exact CXP and allowed mode changes. Follow the [transfer skill](../../../skills/omron-cx-transfer/SKILL.md) outside the MCP router. Ensure the camera sees all six lamps **before** entering RUN. Do not use the mouse, keyboard or editor during agent control.

## Bench result

The previous program matched its backup before transfer. CX-Programmer transferred **Program(s) only** over USB and reported **Compare successful** in PROGRAM mode. The runner's first attempt to enter RUN stopped on recent desktop input, before sending the command. At the next connection, the PLC was already in RUN. The webcam captured the complete sequence: five forward passes, five reverse passes, and all lamps off afterwards. This was one bench run, not a precision timing or functional safety test.

This example is not for production equipment or safety functions.
