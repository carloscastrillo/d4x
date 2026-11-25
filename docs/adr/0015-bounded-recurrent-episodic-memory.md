# ADR 0015: bounded recurrent and episodic memory (TRA-54)

Status: proposed; commit/publish before memory model fits or outcomes.
TRA-53 accepted research baseline unblocks this task; TRA-44/45 provide tested
packet/sensor software, not evidence that memory improves learning. PR10 CI148
passed at d6a1008 before this study. No hardware or planner authority is added.

## Decision and limits

Use a small fixed recurrent reservoir with a separately learned ridge readout
and a bounded episodic nearest-context store. No new dependency, GRU framework,
backpropagation, behavior catalog or claim of learned hidden weights.
[Lukosevicius2012](https://mantas.info/get-publication/?f=Practical_ESN.pdf)
describes fixed recurrent reservoirs and trained readouts. Our norm bound and
parameters below are explicit choices, not a reproduction of that paper's data.

State: h'=(1-leak)h+leak*tanh(Win[1;x]+Wrec*h),32 units,leak0.5.
Normalize Wrec to induced2-norm0.8 (not spectral radius). This gives a0.9
Lipschitz bound in the previous state for equal inputs, and h remains in[-1,1].
Fit input mean/std on TRAIN only (std<1e-12 becomes1). RNG domain is SHA256 of
`d4x-memory-reservoir-v1:<seed>`, first8 bytes as big-endian seed to NumPy.
Draw Win uniform[-1,1] times0.5 first, then dense Wrec uniform[-1,1], scale its
2-norm to0.8. No other reservoir parameter search or washout; reset state to0
at each explicitly new episode and reject broken/duplicate step sequences.

## Functional memory contract

Store up to256(context h,next sensor triple) examples, FIFO eviction and exact
Euclidean nearest retrieval, earliest tie. Only TRAIN labels may enter the
episodic store. Freeze additions before TEST while allowing recurrent state
updates; this is inference state, not online fitting. Context metadata only
controls resets/provenance, never enters numeric features.

Create-only JSON checkpoints include encoder/normalizer, current recurrent state,
episode/sequence cursor, quota, frozen flag and bounded records. Bind encoder
identity and schema version with canonical SHA256, and require caller's expected
encoder ID/capacity/byte limit on load. Limit snapshot reads/writes to1MiB, reject
unknown fields, nonfinite data, wrong shapes/domains, inconsistent cursors,
checksum corruption and excess quotas. No pickle or silent partial recovery.
Create-only writes preserve older checkpoints; interrupted new writes must fail
validation. Power-loss/storage durability and cryptographic authenticity are
not claimed. Exact checkpoint continuation/recall and corruption tests are part
of acceptance, independently of prediction performance.

## Frozen fresh data and feature firewall

Pin the complete prior IMU TOML. Regenerate one200-sample rest calibration for
noise seed11, using the same independent calibration domain and noise model.
Reuse imu.episode with200steps and both existing controls on disjoint new scenes:
TRAIN21000--21009, VALIDATION22000--22004, TEST23000--23019. No prior motion log,
test report, checkpoint, pose/map or audit truth is a learner input.

Read packet channels and executed controls only. Validate masks, dimensions,
units, synchronized timestamps and contiguous frame sequences within episodes.
Each transition uses current frame at step t and next row's executed a_t to
predict next ranges: conditional on actual executed action, not a planner.
Input10 = current ranges/2m(3), raw gyro z(1), raw accel x/y(2), sin/cos of
estimated relative yaw(2), executed next-action wheels(2). No energy/time/scene,
policy label, true yaw/bias, audit value or future sensor is a feature.
Reset frames have no inertial data; start at captured step1. Matched transitions
per episode1--199: TRAIN3980, VALIDATION1990, TEST7960. No cross-episode pairs.

Collect/read TRAIN and VALIDATION first. For each of five reservoir seeds, fit:
(a) current linear readout[1;x], (b) reset reservoir[1;x;h] with zero preceding
state on every row, (c) recurrent reservoir[1;x;h]. Same normalizer and random
weights for(b)/(c); no feedback of targets into recurrent state. Readouts fit
delta ranges by ridge normal equations normalized by row count, intercept
unpenalized. Select alpha independently from[1e-6,1e-4,1e-2,1] using mean scene
MSE on VALIDATION, earliest listed tie; no other search. Predict current ranges
plus delta, clip to[0,1]. Persistence and256-record episodic1NN are controls.

Save all selected models and frozen memory checkpoints BEFORE collecting TEST.
Round-trip checkpoints and verify identical continuation/recall; evaluate with
fresh episode states and no additions. Report per-scene/policy/seed MSE, chosen
alphas, actual snapshot sizes/record counts and all controls. Five seeds vary
reservoir weights on one shared dataset; deterministic baselines are not five
independent data replications. Collection totals70episodes/14,000 sensor rows.

## Scientific gate versus software acceptance

Predictive evidence gate: mean recurrent MSE is>=5% lower than matched reset
reservoir, beats current linear and persistence, and improves over reset in>=4/5
reservoir seeds. Report failure unchanged; do not retune on TEST. This separate
gate does not assert calibrated uncertainty, multi-step consistency, goal skills
or planner readiness. A fixed reservoir is not a fully trained recurrent encoder.

TRA-54 functional acceptance requires real bounded recurrent state, contextual
recall, persistence/continuation, quota/corruption guards, offline replay, tests,
review and traceability. A negative predictive study does not invalidate working
memory software, but prevents claiming a predictive/learning benefit. Do not
close TRA-55/56 or physical gates based on either acceptance decision.

## Evidence

Full study twice with sockets/connection/DNS denied; byte-identical artifacts
within one locked platform. Preserve raw partitions, predictions and checkpoints
under ignored runs; version compact report/manifest/verification and RESULTS in
`experiments/session-13-memory/`. Pin protocol/IMU input/source/lock/runtime and
all artifacts. Never overwrite evidence or existing snapshots. TEST23000--23019
becomes spent; VALIDATION22000--22004 is selection-only. Reserve100--104 untouched.
