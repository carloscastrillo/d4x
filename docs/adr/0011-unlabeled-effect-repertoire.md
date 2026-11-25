# ADR 0011: experience-derived effect repertoire (TRA-61)

Status: proposed; freeze in Git before any new discovery outcomes.
Dependency TRA-60 is accepted for bounded sensory practice. This is a diagnostic
of unsupervised selection from that experience, not a DIAYN implementation or a
claim of general skill discovery.

## Context, alternatives and decision

The inverse learner improves sensory reaching, but its motor family is fixed
and progress selection does not beat uniform. Before adding neural skill
learning, test whether selecting diverse observed sensory effects yields
reusable options in new contexts. Use the smallest existing mechanism:
`goals.select_goals` farthest-point sampling, random sampling and a repeated
candidate collapse control. No human behavior names, map, pose, hand-labeled
examples, new dependencies or world-model planner.

DIAYN studies learned discriminable policies ([original paper](https://arxiv.org/abs/1802.06070));
MAP-Elites studies diversity in a designer-chosen descriptor space
([original paper](https://arxiv.org/abs/1504.04909)). Here the designer chooses
three normalized range changes as descriptors. This simpler offline selection
does not implement either learning algorithm. Constant commands, their duration,
three sensors, and the previous practice goals remain explicit biases. A negative
transfer result must not be renamed successful emergent skill discovery.

## Frozen inputs and discovery

`experiments/discovery.toml` is authoritative and pins the complete previous
practice protocol. Re-execute only its TRAIN procedure using unchanged
`reaching.train`, the pinned eight goal inputs, five training seeds, both progress
and uniform curricula, 800 attempts per learner and scenes 13000--13004. Do not
call reaching evaluation or read its evaluation logs/models/results. Export full
training attempts. Regeneration avoids a platform-specific archived data-byte
dependency; pin input, consumed source and runtime hashes in the new manifest.

Each executed attempt gives a candidate with initial/final sensor triples,
effect = final minus initial, actual executed constant wheel commands, and actual
duration in simulator steps (1--20). Preserve early stopping durations: replaying
every candidate for 20 steps would silently change its observed effect. Reject
nonconstant executed parameters, missing/out-of-domain values and forbidden
training scenes. Exclude zero-step attempts, without filtering success, novelty,
collision, effect size or duration. Goal labels and competence never enter
selection. Provenance fields are audit metadata only.

For each source curriculum and seed independently, select 16 candidates by
farthest/random/repeated using the existing seeded selector. Selection uses only
the 3D effect vectors, unweighted Euclidean distance, existing first-point RNG
and earliest ties. Preserve original candidate indices. Freeze and export all
30 repertoires before evaluating any new scene. No added training, mutation,
retuning, candidate reordering or feedback from evaluation.

## Independent evaluation and gates

Use 20 previously unused scenes 17000--17019; reserve 100--104 stays untouched.
Execute each option from the same scene reset, holding its stored commands for
its stored duration under the unchanged independent simulator supervisor. No
goal-based stopping, adaptation or hidden-state feature. Record every step,
sensor effect, actual duration, collisions, energy and executed controls. Each
strategy has the same 16-option budget and 20-step upper limit per option;
actual durations/energy may differ, so no interaction-efficiency claim follows.

Build an independent reference of 32 random constant command pairs per scene,
each with an independently uniform integer duration 1--20. RNG domain
`d4x-discovery-reference-v1:<scene>:<index>`; draw two commands then duration.
The same reference is shared across every seed/source/strategy, never used in
selection. It samples effects reachable in this bounded family, not the full
reachable state distribution. Coverage per scene is the p95 Euclidean distance
from these reference effects to the nearest actually executed repertoire effect.
Primary coverage is mean over scenes then training seeds, separately by source
curriculum. Do not pool seeds/scenes as independent training replications.

Transfer is the fraction of option/scene pairs whose maximum absolute effect
error from the original training descriptor is <=0.15 (0.30 m per sensor).
Report mean error, per-scene coverage, pairwise effect distances, candidate and
executed effect uniqueness, collision steps, energy and total steps. Repeated
control must collapse to one executed descriptor per scene; a deterministic
same-scene replay of selected options must reproduce their effects exactly.

Gate passes only if, for EACH source curriculum, farthest sampling reduces mean
held-out coverage distance by >=10% against random, wins in >=4/5 training seeds,
and mean transfer fraction is >=0.5. Repeated is a diagnostic only. Do not adjust
thresholds after outcomes. Failure leaves TRA-61 In Progress and TRA-62 blocked;
candidate extraction alone is insufficient evidence of reusable diverse skills.

## Evidence and consequences

Run the full frozen experiment twice with Python sockets/connection/DNS denied;
compare all raw artifacts byte-for-byte within the same locked platform.
Version compact report/manifest/verification and RESULTS in
`experiments/session-09-discovery/`; raw training, repertoires and execution
traces stay ignored under `experiments/runs/`. Refuse existing output directories.
Tests protect descriptor arithmetic and duration replay, no evaluation leakage,
input/domain validation, collapse control, replay and provenance. Source and
protocol edits after outcomes require rerun, never stale hashes.

Partial sensor observability, training from only five reset geometries, lack of
context-conditioned execution and variable option durations may defeat transfer.
That would motivate a separately preregistered context-conditioned experiment,
not immediate hardware, more compute, or a claim that all skill methods fail.
Physical position, emergent autotelia, safe hardware and planning remain unproven.
