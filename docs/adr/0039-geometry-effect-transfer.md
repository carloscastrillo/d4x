# ADR 0039: geometry transfer of contextual effects (TRA-61)

Status: frozen before implementation and outcomes, 2026-11-28. Base `c6e7679e32feda1cea8880546bba754b9b70c31a`. Simulation only.

Repeat ADR 0036's full protocol, selectors, six TRAIN-only farthest effect targets, seven RICH options, six ticks, group shuffle seed 6101, tie breaking, commitment before any TEST replay, separate selected and seven-option audit replays, metrics, incident definition, offline double replay and output hashes. Retain identical physics, safety supervisor, range normalization, interaction and selection budgets. No pose, geometry, goal labels or TEST outcomes enter selectors. No threshold tuning.

Use 20 fresh TRAIN seeds 60000--60019 in the default 6.0 m square arena and 40 independent TEST seeds 60100--60139 in one fixed 8.0 m square arena. These seeds have no prior protocol allocation in the repository. Reserves 100--104 and 28400--28439 are excluded. Every TEST condition sees the same reset and target set; all seven options are available. The only distribution change is arena size, which also affects natural scene generation.

Primary gate: contextual mean error at least 10% below blind, strictly better mean error in at least 32 of 40 paired scenes, no more chosen incidents than blind, and shuffled control does not meet both 10% and 32-win error criteria. Zero blind mean makes the gate fail. The decision and all methods are fixed before observing held-out effects.

Record separate simulator executions and steps, chosen incident counts, per-target errors and success, scene wins/losses/ties and the full seven-option auditor evidence. Preserve two socket/DNS-denied raw replays under ignored runs until review; commit compact report, manifest, results, focused tests and LOG. Reproduce without changing the original ADR 0036 defaults. Scope is this geometry shift and simulator configuration alone: no learned policy, general transfer, physical safety or hardware claim.
