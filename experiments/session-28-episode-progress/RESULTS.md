# Session 28: predictive progress in moving episodes

TRA-55; ADR 0037 was pushed at `003ddd7` before implementation, training or test outcomes, on base main `60c83d8a4df9c7ec9ce9218521e49f2300a93d75`. This new dynamic test is separate from session 27's fixed-state result.

The frozen gate **failed**: persistence MSE 0.004625252874089004; trained MSE 0.0045256699380831125; relative improvement **2.153%**, below 5%. Mean paired episode gain was 0.00009958293600589131 and one-sided lower bound 0.00005654879621465694 (>0). Identity lower bound was 0 and reverse lower bound -0.00014261707579712568. These two checks are diagnostics, not calibrated false-positive rates. Report contains all frozen deltas and bound width.

The predictors score the same fixed commands and observed transitions; they do not control the agent. The certificate assumes iid episodes conditional on training. Deterministic distinct seed blocks and domain-separated pseudorandom streams enable replay but do not establish statistical independence or literal random sampling; inference is conditional on that modeling assumption. The sample unit is an entire six-step episode, not individual correlated ticks. No ideal range or noise realization is supplied to fit or certificate.

All 1,536 training and 49,152 test actions were accepted, with zero collisions or early ends; 256 training and 8,192 test episodes ended at the expected sixth-step time limit. The preregistered hold-last-observation rule for a premature end was therefore unused. Search of source and protocol text found no previous use of the planned seed blocks; numerical occurrences in derived JSON were not treated as evidence of seed use.

Reproduce from this checkout with the project's locked environment, offline:

```powershell
C:/Users/carca/OneDrive/DESARROLLO/d4x/.venv/Scripts/python.exe -m d4x.episode_progress --output experiments/runs/episode-progress-a
C:/Users/carca/OneDrive/DESARROLLO/d4x/.venv/Scripts/python.exe -m d4x.episode_progress --output experiments/runs/episode-progress-b
```

Both retained local replay directories contain byte-identical `report.json` SHA256 `7c4544b363b07ef20e7d0c522d23c7fb4b881df89139e6e457f4b165aa82c402`; the tracked copy is `report.json`. On the execution checkout, SHA256 source `d4x/episode_progress.py`: `97f66e090a5270e973534f3bc2f5b73b84ed4593ebd6f8b4325a32bb7a3d5c96`; ADR0037: `f39bbbfd3ad9f3f8945dedbf9738aad49dbb25b5a2cb43fa389cc9cf8618c056`; `uv.lock`: `3faf7ad1a69fec4908e33c5c28672dbd0461cb2a45540b833181738e8e640d38`. File hashes reflect checkout line endings. Focused pytest: 14 passed; Ruff and mypy passed. No operational goal-selection, skill, hardware or physical safety conclusion follows; TRA-55 remains open.
