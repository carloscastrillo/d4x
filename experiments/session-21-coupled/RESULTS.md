# Coupled progress practice (TRA-55)

Frozen protocol: ADR0025, commit 2e74678. Two independent executions with
socket creation denied produced identical bytes for all 14 artifacts. Complete
raw runs are retained locally under `experiments/runs/session-21-coupled` and
`experiments/runs/session-21-coupled-replay`; the manifest records their hashes.

Progress minus uniform held-out success by seed 11,22,33,44,55 was
[-0.0062893081761006275, 0, -0.018867924528301883, 0,
-0.01257861635220131]. Mean -0.00754717; no seed improved. Progress diverted
15,4,12,4,11 choices respectively (46 total). The predeclared benefit gate
failed. A diversion is relative to the uniform counterfactual at that attempt,
not proof of a causal advantage or independent physical generalization.

Focused tests: 26 passed. Whole-tree Ruff check and format check passed; mypy
passed 49 source files. The simulator and fixed goal/scene distributions bound
the interpretation; no hardware or physical safety was evaluated.
