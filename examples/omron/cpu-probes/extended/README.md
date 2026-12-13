# Extended Omron CP1H/CP2E, CP1L and CJ2 LD probes

## Measured result — 2026-11-04

- [x] All 28 profiles authored through real MCP; 27 common rungs / 29 on CJ2.
- [x] Native compile, save, close, reopen and recompile: **0 errors / 2 warnings per project**.
- [x] Fresh read-only MCP matched the native-saved CXP instructions and exact CPU identity.
- [x] Limited Python model: **56 scenario runs / 784 assertions**; removing the reset rung is detected.
- [x] 28 compact native step GIFs; all 56 frames privacy-reviewed.
- [ ] Vendor runtime assertions: CX-Simulator was attempted on CP1L M and CJ2M CPU31, but both stopped before transfer with `Failed to open communications with the PLC. CX-Server reported an unknown error.`
- [ ] Physical PLC validation; full instruction sets, communications and electrical variants.

Find **each source, ready CXP and GIF** in the [root README's individual profile catalog](../../../../README.md#extended-cp1lcj2-and-cp1hcp2e-instruction-examples). The [evidence manifest](evidence.json), [actual compiler logs](evidence/), [model results](model-results.json) and [simulator limitation](simulator-result.json) retain distinct outcomes.

![CP1L-E EM: two actual native editor steps, not simulation](media/CP1L_E_EM.gif)

These are original **internal-memory instruction examples**, not physical I/O commissioning projects. The agent authors each ladder through the real multi-plc-agent stdio router and an external Omron MCP process. No operator draws the rungs manually.

## Scope

- CP1H X/XA and CP2E-N N: additional common instructions.
- CP1L M/L/L10, plus Ethernet CP1L-E EM/EL.
- CJ2M CPU11–CPU15 and CPU31–CPU35.
- CJ2H CPU64–CPU68, with separate saved `-EIP` and non-EIP identities.

These are **28 CPU profiles**, including 25 CP1L/CJ2 profiles, not every commercial I/O, voltage or relay/transistor product SKU. Ordinary holding memory is deliberately limited to H0–H511 (CP2E: H0–H127); this is not full FB holding-area coverage.

## What to open

The source JSON includes English rung comments and two explicit behavioral scenarios. Native CXP projects are the ready-to-open artifacts; decoded CXT is reference text, not a separately exercised GUI export/import path. Keep every project **Offline** and inspect `ExamplePLC → Programs → Main (00) → Instruction_Probe`.

Select the PLC and use **PLC → Compile All PLC Programs**. Inspect the complete diagnostic output, not only a green status icon. Timer/counter execution must remain **Binary**. This package deliberately uses two ordered `SET W2.00` / `RSET W2.00` writers: the native compiler reports two duplicate-output warnings. They are retained and documented, not disabled or disguised as a zero-warning result. `KEEP` provides a separate single-writer reset-dominant latch example.

## Instructions and scenarios

Each ladder has 27 common rungs; CJ2 adds two EM-bank boundary rungs (29 total).

- `TIMX` (100 ms) and `TIMHX` (10 ms), internal completion outputs and enable reset.
- `CNTX`: rising-edge counting, first-cycle reset and reset dominance.
- `DIFU`, `DIFD`, `KEEP`, `OUTNOT`, ordered `SET`/`RSET`.
- `MOV`, `MOVL`, `ANDW`, `ORW`, `XORW`, one-word `SWAP`.
- Signed `*`, `/L` (quotient plus remainder), `-L`, `+L`, `LD<S`.
- CPU-specific DM segments, work/ordinary holding upper bits, CJ2 Auxiliary upper segment and last installed EM bank/word.

The two source scenarios test timer thresholds/reset, one-scan edges, latch/reset precedence, word arithmetic and three counter edges followed by reset. For input D12 = -200, the signed quotient is -66 and remainder -4000; D130 = -1066 and D132 = 934. A deterministic Python scan model checks these expectations, **not a vendor runtime**. It does not reproduce scheduling, timer jitter, power cycling, communications, interrupt tasks, all status flags or a physical I/O image.

Only bank-qualified `E<hex-bank>_<word>` operands are covered. Indirect/current-bank addressing, FB-reserved allocation, full CPU instruction sets, interrupt/event tasks and electrical variants remain outside this package. Multiword operands must fit one permitted segment/bank; no wrap across D32767, a CP1L DM hole or E-bank end is allowed.

## Rebuild with the actual MCP router

Use an authorized Windows environment and the external Omron backend configured in your private router configuration:

```powershell
python examples/omron/mcp_build.py `
  --config C:\local\multi-plc-config.json `
  --program examples/omron/cpu-probes/extended/sources/CP1L_E_EM.json `
  --output C:\local\new-cp1l-em\instruction_probe.cxt `
  --draft-seed `
  --receipt C:\local\new-cp1l-em\mcp-receipt.json
```

Choose a fresh directory. `--draft-seed` creates an original CPU-specific construction seed from observed numeric installed-metadata facts; it is **not native acceptance**. Then compile, save, close, reopen, compile again and compare the saved CXP through a fresh read-only MCP without a stale CXT sidecar.

The external Omron backend requires the local CPU-bank, interval, high-speed timer and multiword-span corrections described in the [validation record](../../../../docs/operations/omron-cpu-validation.md). Its source has no published redistribution license and is not included. Opening the ready CXP needs no MCP backend.

To rerun **only the limited Python model** for all sources from the repository root (Python 3.10+, no extra packages):

```powershell
python -c "import json,sys; from pathlib import Path; sys.path.insert(0,'examples/omron'); from offline import run_scenarios; rows=[(p.name,run_scenarios(json.loads(p.read_text()))) for p in sorted(Path('examples/omron/cpu-probes/extended/sources').glob('*.json'))]; print(rows); print('Profiles:',len(rows),'scenarios:',sum(len(r) for _,r in rows))"
```


## Evidence levels

Creation, native compilation, persisted read-back, model scenarios, CX-Simulator and physical PLC tests are separate outcomes. Consult `evidence.json` and each compiler log for measured results. Media must be labelled native step captures rather than a continuous authoring or runtime recording. Native compiler acceptance does not prove process behavior or functional safety.

No physical PLC was connected, downloaded to or forced. No new installation, account, VM, activation or paid cloud service is required for these offline fixtures. Raw captures, private paths and full MCP receipts stay local. HMI-AI and Content Studio retain the canonical seven-example bindings; this package does not invent live HMI mappings.

## References

- [W462 CP1L CPU Unit Operation Manual](https://files.omron.eu/downloads/latest/manual/en/w462_cp1l_cpu_unit_operation_manual_en.pdf?v=1)
- [W473 CJ2 CPU Units Software User's Manual](https://assets.omron.eu/downloads/latest/manual/en/w473_cj2_cpu_units_software_users_manual_en.pdf?v=6)
- [W483 CP1E/CP2E Instructions Reference](https://assets.omron.eu/downloads/latest/manual/en/w483_cp1e_cp2e_cpu_unit_instructions_reference_manual_en.pdf)
- Numeric CPU capacities and EM bank counts were checked against installed CX-Server metadata. No vendor metadata, manual or executable is redistributed.
