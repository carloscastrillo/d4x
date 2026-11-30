# ADR 0042 — Experience command bank pilot

Protocol published as `6d33a01` before implementation and outcomes; code frozen at
`3911b2d`. The two full Python socket/connection/DNS-denied replays `adr0042-replay-c`
and `adr0042-replay-d` matched all 10 files byte for byte. Raw artifacts are retained
under ignored `experiments/runs/` through review. `manifest.json` records hashes of
all source, protocol, lock, goal input, runtime and raw artifacts; source hashes match
the canonical Git blobs of `3911b2d` (LF normalization).

The seven commands were the first eligible post-warmup learner retrievals, at attempts
320, 321, 322, 324, 325, 326, 327; their commands and provenance are in `bank.json`.
The common six TRAIN-derived target vectors and pool indices are in `targets.json`.
The independently committed choices SHA-256 is in `commitment.json`.

| Selector | Experience mean error | RICH mean error | Experience success / 120 | RICH success / 120 |
|---|---:|---:|---:|---:|
| Pooled | 0.613337 | 0.747612 | 0 | 1 |
| Contextual | 0.566831 | 0.536620 | 5 | 6 |
| Shuffled context | 0.686969 | 0.691857 | 1 | 4 |

The experience contextual error is 5.63% higher, with 6 wins, 14 losses and 0 ties
across 20 scenes. Both contextual arms have zero selected incidents, so the frozen
10% improvement and 16/20 win gate **fails**. Each selector and repertoire had 120
selected runs and 720 steps. Independent TEST audits had 140 runs, 840 steps and
zero incidents per repertoire. Energy totals, per-target errors, scene means and
all control metrics are in `report.json`; energy is an uncalibrated simulator proxy.

Reproduce from the repository root with the locked Python 3.12 environment, choosing
new output directories each time:

```powershell
$env:PYTHONPATH = '.'
../d4x/.venv/Scripts/python.exe experiments/session-29-experience-bank/offline_replay.py experiments/runs/new-replay-a
../d4x/.venv/Scripts/python.exe experiments/session-29-experience-bank/offline_replay.py experiments/runs/new-replay-b
```

Validation: focused tests 6 passed, whole-repository Ruff check passed and strict
mypy passed (82 files). Whole-tree Ruff format check reports a pre-existing missing
final newline in `experiments/session-28-geometry-transfer/offline_replay.py`;
changed files pass formatting. No prior file was changed to hide this failure.

This is one learner and a fixed six-tick simulator distribution. A negative pilot
is not proof that learned repertoires cannot transfer; it establishes neither useful
learned skills nor physical safety. TRA-61 remains open, and TRA-62 stays blocked.
