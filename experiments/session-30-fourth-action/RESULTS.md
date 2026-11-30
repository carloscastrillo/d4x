# TRA-56: causal fourth-action repetition

ADR 0040 was pushed as `e8c4b4f` before implementation and measurement. Matched natural scenes 60700--60719 and three goals used the existing compact9 planner and its 64 supported three-action prefixes. The richer seven-action oracle bank is outside the predictor's supported domain. The independent simulator supervisor remained in place; this is not a physical safety or navigation result.

| Arm | Success / 60 | Incidents | Final MAE (m) | Repeat / fallback |
| --- | ---: | ---: | ---: | ---: |
| No-op | 32 | 0 | 0.232799 | 0 / 60 |
| Unconditional repeat | 32 | 0 | 0.229165 | 20 / 40 |
| Conditional repeat | 32 | 0 | 0.232349 | 1 / 59 |

Conditional versus each control: gain 0/60; 0 scene wins, 0 losses, 20 ties. The frozen gate (+6 successes, 12 scene wins, zero incidents) fails. There is no observed success advantage attributable to the trigger against unconditional repetition. Exact observable groups (initial and tick-3 compact9, goal, executed prefix and safety history) numbered 60, none repeated, so this sample cannot assess within-group heterogeneity or inversions. Central reading was capped at 2 m in 18/60 initial and 6/60 prefix queries. These results do not establish general identifiability, operational performance, or hardware safety; do not tune the threshold on this block. TRA-57 was not run.

Two full socket/DNS-denied final runs are retained locally under `experiments/runs/fourth-action-canonical-a` and `-b` pending review. Their three files match byte-for-byte; report and scene bytes also match the previous CRLF checkout runs. These replays used exact Git blob bytes for the protocol and Python sources; `manifest.json` includes source, protocol, lock and artifact hashes. Focused tests: 6 passed; Ruff passed; see LOG for mypy. To reproduce from repo root with the locked environment, use a Python wrapper that denies `socket.socket`, `socket.create_connection`, and `socket.getaddrinfo`, then calls `d4x.fourth_action.run` with a new output directory. Outputs are create-only.

Reproduce from repository root with Python 3.12 and locked dependencies, replacing the output path for each run:

```python
import socket
from pathlib import Path
from d4x.fourth_action import run


def denied(*args, **kwargs):
    raise RuntimeError("network disabled for offline replay")


socket.socket = socket.create_connection = socket.getaddrinfo = denied
print(run(Path("experiments/runs/fourth-action-replay")))
```
