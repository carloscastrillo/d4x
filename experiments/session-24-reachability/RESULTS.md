# TRA-56: paired reachability audit

ADR 0029 was frozen and pushed at ab3c6ca before implementation or observation. Run twice offline from the repository root with `.venv/Scripts/python -m d4x.reachability_audit --output NEW_DIRECTORY`. Candidate-level evidence is retained locally in `experiments/runs/reachability-first/scenes.json` and `experiments/runs/reachability-replay/scenes.json`.

Across 20 natural scenes (28500–28519), 60 goals and three ticks, the baseline safe ceiling was 22/60 and the richer ceiling was 27/60. The richer set won 5/20 scenes. Mean best safe errors were 0.3423723754 m and 0.3127942794 m, respectively. All 343 sequences per scene were audited, 20,580 steps; zero candidate incidents in either set. The gate fails: gain 5/60 and 5/20 wins, versus required 6/60 and 12/20. This is an oracle ceiling using simulator outcomes, not a realizable policy. The conditional causal evaluation was not run; seeds 28520–28539 remain unused by this experiment. TRA-56 remains open and no physical safety or navigation is demonstrated.

Each corresponding file from both runs matched SHA-256:

- `scenes.json`: `4d435948714fe6d34726ae2c6e44124c2786601e9a7d6992234dfb4c1b80dec7`
- `report.json`: `e30d4d1fcf340ddcec89d848b5302d08565e7dd5b7166811805fa9d5afcf62c1`
- `manifest.json`: `1ae45a60b370991f686d5f9bf1a04ef646e28406fe962ed874564f74bac045fe`

The manifest records executed source bytes, canonical protocol and lock hashes. Focused audit and existing movement tests: 6 passed; Ruff and mypy passed for changed source. Original reserve 100–104 and shifted 28400–28439 were not used.
