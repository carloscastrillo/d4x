# Session 01 — initial ground controls, 2026-11-22

> Review correction: these numbers are preserved historical evidence. The
> initial random policy replayed the scene RNG stream, coupling its first action
> to heading. Use the [reviewed baseline](../session-01-reviewed/RESULTS.md) for
> the corrected comparison. Original numeric artifacts are unchanged.

Issues: TRA-31, TRA-32, TRA-38, TRA-39, TRA-41, TRA-42.
Protocol: [`docs/session-01-plan.md`](../../docs/session-01-plan.md).
Configuration: [`baseline.toml`](../baseline.toml), fixed before the first run.
No policy parameters were tuned after seeing these results.

## Executed evidence

- Python 3.12.10, uv 0.13.5, pytest 9.2.0, ruff 0.17.6, mypy 1.20.2 on Windows.
- `uv sync --locked`: dependency resolution/provisioning succeeded (online setup).
- A fresh `.offline-venv` was created by `uv sync --offline --locked` from the
  local cache. The four checks below also passed inside that environment.
- `uv run --offline --frozen ruff check .`: passed.
- `uv run --offline --frozen ruff format --check .`: passed.
- `uv run --offline --frozen mypy`: no issues in 7 source files.
- `uv run --offline --frozen pytest -q`: 18 passed, 1.17 s in the prepared offline
  environment. Tests execute the full ten-episode benchmark twice with Python
  socket creation, connection and DNS resolution denied. Both artifact sets
  (including manifests and all trajectories) match byte for byte.
- `python -m d4x.experiment --output experiments/runs/session-01-release`: completed
  10 episodes, 5 paired scene seeds, 4,000 transitions, all time-truncated at
  400 steps. Earlier exploratory invocation produced identical summary values.
- Historical/live reconciliation: all 68 dependency sets match; 78-node graph
  with 80 blocking edges is acyclic. Six conventional priority mappings differ;
  live Linear values take precedence. No issues imported or recreated.
- A regression check for partial grid-edge cells failed against the pre-fix
  coverage denominator and passed with the integer cell count. Source restored
  before the final full checks; the default protocol's numerical results did not
  change. Exported source/config and compact artifacts use canonical LF endings
  so Git normalization does not invalidate their hashes.
- Scoped Graphify AST extraction: 52 nodes/90 edges, queried for environment,
  policies and runner; results checked against their source. Graph is local and
  ignored, not an additional runtime dependency.
- [GitHub Actions run 2](https://github.com/carloscastrillo/d4x/actions/runs/45042139491)
  passed on Ubuntu for implementation commit `bd0c5f1`: offline lint, format,
  mypy and pytest after dependency provisioning. [PR #1](https://github.com/carloscastrillo/d4x/pull/1)
  remains open for review; no merge or physical gate acceptance.

## Results (mean ± sample SD across five seeds)

| Metric per episode | Random | Sensor heuristic |
|---|---:|---:|
| Grid coverage fraction | 0.04028 ± 0.02163 | 0.20972 ± 0.04236 |
| Attempted collision steps | 57.2 ± 53.4 | 0 ± 0 |
| Integrated travel, m | 7.0118 ± 1.7803 | 12.8700 ± 2.5826 |
| Synthetic energy, J | 43.4817 ± 1.8047 | 51.6500 ± 2.9799 |

Paired heuristic-minus-random coverage difference: **+0.16944** (16.94 percentage
points). Descriptive 95% Student-t interval: [0.11894, 0.21994], df=4.
Paired energy difference: **+8.16835 synthetic J**, interval [4.91691, 11.41978].
The collision difference interval [-123.51, 9.11] is broad and crosses zero;
these five runs do not establish a general collision reduction or safety rate.

This establishes that the instrumentation detects a meaningful difference
between two controls on this small protocol, with a visible energy cost. It
does **not** test the PRD's learning hypotheses H1–H5. The heuristic is scripted;
zero contacts in five idealized scenes is not a safety guarantee.

## Artifacts and reproduction

[`episodes.csv`](episodes.csv) contains all ten episode rows;
[`summary.json`](summary.json) contains paired seed differences and intervals;
[`manifest.json`](manifest.json) records source/config hashes and all raw artifact
hashes from this Windows run. Full JSONL trajectories and SVG episode views
remain locally in `experiments/runs/session-01-release/` (ignored to avoid committing raw
datasets). Reproduce them in a new directory:

```powershell
uv run --offline --frozen python -m d4x.experiment --config experiments/baseline.toml --output experiments/runs/reproduce-session-01
```

The manifest intentionally omits wall time and output paths. Exact bytes are
checked on the same Python/platform; cross-platform hashes can differ. The raw
artifacts are regenerated from the versioned source, config and seeds.

## Limits and next decision

The same 40 s cap and 60 J allowance apply to both policies; actual energy spent
differs. Do not call this an equal-expenditure comparison. Obstacles are simple,
rays noiseless, start position fixed, dynamics have no inertia/slip, and contact
rolls back the entire outer step. Coverage is a coarse sampled-cell index over
all arena cells, including obstacles. There is no goal success, retained skill,
world model or independent physical safety evidence.

Keep the controls and seeds frozen. Review this baseline before a Gymnasium
adapter (TRA-43) and provenance-bearing train/test transitions (TRA-52). Then
test a small goal-conditioned learner, including uniform goals, progress-based
selection, frozen/reset controls and a noise distractor. Seeds 100–104 remain
reserved and unexecuted. TRA-33 physical FMEA remains open; no gate or epic passes.
