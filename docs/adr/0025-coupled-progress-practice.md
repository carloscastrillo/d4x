# ADR 0025: isolate progress selection (TRA-55)

Status: proposed; freeze before implementation or outcomes. Base: PR21
f9e8f8f2b8a4bb5c5cd3134a543ed1d6752bf616. This is a finite simulation
experiment, not evidence of physical safety or completion of TRA-55.

Reuse ADR0010's eight pinned goals, clean true competence, simulator, inverse
memory, motor draws, stopping and evaluation. Train progress and uniform for
800 attempts each, with seeds 11,22,33,44,55. Train scenes 28100--28109
rotate by attempt; evaluate frozen models on disjoint 28200--28219. The
first 320 attempts are balanced warmup, leaving 480 attempts per model.
Original reserve 100--104 is untouched. No evaluation data influences training.

For this experiment only, derive one independent uniform draw per seed and
attempt. Both selectors use that draw for balanced warmup and uniform goal
selection; progress uses it also for inverse-CDF weighted selection. After
warmup, map the draw's first 20% to uniform exploration and the remainder to
the weighted distribution, rescaling within each interval. If all priorities
are zero use the same uniform goal as the control. Motor draws and scene
schedule remain identical by seed and attempt. Log the draw, priorities,
uniform counterfactual, selected goal and whether weighting diverted the goal.
The original selector and its historical random stream remain unchanged.

Primary outcome: nontrivial held-out success fraction, paired progress minus
uniform, macro-averaged across the five seeds. A benefit requires mean advantage
at least 0.05 and strictly positive differences in at least four of five seeds;
also require at least one actual weighted diversion after warmup. Report every
difference and diversion count even on failure. Secondary outcomes include
allocation, final error, competence and collisions. This is an empirical gate,
not a confidence interval or proof of generalization; fixed simulated scenes
are not independent real-world populations. No tuning after measurement.

Retain attempts, evaluations, models, report and source/protocol/runtime hashes;
run twice offline and compare bytes. Test coupling, zero-weight fallback,
warmup, true scoring, equal schedules and original behavior. Do not overwrite
prior evidence or alter previous gates.
