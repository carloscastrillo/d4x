# Session 23 — progress-selected practice with feedback noise

Frozen [ADR0023](../../docs/adr/0023-noisy-goal-practice.md), published as
8eb56b3 before implementation or measurements. Five paired training seeds,
400 attempts per learner, 10 train scenes and 20 held-out scenes; only the
selector feedback receives bounded synthetic noise. No sensor or motor noise
claim follows from this experiment. TRA-55 remains In Progress.

| Condition | Progress success | Uniform success | Difference |
|---|---:|---:|---:|
| Clean | 31.39% | 32.15% | -0.76 pp |
| Noisy | 31.39% | 32.15% | -0.76 pp |

Seed differences (percentage points, seeds 11/22/33/44/55): clean +6.33,
-10.76, +1.27, 0, -0.63; noisy +5.70, -10.13, +1.27, 0, -0.63.
The frozen gate fails in both conditions. Five seeds and the limited budget do
not establish that all progress selectors fail. See report.json for full
per-seed, per-goal results and training allocations.

Two final-source executions denied Python socket creation, connection and DNS and
produced identical manifests and all 23 recorded artifact SHA256 hashes. Those
scientific artifacts also match the original runs. Raw files are in ignored
experiments/runs/session-23-final-c and session-23-final-d. The attempt
rows have no condition field: their fixed order is seed, clean then noisy,
progress then uniform, 400 sequential attempts per block. All 20 blocks and
8,000 attempt indices were checked. Uniform's clean/noisy models are identical.

Progress goal allocations differed between clean and noisy runs in 3/5 seeds;
the equal macro means do not imply an invariant progress selector. Both uniform
controls produce identical frozen models. The manifest hashes the final source,
uv.lock, the inputs, and the canonical LF ADR, with portable relative paths.
No earlier evidence is overwritten.

Reproduce from the repository root with a network-denying wrapper around
`python -m d4x.practice_noise --output experiments/runs/NEW_NAME`.
Evaluation uses true simulator ranges and is not physical validation. The
selector is ADR0010's competence heuristic, not ADR0019's iid certificate.
