# Session 05 — one preceding observation/action

2026-11-24, TRA-53 (In Progress), PR #3 continuation. [ADR 0005](../../docs/adr/0005-one-step-history.md),
parameters and data recipe committed as `ee4615f` before fresh collection,
history fits or new calibration/evaluation outcomes. No post-test tuning.

## Matched comparison

Original train 1000–1004 and selection 2000–2004 remain fixed. Add one preceding
observation's three normalized ranges and its two executed actions to current
ranges/current executed actions. This is 100 ms of finite history, not a
recurrent/episodic architecture. No pose, map, time, energy or identity feature.
Never use the preceding transition's next observation as extra history: it is
already the current observation. Episode IDs align records, not model inputs.

Omit each episode's first transition from every predictor, including frozen
controls. Matched train/selection: 3,990 transitions each (10 omitted each).
Fresh calibration 6000–6019 and evaluation 7000–7019: 15,960 transitions each
(40 omitted each). These new scene IDs/seeds exclude both original data and
the SHA-pinned session-04 manifest. Same environment and original training
records checked. No windows cross episodes, scenes or partitions.

Controls: persistence, original frozen ridge/no-action, newly fitted matched
current-only ridge, and duplicated-current-input ridge. The duplicate control
has equal nominal feature count, not equal effective rank. Fit normalization
and weights only on matched train rows; select each new alpha only on matched
original validation. Chosen alphas: current 0.001, history 0.001, duplicate 0.1.
Original ridge 0.001 / no-action 0.1 remain unchanged. Selected point models
are persisted before loading calibration features; radii before evaluation.

Intervals retain the complete-scene maximum absolute error, finite-sample 19th
order statistic from 20 calibration scenes at alpha=0.1, and [0,1] support
intersection. Exchangeability of whole scene blocks remains an assumption.

## Fresh evaluation: 20 scenes, identical rows for every model

| Predictor | Mean scene MSE | Completely covered scenes | Mean interval width / support |
|---|---:|---:|---:|
| Persistence | 0.01943467 | 17/20 (85%) | 92.80% |
| Frozen ridge with actions | 0.01716381 | 19/20 (95%) | 95.17% |
| Frozen ridge without actions | 0.01853946 | 19/20 (95%) | 93.33% |
| Matched current-only ridge | 0.01716942 | 19/20 (95%) | 95.16% |
| One-step history ridge | 0.01892938 | 17/20 (85%) | 94.49% |
| Duplicated-current ridge | 0.01728204 | 19/20 (95%) | 92.65% |
| Full-support interval control | N/A | 20/20 (100%) | 100% |

**The history criterion fails.** History improves MSE in 14/20 scenes, but its
mean error is **10.25% worse** than matched current-only ridge, not the required
5% reduction. It is also worse than the duplicate-current control. The paired
mean difference (history minus current) is +0.00175996. Larger regressions in
the six remaining scenes outweigh smaller improvements; counting wins alone
would misrepresent the result. Per-scene differences are retained in `report.json`.
These are descriptive outcomes, not a significance or causal-memory claim.

Predeclared policy strata also differ:

| Mean scene MSE by collection policy | Current only | History |
|---|---:|---:|
| Heuristic | 0.02556062 | 0.03006920 |
| Random | 0.00877822 | 0.00778956 |

**All six predictors fail the interval usefulness gate** (observed complete-scene
coverage >=90% AND mean width <=50%). History also misses nominal 90% observed
scene coverage. Wide intervals and teacher-forced one-step tests do not support
planning confidence. Do not compare this table directly with sessions 03/04 as
if their scenes or retained rows were identical.

## Reproducibility and checks

- 56 tests passed in 60.27 s after cleanup; ruff lint/format and strict mypy pass.
- Independent interleaved-episode inputs check exact past values, normalization,
  matched targets and broken-chain rejection. A synthetic hidden-history task
  recovers held-out targets while current-only/duplicate controls cannot; future
  targets cannot affect predictions and missing history is rejected.
- Full history pipeline tests match counts, restore the exported model, repeat
  all artifact bytes and reject previously evaluated scenes/wrong exclusion SHA.
  Tests and full experiments ran with Python socket/DNS access denied.
- Two full final-source experiment runs have byte-identical point models,
  calibration, report and manifest. Cleanup preserves every numeric outcome.
  The original session-04 numerical report also reproduces exactly with current
  code. Historical artifacts are preserved.
- Independent code review found no material defects. Simplify identified the
  duplicated candidate-selection block; PCA/history now share that procedure.
- Full raw data: `experiments/runs/session-05-data/`, 45 scenes / 90 episodes /
  36,000 transitions, 197 files / 53,044,154 bytes. Five train scenes are reused;
  40 calibration/evaluation scenes are new. Compact `fresh-data-manifest.json`
  is a COPY whose relative paths refer to that raw root, not this directory.
- Models, selected alphas, calibration scores/radii, scene/policy metrics,
  source/protocol/data hashes and excluded/included counts are versioned here.
  Collector lineage and final predictor-source hashes are recorded separately.

```powershell
uv sync --locked
uv run --offline --frozen python -m d4x.dataset build --config experiments/dataset.toml --output experiments/runs/original-rebuilt
uv run --offline --frozen python -m d4x.dataset build --config experiments/history-data.toml --output experiments/runs/history-data
uv run --offline --frozen python -m d4x.calibration --original experiments/runs/original-rebuilt --fresh experiments/runs/history-data --protocol experiments/history.toml --output experiments/runs/history-result
```

Use new output directories. No new dependencies. Exact replay is verified
within one Python/platform; cross-platform bitwise identity is not promised.

## Decision and limits

Keep matched current-only/frozen ridge as research controls. This experiment
does not justify advancing this history variant to planning or assuming a
larger recurrent model will fix it. Training-scene diversity, outlier errors,
model capacity and sensor ambiguity remain possible explanations, not proven
causes. A future learning-curve/tail-error study needs a new frozen protocol
and untouched evaluation scenes; do not tune against 7000–7019, now spent.

TRA-53 remains In Progress, TRA-54 remains dependent, and no downstream or
physical gate closes. No OOD confidence, uncertainty-type separation,
multi-step rollout, autonomous-goal or physical-safety evidence is established.
Reserved seeds 100–104 remain unused.
