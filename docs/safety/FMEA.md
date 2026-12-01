# TRA-33 — preliminary risk analysis

2026-11-24. Scope: the current offline simulator and future hardware boundary.
Qualitative priorities describe required engineering action, not measured
probabilities, certified risk ratings or evidence of physical safety.

| Failure/hazard | Current evidence/control | Residual risk and required gate |
|---|---|---|
| Nonfinite/oversized action | GroundEnv rejects nonfinite commands and clips wheel commands; test_sim supervisor test | Software check only; physical motor limits still required (TRA-34) |
| Emergency stop | Explicit simulation flag halts motion immediately; stop/reset test | Caller must supply flag; no independent physical switch/watchdog exists |
| Lost/frozen policy or sensor | No independent stale-message deadline or sensor-health monitor | Critical before hardware; watchdog must act outside the learned process |
| Collision/penetration | Swept finite disk and arena containment tested | Ideal geometry; no proof of sensor completeness, real braking or contact safety |
| Rear/occluded obstacle | Three ideal forward-sector rays are partial observations | Blind areas remain; a geometric simulator guard is not a real sensor guarantee |
| Energy exhaustion | Synthetic budget truncates movement, rejects steps after termination | No measured battery, BMS, brownout or thermal protection (TRA-71) |
| Battery fire/electrical fault | No electrical hardware in this slice | Critical physical gate; wiring, protection and monitored bench qualification pending |
| Rotor injury/falling vehicle | No flight actuation or flight platform implemented | Critical; no flight approval. Propulsion isolation, containment and independent FC pending |
| Corrupt/stale model/data | SHA binding, verified provenance and split checks | Integrity under trusted manifests, not authentication; deployment rollback/compatibility pending |
| Confident model error/OOD | Sessions 04/05 show wide intervals; rollout research gate fails | Experimental predictions must not authorize physical actions |
| Network/privacy dependency | Python sockets/DNS denied in tests/experiments | Does not prove physical radio disablement or OS-wide isolation |
| Learned policy bypasses safety | Current model experiments do not control actuators | Future architecture must place supervisor/limits after policy, with independent stop authority |

Decisions: no procurement, powered motor bench, physical flight or autonomous
deployment follows from simulator test success. TRA-34 and TRA-36 remain
separate work; G1/G2/G3 and later physical gates remain unpassed. A future
hardware FMEA must replace assumptions with measured component/fault evidence.
TRA-33's preliminary report is reviewable; do not mark a complete physical
safety assessment based on this document.

Reproducible software checks and stop conditions: [test protocol](test-protocol.md).

## TRA-34 reference simulation

ADR 0046 and session-32 provide a deterministic watchdog contract with hypothetical 100 ms deadline, fault latch and explicit healthy rearm. This is an in-process model; it does not provide an independent physical stop, sensor health monitor, or hardware timing evidence. The existing physical gates remain open.
