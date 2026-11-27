# Memory works; predictive history benefit is unproven

2026-11-25, TRA-54. Protocol committed/published as `8b7a7b2` before fits or
outcomes; [ADR0015](../../docs/adr/0015-bounded-recurrent-episodic-memory.md).
No candidate, quota, feature, split, reservoir parameter or threshold was tuned
against TEST results.

## Functional memory

A32-state fixed recurrent reservoir carries fading context; only its input
normalizer and separate readouts are fitted. A256-record FIFO stores context and
observed next range triples, with deterministic nearest retrieval. Frozen stores
accept inference-state updates but reject new labels. Checkpoints bind schema,
encoder identity, current state/episode cursor, quota and records by canonical
checksum. They are create-only and limited to1MiB on both save/load.

All five study checkpoints restore exact state/recall with256 records. Sizes
220,804--221,337 bytes. Independent tests resume a nonzero cursor and obtain
identical continuation/recall, check FIFO eviction/ties, frozen additions, broken
sequences, overwrite refusal and malformed/checksummed/corrupt/excess-quota files.
Functional persistence is demonstrated; power-loss durability or authenticity
is not. Context snapshots do not contain the ridge readout; models.json does.

## Fresh predictive experiment

Reuse the fixed IMU noise protocol and one rest-calibrated device seed11; collect
new scenes only. TRAIN10scenes21000--21009, VALIDATION5scenes22000--22004,
TEST20scenes23000--23019. Both existing controls,200steps per episode:70episodes,
14,000 sensor packets. Aligned one-step transitions3980/1990/7960; episode starts
and boundaries treated identically for all controls.

Ten inputs contain current observable sensor features plus the next row's actual
executed action, predicting next ranges conditional on that executed action.
Only packet fields/actions enter; audit truth, future sensors and scene/policy
labels do not. Fit normalization/readouts on TRAIN, choose alpha on VALIDATION,
save every model/checkpoint before collecting TEST. Five seeds vary reservoir
weights on the same dataset; they are not independent data replications.

| Model | Mean seed/scene sensor MSE |
|---|---:|
| Persistence | 0.008767721 |
| Current linear | 0.008546855 |
| Reset reservoir, no history | 0.008243939 |
| Recurrent reservoir | 0.008261922 |
| FIFO episodic1NN | 0.094487200 |

**Predictive gate fails.** Recurrence is0.218% worse than the same nonlinear
reservoir reset on every row; it wins in3/5 seeds, below4/5 and5% improvement.
It beats linear/persistence here, but the matched reset control also does, so
that comparison does not establish a history benefit. The small FIFO nearest
predictor is much worse; do not promote it or enlarge its quota after this test.
Per-scene/policy/seed MSE and alpha choices remain in report/raw model evidence.

## Validation and reproduction

```powershell
uv sync --locked
uv run --offline --frozen python -m d4x.memory_experiment --output experiments/runs/memory-run
```

Output must be new. Raw partitions/predictions/calibration/models/checkpoints
remain ignored in runs; compact report/manifest/verification retain hashes and
preserved replay paths. Full study twice with Python sockets/connection/DNS
denied and byte-identical artifacts within the locked platform. Exact checks and
raw counts are recorded in verification.json/LOG.md after final validation.
Source/inputs/lock/geometry/runtime provenance is recorded, not signed.

The matched designs share weights/normalizer and transition rows. Gram/RHS are
computed once per design, then reused across four ridge penalties without
changing selection order or equations. Mapping-based frame decode reuses the
strict observation contract; raw NDJSON still rejects duplicate/nonfinite JSON.

## Acceptance boundary and next question

Functional acceptance requires bounded recurrence/recall, exact persistence,
quotas/corruption guards, offline tests, review and traceability. It does not
require a positive prediction outcome (declared before results). Accept working
memory software only after these checks; do not claim an improved world model,
GRU training, policy learning, skill reuse or planner readiness.

Fixed random hidden weights, one device-noise profile, short single-step
prediction and recency-biased FIFO storage limit this experiment. It does not
rule out trained recurrent models or different memory designs. Any follow-up
needs a fresh protocol/test set rather than tuning to this TEST.
TEST23000--23019 is spent; VALIDATION22000--22004 remains selection-only.
Reserve100--104 and all hardware/physical/failed planning gates remain untouched.
