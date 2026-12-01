# TRA-55: predictive goal-selection pilot

ADR0041 was frozen and published as `b86fca6` before implementation or data. The prior one-step synthetic result did not establish this experiment's outcome.

The fit used two uniformly allocated reaching learners (61400--61401, scenes 61300--61309); validation used distinct learners (61402--61403, scenes 61310--61319). The frozen action/range-conditioned correction supported 99.9625% of 96,000 validation channel-transitions. Paired persistence MSE was 0.009581492594 and predictor MSE 0.009167820032: relative gain 4.3174%. Both preregistered calibration requirements passed. This is a descriptive screening result, not a confidence bound or evidence that predictive uncertainty is discriminated.

The conditional equal-budget pilot compared five paired learners with fresh training and held-out evaluation scenes. Every arm executed exactly 800 attempts, 16,000 ticks and 800 memory updates. The original frozen `reaching.evaluate` scored 158 nontrivial scene-goal pairs per learner.

| Learner seed | Predictive success | Uniform success | Difference | Weighted diversions | Predictive / uniform training collision steps |
| --- | ---: | ---: | ---: | ---: | ---: |
| 61000 | 0.17722 | 0.22785 | -0.05063 | 351 | 611 / 732 |
| 61001 | 0.31013 | 0.29114 | +0.01899 | 292 | 375 / 291 |
| 61002 | 0.20253 | 0.17722 | +0.02532 | 299 | 353 / 244 |
| 61003 | 0.32278 | 0.25316 | +0.06962 | 320 | 583 / 371 |
| 61004 | 0.31646 | 0.27215 | +0.04430 | 431 | 146 / 252 |

Mean paired difference was +0.02152, below the required +0.05; four of five differences were positive and there were 1,693 genuine diversions. **The policy gate failed.** Calibration collision-step counts were 246, 285, 372 and 403 for seeds 61400--61403. These counts show simulated collisions, not physical safety. Full per-goal allocations, evaluation incidents, fitted cells and audit totals are in `report.json`.

No tuning followed inspection. The fixed simulator, limited scenes and seeds, and clipped retrospective prediction gain constrain the conclusion. TRA-55 remains open; no physical, broad uncertainty-discrimination, or general goal-selection benefit is established.

## Reproduction

From the repository root in the locked environment, run twice with distinct new output paths:

```powershell
python -c "import socket,sys; from pathlib import Path; from d4x.predictive_selection import run; socket.socket=socket.create_connection=socket.getaddrinfo=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('network disabled')); run(Path(sys.argv[1]))" experiments/runs/tra55-replay-1
```

The complete raw JSONL traces and models are ignored under `experiments/runs/`. The tracked report and manifest preserve compact outcomes and checksums. Hashes are byte hashes, with source text line endings normalized to LF as in the runner.


Two socket/DNS-denied replays (`tra55-predictive-d` and `tra55-predictive-e`) matched all 15 artifacts byte for byte. Every source hash in the manifest was verified against the corresponding committed Git blob. Focused tests: 16 passed. Ruff lint and format checks passed on changed Python files; configured mypy passed (86 source files) after correcting two test typing errors found in CI.
