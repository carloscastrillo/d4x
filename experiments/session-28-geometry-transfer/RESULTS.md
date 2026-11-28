# TRA-61: fixed geometry transfer of contextual effects

ADR 0039 was published at `83214ca` before implementation or outcomes, from main `c6e7679e32feda1cea8880546bba754b9b70c31a`. The ADR 0036 effect-matching experiment is repeated with 20 new TRAIN seeds in a 6 m square and 40 new TEST seeds in an 8 m square. Arena size also changes the scene generator distribution. Seven fixed commands, six ticks, six TRAIN-derived targets, normalized range observations, pooled and nearest-three selectors, group-shuffled control, and the unchanged safety supervisor are held fixed. All TEST choices were committed before any TEST effect replay; their SHA-256 is `aa6dadb64cd80bbef4f570980ded98b0b972f9ab0c8c7c9f000c86df9627167c`.

| Selector | Mean error | Success <= 0.15 | Selected incidents |
|---|---:|---:|---:|
| Blind | 0.700668 | 36/240 | 0 |
| Contextual | 0.510966 | 48/240 | 0 |
| Shuffled | 0.720271 | 45/240 | 0 |

The contextual selector reduced mean error by 27.07%, with 39 wins, 1 loss and 0 ties across paired scenes. Shuffled had 13 wins, 27 losses and 0 ties; it did not clear both error criteria. **The frozen gate passed** (at least 10% improvement, 32/40 wins, no extra incidents, shuffled control exclusion). Each selector used 240 selected executions and 1,440 simulator steps; the independent auditor used 280 executions and 1,680 steps. TRAIN used 140 executions and 840 steps. Per-target outcomes and per-scene means are in `report.json`; train and audit traces are retained in raw runs. Simulator energy is a proxy.

Two full runs with Python socket creation, connection and DNS functions denied matched byte for byte across all eight artifacts; the complete raw replays are retained at ignored `experiments/runs/tra61-geometry-revised-a` and `tra61-geometry-revised-b` until review. The manifest records hashes of source, protocol, lock and outputs. To reproduce offline from the repository root, set `PYTHONPATH=.` and run `python experiments/session-28-geometry-transfer/offline_replay.py <new-directory>`. The script denies Python socket and DNS calls before execution. The default original experiment was rerun and all seven non-manifest artifacts matched their previously published hashes; its choices SHA-256 was `261cffa14a3a906033e8435744f917ab4c72dbf1ae663c56b6b4fef179af26db`.

This is a bounded simulator comparison for fixed commands and one geometry shift. It establishes neither a learned policy or useful skills nor general transfer, physical safety or hardware behavior. Reserved seeds 100–104 and 28400–28439 were not used.
