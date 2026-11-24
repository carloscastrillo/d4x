# ADR 0003 — First sensor-dynamics falsification test

2026-11-22. TRA-53, proposed. Fixed before inspecting model validation/test errors.

Start with normalized range observations and executed wheel commands. Use a
quadratic feature map and ridge regression to predict the next range delta.
No learned latent encoder, recurrence or neural dependency yet: this baseline
first measures whether instantaneous observations contain useful dynamics.
Exclude pose, map, time, energy, scene IDs, policy labels and diagnostics from
model inputs. Predict only the three next ranges; predicting deterministic time
or energy would inflate performance. Clip predicted ranges to [0,1].

Use the immutable session-02 dataset: train scenes 1000–1004, validation
2000–2004, test 3000–3004. Verify its complete manifest before fitting. Fit feature
normalization and weights on train only. Choose regularization from the frozen
grid [0.000001, 0.001, 0.1, 1.0, 10.0] using mean validation scene MSE. Export
the selected model before loading test features. Do not refit on validation.

Controls: persistence (next range = current range) and an independently selected
ridge model without action inputs. The latter tests whether an apparent gain
requires action information. Both learned models receive the same train data.
The quadratic map is an engineered representation, not a learned latent space.

Primary metric: normalized next-range MSE, averaging within each scene, then
equally across the five scenes. Report policy-stratified errors, per-scene errors
and paired ridge-minus-persistence differences. A descriptive 95% Student-t
interval uses five scenes/df=4; steps are not independent replicates. The model
fit is deterministic, so scene seeds are not independent training runs.

Refute the improvement claim if the mean test error does not beat persistence.
An interval crossing zero or no advantage over the no-action control weakens
the interpretation. Report negative outcomes without tuning against test.
No rollout/planning, calibrated uncertainty, autotelic goal generation, physical
dynamics, OOD generalization or hardware safety is demonstrated by this test.
TRA-53 remains partial until representation and uncertainty requirements are
addressed with evidence. Existing downstream tasks are not closed automatically.

Use NumPy already installed. Ridge solves a small regularized linear system
with [`numpy.linalg.solve`](https://numpy.org/doc/stable/reference/generated/numpy.linalg.solve.html);
weights/scales are JSON arrays, avoiding executable pickle artifacts.

## 2026-11-24 reproducibility amendment

The original full-manifest pin included collector/runtime provenance and rejected
regenerated, byte-identical learner records. The current protocol instead pins
canonical JSON of SHA-256 file hashes for `dataset.toml`, `train.jsonl`,
`validation.jsonl` and `test.jsonl`; full verified manifest SHA remains lineage.
Identity is still byte-level, including config formatting. This changes no
observations, fit, alpha grid, validation choice or numerical result. Original
session-03 artifacts and this protocol's first commit remain preserved. The
follow-up [ADR 0004](0004-latent-and-scene-calibration.md) pre-registers learned
PCA candidates and genuinely fresh calibration/evaluation scenes.
