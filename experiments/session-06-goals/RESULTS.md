# Session 06 — experience-derived goal candidates (TRA-58)

ADR 0008 and `goals.toml` frozen as `1213608` before fitting/evaluation. Learn
PCA2 only from 4,000 current TRAIN range observations (1000–1004). Generate
32 supported candidates per strategy, using seeds 11/22/33/44/55. Random and
repeated-row controls use the same source/budget. Persist the learned space
and candidates before loading 4,000 VALIDATION observations (2000–2004).
No TEST learner file or raw audit log is opened; no new holdout is consumed.

| Seed-mean latent metric | Farthest-point | Random | Repeated |
|---|---:|---:|---:|
| TRAIN p95 nearest-goal distance | 0.14695737 | 0.21390976 | 1.08162810 |
| Minimum pairwise candidate distance | 0.18782656 | 0.00034440 | 0 |
| VALIDATION p95 nearest-goal distance (diagnostic) | 0.14521645 | 0.26689449 | 1.14613341 |

**Limited candidate-generation gate passes.** Every farthest batch has 32
unique codes with exact TRAIN support; repeated batches collapse to one code.
TRAIN p95 distance is 31.30% lower than random and minimum separation is larger.
PCA reconstruction MSE: train 0.01344773 / validation 0.01376778. Two-component
compression can alias physical states. Distances are in learned normalized
sensor space, not metres or physical task success; validation never changes
the gate, dimensions, strategy or candidates.

This delivers a learned goal space and a generator of supported candidates.
It does NOT demonstrate goal reaching, learned skills, competence progress,
useful planning or emergent autotelia. Diversity is an engineered bias and the
support comes from two scripted collection policies on five training scenes.
TRA-59/60 require distinct controlled policy-learning experiments.

Two complete goal runs have identical model/goals/report/manifest bytes.
Source/input/artifact hashes and the original collector lineage are verified.
Archived input root: `experiments/runs/session-02-dataset/`. A current rebuild
with the pinned config/train/validation bytes reproduces models, goals and
metrics; its full collector/goal manifest lineage can differ. The recipe pins
learner bytes independently of that full-manifest lineage.

```powershell
uv run --offline --frozen python -m d4x.goals --dataset experiments/runs/session-02-dataset --output experiments/runs/goals-result
```

Use a new output directory. Synthetic tests verify a known plane, square
coverage, duplicate controls, input rejection, frozen goals under changed
validation, exact replay and corruption rejection. Fixtures now satisfy the
five-scene contract without weakening production checks. Independent review
found no material defects. Sockets/DNS denied; no dependencies or hardware
interfaces added. Integrated checks and CI are recorded in LOG/PR.
