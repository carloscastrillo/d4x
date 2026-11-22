# Reviewed baseline — RNG separation correction

2026-11-22, TRA-31 / TRA-41. Same frozen baseline config and scene seeds 0–4.

Review found that separate `random.Random(seed)` objects replayed the same
stream: the first left-wheel action equalled the initial heading divided by pi.
This coupled the random control to scene generation. It invalidates the claim
of independent streams in the initial baseline. Scene RNG is unchanged; policy
RNG now uses the stable domain `d4x-policy-v1:<seed>`. This is a control-design
correction, not parameter tuning to improve results.

The regression failed on the original code, then passed after this one-line
change. Full checks: 18 tests passed; ruff lint/format and strict mypy passed.
Tests repeat the full experiment with Python sockets denied. The original
`session-01` CSV, summary and manifest remain unchanged; reproduce those with
implementation commit `bd0c5f1`, not the revised policy.

| Mean per episode, five paired seeds | Random (corrected) | Heuristic |
|---|---:|---:|
| Grid coverage | 4.7222% | 20.9722% |
| Contact attempt steps | 14.4 | 0 |
| Travel, m | 7.3341 | 12.8700 |
| Synthetic energy, J | 43.3088 | 51.6500 |

Paired coverage difference: +16.25 percentage points, descriptive Student-t
95% interval [11.7036, 20.7964] percentage points. Contact-attempt difference
interval [-38.80, 10.00] crosses zero. No learning or physical-safety claim.
All 10 episodes ran 400 steps (4,000 transitions). The heuristic is unchanged.

Artifacts: `episodes.csv`, `summary.json`, `manifest.json`; complete raw logs and
SVGs are local in `experiments/runs/session-01-reviewed/`. To regenerate:

```powershell
uv run --offline --frozen python -m d4x.experiment --output experiments/runs/reviewed-reproduction
```

All other limits from the initial report still apply: idealized sensing,
synthetic energy, only five scenes and no learned goals, held-out evaluation or
physical validation. Seeds 100–104 remain reserved and unexecuted.
