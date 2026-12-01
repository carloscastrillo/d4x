# TRA-63: two-tick exploration burst

2026-12-01. ADR 0052 was published at `c8aa4a74f1667fd9033a895653c5fc4b8440f078` before implementation or outcomes. Base `4317a9d1085726d22066601d101eb1c5b88f1613`. No retuning was performed.

The frozen gate **fails for both curricula** because the calibrated arm has contact steps, although both attain 4/5 active seeds and exceed 90% sensory-response coverage. Contacts are simulator collision steps, not physical measurements. Identical counts in the zero control do not establish that the perturbation caused them or that paths were identical.

| Curriculum | Active seeds | Calibrated coverage | Matched-sigma full coverage | Fixed 0.2 full coverage | Calibrated contacts | Zero contacts |
|---|---:|---:|---:|---:|---:|---:|
| Progress | 4/5 | 100% | 78% | 13% | 41 | 41 |
| Uniform | 4/5 | 98% | 73% | 12% | 76 | 76 |

Across 100 evaluation queries per curriculum, the burst changed 160 proposed and 160 supervisor-applied ticks; matched full changed 1,600 and 1,600. The fixed comparator changed 2,000 of each. Of 2,000 ticks per curriculum, 1,840 proposals were unchanged: 40 first-two ticks from 20 inactive-seed queries and 1,800 later ticks using the base command. Matched-full contacts were 41 and 79; fixed contacts 67 and 75, respectively. All arms ran separately for 20 ticks, even when selected sigma was zero. Selected sigmas by seeds 11,22,33,44,55 were progress `[0.01,0.01,0.01,0.05,0]` and uniform `[0.05,0.01,0.05,0.01,0]`. Full per-seed radii, responses, goal errors, energy and contacts are in `report.json`; candidate calibration scores are in `calibration.json`.

After replacing duplicated helpers with the original implementations, two independently trained complete runs with socket creation, connection and DNS denied produced all 16 artifacts byte-identically. All 15 non-manifest artifacts also match the earlier runs; manifest metadata changes reflect the final source and canonical LF protocol bytes. The earlier Windows CRLF source hash and final LF source hash are recorded in verification.json. `verification.json` contains their SHA-256 values; `manifest.json` pins runtime, scenes, inputs and consumed source. Raw traces and models are ignored under `experiments/runs/session-34-burst-canonical-1` and `experiments/runs/session-34-burst-canonical-2`. To replay in the locked Windows environment, use new output directories:

```powershell
$env:PYTHONPATH='.'
& ../d4x/.venv/Scripts/python.exe experiments/session-34-exploration-burst/offline_replay.py experiments/runs/burst-new-1
& ../d4x/.venv/Scripts/python.exe experiments/session-34-exploration-burst/offline_replay.py experiments/runs/burst-new-2
```

Focused tests: `python -m pytest tests/test_exploration_burst.py tests/test_exploration.py -q -k 'not full_calibrated'`: 11 passed, 1 deselected. Ruff check and format on new Python files passed; configured mypy passed 99 files. The excluded session-10 full replay is separate from the two actual new offline replays above.

Coverage is a bounded final sensory-response metric, not a trajectory or safety guarantee; exchangeability is assumed, not established by fixed scenes. No learning benefit, physical safety or hardware conclusion follows. TRA-63 remains open. Evaluation seeds 64500–64519 are spent; reserved 100–104 and 28400–28439 remain untouched.
