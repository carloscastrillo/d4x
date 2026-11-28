# Session 25: bounded-noise sensitivity (TRA-55)

ADR 0031 was published at `b13e8b6` before implementation and data, from
main `3e0a47664cb4aeb35f61c3cfba634537f991a5a7`. Twenty fresh resets
28800--28819 use ADR 0028's paired artificial mismatch and oracle controls,
128 training and 512 independent test readings. Records include every draw,
prediction, certificate and exact-population audit; the same test readings
and fitted prediction are shared by both comparisons.

The preregistered synthetic gate **passed**: mismatch 20/20 (threshold >=16),
oracle 0/20 (threshold <=2). The secondary full-cube certificate on the same
draws gives mismatch 0/20, oracle 0/20. There were 0/40 bound violations
against exact gain and no collisions. Mismatch exact gain ranged 0.0002226013
to 0.0035980957; lower bounds ranged 0.0000430493 to 0.0031104248. Minimum
normalized residual noise MSE was 0.000225. Clipping and small mismatch reduce
margin; the probabilistic confidence statement does not prohibit violations.
The prior ADR 0028 experiment failed and remains unchanged.

This is not an operational goal-selection result. Old predictions use a
privileged exact conditional mean and the tighter bound assumes a known noise
support; neither is available automatically in deployment. Before any such
selection, establish independently observable initialization and a validated
support assumption, and compare under realistic conditions with equal budgets.
No policy, home deployment, hardware or physical safety is validated here.

Two offline runs with Python socket creation and DNS disabled matched byte for
byte. Python 3.12.10 and locked NumPy 2.5.5, protocol and source hashes are in
`manifest.json`. From repository root on Windows with locked dependencies, run
`python -m d4x.noise_sensitivity --output <new-directory>` twice. Output paths
must not exist. The manifest uses Windows path separators; compare on the same
platform and runtime. SHA256: `records.json`
`a8f6ff621cbf9888c2d7bea2760a51d77042873103e8f5c36b9d8adef81b65e5`,
`report.json` `054393cb9a936bf73903302a00cec771690b25849ebb66721441d6e550eac926`,
`manifest.json` `e254c977f27bc18088b1d16ac14c8ae90da0f2a92379c95f039bebed81b6638c`.
Focused tests: 26 passed; Ruff and mypy passed. Known-answer test checks gain
0.0036, width 0.0072, radius approximately 0.000582 and LCB approximately
0.003018. The fitter sees only noisy training readings; the certificate uses
frozen predictions, test readings and the stated support assumption.
