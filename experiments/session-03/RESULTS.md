# Session 03 — first fitted sensor-dynamics baseline

> Reproduction update, 2026-11-24: the current command binds byte-level learner
> data/config content, while retaining collector/runtime manifest lineage. A
> fresh default dataset rebuild produces the same data and numerical results.
> The original artifacts below are unchanged historical evidence. See
> [session 04](../session-04/RESULTS.md) for the new, larger held-out experiment.

2026-11-22, TRA-53 (partial). Protocol committed as `a360d17` before the first
fit/validation/test run on the frozen session-02 dataset. No post-test tuning.

Quadratic-feature ridge regression predicts next normalized ranges from current
ranges and executed wheel commands. The engineered map is not a learned latent
encoder. Time, energy, pose, map, IDs and policy names are excluded as predictors.
Scaling/fitting use train; regularization selection uses validation; selected
weights are saved before loading numeric test features. No validation/test refit.

| Model | Mean test scene MSE | Random-policy MSE | Heuristic-policy MSE |
|---|---:|---:|---:|
| Persistence | 0.00517544 | 0.00818875 | 0.00216212 |
| Ridge with actions | 0.00375233 | 0.00546740 | 0.00203726 |
| Ridge without actions | 0.00511554 | 0.00798367 | 0.00224740 |

The action-conditioned model reduces primary MSE by **27.5%** and improves on
all five test scenes. Validation selected alpha 0.001 with actions and 0.1
without actions. Paired ridge-minus-persistence mean: -0.00142310; descriptive
Student-t 95% interval [-0.00185997, -0.00098623], df=4. These are five scene
replicates, not independent training runs or broad generalization evidence.
The no-action control barely improves the overall mean and worsens heuristic
episodes. This supports narrow action-dependent prediction, not autonomy.

## Executed verification

37 tests passed (10.09 s), ruff lint/format and strict mypy passed (13 files).
Synthetic held-out transitions test recovery of an independently specified
action-dependent rule and independence from prediction-time targets. End-to-end
tests cover selection, deterministic artifacts and wrong-manifest rejection,
with Python sockets denied. A separate full frozen-data replay produced identical
artifact bytes. `report.json`, `selection.json` and `manifest.json` retain errors,
validation curves, weights, scales, runtime and data/protocol/source/file hashes.

```powershell
uv run --offline --frozen python -m d4x.dynamics --dataset experiments/runs/session-02-dataset --output experiments/runs/dynamics-reproduction
```

Requires the preserved session-02 dataset and full manifest hash. Exact data
regeneration uses collection sources `d799d01` and the recorded Python/platform.
New source files/platforms can change provenance despite identical numerical
data: a new dataset must use a new explicitly frozen protocol, not silently
replace this experiment. Compact results are versioned; raw data remain local.

The paragraph above describes the initial full-manifest pin. After the identity
repair, current-code regeneration is accepted when the learner files and exact
dataset config bytes match; changed source/runtime provenance is recorded rather
than treated as changed observations. Actual changed data still require a new
frozen protocol. Cross-platform bitwise data identity is not promised.

TRA-53 remains In Progress: latent learning, calibrated uncertainty, multi-step
rollouts, goals and physical validation are pending. Test scenes 3000–3004 have
now been evaluated; future model selection must not treat them as untouched.
Reserved seeds 100–104 remain unused. Pre-register fresh calibration/evaluation
before further claims.
