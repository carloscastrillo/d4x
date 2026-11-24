# ADR 0006 — Training-scene learning curve and controlled target noise

2026-11-24, TRA-55 diagnostic. Freeze this ADR, `uncertainty.toml` and
`uncertainty-data.toml` in Git BEFORE collecting, fitting or evaluating the
new simulator data. Implementation and synthetic unit checks may precede the
freeze. Record that commit in session-06 evidence. No post-evaluation retuning.

## Decision and question

Reuse the current action-conditioned quadratic ridge, its train-only feature
normalization, and no-action ridge control. No ensemble, neural dependency,
history feature, environment change or reward. Compare 5, 20, 50 TRAIN scenes,
nested by ascending configured seed: 8000–8004, 8000–8019, 8000–8049. Every scene
contains random and heuristic episodes, each at most 400 steps. The unchanged
environment is copied from the original data recipe. Larger sets add scenes,
not repeated timesteps from the same scenes.

Choose alpha separately for each training size and each ridge control using
ONLY the new selection scenes 9000–9009 (recipe `validation`). The same fixed
grid [1e-6, 0.001, 0.1, 1, 10] applies throughout; minimize mean scene MSE and
break ties in listed order. Persist ALL selected point-model parameters and
selection scores before loading evaluation features or targets. Evaluate once
on new scenes 10000–10019 (`test`), shared by every size/control and persistence.
Do not select training size or noise setting from evaluation outcomes.

Exact recipe bytes and prior dataset manifest copies from sessions 02, 04, 05
are SHA-pinned in `uncertainty.toml`. Reject prior seeds/scene identities and
split overlap. Reserved 100–104, historical train/validation/test and the
previous evaluation scenes remain unused by this experiment. Historical test
data are neither loaded as learner features nor used to select a model.

## Fixed metrics and gate

Report normalized-range squared error. A transition MSE averages three sensor
squared errors; a scene MSE averages its transitions. Report every scene MSE,
mean/sample SD, paired per-scene differences for each size versus 5 scenes,
and random/heuristic strata using the same scene-weighted method. Report per
scene 95th/99th percentiles of transition MSE using NumPy `method="higher"`,
maximum transition MSE and maximum absolute sensor error; aggregate tails by
mean across scenes, with worst-scene MSE recorded separately. These descriptive
tails do not constitute calibrated uncertainty or a confidence guarantee.

The predeclared exploratory data-scaling gate compares action-conditioned
50 versus 5 scenes: >=5% lower mean scene MSE, strictly lower scene MSE in
>=70% (14/20) scenes, no increase in mean scene 99th-percentile transition MSE,
and no increase in either policy's mean scene MSE. All conditions must pass.
Report the 20-scene point and no-action control regardless of this gate.
Failure is a valid result; do not retune alpha/grid, scenes, model or gate.

## Known added noise, separate from unknown residual causes

For each already frozen action-conditioned point predictor, keep evaluation
inputs/predictions and CLEAN simulator targets fixed. Generate 32 independent
Gaussian target replicates per transition/sensor, with normalized standard
deviations 0, 0.05, 0.1 and RNG seed 11000. Reuse the identical noise arrays
across training sizes. Noise is added only to labels, is NOT clipped, and is
not fed back into the simulator, features, training or alpha selection.

For each level report mean repeated noisy-target MSE, clean-target MSE,
empirical mean noise square, the cross term, and MSE against the mean of the
32 noisy targets, with per-scene and policy strata. Check the exact finite
sample identity noisy MSE = clean MSE + mean(epsilon^2) -
2*mean((prediction-clean)*epsilon). The expected added MSE is sigma^2 for a
single noisy target and sigma^2/32 for the average target; finite sample cross
terms need not vanish. Also report empirical noise variance and noise-mean
square. Clean targets are available here by experimental construction.

This separates KNOWN ADDED label noise from clean model residual in this
controlled diagnostic. A nonzero clean residual may reflect model class,
finite data, regularization, partial observability/aliasing or other error.
It does NOT demonstrate irreducible physical sensor noise. Averaging noisy
labels is an analysis control, not a deployed noise estimator or evidence
that curiosity/reward would resist noisy loops. TRA-55 stays incomplete at
the broader acceptance boundary; no downstream or physical gate is closed.

## Recipe, evidence and alternatives

After the freeze, run the following complete recipe twice with the same
locked Python/NumPy environment and Python sockets/DNS denied; each output
directory must be new. Preserve compact `selection.json`, `report.json`,
`noise.json`, provenance/source/artifact hashes, and a data-manifest copy in
`experiments/session-06-uncertainty/`. Verify artifact bytes match across both
runs. Raw episodes remain in the ignored run directories.

```powershell
uv run --offline --frozen python -m d4x.dataset build --config experiments/uncertainty-data.toml --output experiments/runs/session-06-uncertainty-data-a
uv run --offline --frozen python -m d4x.uncertainty --dataset experiments/runs/session-06-uncertainty-data-a --output experiments/runs/session-06-uncertainty-result-a
# Repeat both commands with suffix b, then compare all output file hashes.
```

Reusing old tests would lose an untouched evaluation; adding model capacity
would confound the data-scaling question. Ensembles are deferred. This small
slice measures one-step prediction and a controlled noise decomposition only;
it does not establish useful uncertainty, imagined planning, OOD transfer,
autotelic behavior, recurrent memory or hardware safety.
