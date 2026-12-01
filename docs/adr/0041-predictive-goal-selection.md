# ADR 0041: predictive goal selection on reaching trajectories (TRA-55)

Status: preregistered before implementation or new data, 2026-11-30. Base main `f2b1e24` (full revision in Git history). This is a bounded simulator study, not physical or general uncertainty-discrimination evidence.

## Calibration gate

Use the eight checksum-pinned ADR0010 goals and the existing reaching learner and motor draws. Two independent learner seeds 61400, 61401 train on scenes 61300--61309, and two distinct seeds 61402, 61403 validate on scenes 61310--61319. Each learner uniformly allocates 800 attempts with coupled balanced warmup, then uniform; each attempt commits exactly 20 simulator ticks, including initially achieved goals, and exactly one inverse-memory update. Abort on early simulator exhaustion or changing executed command. Evaluate all observed transitions, including incidents; never discard difficult data. Reserved scenes 100--104 and 28400--28439 are untouched. The two calibration splits and policy splits are disjoint.

Fit a frozen mean next-minus-current normalized range correction for each channel, current range bin [0,1/3), [1/3,2/3), [2/3,1], and each pair of executed wheel sum and difference categories: negative (<-0.25), neutral (inclusive [-0.25,0.25]), positive (>0.25). A cell needs at least 20 training transitions; unsupported cells predict persistence. Clip predictions to [0,1]. Report supported fraction and paired mean squared losses across all validation channel-transitions, persistence versus this frozen prediction. Calibration passes only when supported fraction is at least 80% and relative improvement `(persistence_loss - predictor_loss) / persistence_loss` is strictly positive (zero baseline fails). This is a screening gate, not a statistical generalization claim. If it fails, do not run the policy comparison.

## Policy gate, conditional on calibration passing

Freeze this predictor and compare prediction-selected and uniform arms on the same pinned goals using five independent learner seeds 61000--61004, 800 attempts per arm, rotating scenes 61100--61109. Each arm executes exactly 20 ticks and one memory update per attempt. Reject early exhaustion, unequal budgets, or unequal update counts. Training uses no evaluation observations. Evaluate with the unchanged reaching.evaluate on scenes 61200--61219.

For each completed attempt calculate paired persistence minus predictor mean squared error across its 20 transitions and three channels, divided by max(persistence mean squared error, 1e-12), clipped to [-1,1]. Its goal's priority is the nonnegative mean of its last eight such observed scores; no future data or hidden state is used. Both arms use the ADR0025 coupled random draw by learner seed and index, balancing eight attempts per goal during 64-attempt warmup. Thereafter 20% of draws uniformly explore; on remaining draws prediction selection uses inverse-CDF priorities, with identical uniform fallback when their sum is zero. The uniform arm uses the corresponding rescaled uniform draw. Report every selection, uniform counterfactual, actual diversion, per-goal allocations, incident, steps and updates.

The policy gate requires mean paired held-out nontrivial success advantage >=0.05, positive advantage in at least four of five seeds, and at least one genuine weighted diversion. Report all paired results; no tuning after outcomes. Fixed simulated scenes and small seed count limit interpretation. A gate failure does not close TRA-55.

## Reproducibility

Retain compact data, protocol, source/runtime hashes and two offline byte-identical reruns. Test fixed-horizon behavior, causal scoring and coupling, support and fallback, budget equality, and preservation of original defaults. Report negative outcomes without retroactive selection or physical claims.
