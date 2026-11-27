# D4X — Dax

**D4X ("Dax")** is an experimental, completely offline, embodied autonomous agent research project. Its long-term hardware target is a lightweight ground–air hybrid robot with multimodal sensing, a learned world model, self-generated goals, reusable learned skills, and independent safety controls.

**Project status:** Reproducible ground simulation with bounded sensory goal learning.
Physical flight, general navigation and emergent autotelia remain unvalidated.

TRA-59 adds a bounded competence-progress goal selector; run
`uv run --offline --frozen python -m d4x.competence --output experiments/runs/competence-run`.
[Session 07](experiments/session-07-competence/RESULTS.md) validates its mathematical
contract against uniform/error-seeking controls. These synthetic results are
separate from learned goal-reaching skills, evaluated in TRA-60.

TRA-60's [bounded sensor-goal experiment](experiments/session-08-reaching/RESULTS.md)
now demonstrates improvement after practice: 28.50% held-out sensory success
versus 10.75% untrained. A uniform curriculum reaches 28.875%, so no advantage
for progress-based selection is established. In the locked environment:

```powershell
python -m d4x.reaching --output experiments/runs/reaching-run
```

Constant motor
primitives and sensory goals are explicit limits; no physical navigation or
emergent-autotelia capability is claimed.

TRA-61 tests whether unlabeled sensory-effect diversity transfers to new scenes.
[Session 09](experiments/session-09-discovery/RESULTS.md) finds that selecting
diverse training effects is insufficient: transfer is 7.5–8.56%, and held-out
effect coverage is worse than random selection. TRA-61 stays In Progress;
repertoire reuse (TRA-62) remains blocked. Reproduce with
`uv run --offline --frozen python -m d4x.discovery --output experiments/runs/discovery-run`.

TRA-63's [sensory-response calibration](experiments/session-10-exploration/RESULTS.md)
rejects every tested nonzero motor-noise intensity for all ten trained memories.
The explicit zero-noise fallback preserves its bound but provides no exploration;
TRA-63 stays In Progress. A fixed sigma0.2 keeps response within0.1 in only
15–19% of held-out queries. Run
`uv run --offline --frozen python -m d4x.exploration --output experiments/runs/exploration-run`.

TRA-44 adds a [versioned sensor-frame contract](docs/observations.md) with explicit
units, capture times, missing-data masks and calibration/confidence metadata.
`uv run --offline --frozen python -m d4x.observations` emits a real range/energy
frame from the current simulator. Existing learner observations remain unchanged;
this contract does not add physical sensors or temporal fusion.

TRA-46's [compact depth study](experiments/session-19-depth/RESULTS.md) compares
3, 9 and 17 ideal rays for one-step range prediction during in-place turns.
The 9-value profile lowers error by 99.10% across 20 paired reset scenes and
separates all five designed aliasing pairs. RGB and power measurements remain
pending. Reproduce with `uv run --offline --frozen python -m d4x.vision --output experiments/runs/compact-depth`.

TRA-45's [planar IMU experiment](experiments/session-12-imu/RESULTS.md) adds
simulated noisy gyro/accelerometer channels and measurement-only relative yaw.
Stationary bias calibration reduces endpoint yaw RMS from about0.40rad to
0.016–0.019rad across the frozen scenarios. This is a controlled planar sensor
test, not new policy learning, absolute localization or flight attitude.
Run `uv run --offline --frozen python -m d4x.imu --output experiments/runs/imu-run`.

TRA-54 adds [bounded recurrent/episodic memory](docs/memory.md), create-only
checkpoints and corruption/quota guards. Its [fresh prediction study](experiments/session-13-memory/RESULTS.md)
does not establish a benefit from history: recurrent MSE0.008262 versus matched
reset-state MSE0.008244. Functional persistence and a predictive benefit are
separate outcomes. Run
`uv run --offline --frozen python -m d4x.memory_experiment --output experiments/runs/memory-run`.

TRA-50 adds [causal sensor alignment](docs/fusion.md) with explicit ages, stale/
missing masks and bounded latest-capture storage. [Session 15](experiments/session-15-fusion/RESULTS.md)
replays actual sensor packets with multirate delay/dropout faults: zero aligned
freshness violations versus208 stale-valid channel/tick pairs in last-delivered
hold. No physical timing, estimator accuracy or new learning benefit is claimed.
Run `uv run --offline --frozen python -m d4x.fusion_experiment --output experiments/runs/fusion-run`.

TRA-55's [observable-aliasing diagnostic](experiments/session-16-aliasing/RESULTS.md)
finds five constructed pairs with identical range/action inputs and about0.55m
next-range disagreement. It separates this representation ambiguity from known
added noise using exact audit controls. These are designed counterexamples, not
new learned performance or natural failure-frequency estimates; TRA-55 stays open.
Run `uv run --offline --frozen python -m d4x.aliasing --output experiments/runs/aliasing-run`.

