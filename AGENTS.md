# Instructions for coding agents — D4X (Dax)

## Mandatory orientation
- This is the **existing** D4X project, not a greenfield project to recreate.
- GitHub target: `carloscastrillo/d4x` (private; verify accessible before any remote operation).
- Linear project: **P-TRA-2**, [D4X — Autonomous Embodied Intelligence](https://linear.app/carcasanc-trading-lab/project/d4x-autonomous-embodied-intelligence-7ddc4e5e046b). Contains 10 parent issues and 68 child issues; inspect actual current issues, IDs, blockers, and status. Do not duplicate.
- Historical project name: MSE-X. Preserve historical source files; refer to the current system as D4X / Dax.
- Read `README.md`, `docs/PRD.md`, `ROADMAP.md`, and `LOG.md` before implementation.

## Non-negotiables
1. Deployed robot 100% offline (no cloud, internet, external API, Wi-Fi/Bluetooth dependence). Development may use GitHub, Linear, package registries.
2. Research genuine autotelic goal generation, embodied learning, world models, intrinsic motivation and skill discovery. Avoid presenting random wandering, a hard-coded behavior list, or a hand-scripted state machine as emergent intelligence.
3. Independent safety supervisor, flight controller, battery protection, motor limits, watchdog and physical emergency stop. Never let experimental policy bypass them.
4. Simulation, independent baselines and measurable gates before hardware procurement or flight autonomy.
5. No claims of learning, safety or test success without actual evidence.

## Working protocol
- Start from an unblocked Linear issue. Explain dependencies and expected deliverable.
- Create a focused branch with its `TRA-nn` ID when available.
- Prefer the smallest tested vertical slice; no speculative empty module tree.
- Implement reproducible experiments: configuration, versions, seeds, baselines, metrics, negative results, and run instructions.
- Run checks, report their exact outcomes, create a PR and crosslink Linear when authorized.
- Update `LOG.md` after substantive work: date, issue, changes, executed tests, outcomes, risks, next step.
- Add architecture decisions to `docs/adr/` with context, alternatives, consequences, and decision status.
- Do not purchase components, make repo public, auto-merge major changes, claim consciousness, or treat learning policies as safety controllers.

## Sprint closure
- Before declaring a sprint complete, finish routine, in-scope reviewed PRs in dependency order under the maintainer's standing authorization. Confirm each final head, required checks, review, and absence of blockers before merging; never bypass checks or auto-merge major changes.
- Preserve research records and negative results. Verify CI on the resulting `main` and the linked Linear evidence and accurate issue states. Keep an issue open when its acceptance gate failed; a planned negative experiment can still count as integrated sprint work.
- Report actual integration blockers, blocked acceptance criteria, or missing authorization with evidence instead of claiming closure.

## First engineering priority
Demonstrate a minimal autotelic learning experiment in a simple embodied simulator against random and heuristic baselines, before implementing complex robot hardware.
