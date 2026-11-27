# ADR 0010: bounded goal-conditioned practice (TRA-60)

Status: proposed and frozen before the first simulator benchmark. Depends on
acceptance of TRA-59's controlled selector experiment. No benchmark may run
before this protocol is committed and TRA-59 is accepted.

## Context and decision

TRA-58 produced experience-derived sensor goal candidates, without testing
reachability. TRA-59 tests competence selection on controlled feedback, without
robot learning. Connect these only through a small measurable inverse learner;
do not promote the failed predictive models to planning.

The policy's primitive is two continuous normalized wheel commands held constant
for at most 20 simulator steps. This is an explicit architectural bias, not an
emergent behavior catalog or evidence of autotelia. An inverse nearest-neighbor
memory stores `(initial three normalized ranges, achieved three normalized
ranges, executed two parameters)`. Query using the concatenated initial ranges
and desired ranges, unweighted Euclidean distance in 6D, k=1, earliest row on a
tie. No pose, scene identity, map, prediction model, network or new dependency
is a learner feature. Sensor goal reaching does not mean physical position
reaching: multiple poses can have the same three ranges.

## Frozen experiment

`experiments/reaching.toml` is authoritative. Pin the complete SHA-256 of
`experiments/session-06-goals/goals.json`; take the first eight
`farthest/11/observed_normalized_ranges` in their existing order. Do not optimize
or filter goals using evaluation results.

Train separate progress and uniform learners with 800 attempt slots for each
of seeds 11/22/33/44/55. Reuse `CompetenceSelector` with window=20,
exploration=0.2 and noise penalty=2. Training scenes rotate deterministically
through 13000--13004, resetting to their seeded initial state for every attempt.
These geometries are the only training environments. At each attempt choose a
goal using the named selector strategy. Independently draw a motor exploration
decision, two uniform commands and two Gaussian perturbations from an RNG
domain keyed by training seed and attempt, shared between the two learners.
Use random commands with probability 0.2 or when memory is empty; otherwise add
N(0, 0.2) independently to the retrieved commands and clip to [-1, 1]. Selection
and environment RNG domains cannot consume these motor draws.

Every attempt uses the unchanged GroundEnv supervisor and default physical
configuration, with max_steps=20. The success scorer is maximum absolute error
over the three ranges divided by sensor range, with success <=0.1. Check at
reset and after every step, stopping all policies at first success or normal
environment termination. Record dense competence as
`1 - min(1, final_error / max(initial_error, 1e-9))`, using that same max-error
distance. Initially achieved attempts consume an attempt slot, have zero steps
and zero competence improvement, and cannot add an unexecuted parameter to
memory. Other attempts add their actual executed constant parameters and final
sensor ranges, whether successful or not. Memory holds at most 800 examples.

Freeze each learned memory after training; evaluation cannot update memory,
selector, or parameters. Evaluate checkpoints 0 and 800 on 20 unseen scenes
15000--15019 x eight goals x five training seeds, each with the same 20-step
limit. Checkpoint 0 is an untrained random constant policy from the same
primitive family. Also evaluate the existing `RandomPolicy` and existing
`heuristic`. Seed evaluation random policies independently by training seed,
scene and goal, so all runs replay. No exploration or Gaussian perturbation
during trained evaluation. Record initially achieved pairs separately and
exclude them from primary success, final-error and improvement statistics.

Primary outcome is macro mean over training seeds of nontrivial-pair success
fraction. Gate: trained progress success is >= untrained +0.1, >= RandomPolicy
+0.1 and >= heuristic +0.1, and exceeds its untrained success in >=4/5 training
seeds. Report uniform results even if they win. Report before/after final error,
success by goal/seed, attempt allocation, collisions, steps and dense competence;
no retuning, no new training scenes, no extra checkpoint search. A failed gate
is a negative result and leaves TRA-60 In Progress.

## Evidence and consequences

Tests cover independent inverse examples, validation and bounded memory,
scorer limits, success stopping, evaluation immutability, and complete replay.
Run the full protocol twice with Python socket creation/connection/DNS denied
and compare every artifact byte-for-byte. Keep complete attempts, evaluation
rows and exported models in ignored `experiments/runs/` directories. Version
only compact report, manifest, hashes, RESULTS and replay verification in
`experiments/session-08-reaching/`. Manifest pins protocol, goal input, runtime,
sources and raw artifacts. Existing evidence is never overwritten.

Alternatives deferred: neural policy, recurrent/world-model planner, richer
time-varying primitives, goal filtering and bigger budgets. This slice measures
sensor reaching and transfer to held-out geometries under a deliberately limited
primitive family; it establishes no physical safety or general autonomy gate.
