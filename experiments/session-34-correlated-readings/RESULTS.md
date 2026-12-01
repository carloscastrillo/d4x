# Session 34: correlated observation stress test (TRA-55)

ADR0053 was frozen in `52353a02def46dce7d235d875bda67ce595a8de4` and published before implementation and outcomes. Fit scenes 64600--64624 and evaluation scenes 64625--64649 are disjoint. The same 25 held-out clean trajectories, current observations, forecasts and first positive/null draws are used in each comparison. The correlated 16 repeats each first draw per transition, channel and control; positive and null streams are separate. It is an extreme perfect-correlation control, not a model of partial correlation. Each individual reading has the same bounded uniform marginal; independence and the corresponding within-batch variance reduction and concentration no longer apply.

| Frozen threshold >0.0005 | Positive scenes | Null alarms | Identity alarms | Full screen |
| --- | ---: | ---: | ---: | --- |
| One reading (both regimes) | 15/25 | 5/25 | 0/25 | fail |
| 16 independent readings | 14/25 | 0/25 | 0/25 | fail |
| 16 perfectly correlated readings | 15/25 | 5/25 | 0/25 | fail |

Clean positive gains were 18/25 (gate >=20), nonzero null energy 25/25, mean clean gain 0.0016359630303146044. The independent batch resolves five single-reading null alarms, introduces none, loses one positive and gains none; its replication gate fails because its full screen fails. The evaluator reuses the first-reading score for the correlated batch: repeating the same reading 16 times leaves the average loss difference unchanged. The correlated batch cannot satisfy the strictly-fewer-alarms replication gate. Mean gains and threshold sensitivity appear in report.json; thresholds 0 and 0.001 are descriptive only. There are 18 versus 288 scored samples per scene and control, but only 18 distinct draws in the correlated batch. There were 35 clipped predictions, 363 zero-amplitude trajectory observations, 35 zero-amplitude null transitions, zero collisions and zero terminations. Separately, all 50 scenes had their expected final horizon truncation; no early termination occurred.

Two create-only complete replays in `experiments/runs/tra55-correlated-a` and `-b` used locked Python 3.12 with socket creation, connection and DNS disabled; all three canonical artifacts were byte-identical. Their SHA-256 values:

- manifest.json: `36ff23d6e64aaa26a37df5199cec9e97569d7c77de5be734f80326e6eff43a63`
- records.json: `d94f5fec3e4ce0aa447676142dc364483a2cbace61ce12c29e98de3b4882fa6d`
- report.json: `99c40f513d125690fa6b6afc404950bd336217977cdab1ba3ea08c11e571966b`

Replay command for each fresh output path (replace OUTPUT):

```powershell
../d4x/.venv/Scripts/python.exe -c "import socket,sys,runpy; deny=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('network denied')); socket.socket=deny; socket.create_connection=deny; socket.getaddrinfo=deny; socket.gethostbyname=deny; socket.gethostbyname_ex=deny; sys.argv=['d4x.correlated_readings','--output','OUTPUT']; runpy.run_module('d4x.correlated_readings',run_name='__main__')"
```

`manifest.json` identifies runtime and normalized source/protocol/lock hashes; raw records retain every independent draw, with the correlated draws defined exactly by repeating the first. Focused tests: four passed (`tests/test_correlated_readings.py`, `tests/test_moving_replication.py`, `tests/test_moving_noise.py`); Ruff check and format passed on `d4x tests`; configured mypy passed 99 files. Full-tree Ruff includes preexisting untracked `runs/tra55-offline.py` and fails there; it was preserved. These controlled synthetic results cannot establish physical sensor behavior, general false-alarm rates or robustness to partial correlation.

