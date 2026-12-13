# Omron CP1L/CJ2 expansion implementation plan

> Execution: inline BMAD Build. Extend the existing Omron example/MCP flow, not a new backend architecture. The operator requested the remaining CP1L/CJ2 variants and broader instruction/runtime coverage. Use the existing primary Windows account and synthetic projects; no physical PLC connection, download, new installation, licensing action, global configuration change or upstream submission is authorized.

**Goal:** Deliver agent-authored LD examples for every installed CP1L/CJ2 CPU profile, with expanded instruction probes and independently classified native/model/simulator evidence.

**Architecture:** Keep canonical examples and consumer bindings unchanged. Add an extended probe package under `examples/omron/cpu-probes/extended/`; reuse `mcp_build.py`, the actual stdio router and the existing external Omron backend. Extend the local external validator only; its unlicensed source is not redistributed. Native CX-Programmer creation, save/reopen/build and fresh read-only saved-CXP MCP are separate checks. The limited Python scan evaluator remains explicitly distinct from CX-Simulator.

**Tech stack:** CX-Programmer 9.75; existing Windows Python 3.13 and cached pywinauto 0.6.9 / ABI-matching pywin32; installed CX-Server numeric metadata; existing Pillow for native-step GIFs. Cached packages are imported in-process without copying/installing packages or creating an environment.

**Spec:** The operator's remaining-variants request, repository `AGENTS.md`, `CONTRIBUTING.md`, existing CPU probes and `docs/operations/omron-cpu-validation.md`.

## Scope

- All five CP1L CPU profiles: CP1L M/L/L10 and CP1L-E EM/EL.
- All ten CJ2M profiles: CPU11–15 and CPU31–35.
- All ten CJ2H profiles: CPU64–68, each with and without EIP.
- Broader common instruction probes also run on the three established CP1H X/XA and CP2E-N profiles: 28 concrete native projects in total, not every electrical/product SKU.
- Internal work/holding/DM operands only; CJ2 extended-memory banks are bounded per CPU. No verified physical I/O mapping is inferred.
- Expand binary timers/counters, edge/latch/inverted outputs, set/reset, word logic/byte swap, signed multiword arithmetic and comparisons. Native compilation determines actual instruction acceptance; unknown model instructions still fail.
- Runtime scope: run deterministic scan-model assertions; inspect and exercise the actual vendor simulator separately if its local identity/controls/license permit. A component's presence is not a runtime pass. Record unsupported or blocked simulator cases rather than manufacture success.

## Tasks

### 1. Explicit CPU and memory support

Files: public `examples/omron/mcp_build.py`; local external `cp1e.py` and original local regression tests.

- [x] Read installed family catalogs and numeric UM/EM facts, resolving metadata inheritance without copying vendor files.
- [x] Write failing tests for EM/EL DM holes, all CJ2 identities, per-CPU hexadecimal EM bank limits, multiword spans and high-speed timer indices.
- [x] Extend existing profile/seed tables and bounded operand validation; retain fail-closed unknown CPU/indirect-address behavior.
- [x] Run the actual router/MCP builder for each authored input using fresh output paths; compare saved instructions and explicit CPU.

### 2. Expanded instruction behavior and native fixtures

Files: `examples/omron/offline.py`, original behavior regressions and extended probe inputs/projects/evidence.

- [x] Write failing behavioral tests for binary timer units/reset, counter edge/reset priority, falling-edge/latch/inverted output and word XOR.
- [x] Implement the missing bounded evaluator semantics; do not turn this into a claimed vendor runtime or full PLC interpreter.
- [x] Create 28 original LD sources and meaningful behavioral scenarios; refuse empty scenario success.
- [x] In fresh owned CX-Programmer windows, compile, save/close, reopen/recompile and verify exact CPU, timer mode, instructions and source hashes through fresh read-only MCP.
- [x] Save real diagnostics and privacy-reviewed native step GIFs. No frame or success count is synthesized.

### 3. Simulator evidence

Files: private owned simulator fixtures/receipts; public sanitized simulator results and limitations.

- [x] Inspect the owned CX-Programmer simulation menus and installed CX-Simulator identity before action.
- [x] Attempt only the explicit virtual Simulator entrypoint on CP1L M and CJ2M CPU31. Both stop before transfer with an actual unknown CX-Server communication error; no runtime assertion pass is claimed.
- [x] Preserve successful, failed and unsupported outcomes separately; do not infer hardware behavior or simulator success from model tests.

### 4. Documentation and final verification

Files: extended README/evidence, root example lists and Omron validation record/changelog.

- [x] List concrete models, ready projects, instructions, scenarios and evidence levels in English. Keep unverified broader features unchecked.
- [x] Keep HMI-AI/Content Studio canonical bindings unchanged; add no private consumer dependency or writable HMI binding.
- [x] Run public/external regression suites, actual native paths, source-pin consistency, media-size and secret checks. Do not publish the external backend, proprietary components, private receipts or raw recordings.

## Review focus

- A family-compatible seed must not hide the wrong saved CPU or UM/EM size.
- An EM bank/word span cannot cross a CPU boundary or a CP1L DM hole.
- Timer units, reset dominance and held-input restart behavior require behavioral assertions, not instruction-presence checks.
- Saved-CXP read-back must not read a stale CXT sidecar; normalization is limited to observed vendor spelling/formatting.
- Simulator ownership, offline/native/model distinctions and media provenance remain explicit.

## Evidence and rulings

- Native UI is available on the authorized `wayandadang` Default desktop; fresh process identity/privilege/control checks remain mandatory per fixture.
- The original native runners are reusable patterns, not permission to reopen their old projects or overwrite old receipts.
- CX-Simulator 2.0.1.1 components launch, but CP1L M and CJ2M CPU31 stop before transfer with `Failed to open communications with the PLC. CX-Server reported an unknown error.` The editor stays Offline; cause is unknown. Explicit simulator exit and owned-editor close leave no owned processes.
- No additional Windows account, VM, dependency installation or environment creation is needed for GUI automation: reuse the cached ABI-matching packages in-process.

## Completion evidence

- 28 native projects, 0 errors / 2 retained intentional SET/RSET duplicate-output warnings each; save/reopen/recompile and fresh saved-CXP MCP match.
- 56 limited-model scenario runs / 784 assertions; missing-reset mutant rejected. Not CX-Simulator.
- 28 native-step GIFs / 56 reviewed frames, total 3,729,621 bytes; largest 139,449 bytes. No MP4 or proprietary implementation.
- Public suite: 273 passed / 3 skipped / 24 subtests. External local suite: 29 passed.
- Canonical seven examples / eight programs / 40 scenarios and both consumer indices/read-only HMI bindings pass unchanged.
- 142 artifact pins and 274 relative links checked. Full public-tree gitleaks scan reports no leaks; tracked-file and explicit new-package media checks pass.
- Source/package ready locally; this task did not create a new commit or push. The external backend remains local because redistribution rights are unestablished.
