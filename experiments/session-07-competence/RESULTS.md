# Session 07 — competence progress selector (TRA-59)

ADR 0009 and recipe frozen as `3942889` before outcomes. A goal-ID selector
stores forty bounded competence scores per goal, compares two twenty-score
windows, discounts their difference by an empirical variance penalty, and
retains uniform exploration. The penalty is a heuristic, not a statistical
confidence bound or guarantee against adaptive noise. Negative progress is
not prioritized; recovery from forgetting is not solved.

The controlled benchmark has six mathematical arms, 800 attempts, five seeds,
and outcome streams paired by seed/arm/visit. They are fixtures, not scripted
robot behaviors. Compare progress, uniform and error-seeking strategies with
identical forced initialization and attempt budgets.

| Seed-mean synthetic metric | Progress | Uniform | Error-seeking |
|---|---:|---:|---:|
| Final competence of the two increasing arms | 0.90250 | 0.49975 | 0.56125 |
| Fraction of attempts spent on independent noise | 0.07175 | 0.16425 | 0.15725 |

The limited gate passes: competence advantage +0.40275 exceeds 0.1 and noise
allocation is 0.09250 lower than uniform, below its allowed +0.05 margin.
No tuning follows the benchmark. This verifies the selector under known
curves; it does NOT demonstrate learned Dax skills, physical goal reaching,
noisy-TV immunity or emergent autotelia. TRA-60 must evaluate an actual policy.

Independent tests check score arithmetic/variance, flat/decreasing/noisy cases,
bounded memory, balanced warm-up, seeded replay and invalid feedback. Full
suite: 86 passed (29.02 s), ruff lint/format and strict mypy pass (23 files).
Independent correctness review found no material defects; four cleanup angles
found no justified additional changes. A transient Windows DLL lock during
an earlier mypy invocation cleared on retry; final mypy succeeds.

Two complete benchmark runs match all three artifact bytes with sockets/DNS
denied. Compact report/manifest are here. `attempts.jsonl` in the manifest is
the full ignored run log at `experiments/runs/session-07-competence-a/`, not
a missing compact artifact. It contains all 12,000 attempts across strategies
and seeds. Source/config/artifact hashes and runtime/platform are recorded.

```powershell
uv run --offline --frozen python -m d4x.competence --output experiments/runs/competence-run
```

Use a new output directory. No dataset/holdout or hardware was consumed;
reserved seeds 100–104 remain unused. Exact replay is tested within one
Python/platform. Goal representations and actuator safety remain independent
of this feedback-only software contract.
