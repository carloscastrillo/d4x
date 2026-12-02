# Session 36 — preventive advance limit (TRA-63)

ADR 0056 was published at `832228b19cd737b8f0b8168616b173e409566158`; passing source and tests were published at `5c9ca9c3e0ce3c1dabc3a86c62e7cff1a9e3b33d` before held-out results. No threshold tuning or fresh training. The fixed 0.18 m trigger uses only the existing three ranges and cancels positive center translation, preserving wheel differential and the existing supervisor. Each intervention is a forward-translation abstention, though a turn may remain.

The matched block has 20 scenes x eight pinned goals x five original progress models = 800 episodes per arm. Ten initially achieved episodes per arm were excluded from success; contact denominator is all 800 in each arm. Success requires contact-free arrival and 200 ms zero hold in tolerance.

| Measure | Baseline | Guarded |
|---|---:|---:|
| Contact episodes / 800 | 64 | 13 |
| Contact ticks | 488 | 138 |
| Stable successes / 790 | 291 (36.84%) | 297 (37.59%) |
| Intervened episodes | 0 | 60 |
| Intervention / forward-abstention ticks | 0 | 448 |
| Unexpected supervisor stop, failed zero, hold motion | 0 each | 0 each |

The preregistered gate passes: 79.6875% relative reduction in contact episodes, with success improving by 0.7595 percentage points rather than losing more than two points, and no recorded supervisor/hold violations. Across the 800 matched pairs, 51 baseline contact episodes were resolved and zero were introduced; nine stable successes were gained and three lost. Scene 65108 accounts for the three lost successes. Contacts remain in 13 guarded episodes, all in scenes with no interventions for those pairs; the three rays do not cover the whole disk. Per-seed and per-scene counts are in `report.json`. Energy and contacts are simulated quantities.

The five regenerated progress model hashes match the session-08 manifest. Two separate create-only runs deny Python socket creation, connect, connect_ex and DNS; all seven canonical output hashes match. Raw episodes and models remain ignored in `experiments/runs/session36-preventive-1` and `experiments/runs/session36-preventive-2`; `verification.json` records hashes, runtime and source provenance. The first development test used a scene that never triggered the guard and failed; it was corrected to a separate known development scene, before the held-out block. Focused tests then passed 13/13, Ruff lint and format passed, and mypy passed 109 source files.

```powershell
../d4x/.venv/Scripts/python.exe -m d4x.preventive_advance experiments/runs/session36-preventive-1
../d4x/.venv/Scripts/python.exe -m d4x.preventive_advance experiments/runs/session36-preventive-2
../d4x/.venv/Scripts/python.exe -m pytest tests/test_preventive_advance.py tests/test_supervised_reaching.py tests/test_operator_rearm.py tests/test_watchdog.py -q
../d4x/.venv/Scripts/python.exe -m ruff check d4x/preventive_advance.py d4x/supervised_reaching.py tests/test_preventive_advance.py
../d4x/.venv/Scripts/python.exe -m ruff format --check d4x/preventive_advance.py d4x/supervised_reaching.py tests/test_preventive_advance.py
../d4x/.venv/Scripts/python.exe -m mypy
```

Use new output directories for reproduction. Deterministic logical simulation, ideal rays and this fixed cohort do not establish physical braking, real-time guarantees, obstacle coverage or hardware safety. The guard is not a replacement for an independent supervisor and does not establish that exploration noise is safe.
