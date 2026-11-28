# TRA-61: context-conditioned short-effect transfer

Protocol frozen and published in ADR 0036 before implementation or outcomes
(commit `c6b6852`). Base source is `93ceea9442e36164247e2afc1641db948d2382e4`.
This is a small causal comparison for fixed simulator options; it is not a
learned policy or evidence that the options are useful skills.

## Method and gate

Collected seven fixed wheel commands for six ticks in each of 20 TRAIN scenes
(29700–29719). From the 140 unlabeled effect snapshots, selected six observed
targets with the frozen farthest-point selector. Compared blind per-option
TRAIN means, per-option means from the three nearest TRAIN range contexts, and
the same contextual estimator with TRAIN contexts permuted by scene group. All
20 TEST scene choices for all six targets and three selectors were written and
hashed before any TEST option replay (commitment SHA-256:
`261cffa14a3a906033e8435744f917ab4c72dbf1ae663c56b6b4fef179af26db`). No
TEST outcome changed a choice.

The primary gate required at least 10% lower mean target error, wins in at
least 16/20 paired TEST scenes, no additional selected incidents, and rejection
of the contextual interpretation if the shuffled control also cleared both
error criteria.

| Selector | Mean normalized target error | Success at max component error ≤0.15 | Selected incidents |
|---|---:|---:|---:|
| Blind | 0.768513 | 19/120 | 0 |
| Contextual | 0.565623 | 26/120 | 0 |
| Shuffled context | 0.802674 | 20/120 | 0 |

Contextual improved mean error by 26.40% and won/lost/tied 18/2/0 scenes. The
shuffled control did not clear both error criteria. **The preregistered gate
passed.** Each selector used 120 committed replays and 720 steps. Separately,
the independent seven-option auditor performed 140 executions and 840 steps.
Together these are 500 TEST executions and 3,000 steps per run; TRAIN used 140
executions and 840 steps. Energy is a simulator proxy; no efficiency claim is
made.

## Reproducibility and limits

Two Python socket/DNS-denied runs were byte-identical across all eight artifacts. Tracked source, protocol, lock, runtime and artifact hashes are in the [manifest](manifest.json). The exact choices are preserved before execution. Raw outputs remain in
ignored `experiments/runs/tra61-contextual-a` and `experiments/runs/tra61-contextual-b`
until review.

The result concerns only seven fixed wheel commands, six ticks, three
normalized range readings and these independent simulator reset scenes. It
supports a context-conditioned effect-matching result in simulation; it does not
establish physical transfer, safe deployment, learned useful skills, full skill
learning, autotelic goal generation or generalization beyond this test.