# ADR 0004 — Learned linear representation and scene-level uncertainty

2026-11-24, TRA-53. Proposed protocol, committed before fresh data collection
or candidate/calibration outcomes. Extends, rather than replaces, session 03.

## Reproducibility repair

Review reproduced that rebuilding identical learner records changes the full
manifest because collector source/runtime changes. Pin canonical SHA-256 of
`dataset.toml` plus train/validation/test learner file hashes instead. Continue
verifying every generated artifact and recording the full manifest as lineage.
This does not alter samples, fitting, selection or previous numerical results.
Original session-03 artifacts/protocol remain historical evidence. Protocol
amendment changes identity only, after the original test was evaluated; no tuning.

## Frozen point predictors

Reuse the original 1000–1004 train and 2000–2004 selection scenes. Restore the
ridge and no-action model from the SHA-pinned session-03 JSON artifact. Add two
learned PCA encoders with two and three components, trained on current training
ranges only (SVD). Fit quadratic, action-conditioned latent delta models using
training transitions; select alpha independently for each dimension using only
the original validation scenes and the same frozen five-alpha grid. Decode to
range space and clip to [0,1]. No raw-range bypass around the latent bottleneck.
Three-component PCA is an invertible learned rotation, NOT compression; two
components form an actual bottleneck and may lose predictive information.

Compare all candidates and persistence. Freeze/export selected point models
before accessing numeric calibration/evaluation features. Do not choose the
winning dimension from the new test. This is a small learned linear encoder,
not a neural representation, recurrent world model or autotelic agent.

## Calibration and independent evaluation

`calibration-data.toml` reuses train scenes for identity checks, assigns fresh
4000–4019 scenes to its `validation` split (CALIBRATION ONLY), and fresh
5000–5019 scenes to test. Model selection never uses these calibration scenes.
The original 3000–3004 test scenes are already spent and excluded. Check fresh
scene identities/seeds against all original splits; environment config must match.
Reserved seeds 100–104 remain unused.

Use split conformal scores at the scene level: for each calibration scene,
take the maximum absolute normalized range error over all three sensors, all
steps and both frozen control policies. With n=20 and alpha=0.1, radius is the
19th order statistic (ceil((n+1)*(1-alpha))). Reject configurations with too few
calibration scenes for a finite empirical quantile. Do not treat correlated
timesteps as independent calibration samples. Form prediction +/- radius,
intersected with the known [0,1] sensor support. Freeze radii before loading
numeric evaluation features.

The nominal 90% simultaneous coverage applies to a new exchangeable whole-scene
block under a fixed predictor and the same collection protocol. Exchangeability
across procedural scene seeds is an assumption, not a physical guarantee.
This is our scene-block application of the standard split-conformal order
statistic; it does not implement a general dependent-time-series theorem.

References consulted: [Angelopoulos and Bates](https://arxiv.org/abs/2107.07511v6)
for split conformal and finite-sample correction; [Chernozhukov et al.](https://proceedings.mlr.press/v75/chernozhukov18a.html)
for the importance of temporal dependence/exchangeability. Their results are
not claims that our scene generator or real robot meets those assumptions.

Report coverage of complete scenes (20 independent units), simultaneous
per-transition coverage, mean normalized interval width, full-support baseline
width=1/coverage=1, per-scene point MSE and policy-stratified point errors.
Widths can become almost full support near discontinuous ray/obstacle changes;
nominal coverage alone is not usefulness. Predeclared exploratory utility gate:
observed whole-scene coverage >=90% AND mean width <=0.5 (half sensor support).
Failure means these intervals are not yet useful for planning. This threshold
is an experimental information criterion, not a validated physical safety limit.

## Scope and acceptance

No post-test model tuning, no radio/hardware interfaces, no physical gate or
downstream issue completion. Report negative bottleneck/width results. Hashes
detect corruption under trusted manifests, not malicious substitutions.
TRA-53 remains In Progress unless its broader acceptance is reviewed explicitly;
do not infer calibrated epistemic/aleatoric separation, OOD confidence or planning
quality from empirical in-distribution coverage.
