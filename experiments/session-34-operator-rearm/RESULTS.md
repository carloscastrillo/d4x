# Session 34: simulated operator rearm

ADR 0051 was published at `5c714677388b5d9a686803c998efa5372354a2c2` before implementation. The deterministic supervisor owns a watchdog and mock actuator. Operator rearm is a separate simulated input; it also requires an explicitly supplied, current-session, newer and recent policy heartbeat. The watchdog's internal counters are generated after that validation, not evidence of an actual heartbeat transport. Policy commands are session/generation/sequence/timestamp checked. No real process, network or hardware is exercised.

Two independent Python executions denied socket creation and DNS resolution at the Python API level. Both canonical LF files have SHA-256 `b6877cd1820b901a306e4b055c5fb77b18d017a31f5b4e21e06d780628a4b903`. The assertions passed, including nonzero held output at age 99 ms, zero at 100 ms, fault precedence, explicit rearm and a new command, changed-payload duplicate, wrong provenance, delayed and old-generation messages, old-session command with valid sequence, restart and clock regression. Separate tests reject operator token alone and wrong-session, stale, and repeated heartbeat. A first invocation failed because the script path lacked `PYTHONPATH`; no result was produced. Initial lint findings were corrected before final checks.

From repository root using the prepared locked environment:

```powershell
$env:PYTHONPATH='.'
New-Item -ItemType Directory -Force experiments/runs | Out-Null
../d4x/.venv/Scripts/python.exe experiments/session-34-operator-rearm/replay.py experiments/runs/session34-replay-1.json
../d4x/.venv/Scripts/python.exe experiments/session-34-operator-rearm/replay.py experiments/runs/session34-replay-2.json
Get-FileHash experiments/runs/session34-replay-*.json
../d4x/.venv/Scripts/python.exe -m pytest tests/test_operator_rearm.py tests/test_watchdog.py -q
../d4x/.venv/Scripts/python.exe -m ruff check d4x/operator_rearm.py tests/test_operator_rearm.py experiments/session-34-operator-rearm/replay.py
../d4x/.venv/Scripts/python.exe -m ruff format --check d4x/operator_rearm.py tests/test_operator_rearm.py experiments/session-34-operator-rearm/replay.py
../d4x/.venv/Scripts/python.exe -m mypy
```

Output paths must not exist; choose fresh names for subsequent runs. The tracked
canonical traces use explicit LF bytes and must match both new hashes. The
initial Windows worktree traces used CRLF (SHA-256 `d7c38fe6ae0729cadacd1a6e585f4a8353a75c2752ea10ae51cee7f9b75613c2`); Git normalized their blobs to LF.

Final results: 7 tests passed; changed-file Ruff lint and format passed; configured mypy passed 99 source files. This is a trusted-input logical model. It does not authenticate provenance, implement IPC or establish process isolation, real-time guarantees, physical stopping, or crash-persistent session identity. The hypothetical timeout is not a hardware safety limit. TRA-34 and physical safety gates remain open.
