# Session 35 — supervised sensory reaching (TRA-34)

ADR 0055 was published before implementation as `8e2535b0f387ad7dee10f1e47cb6c382bb2738b7`; the passing development source and tests were published before the nominal block as `14697ea6bc827333a89ffc2b91f3b897b4c3334c`. No nominal tuning. This is a deterministic simulated composition, not physical safety evidence.

The 20 scenes 65000–65019, eight pinned TRAIN-derived goals, five training seeds and five policies were paired. Each policy/seed had 155 nontrivial scene-goal pairs and five initially achieved exclusions: 775 eligible and 25 excluded per policy. Success requires arrival without any contact followed by 200 ms zero hold within tolerance. The 50 ms source/actuator cadence and 100 ms policy decisions preserve the two-second movement horizon while changing the sampling relative to session 08. A live emitter renewing a cached decision is an explicit assumption; absence never creates a heartbeat.

| Policy | Success / 775 | Rate | Episodes with contact | Contact ticks | No first hit | Simulated energy J |
|---|---:|---:|---:|---:|---:|---:|
| Untrained constant | 89 | 11.484% | 48 | 359 | 686 | 1584.344 |
| Random | 94 | 12.129% | 11 | 61 | 681 | 1590.009 |
| Heuristic | 20 | 2.581% | 0 | 0 | 755 | 2015.630 |
| Progress | 235 | 30.323% | 61 | 448 | 540 | 1640.044 |
| Uniform | 241 | 31.097% | 67 | 552 | 530 | 1666.711 |

Progress exceeds untrained by 18.839 percentage points, random by 18.194 and heuristic by 27.742; it wins against untrained in 5/5 training seeds. The preregistered reference gate passes. Progress versus uniform is descriptive: uniform is 0.774 points higher. Per-seed and per-arm counts are in `report.json`. For every arm, departure after reaching, distance during zero hold, failed zero and unexpected supervisor stops were zero. Energy is the simulator proxy summed over all 800 episodes per policy, including trivial exclusions; contacts are also reported over all episodes. Contact is not a physical injury or safety measurement.

The development gate used known scenes only. The arrival case moved and applied zero for four 50 ms ticks with no displacement; genuine emitter loss held output at 99 ms, latched zero at 100 ms and did not refresh; stale or policy-only heartbeat could not rearm, while trusted operator plus healthy heartbeat returned zero and required a fresh subsequent message for renewed movement. GroundEnv pose remained fixed after stop and rearm-zero. All five arms passed the route smoke test. Focused pytest: 10 passed; changed-file Ruff lint and format passed; configured mypy passed 107 source files.

Two separate Python executions disabled Python socket creation and DNS resolution. All 12 canonical output files match byte-for-byte, including episode records, report and ten models; all ten model SHA-256 values match the tracked session-08 manifest. The compact [verification](verification.json) records every hash; raw records and regenerated models remain ignored in the two paths below. Matching logical replay is not a physical air-gap or real-time guarantee.

```powershell
../d4x/.venv/Scripts/python.exe -m d4x.supervised_reaching experiments/runs/session35-nominal-1
../d4x/.venv/Scripts/python.exe -m d4x.supervised_reaching experiments/runs/session35-nominal-2
../d4x/.venv/Scripts/python.exe -m pytest tests/test_supervised_reaching.py tests/test_operator_rearm.py tests/test_watchdog.py -q
../d4x/.venv/Scripts/python.exe -m ruff check d4x/supervised_reaching.py tests/test_supervised_reaching.py
../d4x/.venv/Scripts/python.exe -m ruff format --check d4x/supervised_reaching.py tests/test_supervised_reaching.py
../d4x/.venv/Scripts/python.exe -m mypy
```

Use fresh output paths to reproduce. The supervisor is a trusted-input logical model, not an authenticated IPC boundary or separate process; there is no measured physical braking, scheduling deadline or hardware validation. Three range readings can alias physical positions; this experiment does not demonstrate general navigation, autonomy or safety acceptance. TRA-34 remains open.
