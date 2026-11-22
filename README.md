# D4X — Dax

**D4X ("Dax")** is an experimental, completely offline, embodied autonomous agent research project. Its long-term hardware target is a lightweight ground–air hybrid robot with multimodal sensing, a learned world model, self-generated goals, reusable learned skills, and independent safety controls.

**Project status:** Research / architecture — no physical flight or autonomous learning capability is claimed to exist yet.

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
Development environment and installation commands will be documented after the first working Python package has been implemented. No empty scaffolding is presented as a working system.