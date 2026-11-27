# Session 08 — bounded sensor goal practice (TRA-60)

ADR 0010 and recipe were frozen in `9b9e13b43b1a3e175d020d9cb328076252ea98fa`
before the first simulator benchmark. The benchmark started only after TRA-59
acceptance. No retuning.
Eight pinned experience-derived goals, five training seeds, two learners with
800 attempts each on five training geometries. The inverse memory learns
continuous constant wheel commands from initial/achieved sensor triples;
it does not use a catalog of behaviors, pose, map or scene-ID features.

Each frozen policy is evaluated on 20 unseen scenes x eight goals x five
training seeds, at most 20 steps, stopping on the same success rule. Primary
success means max normalized sensor error <=0.1. All 160 scene-goal pairs per
training seed were nontrivial at reset (zero initially achieved exclusions).
The three-range target is sensory: it does not identify a physical position.

| Frozen evaluation | Success | Mean final max error | Mean dense improvement |
|---|---:|---:|---:|
| Untrained random constant, checkpoint 0 | 10.750% | 0.56672 | 0.21047 |
| Existing RandomPolicy | 10.250% | 0.55563 | 0.21683 |
| Existing heuristic | 5.000% | 0.64720 | 0.07777 |
| Trained progress, checkpoint 800 | 28.500% | 0.34962 | 0.47990 |
| Trained uniform, checkpoint 800 | 28.875% | 0.34594 | 0.48291 |

The preregistered sensor-reaching gate passes. Progress exceeds untrained by
17.75 percentage points, RandomPolicy by 18.25 and heuristic by 23.50, all
above the required ten points. It improves on untrained in five of five seeds.
Uniform is slightly better on the aggregate; this experiment demonstrates
improved sensor reaching after practice, without evidence that progress
selection outperforms uniform selection in this setting.

| Training seed | Untrained success | Progress success | Uniform success |
|---|---:|---:|---:|
| 11 | 13.125% | 21.875% | 25.000% |
| 22 | 13.750% | 29.375% | 25.625% |
| 33 | 8.125% | 27.500% | 31.250% |
| 44 | 8.125% | 30.000% | 31.250% |
| 55 | 10.625% | 33.750% | 31.250% |

Each model contains exactly 800 executed examples; selector history remains
bounded by TRA-59. Attempt allocation, per-goal/per-seed success, errors,
steps and collisions are in `report.json`. Full logs include all 8,000 training
attempts and 4,000 evaluation attempts, including every executed step; ten
frozen model exports contain only sensor triples and executed parameters.
There were no initially achieved training attempts. The independent GroundEnv
supervisor remains active for every step. Collision counts are simulator
measurements, not a claim of physical safety or collision-free motion.

Twelve TRA-60 tests passed in 50.62 seconds with socket creation, connections
and DNS denied by the suite. The full two-run replay was repeated with a
persistent ignored evidence directory (one test passed in 48.63 seconds).
All 14 artifacts per run match byte-for-byte, including reports, models,
complete attempt/evaluation logs and manifest. Ruff lint/format and strict
mypy pass for the two new Python files. Repository-wide final checks are
reported separately by the integrating agent: 98 passed (73.19 s), lint/format
and strict mypy pass (25 files). Independent correctness review approves; four
cleanup angles found no justified additional changes in the frozen method.

Compact report, manifest and `verification.json` are versioned here. Manifest
raw-artifact entries refer to the ignored directories recorded in verification,
not missing compact files. Each full run is approximately 56 MB. The manifest
pins protocol, selected goal bytes, source files, Python/NumPy/platform and
scene identities. Frozen memories cannot accept updates during evaluation.

```powershell
uv run --offline --frozen python -m d4x.reaching --output experiments/runs/my-reaching-run
uv run --offline --frozen pytest tests/test_reaching.py
```

Use new output directories. Exact replay applies within this Python/platform;
the tests do not demonstrate a hardware air gap. Constant motor primitives,
three-range state aliasing, only five training geometries and the absence of
physical validation limit the result. There is no world-model planning,
emergent autotelia, general navigation or physical robot capability claim.
