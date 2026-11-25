# Session 04 — learned PCA and scene-block uncertainty

2026-11-24, TRA-53 (In Progress), PR #3 continuation.
Protocol [ADR 0004](../../docs/adr/0004-latent-and-scene-calibration.md), recipe
and parameters committed as `bc4c224` before collecting fresh data or inspecting
candidate/calibration results. No post-test tuning or model promotion.

## Roles and methods

Train: original 1000–1004 scenes; model selection: original 2000–2004. Original
ridge/no-action weights are restored from the SHA-pinned session-03 artifact.
Two learned PCA encoders (2/3 components) are fitted on training observations;
their latent delta regressors select alpha on original validation only. All
selected point models are persisted before numeric calibration data are loaded.

Fresh calibration: scenes 4000–4019 (the new recipe's `validation` directory is
CALIBRATION ONLY). Fresh evaluation: 5000–5019. The original 3000–3004 test is
not reused. Geometry IDs and seed sets are checked for separation; train records
and environment must match the original data. The new dataset contains 45
scenes / 90 episodes / 36,000 transitions, with 5 reused training scenes and
40 fresh calibration/evaluation scenes. Local raw data: `experiments/runs/session-04-data/`
(197 files, 53,045,649 bytes; ignored).

One calibration score is the worst absolute normalized range error of an entire
scene, over both control policies, all steps and all three sensors. For 20
calibration scenes at alpha=0.1, use the 19th order statistic. Freeze radii before
numeric evaluation data are loaded. Intervals are intersected with [0,1].
The nominal simultaneous scene coverage is conditional on exchangeability of
whole scene blocks; exchangeability and real-world validity are not established.

## Fresh evaluation results (20 scene units)

| Predictor | Mean scene MSE | Completely covered scenes | Mean interval width / sensor support |
|---|---:|---:|---:|
| Persistence | 0.01505469 | 14/20 (70%) | 91.66% |
| Ridge with actions | 0.01360190 | 18/20 (90%) | 94.54% |
| Ridge without actions | 0.01436096 | 15/20 (75%) | 91.79% |
| PCA 2 + latent dynamics | 0.02537997 | 19/20 (95%) | 97.34% |
| PCA 3 + latent dynamics | 0.01364199 | 18/20 (90%) | 94.50% |
| Full-support interval control | N/A | 20/20 (100%) | 100% |

The frozen action-conditioned ridge improves MSE by **9.65%** relative to
persistence on these fresh scenes. The earlier 27.5% result is valid for its
original five-scene study, not a general improvement guarantee. Three-component
PCA is an invertible learned rotation, not compression, and gives similar point
performance. The two-component bottleneck worsens MSE by **68.59%** relative to
persistence; reconstructive compression did not preserve enough predictive
information in this experiment. PCA candidate alphas both selected as 0.1.

**Every predictor fails the preregistered usefulness gate:** at least 90% observed
whole-scene coverage AND mean width <=50% of sensor support. Ridge's interval
width averages 1.891 m on a 2 m range. It covers almost all possible values,
so 18/20 coverage is not sufficient evidence of useful planning confidence.
The 20-scene observed frequency is not proof of a true 90% probability.

Simultaneous per-transition coverage is 99.875–99.975%, but treating those
correlated steps as independent observations would hide whole-scene failures.
The primary metric remains complete-scene coverage. Undercoverage of several
controls is reported, not repaired by tuning against this evaluation set.

## Verification and provenance

- 53 tests passed (47.17 s); ruff lint/format and strict mypy passed (15 files).
- Synthetic plane dynamics test learned 2D encoding, held-out prediction and
  invariance to discarded components/future targets; no raw observation bypass.
- Independent order-statistic, finite-calibration, scene-max, clipping and
  scene/transition-coverage tests pass. Pipeline tests check frozen original
  models, wrong-model rejection, original-scene exclusion and deterministic runs.
  Python socket creation/connection/DNS are denied during tests.
- A separate full experiment replay matches all final-source artifact bytes.
  Cleanup preserved all numerical outcomes. Independent code review found no
  material defects; simplify reviews retained required integrity checks.
- The reproducibility defect in session 03 is fixed: regenerated default data
  have identical learner/config content, different manifest lineage, and are now
  accepted. The original point-model metrics remain exactly unchanged.
- `point-models.json`, `calibration.json`, `report.json`, `manifest.json` retain
  parameters, calibration scores/radii, per-scene diagnostics and hashes.
  `fresh-data-manifest.json` is a compact COPY: its relative paths refer to the
  full local dataset root above, not this results directory.

## Reproduce

```powershell
uv sync --locked
uv run --offline --frozen python -m d4x.dataset build --config experiments/dataset.toml --output experiments/runs/original-rebuilt
uv run --offline --frozen python -m d4x.dataset build --config experiments/calibration-data.toml --output experiments/runs/calibration-data
uv run --offline --frozen python -m d4x.calibration --original experiments/runs/original-rebuilt --fresh experiments/runs/calibration-data --output experiments/runs/calibration-result
```

Use new output directories. Config and learner-data bytes are fixed; full
collector/runtime provenance remains recorded. Exact replay is tested within
one Python/platform, not across operating systems. No new dependencies.

## Decision and limits

Keep the current predictor as a research baseline, not a planning/safety model.
The results support investigating partial observability/history or richer
observations under a new frozen protocol; they do not prove that memory will
solve the problem. Do not add model complexity on the strength of a 3D PCA
rotation or wide nominal intervals. TRA-53 stays In Progress pending acceptance
and useful representation/uncertainty evidence; downstream tasks are unchanged.

This is teacher-forced, one-step prediction in one idealized procedural
generator. It does not demonstrate multi-step rollout quality, separation of
epistemic/aleatoric uncertainty, OOD confidence, autonomous goals or hardware
safety. Test scenes 5000–5019 are now evaluated; do not treat them as untouched
for future model selection. Reserved seeds 100–104 remain unused.
