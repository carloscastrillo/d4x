# Session 20: causal in-place turn selection (TRA-56)

The [protocol commit cc1598a](https://github.com/carloscastrillo/d4x/commit/cc1598a72840c29a907da07d086ff852ce369ddf)
was pushed before implementation and outcomes. The planner sees one initial
angular range profile and a goal. It ranks 27 sequences of three bounded
commands by interpolated final-range error, command effort and lexicographic
order. These sequences cover seven nominal terminal yaws. No future sensor
input or simulator truth enters selection. Every choice is fixed before any
candidate realization. The exhaustive audit separately observes all plans.

## Measurements

| Initial profile | Mean absolute goal error (m) | Mean excess error above exhaustive oracle (m) |
|---|---:|---:|
| Stationary | 0.569079 | 0.316532 |
| Legacy 3 rays | 0.316558 | 0.064012 |
| Compact 9 rays | 0.254379 | 0.001832 |
| Raw 17 rays | 0.252566 | 0.000020 |

Compact beats legacy by **19.64%** and wins **12/20** paired scenes, tying the
other eight. The frozen criterion required at least 20% and 12/20 wins, so it
**fails**. No threshold, evaluator or goal was adjusted. The raw 17-ray profile
has lower absolute and excess error. It is a descriptive reference.

The exhaustive oracle's mean error is 0.252546m, and in 40/60 queries its best
plan still leaves more than 0.10m of error. The 10cm count is descriptive. It
reveals a limitation of the discrete in-place action space under these goals.
Each of 20 fresh reset scenes (25000–25019, now spent) contributes three goal
queries. 540 candidate plans executed 1,620 steps without rejection, contact
or translation. The original reserve remains untouched.

## Reproduce

```powershell
uv run --offline --frozen python -m d4x.turn_planning --output experiments/runs/turn-planning
uv run --offline --frozen pytest tests/test_turn_planning.py
```

29 offline tests passed across planning, vision and simulation. They check
a known plan and angle, invalid views/ranges, independent metric aggregation,
create-only output and that choice never occurs after the first oracle step.
Three artifacts match byte for byte across both test runs and the CLI. The
before/after review data and metrics also match. Records include each initial
profile, chosen plans, intermediate predictions, actual readings and oracle
candidates. [Report](report.json), [manifest](manifest.json), [verification](verification.json).

TRA-56 remains In Progress. Applicability is limited to in-place turns and
static ideal range geometry at reset. Translation, recursive state updates,
noise calibration, safety and the prior readiness gate remain open. TRA-57
still depends on broader TRA-56 acceptance.
