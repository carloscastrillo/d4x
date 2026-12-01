# TRA-61: two-command sequence study

Protocol: [ADR 0054](../../docs/adr/0054-tra61-two-command-sequences.md), frozen and published at `2746ce8a8536b6e462b1cab9920490e0e96d608a` before implementation and outcomes. The gate **failed**.

| Metric | Repeated | Composed |
| --- | ---: | ---: |
| Mean held-out effect-target error | 0.569126 | 0.603164 |
| Selected incidents | 0 / 120 | 0 / 120 |
| Audit incidents | 0 / 140 | 0 / 140 |
| Selected simulator ticks | 720 | 720 |
| Audit simulator ticks | 840 | 840 |
| Selected energy (simulated J) | 95.779569 | 82.604519 |
| Audit energy (simulated J) | 91.769719 | 91.769719 |

Relative improvement was -5.98% (composed error was higher), with 5 wins, 15 losses, and no ties across 20 paired scenes. The required >=10% improvement and >=16 wins both failed; zero selected incidents in each arm passed. Both arms trained seven candidates on the same 20 TRAIN scenes, 140 rollouts and 840 ticks each; all evaluated options used six ticks. The six common targets were selected from pooled TRAIN effects. Combining the arms affects which targets are selected, so these results depend on that fixed target distribution and cannot be generalized to natural task frequencies.

Both primitives in each composite were individually executed by the learner; the composite itself was assembled prospectively and was not shown to have been learned. Ideal six-tick simulator outcomes do not establish physical safety, skill discovery or general transfer. The supervisor is invoked on every simulator step; incidents include any collision, clipping/rejection, or incomplete six-tick execution. The software-level socket and DNS denial used below is not OS-level network isolation.

## Reproduction and evidence

In the locked environment from the repository root, with two new output paths:

```powershell
$env:PYTHONPATH='.'
../d4x/.venv/Scripts/python.exe experiments/session-34-command-sequences/offline_replay.py experiments/runs/tra61-sequences-frozen-1
../d4x/.venv/Scripts/python.exe experiments/session-34-command-sequences/offline_replay.py experiments/runs/tra61-sequences-frozen-2
```

Both printed `False`. All ten output files including manifests matched byte-for-byte across the two fresh complete runs. Their local raw evidence remains in the two ignored output directories; `manifest.json` records SHA-256 for each output, normalized source/config hashes, Python 3.12.10 and NumPy 2.5.5. `pool.json`, `targets.json`, `commitment.json` and `report.json` are compact committed evidence. The choice commitment SHA-256 was `fb0d9901dbadf470bd0d34a97d81a05daef802afe82c440c59a91244c50bcd25`, written before TEST execution. See raw traces for all proposed/executed actions and intervention flags. No live hardware or external service was used.

Checks: `ruff check` and `ruff format --check` on the implementation, tests and replay wrapper; `mypy d4x/command_sequences.py`; `python -m pytest tests/test_command_sequences.py tests/test_experience_diversity.py -q` (6 passed). They use the locked `../d4x/.venv/Scripts/` executables.
