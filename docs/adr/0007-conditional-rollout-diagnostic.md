# ADR 0007 — Conditional recursive range prediction

2026-11-24, TRA-56 initial diagnostic. Freeze before collecting new scenes or
evaluating recursive predictions. Use the SHA-pinned original ridge model;
no fitting, model selection, planner or new controller in this experiment.

Recipe reuses original train/selection solely for dataset structure, and adds
fresh evaluation seeds 11000–11019. Verify original train/validation records
and environment identity. Check evaluation scene IDs/seeds against original
and session-04/05 manifests. Reserved 100–104 remain unused.

Compare persistence and recursive ridge at horizons 1, 3, 5 steps. For each
episode retain only starts with five consecutive transitions, so every horizon
and predictor uses identical start positions. Iterate predictions without
teacher forcing after the initial observation. Condition on the recorded future
executed actions, which were produced by the collection policy/supervisor using
real observations. This is an action-conditioned offline diagnostic, NOT an
evaluation of an executable open-loop plan or counterfactual safety.

Report mean scene MSE, per-scene/policy MSE, absolute-error p95 and included
window counts. Overlapping windows are correlated; scenes are reporting units.
No post-test tuning. Predeclared exploratory research gate: horizon-5 mean
MSE below persistence, absolute-error p95 <=0.1 normalized range (0.2 m), AND
the frozen ridge's prior interval usefulness gate passes. That prior gate is
known to fail; this diagnostic therefore cannot authorize planning. Report the
failure rather than weakening thresholds. TRA-56 stays In Progress because
imagined action selection is not implemented by this slice.

Tests must show recursion against independent arithmetic, future target
invariance, episode boundaries and identical horizon window counts. Persist
input/model/config/source hashes and deterministic compact reports. Physical
execution, OOD confidence and goals reaching remain outside this diagnostic.

## 2026-11-25 portability amendment

Ubuntu CI reproduced that regenerated TRAIN/VALIDATION learner-file hashes can
differ from archived Windows bytes. This diagnostic never loads those partitions
as model inputs or fits; the original model and prior report are independently
SHA-pinned. Check their original seeds/geometry IDs rather than requiring byte
identity of unused records. Full dataset checksum/lifecycle checks, TEST scene
exclusions, environment identity and frozen-model/prior hashes remain enforced.
Raw provenance remains recorded. No consumed observation, fit, threshold or
numerical result is changed or retuned by this identity amendment.
