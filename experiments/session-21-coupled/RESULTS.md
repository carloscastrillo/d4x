# Coupled progress practice (TRA-55)

Frozen protocol: ADR0025, commit 2e74678. Two independent executions with
socket creation denied produced identical bytes for all 14 artifacts. Complete
raw runs are retained locally under `experiments/runs/session-21-coupled` and
`experiments/runs/session-21-coupled-replay`; the manifest records their hashes.
After incorporating PR21's base, two final-source offline replays in
`experiments/runs/session-21-final` and `session-21-final-replay` matched each
other byte for byte and matched all original scientific artifacts; only the
manifest changed. The original simulator used `_ray` (SHA256
`3bb57a2eb6090c08656de21b9477b851d660cb423e43e221c3fd3d37f53b879d`);
the final simulator's renamed method has SHA256
`54b9b30f3fec9585cd58f8e611626d57dd2b20535db01fe2d604f2c2de103eeb`.
The tracked manifest identifies the final executed sources and artifacts.

Progress minus uniform held-out success by seed 11,22,33,44,55 was
[-0.0062893081761006275, 0, -0.018867924528301883, 0,
-0.01257861635220131]. Mean -0.00754717; no seed improved. Progress diverted
15,4,12,4,11 choices respectively (46 total). The predeclared benefit gate
failed. A diversion is relative to the uniform counterfactual at that attempt,
not proof of a causal advantage or independent physical generalization.

Focused tests: 26 passed. Whole-tree Ruff check and format check passed; mypy
passed 53 source files. The simulator and fixed goal/scene distributions bound
the interpretation; no hardware or physical safety was evaluated.