TRA-55 also adds a [paired progress signal](docs/progress.md) from independent
measurement loss comparisons. [Session18](experiments/session-18-progress/RESULTS.md)
certifies fitted-mean improvement in50/50 frozen64-target cases, with0/150 positive
certificates against a mean-oracle negative control. This is a controlled batch
signal, not an autonomous reward policy or a classifier of physical noise.
`uv run --offline --frozen python -m d4x.progress --output experiments/runs/progress-run`.

TRA-88 adds [bounded local storage formats](docs/storage.md): immutable telemetry
chunks, existing memory checkpoints, checksums/quotas and an explicit legacy IMU
projection. It does not certify power-loss recovery, offline OS isolation or
physical energy use. See [storage verification](experiments/session-17-storage/RESULTS.md).

TRA-53's research baseline is accepted ([decision](docs/acceptance/TRA-53.md));
its models are not approved for planning. Parallel follow-ups investigate data
scaling/known noise (TRA-55), conditional recursive predictions (TRA-56),
experience-derived goal candidates (TRA-58), and documented safety risks
(TRA-33). Their protocols are frozen in ADRs 0006–0008. Goal candidates do not
demonstrate goal reaching or competence acquisition; physical gates stay open.

## Core constraints
- The deployed robot operates entirely offline; local wired/removable-media diagnostics and updates only.
- [Privacy/offline policy v1](docs/privacy-offline.md) records current source evidence and pending OS, traffic and radio checks (TRA-35).
- No hard-coded catalog of high-level behaviors; evaluate autotelic goals, intrinsic motivation, and skill discovery empirically.
- Safety and low-level stabilization remain independent from learned policies.
- Simulation and baselines precede physical robot builds and flight tests.
- Results require reproducible configurations, seeds, metrics, tests, and honest reports.

