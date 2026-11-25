# Motor exploration: calibration abstains

2026-11-25, TRA-63. Protocol frozen/published as `fcab199` before outcomes;
[ADR 0012](../../docs/adr/0012-calibrated-motor-exploration.md). No candidate,
threshold, seed, budget or method was tuned against these outcomes.

## Frozen method

Regenerate only TRAIN practice from TRA-60, freeze ten inverse memories (five
seeds x progress/uniform sources). Each model calibrates four Gaussian motor
sigmas0.01/0.05/0.1/0.2 on 40 fresh scenes18000--18039. One uniformly sampled
existing goal and one Gaussian pair per model/scene, shared across intensities.
Execute constant commands through the same supervisor for twenty steps maximum.
Score = maximum final sensor-range difference from that query's unperturbed
execution, normalized by2m. This is neither goal error nor path deviation.

Use alpha/4=0.025 per candidate to correct selection. The finite-sample conformal
rank is40/40 (maximum), not an interpolated percentile. Select largest intensity
whose radius<=0.1; otherwise explicitly select sigma0, radius0, inactive.
Store all calibration decisions before querying20 new evaluation scenes19000--
19019. Execute actual zero/calibrated/fixed0.2 controls with matched noise draws;
even duplicate commands are independently executed under the same step budget.

## Results

**All ten models select zero.** Even sigma0.01 calibration radii range from
0.328375 to0.892612, above0.1. This does not mean every small perturbation has a
large effect; the corrected radius is sensitive to extreme scene responses.
It means this global procedure cannot certify a useful nonzero candidate under
the frozen tolerance/sample budget. No smaller candidate or relaxed bound was
added after observing failure.

| Source | Policy | Coverage at0.1 | Mean response | Mean goal error |
|---|---|---:|---:|---:|
| Progress | Calibrated / zero | 100% | 0 | 0.440262 |
| Progress | Fixed sigma0.2 | 19% | 0.406140 | 0.531514 |
| Uniform | Calibrated / zero | 100% | 0 | 0.440436 |
| Uniform | Fixed sigma0.2 | 15% | 0.415893 | 0.562900 |

Primary coverage averages20 scenes within each seed, then five seeds. Each policy
executes400 steps per model. Fixed noise changes99%/100% of motor proposals;
calibrated noise changes0%. Complete per-model radii/scores, selected-radius
coverage, clipping, contact, synthetic energy and scene responses are retained.
The zero fallback stops *perturbing*; the underlying retrieved motor action
still executes. It is not an emergency stop or a physical safety certificate.

**Gate fails:** active training seeds0/5 for each source, below4/5. The fallback's
perfect response coverage cannot substitute for useful stochastic exploration.
TRA-63 remains In Progress. No learning-benefit experiment was performed.

## Reproduction and evidence

```powershell
uv sync --locked
uv run --offline --frozen python -m d4x.exploration --output experiments/runs/exploration-run
```

Use a new output directory. Full offline replay and exact check outcomes/paths
are recorded in `verification.json` and `LOG.md`. Each run contains8,000 training
attempts,2,000 calibration executions,600 held-out control executions, ten model
exports, calibration decisions, report and manifest. Raw artifacts remain ignored
under `experiments/runs/`; compact report/manifest copies retain full provenance.
Hashes/comparisons stream large files. No old numerical evidence was modified.

Tests protect candidate-selection correction that changes the winning intensity,
abstention, insufficient calibration size, pairing/clipping, immutable memory,
scene/input separation, real duplicate-control execution and full replay with
Python sockets/connection/DNS denied. Independent correctness and four cleanup
angles reviewed the change. Added explicit clipping diagnostics without changing
the preregistered algorithm or outcomes; final artifacts use the final source.

## Limits and next action

Exchangeability of scene/query/noise pairs is an assumption, not demonstrated by
fixed seeds. The union bound gives per-model marginal coverage under that
assumption; it gives neither conditional certainty for an artifact nor simultaneous
coverage of all ten models. Global max-based calibration, aliased ideal rays and
long open-loop primitives constrain utility. This does not rule out local or
short-horizon exploration under a new protocol.

No epistemic/aleatoric decomposition, planner readiness, safe real movement or
emergent autonomy follows. Calibration18000--18039 remains calibration-only;
evaluation19000--19019 is now spent. Reserve100--104 stays unused. Reassess
observable context and sensing contracts before expanding learned control;
do not promote failed effect/exploration gates to hardware.
