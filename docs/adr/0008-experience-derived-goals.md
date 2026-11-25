# ADR 0008 — Experience-derived latent goal candidates

2026-11-24, TRA-58. Status: proposed offline research baseline. Commit this
protocol and `experiments/goals.toml` before fitting or evaluating the original
data. No dependency on a successful dynamics or planning result is assumed.

## Question and boundary

Can a small, offline generator produce diverse candidate sensor goals inside
the support of its training experiences? This implements a learned goal space
and a candidate generator. It does not demonstrate goal reaching, useful
planning, competence acquisition, competence progress or emergent autotelia.
Those require distinct controlled experiments (TRA-59/60). The diversity
criterion is an explicit designer bias, not a learned preference or behavior.

## Frozen data and learned representation

Reuse only the original TRAIN scenes 1000–1004 and VALIDATION scenes 2000–2004.
Pin exact `dataset.toml`, `train.jsonl` and `validation.jsonl` bytes in the recipe;
record the dataset manifest as lineage. Never open test learner records or raw
audit logs, and never call the full-dataset verifier which would open them.
No new scenes or holdouts are consumed. Scene/episode IDs serve provenance and
diagnostic grouping only and cannot enter the representation or selection.

Use the current observation of each transition once, including duplicates:
4,000 expected observations per original split. The sole model input is the
three right/front/left sensor ranges divided by the configured 2 m sensor
range. Validate finite values in [0, 1]. Exclude action, next observation,
time, energy, pose, map, scene/episode IDs and all audit features. Center and
fit an unwhitened, two-component PCA by NumPy SVD on TRAIN only, canonicalizing
component signs. Two dimensions are fixed, not selected using validation.
Persist center, basis, explained variance and TRAIN code bounds before loading
VALIDATION features. Report mean reconstruction MSE on each split as a
diagnostic only; no model choice or retuning follows these outcomes.

## Goal contract and controls

A goal is a two-dimensional code of an actual TRAIN observation, accompanied
by that observed normalized range vector and its zero-based TRAIN row index
as provenance. Row indices and vectors never determine selection beyond the
PCA code. The vector is an observed example, not a claim that PCA decoding
recovers it or that any policy can reach it from an arbitrary state. Selection
cannot extrapolate outside observed codes; the persisted TRAIN min/max box
is a descriptive bound, not proof that every interior code is supported.

Generate 32 candidates per strategy for each fixed seed 11, 22, 33, 44, 55:

- `farthest`: start from a uniformly sampled TRAIN row, then greedily select
  the unselected row farthest in Euclidean latent distance from the nearest
  selected code. Resolve equal distances by first row order.
- `random`: uniformly sample 32 TRAIN rows without replacement.
- `repeated`: repeat the same uniformly sampled initial row 32 times.

Each strategy gets a fresh NumPy generator with the same seed. Thus farthest
and repeated share their starting observation; random has the same source and
budget. Sampling rows retains empirical duplicate frequency; random may select
duplicate codes. Farthest selects distinct rows and can still exhaust distinct
codes on degenerate data. Report this failure rather than inventing diversity.
Reject nonfinite/rank-invalid observations, invalid seeds/counts or unknown
strategies. Count cannot exceed TRAIN rows even for the repeated control.

## Metrics and decision rule

For each seed/strategy report unique code count, mean pairwise goal distance,
minimum pairwise distance, and mean/95th percentile/maximum nearest-goal
distance for TRAIN and VALIDATION observations. Euclidean distances are in
the unwhitened normalized-range PCA space. Also report the largest goal-to-
nearest-TRAIN-code distance (must be zero), the fraction of observed examples
within sensor bounds, and per-scene validation nearest-distance diagnostics.
Nearest-goal distance measures coverage of recorded observations, not success
or reachability. The 95th percentile uses NumPy's default linear quantile.

Preregistered limited research gate: every farthest batch has 32 unique codes
and exact TRAIN support; repeated batches have one unique code and zero
pairwise diversity; the seed-mean TRAIN p95 nearest-goal distance is at least
10% lower for farthest than random, and farthest has larger seed-mean minimum
pairwise distance than random. Report each condition even if it fails. The
10% margin is an engineering criterion for this candidate set, not a statistical
significance threshold. VALIDATION outcomes are diagnostics and cannot change
the gate or recipe. No independent-sample confidence interval is inferred from
correlated timesteps or the five repeated candidate seeds.

## Reproduction and consequences

Use existing NumPy only. Run the frozen CLI twice in new output directories
and compare every artifact byte. Keep compact model, goal records, report and
manifest with input/protocol/source/model/artifact SHA-256, Python/NumPy/platform
versions. Run synthetic fixtures whose planar geometry, coverage distances
and duplicate behavior are independently specified; deny network via the
repository fixture. Do not overwrite prior runs.

```powershell
uv run --offline --frozen python -m d4x.goals --dataset experiments/runs/session-02-dataset --protocol experiments/goals.toml --output experiments/runs/goals-run
uv run --offline --frozen python -m d4x.goals --dataset experiments/runs/session-02-dataset --protocol experiments/goals.toml --output experiments/runs/goals-replay
```

Alternatives: reuse the previous dynamics-linked PCA, random goals, interpolate
latent codes, or hand-code a behavior catalog. A small independent PCA avoids
coupling candidate generation to failed predictive uncertainty; random is an
explicit control. Interpolation can create unsupported combinations; a behavior
catalog prescribes the high-level outcomes this project intends to discover.
The chosen generator remains biased by two scripted collection policies, five
training scenes, the sensor selection and an engineered diversity objective.
Compressed ranges can alias distinct physical states. No hardware, action
policy, safety claim, downstream task closure or autonomous-learning gate
follows from success here.

2026-11-25 reproduction clarification: the archived run uses the preserved
`session-02-dataset` root, including its manifest lineage. A current-code rebuild
with the pinned config/train/validation bytes reproduces models, goals and
metrics; its full collector manifest and goal-run lineage hash may differ.
This path clarification changes no frozen algorithm, parameters or data roles.
