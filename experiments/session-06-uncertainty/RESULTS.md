# Session 06 — training scenes and known added noise (TRA-55)

Protocol ADR 0006, `uncertainty.toml` and recipe frozen as `1213608` before new
collection or outcomes. Nested TRAIN: 8000–8004 / 8000–8019 / 8000–8049;
selection 9000–9009; common evaluation 10000–10019. Exact recipe and historical
exclusion manifests are SHA-pinned. Reserved 100–104 remain unused.

Fit normalization and weights only on each training subset. Choose alpha
independently for each size/control on the ten selection scenes, then persist
every selected model before loading evaluation features. Training sizes are
reported, not selected using evaluation. Alphas: ridge/no-action at five scenes
both 1e-6; at 20/50 scenes both 0.001. No model, policy or environment change.

## Common twenty-scene evaluation

| Predictor | Mean scene MSE | Mean scene transition-MSE p99 |
|---|---:|---:|
| Persistence | 0.01165492 | 0.13321467 |
| Ridge, 5 train scenes | 0.01014743 | 0.10156241 |
| Ridge, 20 train scenes | 0.01283149 | 0.09932551 |
| Ridge, 50 train scenes | 0.01094852 | 0.09781681 |
| No-action, 5 scenes | 0.01116207 | 0.12544938 |
| No-action, 20 scenes | 0.01352854 | 0.11741385 |
| No-action, 50 scenes | 0.01172165 | 0.12054766 |

**Data-scaling gate fails.** Fifty versus these five training scenes increases
mean MSE **7.89%** (+0.00080109); only 3/20 evaluation scenes improve, and both
policy strata worsen. Mean scene p99 decreases by 0.00374560, so average and
tail criteria differ. The 20-scene point is also worse in mean MSE. This single
nested training order and generator do not establish that more data generally
hurts or identify the cause. Do not tune against these now-spent test scenes.

## Controlled label noise, not inferred physical uncertainty

Frozen clean predictions/targets receive 32 Gaussian target replicates with
known normalized sigma 0/0.05/0.1. Identical noise arrays are shared across
training sizes. Noise never enters training, selection, inputs or simulator;
labels are intentionally not clipped, so this is an analytic noise control.

| Ridge-50 labels | Clean MSE | Noisy-target MSE | MSE against mean of 32 targets |
|---|---:|---:|---:|
| sigma 0 | 0.01094852 | 0.01094852 | 0.01094852 |
| sigma 0.05 | 0.01094852 | 0.01344341 | 0.01102085 |
| sigma 0.1 | 0.01094852 | 0.02092154 | 0.01123850 |

The finite-sample identity noisy MSE = clean MSE + mean(noise squared) -
2*mean(clean residual * noise) is verified, including scenes/policies. Cross
terms need not vanish. Known added noise is separated from clean residual by
experimental construction; residual causes (capacity, finite data, aliasing,
regularization) are not identified. This does not estimate real irreducible
sensor noise or validate an epistemic/aleatoric estimator. TRA-55 stays In
Progress for that broader objective; no planning or physical gate closes.

## Evidence and reproduction

Compact `selection.json`, `report.json`, `noise.json`, hashes and data-manifest
copy are preserved. Two final raw collections match all data bytes; their
learner content also matches the original run. Point/noise studies replay
identically; cleanup preserves every numerical outcome. Collector and final
predictor source hashes are separate provenance, not sample identity.
Raw final dataset: `experiments/runs/session-06-uncertainty-final-data-a/`;
80 scenes / 160 episodes / 64,000 transitions, 337 files / 94,278,829 bytes.
The compact manifest's relative paths refer to that raw root.

```powershell
uv sync --locked
uv run --offline --frozen python -m d4x.dataset build --config experiments/uncertainty-data.toml --output experiments/runs/uncertainty-data
uv run --offline --frozen python -m d4x.uncertainty --dataset experiments/runs/uncertainty-data --output experiments/runs/uncertainty-result
```

Use new output directories. No new dependency. Tests cover independent tail
arithmetic, scene subsets, finite-sample noise identity and complete short
recipe replay/rejection. Python sockets/DNS are denied in tests/experiments.
Independent review found no material defects. Exact replay is verified within
one Python/platform; new collector provenance may differ while pinned learner
content remains identical. Integrated checks and CI are recorded in LOG/PR.
