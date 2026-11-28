# Session 26: observable progress sensitivity (TRA-55)

ADR 0034 was published at `6853a0c` before implementation or outcomes, based on main `361a7e1acef011e0eb4fc07b3d50fac990cbbabe`. Twenty fresh natural scenes 29500--29519 use one observed old prediction, 128 independent noisy training readings, and 65,536 independent paired holdout readings each. Uniform independent noise is clipped to [0, 2] m; all three streams use separate SHA256 domains. The existing full-cube certificate uses family delta 0.05/60.

The preregistered gate **failed**: empirical 10/20 (required >=12), positive control 20/20 (required >=16), identity 0/20 (required 0). Exact conditional gain, audited retrospectively, was positive in 20/20 empirical comparisons and 20/20 positive controls. There were zero false positives and 0/60 lower-bound violations; the probabilistic guarantee permits violations. No collisions occurred. Identity is a weak sanity check, not an independent null. Synthetic repeated observations of a fixed simulated state and action do not establish operational goal selection or physical safety; no policy or hardware is evaluated.

`records.json` stores each frozen prediction, scene, certificate, exact audit, sample means and mean squares, and SHA256 hashes of little-endian float64 sample bytes in C order. `manifest.json` records runtime, source, protocol, lock, and output hashes. Reconstruct all samples using `observe(seed, domain, clean_next_audit, count)` from `d4x.observable_progress`, domains `old`, `train`, `test`, counts 1, 128, 65536, respectively, with the recorded runtime and locked NumPy. Old and train observations precede certification; clean values and conditional means are simulator audit evidence only, never fitter/certificate inputs.

Two create-only executions with Python socket creation, connections and DNS denied matched byte for byte. From the repo root, with locked dependencies and each distinct output directory absent, run twice:

```powershell
python -c "import socket; from pathlib import Path; from d4x.observable_progress import run; socket.socket = socket.create_connection = socket.getaddrinfo = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('network disabled')); print(run(Path('NEW_OUTPUT_DIRECTORY')))"
```

SHA256: `records.json` `5816f3247d05952fe5f20c8f7af206fcd7a2a64162c8f10b588c91c6fc2d23b0`; `report.json` `8c6a2843231b2f8ed934ee02c502c96649576600871673e5347d15a7c8dfe9e9`; `manifest.json` `1f88d714bb85929638ee44a9446c0acba8a17871af06a8ee05dc1d14009cef2c`. Focused tests: 25 passed; Ruff and mypy passed. Independent blind-boundary and analytical arithmetic review found no defects. The held-out observations are deterministic pseudorandom draws; their hashes enable reconstruction without storing approximately 1.3 million rows.
