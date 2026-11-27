# Unlabeled effect repertoire: negative transfer result

2026-11-25, TRA-61. Protocol frozen and published as `04a4446` before outcomes;
[ADR 0011](../../docs/adr/0011-unlabeled-effect-repertoire.md). No thresholds,
descriptor, candidates, seeds or budgets were changed after evaluation.

## Method and results

Regenerated only TRA-60 TRAIN: 800 attempts x five seeds x two curricula on
five geometries. No prior evaluation log, checkpoint or report is an input.
Selected 16 options from each dataset by farthest-point sampling (FPS), random
sampling and a repeated-option control, using only three normalized sensor
changes. Each option preserves its observed continuous wheel parameters and
duration. Goal labels and competence do not enter selection. All 30 repertoires
were exported before evaluation on new scenes 17000--17019.

A common independent reference contains 32 random commands/durations per scene.
Coverage is mean scene p95 Euclidean distance from reference effects to actual
executed option effects (lower is better). Transfer requires maximum per-sensor
effect error <=0.15. Aggregate scenes within each seed, then average five seeds.

| Training source | Selection | Coverage distance | Transfer |
|---|---|---:|---:|
| Progress | FPS | 0.367993 | 8.5625% |
| Progress | Random | 0.325105 | 11.1875% |
| Progress | Repeated | 1.000857 | 8.0000% |
| Uniform | FPS | 0.415159 | 7.5000% |
| Uniform | Random | 0.337086 | 9.4375% |
| Uniform | Repeated | 1.029542 | 4.0000% |

**Gate fails for both sources.** FPS coverage is 13.19% / 23.16% worse than
random and improves in only 1/5 training seeds per source, below the required
10% reduction and 4/5 wins. Its 8.56% / 7.5% transfer is below 50%.
The repeated control collapses to one executed descriptor in every scene;
selected options reproduce their training effects exactly in the same scene.
Extraction/replay works; diverse TRAIN effects do not establish reusable skills.

Actual interaction differs despite the common 16-option/20-step upper budget.
Progress FPS/random use 6,076/5,760 evaluation steps per seed; uniform uses
6,116/5,728. FPS contact-step means are 177/124.2 for progress/uniform versus
79.4/79.8 for random. These are repeated blocked simulator contact attempts,
not counts of physical impacts. Energy in report.json is a synthetic proxy;
no efficiency, physical safety or equal-consumed-step claim is supported.

## Evidence and reproduction

```powershell
uv sync --locked
uv run --offline --frozen python -m d4x.discovery --output experiments/runs/discovery-run
```

Output must be new. Raw training (8,000 attempts), independent reference (640
executions), evaluation (9,600 executions), repertoires, report and manifest are
six artifacts, approximately 90 MB per run. Full traces remain ignored under
`experiments/runs/`; `verification.json` records the preserved final replay paths
and SHA-256 hashes. Compact report/manifest are copied without modifying numbers.
Source/input/runtime lineage is recorded, not signed; byte identity is checked
within one platform, not promised across operating systems.

Tests deny Python socket creation/connection/DNS, exercise the complete frozen
protocol twice, verify all bytes and manifest hashes, descriptor arithmetic,
duration, provenance/input guards, collapse and exclusion of previous evaluation.
Exact executed check results are in `verification.json` and `LOG.md`.

## Decision and limitations

TRA-61 remains In Progress and TRA-62 remains blocked. Do not promote these
options to a reusable repertoire merely because they have different TRAIN
descriptors. Open-loop commands do not condition on new sensor context; the
same command can produce a different delta under another heading/obstacle
configuration. This is a plausible explanation, not an isolated causal result.

The three chosen sensors, old goal-conditioned practice distribution, constant
command family and only five training geometries constrain the result. No DIAYN,
MAP-Elites, latent-policy learning, general skill discovery, physical position,
emergent autotelia or physical-safety validation is claimed. A future transfer
method needs a fresh frozen protocol and new evaluation scenes; 17000--17019 is
now spent. Reserve 100--104 remains untouched. Separately unblocked TRA-63 can
test calibration of stochastic exploration without assuming these options work.
