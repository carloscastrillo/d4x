# ADR 0012: calibrated motor perturbation response (TRA-63)

Status: proposed; commit and publish before any exploration outcomes.
Dependency TRA-60 accepted. Stacked on PR #7 for its tested bounded executor;
does not require or presume that TRA-61's effect repertoire transfers.

## Context and decision

TRA-60 used fixed motor sigma=0.2. TRA-61 shows open-loop sensory effects do
not transfer reliably. Test whether a small train/calibration/evaluation procedure
can choose a nonzero stochastic intensity with bounded *sensory response* to
perturbation, rather than equating small command noise with small sensor change.
This calibrates a stochastic action distribution; it is not epistemic model
uncertainty, information gain, collision avoidance or physical safety.

Reuse unchanged reaching TRAIN, inverse memory, bounded executor and existing
`calibration.conformal_radius`; add no dependencies, planner or hardware path.
Alternative fixed sigma=0.2 is the main comparison; zero perturbation is the
degenerate control. Neural uncertainty/local calibration, online adaptation and
learning-benefit claims are deferred.

## Frozen protocol

`experiments/exploration.toml` pins the prior practice protocol and all budgets.
Regenerate only TRAIN (800 attempts, five seeds, both curricula, five scenes,
eight SHA-pinned goals). Freeze and export ten inverse memories before
calibration. Do not read previous evaluations, discovery outcomes, repertoires
or models. The executor imported from discovery is a software dependency only.

For EACH source curriculum/training seed, use 40 calibration scenes
18000--18039 and then 20 independent evaluation scenes 19000--19019.
One query per scene/model: RNG `d4x-exploration-query-v1:<source>:<seed>:<scene>`
draws a uniform integer goal index, then two standard Gaussian values.
Environment generation never consumes this RNG. Query the frozen memory using
initial normalized sensor ranges and the chosen goal. Execute retrieved
commands for exactly 20 steps maximum, through the unchanged supervisor, without
goal-based stopping. Perturb each wheel by sigma times its Gaussian value and
clip to [-1,1]. The same query/Gaussian pair is shared across intensities and
controls. Calibration and evaluation have distinct scene-keyed draws.

Score is maximum absolute difference between final normalized ranges of the
perturbed and zero-perturbation executions. It lies in [0,1]. This is a sensory
response relative to the same learned action, not goal error or trajectory
deviation at every intermediate step. Log full traces, actual commands,
clipping, steps, energy/contact, goal error and Gaussian draws separately.

## Calibration and selection

For each model independently, calibrate all four predefined sigmas with
miscoverage alpha/4 = 0.025, using one score per calibration scene. The existing
finite-sample rank is ceil((40+1)*(1-0.025)) = 40: no interpolated percentile.
Choose the largest sigma whose calibrated radius is <=0.1 (0.2 m per sensor).
If none qualifies, select sigma=0 with radius=0, explicitly inactive. Store all
scores/radii and selection for all ten models BEFORE any evaluation execution.
No evaluation-based selection, retry, threshold change or extra candidate.

Why divide alpha: selecting a candidate using its own calibration set cannot
retain the naive single-candidate coverage claim. Under exchangeability of
scene/query/noise pairs, the union bound over four per-model score bounds gives
marginal miscoverage <=0.1 for the selected candidate. This is marginal over
calibration and future draws, not conditional certainty for a saved model,
simultaneous coverage for all ten models, or robustness to distribution shift.
Fixed seeded scenes are reproducible evidence, not proof of exchangeability.
See [Angelopoulos and Bates](https://arxiv.org/abs/2107.07511) for the underlying
split-conformal order statistic; the candidate correction here is explicit.

## Evaluation, gates and limits

For each model, execute calibrated, fixed sigma=0.2 and zero controls on the same
20 queries, each under the same 20-step cap and supervisor. Even duplicate
commands are actually executed, not substituted with fabricated log rows.
Freeze all models, goals, radii and choices. Report per seed/source: selected
sigma/radius, active status, response coverage at the chosen radius and 0.1
tolerance, mean/max response, actual motor-change rate, goal error, collisions,
energy and steps. Zero response coverage is expected to be one; it cannot alone
pass the useful stochastic-exploration gate.

Gate requires, for EACH source curriculum, at least 4/5 training seeds select
nonzero sigma and mean held-out response coverage at tolerance0.1 >=0.9. Fixed
sigma and zero metrics remain visible regardless of result. No information-gain,
learning-efficiency, physical-safety or claim about unseen goal distributions.
Failure leaves TRA-63 In Progress; success accepts this bounded calibration
contract only. Reusing a trained inverse memory does not update learning here.

## Evidence

Full experiment twice with sockets/connection/DNS denied; compare every artifact
byte-for-byte within one locked platform. Raw training, models, calibration and
execution traces ignored under `experiments/runs/`. Version compact report,
manifest, verification and RESULTS in `experiments/session-10-exploration/`.
Pin runtime, consumed source, inputs, geometry identities and artifact hashes.
Never overwrite outputs. Tests protect corrected candidate selection, inactive
fallback, clipping/nonfinite guards, common random draws, frozen evaluation,
scene separation, real control executions and full replay. Calibration18000--
18039 is calibration-only; evaluation19000--19019 becomes spent. Reserve100--104
remains untouched, as do every physical/hardware/planning gate.
