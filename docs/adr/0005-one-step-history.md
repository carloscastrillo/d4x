# ADR 0005 — One preceding transition as predictive information

2026-11-24, TRA-53 continuation. Freeze this protocol before collecting the
new scenes or fitting/evaluating history candidates. TRA-54 remains blocked;
this is a finite-history diagnostic, not recurrent or episodic memory.

## Question and minimal comparison

Does adding the immediately preceding observation/action improve one-step
sensor prediction over the current-observation model? Reuse quadratic ridge,
the original train scenes 1000–1004 and selection scenes 2000–2004, and the
same alpha grid. No neural dependency, new simulator feature or policy change.

For each episode omit its first transition from ALL compared models: it has no
predecessor. Match remaining targets, scenes and transitions exactly. History
features are the three ranges observed at t-1 and the two executed wheel actions
at t-1, in addition to current ranges and the current executed action. The
previous next_observation equals the current observation and is NOT an extra
history feature. Never carry history across episode resets or scene boundaries.
This is 100 ms of history at dt=0.1 s; history length is not tuned.

Compare persistence, frozen original ridge/no-action models, a newly fitted
current-only ridge on matched training rows, a history ridge, and a control
with current ranges/actions duplicated in the history slots. Each new ridge
selects alpha separately using original validation only. The duplicate control
matches nominal feature dimension, NOT effective rank or degrees of freedom;
this comparison is predictive evidence, not an isolated causal effect of memory.
All normalization/fit statistics come only from matched training transitions.

## Fresh data and frozen evaluation

`history-data.toml`: original train, new calibration 6000–6019 (recipe's
validation split is CALIBRATION ONLY), new test 7000–7019. Exclude both original
data scene IDs/seeds and the SHA-pinned session-04 manifest's IDs/seeds. Verify
environment and original training-record identity. Reserved 100–104 stay unused.
The original dataset content and original point-model artifact remain SHA-pinned.

Persist all selected point models before loading calibration features, then
persist scene-block radii before loading evaluation features. Use the same
scene-max conformal method (20 calibration scenes, alpha=0.1, 19th order
statistic) and width/coverage usefulness gate as ADR 0004. Compare all models
on the matched rows; do not compare their MSE directly with earlier unmatched
tables as though workloads were identical. Report excluded and included counts.

Primary exploratory history criterion, fixed before outcomes: mean test scene
MSE at least 5% below matched current-only ridge, strictly lower MSE in at
least 70% of test scenes (14/20), AND mean MSE below the duplicate-current
control. Report paired per-scene differences and mean differences, plus policy
strata. No test-driven tuning or dimension/model promotion. The existing
interval gate remains observed whole-scene coverage >=90% AND width <=50%.

## Decision boundary and limits

Report all outcomes, including failure of either criterion. A better one-step
point predictor does not establish useful confidence, multi-step planning,
recurrent memory, autonomous goals or physical safety. Scene exchangeability
is assumed. Partial observability is a hypothesis, not a conclusion forced by
the earlier PCA result. Even a successful history comparison leaves TRA-53
In Progress pending review and broader acceptance; no downstream task is closed.
