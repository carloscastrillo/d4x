# TRA-34 host-process watchdog experiment

ADR 0049 was published at `f9c3af3f6a5c49dfd504deb81166a7d4da039452` before implementation or observations. On Windows, Python 3.12 from the locked project environment, two final executions both passed the frozen semantic criteria. In each, a spawned safety process alone owned the monotonic clock, unchanged reference watchdog and mock actuator; the separately spawned policy child sent commands only. An event confirmed the stall child reached its blocking read before expiry in the safety process; in the exit case the child was joined with exit code zero before expiry observation. The last nonzero command remained held through timeout. Both cases latched and forced zero, rejected a fresh heartbeat without explicit rearm, returned zero on healthy rearm and resumed only with a later command. Recovery used a new policy child.

Final observed watchdog ages at latch, in milliseconds: stall 110 / 110; exit 110 / 109. These are individual host observations, including polling and scheduling, not deadlines or guarantees. Canonical event traces omit elapsed times and process IDs and match byte-for-byte, SHA-256 `d7ce80dcd4e453dcd0f153d95d70053003341142b7124b2f5c05559978f0ca86` for each of `trace.json` and `trace-repeat.json`.

Two initial attempts failed before a full result: a command after rearm returned zero, consistent with the watchdog requiring a strictly later integer clock tick. Increasing the harness pause between rearm and next command from 10 to 40 ms resolved those observations; timeout and acceptance criteria were unchanged. Further development runs preceded the final two above. No failed run is counted as a pass.

From repository root, offline with the existing environment and no network calls:

```powershell
$env:PYTHONPATH='.'
$runDir = Join-Path $env:TEMP ('d4x-watchdog-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $runDir | Out-Null
..\d4x\.venv\Scripts\python.exe experiments/session-33-watchdog-process/process_experiment.py (Join-Path $runDir 'trace.json')
..\d4x\.venv\Scripts\python.exe experiments/session-33-watchdog-process/process_experiment.py (Join-Path $runDir 'trace-repeat.json')
..\d4x\.venv\Scripts\python.exe -m pytest tests/test_watchdog.py tests/test_watchdog_process.py -q
```

The 100 ms timeout is hypothetical. The 5 s observation limit is a test allowance, not a physical response guarantee. Python IPC and process separation on this host cannot establish scheduling bounds, host-failure protection, electrical cutoff, sensor health, physical stopping, or certification. No physical actuator was accessed. TRA-34 hardware acceptance remains open.
