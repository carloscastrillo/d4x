# TRA-34 watchdog reference results

ADR 0046 was published at `6ff9a62` before implementation. Two independent executions of the frozen deterministic scenarios, with Python socket creation, connection and DNS disabled, produced byte-identical traces. Both canonical JSON files have SHA-256 `f3d27c0186e9e8345c945ac00dea0099b1a37aba9cd411676d2dff538155922f`. Scenarios cover boot, healthy rearm, emergency with simultaneous rearm, invalid command, missing/frozen heartbeat exactly at the hypothetical 100 ms deadline, and clock regression. Tests additionally cover nonfinite commands and stale rearm. Faults latch; rearm is zero output and only a later command moves. This is a finite reference-contract check, not physical fault coverage.

Reproduce from repository root with fresh output paths:

```powershell
$env:PYTHONPATH='.'
python experiments/session-32-watchdog/offline_replay.py trace-a.json
python experiments/session-32-watchdog/offline_replay.py trace-b.json
Get-FileHash trace-a.json, trace-b.json -Algorithm SHA256
python -m pytest tests/test_watchdog.py -q
```

The 100 ms deadline is an uncalibrated simulation assumption. Python socket denial is not OS isolation. Independent process scheduling, power isolation, physical stop, sensors, actuators, electrical cutoff and timing remain untested. TRA-34 hardware acceptance remains open.