## Sources of truth
- [Linear project (P-TRA-2)](https://linear.app/carcasanc-trading-lab/project/d4x-autonomous-embodied-intelligence-7ddc4e5e046b): issue status, priorities and dependencies (10 epics + 68 child issues).
- `docs/PRD.md`: initial technical specification (review against actual Linear issues; do not silently assume it is current).
- `docs/references/`: the original MSE-X source documents, retained for historical traceability.
- `AGENTS.md`: instructions for Codex and other coding agents.
- `LOG.md`: evidence-based development log.

## Initial workflow
1. Read `AGENTS.md`, `docs/PRD.md`, `ROADMAP.md`, `LOG.md`.
2. Query actual Linear issues and unblocked dependencies.
3. Implement the smallest measurable simulation baseline under a linked Linear issue.
4. Report executed tests and record results, not claims.

## Local development

From the repository root, with [uv](https://docs.astral.sh/uv/) installed:

```powershell
uv sync --locked
uv run --offline --frozen ruff check .
uv run --offline --frozen ruff format --check .
uv run --offline --frozen mypy
uv run --offline --frozen pytest
uv run --offline --frozen python -m d4x.experiment --output experiments/runs/my-first-run
```

The first sync provisions Python 3.12.10 and locked runtime/development dependencies and
may use the network. Later runs use the prepared environment. `uv sync --offline
--locked` also works with a complete cache for the current platform. The simulator
core and baseline runner still use only the standard library and can run with plain Python 3.12:

```powershell
python -m d4x.experiment --config experiments/baseline.toml --output experiments/runs/plain-python
```

Every output directory must be new: existing evidence is never overwritten.
Outputs include per-step `random-<seed>.jsonl` / `heuristic-<seed>.jsonl`, matching
SVG episode views (open them in any browser), `episodes.csv`, `summary.json` and
`manifest.json` with config/source/artifact SHA-256 hashes. In the SVGs, dark
circles are obstacles, blue is the path and green/red circles mark the start/end
robot footprints. SVG coordinates place positive y downward; motion and rays
use the same coordinate convention.

The default protocol runs two scripted controls on the same five seeded scenes,
400 steps each. Tests deny Python socket creation, connection and DNS resolution
while executing the complete experiment twice. This verifies that runtime path,
not a physical radio-disconnection or deployment audit.

Read the [session protocol](docs/session-01-plan.md),
[architecture decision](docs/adr/0001-minimal-ground-simulation.md) and
[reviewed results](experiments/session-01-reviewed/RESULTS.md) for definitions,
outcomes and limits. The initial report is preserved with its RNG-coupling caveat.
Energy is an uncalibrated synthetic proxy. Neither baseline learns; physical
robot behavior is not validated.

## Gymnasium and transition datasets

`GroundGymEnv` wraps the same core and passes Gymnasium's official API checker:

```python
import numpy as np
from d4x.gym_env import GroundGymEnv

env = GroundGymEnv()
observation, info = env.reset(seed=42)
observation, reward, terminated, truncated, info = env.step(np.array([0.5, 0.5]))
```

Actions are two normalized wheel commands in [-1, 1]. Observations are five
float64 values in [0, 1]: elapsed-time fraction, right/front/left range fractions,
remaining-energy fraction. No pose or obstacle map is included. Reward is always
zero: this is a data-collection API, before choosing a learned-goal objective.
Diagnostic `info` is metadata, not a policy feature. Rendering remains in the
baseline runner's SVG exports. Gymnasium and NumPy are fixed by `uv.lock`.

Build and check the scene-disjoint dataset:

```powershell
uv run --offline --frozen python -m d4x.dataset build --config experiments/dataset.toml --output experiments/runs/dataset-v1
uv run --offline --frozen python -m d4x.dataset verify experiments/runs/dataset-v1
```

The frozen config uses 5 training scenes (1000–1004), 5 validation scenes
(2000–2004), and 5 test scenes (3000–3004). Both controls stay together in their
scene's partition. Baseline seeds and reserved seeds 100–104 are not reused.
There are 4,000 transitions per split, 12,000 total. `train.jsonl`,
`validation.jsonl` and `test.jsonl` exclude pose/map truth; raw audit logs remain
in separate split subdirectories. Train only on training observations/actions;
use validation for model selection and test only for the frozen final evaluation.

The manifest records scene identities, seeds, counts and file hashes; the nested
run manifests record config, Python/platform and source hashes. `verify` rejects
corruption, overlapping scenes, broken chains and extra observation fields.
It is an integrity check under a trusted manifest, not a digital signature.
See [ADR 0002](docs/adr/0002-gymnasium-and-scene-splits.md) and
[session 02 evidence](experiments/session-02/RESULTS.md). No model is trained here.

## First fitted dynamics experiment

With a session-02 dataset built by the current collector:

```powershell
uv run --offline --frozen python -m d4x.dynamics --dataset experiments/runs/session-02-dataset --output experiments/runs/my-dynamics-run
```

The frozen protocol compares an action-conditioned quadratic ridge predictor to
persistence and a no-action control. Train fits, validation selection and test
evaluation stay separate. [Session 03](experiments/session-03/RESULTS.md) records
a 27.5% lower one-step test error; this is supervised sensor prediction, not
autotelic learning. See [ADR 0003](docs/adr/0003-first-dynamics-protocol.md) for
the preregistered protocol. The current identity pins config/learner bytes and
records full collector/runtime lineage separately, so equivalent data rebuilt
with new source files are accepted. Original numerical artifacts are preserved.

## Learned representation and uncertainty check

```powershell
uv run --offline --frozen python -m d4x.dataset build --config experiments/calibration-data.toml --output experiments/runs/fresh-calibration-data
uv run --offline --frozen python -m d4x.calibration --original experiments/runs/dataset-v1 --fresh experiments/runs/fresh-calibration-data --output experiments/runs/calibration-result
```

The new dataset reuses original training scenes and adds 20 calibration plus
20 evaluation scenes. Its `validation` split is used only for calibration;
model selection stays on the original validation scenes. Point models and
scene-block radii are frozen before evaluation. Two PCA latent candidates are
compared to the frozen ridge controls. [Session 04](experiments/session-04/RESULTS.md)
reports 9.65% lower ridge error on the fresh test, but intervals occupy 94.54%
of sensor support. The compressed PCA model is worse. Every model fails the
predeclared interval usefulness gate. These models are not ready for planning.
That run did not satisfy planning readiness; TRA-53's research baseline was later
accepted separately. No physical or autonomous-goal capability follows from it.

## One preceding observation/action

```powershell
uv run --offline --frozen python -m d4x.dataset build --config experiments/history-data.toml --output experiments/runs/history-data
uv run --offline --frozen python -m d4x.calibration --original experiments/runs/dataset-v1 --fresh experiments/runs/history-data --protocol experiments/history.toml --output experiments/runs/history-result
```

The frozen [history protocol](docs/adr/0005-one-step-history.md) matches rows for
all controls, excludes episode starts and previously evaluated scenes, and adds
only 100 ms of past ranges/actions. [Session 05](experiments/session-05/RESULTS.md)
finds improvement in 14/20 fresh test scenes but **10.25% worse mean MSE** than
the matched current-only model. All interval usefulness checks fail again.
This finite-history diagnostic provides no basis for promoting this model to
planning or declaring recurrent memory complete. No new dependencies.
