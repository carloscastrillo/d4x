# ADR 0052: Two-tick motor exploration burst (TRA-63)

Status: preregistered before implementation and outcomes. Base: 4317a9d1085726d22066601d101eb1c5b88f1613.

## Decision and protocol

Session 10's global 20-tick perturbations failed; test whether restricting the same Gaussian wheel perturbation to the first two ticks improves the ability to select a nonzero intensity while the retrieved base command continues for the same 20-tick horizon. This is a fixed-duration sensitivity experiment, not evidence of learning, epistemic uncertainty, trajectory safety, or hardware readiness. Keep the existing independent supervisor unchanged; no goal-based stopping or admissions from evaluation.

Regenerate the identical ADR 0012 TRAIN protocol (800 attempts each, progress and uniform, five training seeds) and freeze all ten inverse memories. Use the existing goal set and query mechanism, `d4x-exploration-query-v1:<source>:<seed>:<scene>` with uniform goal then two Gaussian draws. Use fresh calibration scenes 64400–64439 and evaluation scenes 64500–64519, disjoint from each other, practice, earlier experiments and reserved 100–104 and 28400–28439. No results from these scenes inform this decision.

Each model/scene executes an independent zero baseline for 20 ticks. For each of the four original candidate sigmas 0.01, 0.05, 0.1, 0.2, apply the same perturbed clipped wheel pair during ticks 1–2 and the unperturbed retrieved base command during ticks 3–20. Reset to the identical scene for every arm; the supervisor processes each actual proposal. Score maximum absolute final normalized range difference from the zero baseline. Use existing conformal rank and alpha/4=0.025 for each candidate: the 40th of 40 calibration scores. Select the largest sigma with radius <=0.1; otherwise sigma 0 and radius 0, explicitly inactive. Persist all models and decisions before any evaluation. No retuning, extra candidate, retries based on results, or evaluation data admission.

For every held-out query execute the calibrated two-tick burst, a full 20-tick perturbation at the same calibration-selected sigma, zero baseline, and fixed sigma 0.2 full 20-tick perturbation, each as a real separate execution with common base, scene, noise and horizon. The selected-sigma full-horizon arm isolates duration at matched amplitude. The fixed full-horizon arm is the ADR 0012 comparator; its sigma is intentionally not calibrated. Report all calibration scores/radii and per-source/seed evaluation tolerance and selected-radius coverage, response, actual changed proposed and supervisor-applied commands per tick, clipping, goal error, steps, energy and collision/contact counts for all arms, including the zero fallback. Retain sufficient trace evidence to verify the two-tick schedule, identical horizon and independent controls.

## Frozen gate and limitations

For each source curriculum at least 4/5 training seeds must select nonzero sigma, the mean held-out coverage at tolerance 0.1 across its five seeds must be at least 90%, and the calibrated burst evaluation arm must have zero contact steps across all seeds/scenes. These are conjunctive; zero fallback coverage cannot satisfy the active requirement. Report all comparator contacts separately. If either curriculum fails, report failure and stop retuning; TRA-63 remains open. Passing only supports this narrow simulator calibration protocol. Under exchangeability the corrected conformal bound is marginal per model; fixed seeded scenes do not establish that assumption or conditional or simultaneous coverage.

## Evidence and checks

Run two independent fresh complete executions with Python socket creation, connection and DNS denied; compare canonical artifact SHA-256 hashes, document exact commands and environment, retain compact metrics, calibration, provenance and verification under `experiments/session-34-exploration-burst/`. Raw outputs remain in new ignored run directories. Preserve existing artifacts. Add focused tests for the actual command schedule, supervisor, pairing, freezing and contact gate; run Ruff and mypy. No physical safety, hardware or learning-benefit claim follows. Never spend the reserved seed blocks.
