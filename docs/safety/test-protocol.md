# TRA-33 — simulation checks and future bench entry conditions

Run from a locked local environment:

```powershell
uv run --offline --frozen pytest tests/test_sim.py -q
```

The repository fixture denies Python socket creation, connection and DNS.
Observable cases in `tests/test_sim.py`:

| Check | Expected observable result |
|---|---|
| Analytic straight/arc/rotation | Pose agrees with independent kinematics |
| Oversized/nonfinite command | Saturation or zero executed action; invalid episode terminates |
| Swept disk against wall/obstacle | No tunnelling or penetration; contact logged |
| Low synthetic energy | Movement shortened; nonnegative energy; episode terminates |
| Explicit emergency stop | Pose and energy unchanged; reset required |
| Terminal lifecycle/config | Step rejected before reset/after done; invalid config rejected |

These cases verify ideal software invariants. They do not test a hardware
watchdog, sensor dropout, electrical cutoff, battery safety, measured stopping
distance or flight controller. A software flag is not an independent e-stop.

Before any future powered bench activity: review the hardware-specific FMEA;
implement and independently verify physical cutoff/watchdog/limits; isolate
propulsion and remove propellers for initial electrical checks; define wired
instrumentation, containment, operator stop authority, and explicit abort
conditions. Record actual hardware, wiring, firmware, supply and measured
outcomes before claiming a passed gate. This is an entry checklist, not a
validated bench procedure or authorization to energize hardware.

Current evidence: original baseline and session results preserve simulator
checks; this parallel session reruns the simulator suite and records its actual
count in LOG/PR. No physical test was executed.

## TRA-34 watchdog reference

Run `python -m pytest tests/test_watchdog.py -q` and reproduce the two socket-denied traces as described in `experiments/session-32-watchdog/RESULTS.md`. This supplements the above checks with a simulated watchdog contract; it does not satisfy powered-bench entry conditions.
