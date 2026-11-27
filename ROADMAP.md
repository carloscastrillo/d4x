# D4X roadmap

Linear project P-TRA-2 is the live source of truth for issue scope, priority, dependencies, and status. This is a high-level conceptual roadmap; dates are not committed.

- **Gate 0 — Foundation:** requirements, safety assessment, repository standards, experiment protocols.
- **Gate 1 — Simulation baseline:** compact reproducible embodied environment with energy, observations and random/heuristic baselines.
- **Gate 2 — Autotelic cognition:** world model, goal generation, intrinsic motivation, skill discovery, robust evaluations.
- **Gate 3 — Multimodal representation:** vision/audio/touch and sensor fusion, with ablations.
- **Gate 4 — Ground body:** mass budget, CAD, printing, power system, wheel/wheg comparison, independent motor safety.
- **Gate 5 — Flight system:** thrust-to-weight, protected rotors, stand-alone stable controller, controlled landing/transitions.
- **Gate 6 — Hybrid autonomy:** learned strategy selection, memory across sessions, completely offline robot demonstration.

**Gate policy:** no milestone can pass on aspirational claims. Record metrics, baselines, failures, safety evidence, and reproducible artifacts.

## Verified checkpoint — 2026-11-26

Latest scientific source: [8ef8215 / PR14](https://github.com/carloscastrillo/d4x/pull/14),
[181 passing CI tests](https://github.com/carloscastrillo/d4x/actions/runs/45799538400).
This checkpoint does not promote any entire gate above or certify physical operation.

- [Sensory goal practice](experiments/session-08-reaching/RESULTS.md) improves
  held-out sensory success from10.75% untrained to28.50%. Uniform practice reaches
  28.875%; a benefit from progress-based goal selection is not established.
- [Bounded memory](experiments/session-13-memory/RESULTS.md) persists and recovers
  correctly, but recurrence fails its predictive-benefit gate. Persistence,
  representation quality and useful planning confidence remain separate results.
- [Causal sensor alignment](experiments/session-15-fusion/RESULTS.md) masks stale
  readings and preserves capture order under designed delivery faults. Its five
  channels and timing budgets are not a physical sensor/safety validation or a
  new learner observation version.
- [Observable aliasing](experiments/session-16-aliasing/RESULTS.md) demonstrates
  identical inputs with~0.55m next-range disagreement in five manual state/map
  interventions. Conditional mean and hidden-world controls are audit oracles.
  The bounds are conditional on the designed populations, not natural-scene
  frequencies or standard-reset reachability estimates.

### Research order informed by the evidence

1. Continue TRA-55: evaluate a measurement-derived uncertainty/learning signal and
   its actual reward-loop behavior under controlled noise and partial observation.
   The current exact diagnostic does not implement that estimator or policy.
2. Measure what information a simulated perception extension (TRA-46) adds before
   defaulting to a larger model. Version any new learner features, masks and
   calibration provenance; retain independent controls and untouched evaluation.
3. Revisit TRA-56 rollouts only with an explicit causal input/state contract and
   a new frozen split. Future true readings cannot be supplied as imagined state.
   Existing failed planning-confidence and usefulness gates remain failed.
4. Evaluate transferable, context-aware effects in TRA-61 before promoting
   repertoire reuse/ablations. Current diverse open-loop effects fail transfer;
   TRA-63's calibrated zero-noise fallback supplies no useful exploration.
5. Keep hardware/flight outside the current work. The [privacy policy PR12](https://github.com/carloscastrillo/d4x/pull/12)
   still lacks OS/traffic/radio acceptance; deployment prerequisites and independent
   physical controls are not inherited from software tests.

Linear dependencies and priorities remain authoritative. Browser verification on
2026-11-26 confirms TRA-54 (functional memory) and TRA-50 (simulated temporal
alignment) Done, with final CI and acceptance evidence linked. TRA-35 and TRA-55
retain their unpassed broader acceptance requirements. TRA-88 is Done after
[PR15/204 passing CI tests](https://github.com/carloscastrillo/d4x/actions/runs/45866962458):
versioned bounded storage and explicit legacy migration, without boot durability.
TRA-55's [paired progress study](experiments/session-18-progress/RESULTS.md) now
validates a measurement-derived batch signal under fixed iid assumptions;
its actual reward-policy integration and natural-scene generalization remain open.
No major PR has been automatically merged.
