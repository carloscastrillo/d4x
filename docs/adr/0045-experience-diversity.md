# ADR 0045: diversity-selected experience bank (TRA-61)

Status: frozen before implementation, training or outcomes, 2026-12-01. Simulation only.

## Question and inputs

Does selecting seven commands for diverse realized effects improve held-out effect matching over random selection of seven from the SAME finite pool of learner-executed commands, with equal measurement data and budget? RICH is a secondary fixed reference, not the primary comparator. ADR 0042 and its negative outcome remain unchanged. No physical transfer or learned skill claim follows.

Use ADR 0042's pinned goals, uniform learner, motor/selector seed 61, 400 attempts, exploration and noise 0.2, 20-step cap and first 320 attempts as warmup; replace only learner reset seeds with 63200--63209. Collect in attempt order the first at most 21 DISTINCT postwarmup eligible commands, using ADR 0042's retrieval draw, prior memory, nonempty constant actual execution and parameter equality rules, with provenance. The cap and eligibility are fixed before measurement. If fewer than seven exist, stop without substitutions; otherwise retain the actual pool, even if smaller than 21.

Measure every pool command and all seven RICH commands independently on each of 20 reset scenes 63300--63319 for six ticks, retaining initial/final normalized range triples, effects, actual executed actions, supervisor decisions, collision, energy and steps. The supervisor remains active. Early termination or any rejected/clipped action or collision is an incident.

## Frozen selection and commitment

Before selecting banks, derive six targets by `goals.select_goals` farthest strategy seed 61 over the complete experience pool TRAIN effects in seed-then-option order; retain indices and vectors. Compute each command's mean realized TRAIN effect. Diversity selects the command with greatest norm (tie by pool index), then repeatedly the command maximizing minimum Euclidean distance to selected means (tie by pool index), until seven. Three random banks each sample seven distinct pool indices without replacement, using independent `numpy.random.default_rng` seeds 6101, 6102 and 6103; retain draw order. These choices do not use TEST outcomes. RICH is measured with the same scenes and target bank.

For every bank use the same nearest-three context estimator: per option, Euclidean distance from TEST initial range triple to each TRAIN initial range triple, ties by TRAIN seed; predict the mean of the three corresponding measured effects. Select minimum predicted Euclidean target error, ties by bank option index. For every TEST seed 63400--63419, target and bank, write all selections, predictions and initial observations, then write a SHA-256 commitment BEFORE executing any TEST command. Afterwards independently audit all seven options and replay every selected option from a fresh reset, six ticks maximum, for every bank. Do not adapt selections. All arms use equal candidate information (20 measurements per option), target, horizon and evaluation budget.

## Outcomes and gate

Report per-arm mean target error, success at max absolute component error <=0.15, selected incidents, steps and energy; per-scene means, audit counts, steps, incidents and energy. Aggregate the three random draws by arithmetic mean of their overall errors and, separately, their per-scene errors and incident counts. Primary gate: diversity error at least 10% lower than random aggregate, diversity strictly wins at least 16 of 20 paired scenes versus random per-scene aggregate, and diversity incidents no greater than the random aggregate. A zero random mean makes relative improvement undefined and gate fails. Report diversity versus RICH only as secondary. Thresholds cannot change after outcomes; failures remain negative evidence.

Two fresh complete offline replays with socket creation, connection and DNS denied must match byte for byte. Preserve compact reports, command provenance, targets, commitments, canonical git-normalized source/protocol/lock hashes, runtime and artifact hashes; retain full raw runs under ignored experiments/runs through review. Refuse existing outputs. Use the existing locked ../d4x/.venv/Scripts/python.exe, focused tests, Ruff and configured full-repository mypy. No reserved seeds 100--104 or 28400--28439, hardware, PR, issue mutation or merge. An assistant reviews protocol and evidence within the sustainable pool; report the gate honestly.
