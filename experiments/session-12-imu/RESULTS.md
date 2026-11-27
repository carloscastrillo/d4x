# Planar inertial calibration and relative yaw

2026-11-25, TRA-45. Protocol committed/published as `139b714` before outcomes;
[ADR 0014](../../docs/adr/0014-planar-inertial-sensing.md). No noise parameters,
thresholds, scenes, sampling schedule or estimator were tuned on motion results.

## Method and results

Simulate a planar gyro3 and accelerometer3 with explicit constant bias and
independent Gaussian noise per sample. Body axes: x forward,y left,z up;
specific force at level rest is +g on z. Gyro uses actual pose increments,
including contact rollbacks; acceleration is a finite-difference kinematic
proxy, not a resolved physical impact. Sampling ambiguity is rejected.

Five independent200-sample stationary calibrations estimate bias from measured
vectors and nominal gravity only. All fits are saved before moving episodes.
No true bias or heading reaches the fitter/yaw estimator. Integrate measured
gyro z after subtracting fitted bias, using actual capture timestamps and
relative yaw0 at reset. Controls integrate the same uncorrected gyro or commanded
differential wheel rates. Pose truth stays in audit records outside sensor frames.

Evaluation: five noise seeds x20 new scenes20000--20019 x existing random/
heuristic controllers x200 steps =200 episodes/40,000 sensor samples. Compute
wrapped endpoint yaw RMS across20 scenes per seed, then average five seed RMS
values. The old controllers do not consume the new sensor features.

| Policy | Raw gyro RMS(rad) | Calibrated RMS(rad) | Command odometry RMS(rad) | Reduction |
|---|---:|---:|---:|---:|
| Random | 0.401664 | 0.016394 | 1.390384 | 95.92% |
| Heuristic | 0.399306 | 0.018776 | ~1.06e-14 | 95.30% |

**Both preregistered gates pass.** Corrected error is below0.1rad, reduction
exceeds50%, and improvement occurs in5/5 noise seeds for each policy.
Command odometry is nearly exact for the ideal no-contact heuristic; noisy
inertial estimation does not beat that diagnostic universally. The random
controller contacts expose differences between commanded and actual rotation.
This is a simulator-specific diagnostic, not a real robot experiment.

Maximum absolute fitted-bias errors across all five calibrations/axes are about
0.001279rad/s for gyro and0.006480m/s^2 for acceleration. Full bias errors,
pooled inertial-component RMS, per-seed/per-scene yaw errors and contact counts are
retained in report/episode/audit data. No uncertainty probability or physical
calibration accuracy is inferred from these controlled noise parameters.

## Evidence and reproduction

```powershell
uv sync --locked
uv run --offline --frozen python -m d4x.imu --output experiments/runs/imu-run
```

Output must be new. Five raw artifacts: calibration samples/fits,200 episode
summaries,40,000 telemetry/audit rows, report and manifest. Raw traces stay
ignored under `experiments/runs/`; compact report/manifest copies and final replay
paths/hashes/check outcomes are in this directory and `verification.json`.
Byte identity is tested within a locked platform, not promised across platforms.

Tests independently check known noiseless rate, acceleration/gravity, angle-wrap
and contact behavior, measurement-only bias fitting, variable timestamps,
malformed configuration and schema/audit separation. Full protocol runs twice
with socket creation/connection/DNS denied. Source/input/lock/artifact hashes are
verified. Independent correctness and four cleanup angles reviewed the change.
Frame.to_dict avoids a dump/parse pair per telemetry row; every nonmanifest raw
artifact and all scientific results remain byte-identical after that cleanup.

## Acceptance boundary

Accept only bounded planar inertial sensing/relative-yaw estimation if final
checks and publication CI pass. No absolute heading, roll/pitch estimation,
drift-free localization,3D flight, sensor saturation/correlation, temperature
drift or bias random walk was modeled. Acceleration is an endpoint surrogate;
real impacts, vibration, calibration energy and sensor bandwidth remain untested.

The sensor simulator may read hidden truth to synthesize measurements; the
estimator receives only measured gyro,timestamp,fitted bias. Raw gyro/accel
packets include modeled bias; fitted correction is applied to relative_yaw and
reported diagnostics. No pose/map/true-bias field is added to the frame. No
learned policy is retrained and no old failed planning/transfer/exploration gate
is repaired by this result. TRA-50 synchronization/fusion is separate.
Evaluation20000--20019 is spent; reserve100--104 remains untouched.
