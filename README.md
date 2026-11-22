# D4X — Dax

**D4X ("Dax")** is an experimental, completely offline, embodied autonomous agent research project. Its long-term hardware target is a lightweight ground–air hybrid robot with multimodal sensing, a learned world model, self-generated goals, reusable learned skills, and independent safety controls.

**Project status:** Reproducible ground simulation baseline. No physical flight or autonomous learning capability is claimed to exist yet.

## Core constraints
- The deployed robot operates entirely offline; local wired/removable-media diagnostics and updates only.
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

The first sync provisions Python 3.12.10 and locked development dependencies and
may use the network. Later runs use the prepared environment. `uv sync --offline
--locked` also works with a complete cache for the current platform. The simulator
itself has zero third-party dependencies and can run with plain Python 3.12:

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
Energy is an uncalibrated synthetic proxy. Neither baseline learns; this is not
a validated physical robot or a complete Gymnasium environment.
