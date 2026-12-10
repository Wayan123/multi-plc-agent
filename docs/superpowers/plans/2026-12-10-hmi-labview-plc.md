# Haiwell SCADA and LabVIEW for PLCs — Planning

**Scope:** Two independent, read-only visualization tracks. Neither is a supported backend. This plan does not approve any installation, PLC connection, project deployment, or change to the PLC program.

The [Omron CP2E-E20DR-A six-lamp trainer](../../../examples/omron/cp2e-e20dr-a-six-lamps-ping-pong/README.md) is the first target. Its ladder, addresses and verification receipt remain canonical here. HMI-AI is a separate consumer; it owns screens, logical bindings and presentation, not PLC code or communications policy. LabVIEW can be evaluated against the same signal contract without depending on Haiwell.

## Track 1 — Haiwell Cloud SCADA Develop

| Evidence | Status |
| --- | --- |
| Offline export candidate | A local `.hwExport` was generated. Independent parsing matched six internal lamp read bindings and one internal completion binding; layout audit passed. This is not a native project. |
| Native editor | The Project menu in Cloud SCADA Develop 3.50.1.19 did not expose the assumed **Project → Import** command. The candidate was not imported, compiled, reopened, or simulated in Haiwell. |
| PLC connection | On hold until a suitable physical USB–RS-232 adapter and cable are available and the owner authorizes a read-only test on the isolated trainer. No PLC connection was made in this pilot. |

### Offline native acceptance

- [ ] In a new, device-free scratch project, create one bit lamp and an internal Boolean tag. Find a supported native import/export route for the installed version using vendor documentation or a disposable native round trip. If no supported import route is found, build the synthetic pilot in the native editor; do not require the unproven `.hwExport` route or reverse engineer protected project formats.
- [ ] Expand to six lamp indicators and a visible replay completion indicator. Bind only local simulation tags. Compare the saved bindings after compile and reopen using an independent native view or export. Record version, error/warning counts and mismatches separately.
- [ ] In native offline simulation, check initial all-off, one lamp lit per step, five round trips (51 lit intervals), final sustained all-off, and a clean restart. Test the screen with multiple active bits and stale/unavailable data so that neither is presented as a valid all-off state. Label the data source as **Simulation**. A Node replay or image preview is not native SCADA simulation.
- [ ] Add a skill or an HMI-AI MCP capability only after the native authoring path is repeatable. Start with offline inspection of an owned scratch project. Use normal Windows privilege boundaries; do not weaken UAC or expose a persistent elevated bridge. Confirm separately before adding any file-write capability, and keep live PLC tools out of the PLC router.

### Later read-only trainer acceptance

- [ ] Confirm the exact CPU, physical COM port, cable pinout and configured serial settings against the [Omron hardware manual](https://assets.omron.eu/downloads/latest/manual/en/w613_cp2e_hardware_users_manual_en.pdf) and the trainer configuration. Treat the Haiwell Omron Host Link serial profile as a candidate, not verified support. The engineering USB cable and virtual COM ports are not substitutes for this path.
- [ ] Verify the six read-only `CIO 100.00`–`100.05` indications against the pinned PLC example and the physical lamps. Do not use an internal replay `Done` tag as a PLC indication; map a completion signal only if independently verified in the canonical program. Label data as **PLC** only after a valid read, and as unavailable or stale on loss of data.
- [ ] Verify that startup, reconnect and normal polling emit no write requests; a screen without write controls alone cannot establish that guarantee. Record positive reads and disconnect/reconnect evidence separately. No download, force, mode change or serial reconfiguration is in scope.

## Track 2 — LabVIEW HMI for PLCs

**On hold:** The LabVIEW development environment is not available on the workstation. The existing trainer build is a private reference, not a verified or redistributable LabVIEW project, a confirmed PLC interface, or a source dependency for this repository. Do not copy customer artifacts, images, paths or configuration into the public branch.

- [ ] Once the owner authorizes setup, establish the LabVIEW edition/version, architecture, license, development environment and any runtime or driver requirements using NI documentation. An executable or runtime alone does not prove the editable VI or its build dependencies are available. If the private reference may be inspected, determine locally whether it has editable source and what interface it uses; publish only independently created, synthetic examples.
- [ ] Build a synthetic VI with six indicators, explicit source/quality status and an offline replay feed. Drive it from the shared six-lamp behavior and check all-off, first and fifth returns, all 51 lit intervals, startup, restart, and fault display. Save, reopen, and rerun the VI. Record the exact environment and evidence; no driver, physical PLC or deployment is needed for this gate.
- [ ] Choose a read-only data source only after the environment and PLC interface are known. Keep transport separate from the front panel so replay and hardware results cannot be confused. For a later authorized trainer test, check address/type correspondence, polling, stale-data indication, reconnect behavior and absence of write requests before describing LabVIEW-to-PLC integration as verified.

## Release boundary

Report offline parsing, native persistence, native simulation, and physical polling as distinct results. Neither track changes the PLC router, the HMI-AI repository, or the physical trainer. Do not mark a platform supported until the corresponding acceptance evidence exists.
