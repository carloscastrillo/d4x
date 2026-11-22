# ADR 0001 — Analytic 2D baseline before learned cognition

Date: 2026-11-22. Status: accepted for this simulation slice; subject to PR review.
Issues: TRA-31, TRA-32, TRA-38, TRA-39, TRA-41, TRA-42.

## Context and critical review

The initial repository contains specifications, not executable components. The
PRD's pipeline is a sensible separation of responsibilities but not yet a
validated architecture. These gaps matter before algorithms or hardware:

1. The initial GRU/latent world model is premature: there is no demonstration of
   partial-observability difficulty, minimum representation needed, calibrated
   uncertainty or predictive baseline. Begin with analytic dynamics and simple
   observations; use a small learned dynamics baseline before a neural stack.
2. H1 confounds goal generation, curriculum, policy and representations. Coverage
   alone can improve without learning. Fix interaction budgets and held-out
   goals; compare uniform goals, progress-selected goals, frozen models and
   resets. Probe unreachable goals and pure sensor noise separately.
3. The schema must distinguish policy information from evaluation truth, applied
   commands from achieved motion, and terminal failure from time-budget cuts.
   These distinctions are implemented here; multimodal timing/masks are deferred.
4. Safety cannot be established by a Python collision check. Flight stabilization,
   watchdog, E-stop, battery protection and rollback still need physically
   independent enforcement. Simulation cannot provide those guarantees.
5. Persisted memory needs capacity/retention/corruption tests, not just a replay
   file. Online learning needs candidate promotion and rollback. Neither is
   implied by the transition exporter.
6. Scientific scaling needs procedural train/selection/test splits, paired seeds,
   uncertainty, failures and immutable provenance before parallel training. No
   distributed services, GPUs or multi-agent framework are warranted yet.
7. PRD gates G0–G5 and ROADMAP gates 0–6 use different names and contents.
   Reports must name the actual evidence; neither gate system passes in this
   session. E07-01 depends on hybrid-flight interfaces, which would delay even
   ground safety contracts: define a ground-only contract in a later review,
   without silently deleting existing Linear dependencies.

## Decision

Use Python 3.12.10, uv with a committed lockfile, pytest, ruff and strict mypy.
Runtime uses only the standard library. Three modules provide simulation,
controls and evaluation. No empty cognitive/hardware module hierarchy.

Integrate differential wheel kinematics analytically in <=20 ms substeps.
Collision checks sweep a finite disk along each chord with a conservative
curvature allowance. Any contact rejects the entire outer-step pose change;
commanded energy is still charged. This is conservative kinematics, without
slip, acceleration, impacts, friction or motor dynamics.

Policies only receive time, ideal center-to-surface range rays and energy.
Pose and obstacle geometry are evaluation truth. Random and reactive policies
are controls explicitly; neither learns. Separate policy and scene RNGs.

The custom reset/step interface has explicit terminal and truncated fields but
is **not Gymnasium-compatible**: no Gymnasium Env inheritance, spaces, reward,
reset info or checker validation. TRA-43 remains open. Add a small adapter when
the first learner needs it. PettingZoo adds no value for one agent.

## Alternatives and evidence consulted

- [Gymnasium Env API](https://gymnasium.farama.org/api/env/): retain the important
  termination/time-limit distinction and fresh observations; defer the dependency
  until integration with a learner is required.
- MuJoCo/PyBullet: useful candidates for contact/3D dynamics; not installed or
  benchmarked here. The analytic model is enough to test instrumentation and
  simple ground controls; it cannot rank wheel/wheg/flight hardware designs.
- [Forestier et al., IMGEP, JMLR 2022](https://arxiv.org/abs/1708.02190v3):
  self-proposed goals, progress and experience reuse motivate later independent
  experimental factors. This session does not implement IMGEP.
- [Original learned-goal exploration implementation](https://github.com/flowersteam/Curiosity_Driven_Goal_Exploration):
  consulted as research precedent; not imported and no reproduction claim.
- [Henderson et al., Deep RL that Matters](https://arxiv.org/abs/1709.06560v3):
  motivates multiple seeds and cautious comparative reporting. Five seeds are
  exploratory evidence, not a broad statistical or safety guarantee.

## Consequences and reconsideration

Offline reproduction after dependency provisioning is cheap and auditable.
Per-step JSONL, CSV, descriptive paired intervals, hashes and SVG trajectories
make errors inspectable. Large raw runs stay ignored; compact summaries are
versioned. A cached offline environment must be prepared for each OS/platform;
GitHub setup and package provisioning can use the network.

Synthetic Joules cannot predict battery life. Whole-step collision rollback and
three ideal rays bias motion. Grid coverage includes blocked cells and samples
only step endpoints. Bitwise replay is tested on the same Python/platform, not
across operating systems. Broader scenes, noise/latency/dropout, time-step
convergence, calibrated dynamics and budget-matched learning are next gates.

Revisit the backend when a measured experiment needs contacts, slope, dynamics,
slip or flight. Revisit representation complexity only after a simpler learner
fails a specified benchmark. Keep hardware selection undecided.
