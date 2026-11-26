# ADR 0017: observable-state aliasing counterexamples (TRA-55)

Status: frozen before generating fixtures or evaluating outcomes, 2026-11-26.
Follow-up to ADR0006, not a replacement for its failed data-scaling result.
TRA-55 is already In Progress and depends on accepted TRA-53. Linear tools
currently fail; no tracker mutation is claimed. Base: PR #13 at d929195.

## Question and fixed construction

Can the current three ranges plus executed action uniquely determine the next
ranges? Construct five counterfactual pairs using unchanged GroundEnv physics.
Each world has four disjoint circles, valid body clearance and the same body
state. Set the body at arena center, heading0 after reset(seed=0); reset only
initializes lifecycle/energy, and its generated geometry is explicitly replaced.
These are designed interventions, not procedural holdout scenes or new seeds.
Reserve100--104 and all natural-scene evaluation blocks remain untouched.

For each configured magnitude c, execute (-c,+c) for one default100ms step.
Place the differing circle along the resulting pure-turn angle
2*c*wheel_speed_m_s*dt_s/wheel_base_m. World A uses the configured far distance
and radius0.30m; world B uses the near distance and radius0.25m. Both contain
three identical radius0.25m distractors at (1,1), (1,arena-1), (arena-1,1).
All positions, actions and thresholds are frozen in aliasing.toml/the formulas
here before reading simulator outcomes. No original simulator code is changed.

Record the actual current/next Frame packets, executed action, collision/safety
status and separate pose/map audit. The current packets and executed actions
must be exactly equal within each pair; distinct next readings certify aliasing.
The observable feature key is current ranges plus executed wheels. Pose, map,
fixture identity and hidden-world label are not additional predictor inputs.

## Exact finite-population controls

Assume worlds A/B equally likely for this controlled population. Independently
add +/-sigma to only the next central range, for sigma0 and0.03m; enumerate all
four equally weighted outcomes, including duplicate values at sigma0. This is
known bounded measurement noise for analysis, not a physical sensor calibration.
Require all enumerated readings inside the sensor range; do not clip them.

For any point prediction p based on the common observable key:

    population MSE(p) = MSE(p, mean(A,B)) + sum((A-B)^2)/12 + sigma^2/3

MSE averages the three ranges and uses meters squared. The second term is the
conditional aliasing floor under this fixed representation; the third is known
added noise. Also report normalized MSE divided by range_m squared. A richer
observation/history may reduce aliasing; this is not irreducible physical noise.

Compare persistence, the conditional-mean oracle and a hidden-world oracle.
Both oracles are audit controls, not trained/deployed models. The conditional
mean knows the population but cannot identify its hidden world; the hidden-world
oracle knows the clean target and leaves only added noise. No model is fitted,
selected or promoted. Positive residual at the known conditional mean shows why
raw prediction error alone cannot certify novelty; no curiosity-policy robustness
or resistance to actual noisy loops is claimed.

Enumerate the smallest L-infinity radius covering95% of this finite population.
Because four outcomes have equal weight,95% requires all outcomes. Report the
best possible coverage at the frozen0.2m radius using the central coordinate;
other coordinates must agree across worlds. This bound applies to these fixtures,
not to a natural-scene marginal frequency or the existing planning benchmark.

## Gates and evidence

All five pairs must have identical current packets/observable keys/executed
commands, accepted unclipped actions and no collision. Require central next-range
gap>=0.5m, unchanged side ranges, exact finite-population MSE decomposition within
1e-12 and all nonzero-noise outcomes valid. Demonstrate that a0.2m radius cannot
cover95% in the controlled pairs; do not reinterpret this as a general calibrated
interval guarantee. Failure is valid evidence; do not tune fixtures after outcomes.

Run the complete protocol twice with Python socket/connection/DNS hooks denied.
Create new output directories, preserve pairs/report/manifest and verify every
artifact byte, source/protocol/lock hash against Git. Tests include independent
known-number risk/coverage oracles and actual simulator transitions. No hardware,
new dependency, new sensor, altered policy or reward implementation is required.
TRA-55 remains incomplete at its broader noise-aware-learning/reward boundary;
previous failed usefulness/planning/skill gates and all physical gates stay open.
