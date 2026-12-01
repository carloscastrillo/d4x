# Session 31: diversity-selected experience bank

TRA-61; ADR 0045 was published before code and outcomes at `eb32cd1589e3f7751549b854d3c3e1edb85b07b6` from main `7ff936703786884ac0af3889cbc409191456628e`. The learner produced the full cap of 21 eligible distinct executed commands; `pool-provenance.json` preserves provenance. Six targets were fixed from the entire TRAIN pool before bank selection. Three random banks and diversity each used seven pool commands, identical TRAIN data, six-tick horizons, nearest-three context estimation, and 20 paired TEST scenes. RICH is a secondary fixed reference.

The preregistered primary gate **failed**: diversity mean error 0.6221396124 versus random aggregate 0.6343579871, an improvement of 1.9261% (required 10%), with 14/20 paired scene wins (required 16). Random draw errors were 0.6412087480, 0.6263619775 and 0.6355032358. RICH error was 0.6319568600. Successes at componentwise 0.15 were 4/120 for diversity, 4/120, 3/120 and 3/120 for random, and 1/120 for RICH. Each arm had zero selected incidents and zero audit incidents; each used 720 selected and 840 audit steps. This is a bounded simulator result, not evidence of physical transfer or reusable skills.

All TEST choices were committed before any TEST execution: `choices.json` SHA-256 `25ac4f51b1da42dbb57cf1a4ceb8fc1eb27ddaa66785bda33031d4127b5dfc09`. Two complete fresh offline runs denied Python sockets and DNS and matched byte for byte across all 11 artifacts; report SHA-256 `c0c09725ce5222c086183986a81f5bf70c0aeedce7dae2a289c20c7bc9475c23`. Raw runs are retained in ignored `experiments/runs/tra61-diversity-a` and `-b`. The compact report, pool, banks, targets, commitment and manifest are tracked here. Canonical hashes normalize CRLF to LF for Git portability.

Reproduce from repository root with the locked environment and a fresh output directory:

```powershell
$env:PYTHONPATH='.'
C:/Users/carca/OneDrive/DESARROLLO/d4x/.venv/Scripts/python.exe experiments/session-31-experience-diversity/offline_replay.py experiments/runs/tra61-diversity-new
```

Focused tests: 8 passed. Ruff lint and changed-file format checks passed; configured mypy passed 88 files. Full-tree Ruff format reports the pre-existing missing final newline in `experiments/session-28-geometry-transfer/offline_replay.py`; this prior file was preserved. No hardware testing was performed; TRA-61 remains open.
