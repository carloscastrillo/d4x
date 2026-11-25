# Acceptance boundary for parallel research

2026-11-25. This supplements TRA-53's accepted baseline and preserves PR #3
as the dependency of PR #4. No automatic merge or physical gate closure.

| Issue | Delivered evidence | Research acceptance boundary |
|---|---|---|
| TRA-33 | Preliminary FMEA, explicit residual controls/gaps, reproducible software/bench-entry protocol, 13 simulator tests | Accept current simulated-system risk report; hardware-specific FMEA and actual cutoff/watchdog/bench validation remain separate |
| TRA-55 | Nested 5/20/50 study, controlled noise decomposition, tests and deterministic artifacts | Remains In Progress: known injected noise does not identify real reducible/irreducible uncertainty |
| TRA-56 | Conditional recursive prediction, exact matched-window tests and deterministic artifacts | Remains In Progress: readiness gate fails and imagined action selection is absent |
| TRA-58 | TRAIN-only learned space, supported diverse candidate generator, controls/tests/replay | Accept space/generator scope; no goal reaching, skill or competence acceptance |

Positive outcomes are not required to accept a reproducible research result.
Conversely, code existence and successful geometric diversity are not evidence
of the broader missing capabilities. Risk records remain living documents;
introducing hardware requires component-specific measurements and review.

Compact methods/results: `experiments/session-06-uncertainty/RESULTS.md`,
`experiments/session-06-rollout/RESULTS.md`, `experiments/session-06-goals/RESULTS.md`.
Checks and exact publication commit/CI are recorded in LOG, GitHub and Linear.
