# ADR 0023: progress-selected practice with noisy competence (TRA-55)

Status: proposed; frozen before implementation and measurement. Base: main
43ab57b998cd4608e30214a6bc4c0aadf0f394ca. This is a limited reward-loop
experiment, not a claim that ADR0019's iid batch certificate is an online
selector or that TRA-55 is complete.

## Decision and frozen protocol

Reuse ADR0010's eight pinned sensor goals, GroundEnv, nearest-neighbor inverse
memory, selector, motor draws, constant commands, stopping, true competence and
held-out evaluation unchanged. Independently train progress and uniform with
400 attempts each for seeds 11,22,33,44,55 and four conditions: clean/noisy
crossed with the two selectors. Train scenes 27000--27009 rotate by attempt;
evaluation scenes 27100--27119 are disjoint. Original reserve 100--104 is untouched.
400 attempts exceed the selector's 320 warmup attempts; this small budget limits
power and does not reproduce the previous 800-attempt benchmark.

In noisy conditions *only* the scalar competence supplied to selector.record is
perturbed: clip(true competence + uniform(-0.1,0.1), 0,1), using independent
random.Random domain `d4x-practice-noise-v1:{seed}:{attempt}`. Clean uses true
competence. The same draw is assigned to both strategies at each seed/attempt;
motor draws and scene schedule are likewise paired. Simulator physics, success
stopping, memory inputs, commanded actions and evaluation remain based on true
observations. Thus this tests a designed feedback-noise channel, not noise in
perception, actuator or deployment. Uniform must be invariant to this feedback.
No oracle or held-out feedback enters a chooser.

Primary endpoint is nontrivial held-out success fraction, macro-averaged over
five training seeds, using the same 20 scenes and eight goals per trained model.
For each noise condition calculate paired progress-minus-uniform success. A
predeclared benefit gate requires >=0.05 absolute mean advantage and strictly
positive advantage in >=4 of 5 seeds in *both* conditions. Report failures and
all seed differences; no tuning, confidence or broad generalization claim.
Secondary diagnostics: final error, competence, goal allocation and collision
steps, plus actual progress priorities/choices. Evaluate untrained random
constant policy as reference in both conditions without retraining. Retain
attempt and evaluation rows and frozen models; never overwrite existing evidence.

## Verification and limitations

Test deterministic independent noise, equal budgets and paired schedules, true
scoring, uniform invariance, held-out separation and immutable evaluation. Run
twice with offline socket denial, compare artifact hashes and retain compact
report, manifests and source/protocol hashes. Fixed seeds are designed geometry
samples, not independent real-world populations. The progress score is the
existing empirical competence-window heuristic, not a validated uncertainty
classifier or the paired-prediction certificate. A negative gate cannot prove
that every alternative selection strategy fails. No physical safety, hardware,
general autonomy, or completion of TRA-55 is established.
