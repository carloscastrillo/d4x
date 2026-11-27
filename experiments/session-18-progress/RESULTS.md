# Session18: paired learned predictive progress (TRA-55)

[Protocol8b55f75](https://github.com/carloscastrillo/d4x/commit/8b55f75)
was pushed before source implementation, sampling or outcomes. Reuses the five
ADR0017 designed pairs and equal-world +/-sigma populations; no new natural
scene, holdout, physics, controller or earlier failed benchmark is changed.

A constant conditional mean is fitted from sampled next measurements alone.
Frozen predictions are compared on512 independent draws per seed/case/noise.
The estimator receives predictions and measured targets, not world labels,
population mean, noise amplitude or exact risk. The exact mean is a labelled
negative audit control; it is not provided to the fitted mean.

## Results

| Training targets | Positive certificates vs persistence | Positive certificates vs mean oracle |
|---|---:|---:|
| 4 | 49/50 | 0/50 |
| 16 | 50/50 | 0/50 |
| 64 | 50/50 | 0/50 |

All300 observed lower bounds lie below their exact finite-population gains,
within1e-12 numerical tolerance. The fixed gate passes:>=80% at64, no positive
oracle certificate, no observed bound violation. The conditional residual MSE
floor remains positive:0.006302083 normalized (clean),0.006377083 with known
added noise. Positive residual does not itself yield a progress certificate.
These are results of one frozen controlled study, not general calibration.

Use per-comparison delta0.05/300=0.0001666667. Hoeffding applies to the paired
loss difference over iid bounded samples, with old/new predictions fixed before
validation; a union bound covers the frozen family without requiring comparisons
to be mutually independent. The cube width is2*L1(old-new)/3 after normalizing
ranges. The expectation cancels a common variance term. This does not classify
physical sensor noise versus unobserved world state, nor produce prediction
intervals or a guarantee for an adaptive robot's future choices.

## Verification

- Initial19 tests passed2.28s; final31 tests (progress+aliasing) passed2.27s.
  Ruff102 files and strict mypy45 source files pass.
- Independent literal gain/radius values and all eight unit-cube corners protect
  the loss/range derivation. Shape/domain/Boolean/nonfinite values, huge integer
  range, identical predictions, frozen-source/seed drift and output reuse tested.
- Review found seeds were not constrained like other frozen fields. A pre-guard
  regression failed with DID NOT RAISE ValueError; the final exact five-seed guard
  passes before output creation. All four cleanup angles and independent static
  mathematics/protocol review complete. Invariant risk computations hoisted.
- Four artifacts are byte-identical across two full offline runs,2,214,617B/run.
  The documented CLI reproduces every hash. Earlier/final samples, comparisons
  and report also match; manifest changes only source hashes after validation/
  efficiency cleanup. All29 source/protocol/lock/test hashes recorded.

| Raw artifact | Bytes |
|---|---:|
| samples.json (50 train/validation sequences) | 2,020,988 |
| comparisons.json (300 comparisons) | 190,139 |
| manifest.json | 3,072 |
| report.json | 418 |

[Report](report.json), [manifest](manifest.json), [hashes and per-prefix summary](verification.json).
Raw pairs live in `experiments/runs/session-18-progress-reviewed-checks/test_frozen_study_records_samp0/`.

```powershell
uv run --offline --frozen python -m d4x.progress --output experiments/runs/progress-run
```

Use a fresh output directory. Tests deny Python socket/connections/DNS. The
[API and assumptions](../../docs/progress.md) specify why validation reuse for
fitting/selection invalidates the certificate. The five RNG seeds are repeated
sampling of designed populations, not five fresh independent environments.
TRA-55 stays In Progress: a batch progress signal is evaluated, not its use in
an autonomous curiosity/reward loop, transfer, OS isolation or physical safety.
Full regression CI is recorded in the published PR after completion.
