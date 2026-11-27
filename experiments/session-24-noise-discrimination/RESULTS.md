# Session 24: repeated measurement noise (TRA-55)

ADR 0028 was committed and pushed as `2dcc9ac` before implementation or data.
Twenty fresh ordinary simulator scenes, each with a fixed initial state and
(0.7, 0.7) action, supplied a matched artificial mismatch and oracle-mean
noise control. Each has 128 training and 512 independent test draws; both
controls share draws. Full samples, frozen predictions, finite-population audit,
and provenance are in the accompanying JSON files.

The preregistered discrimination gate **failed**: positive certificates were
0/20 for mismatch (required >=16), and 0/20 for noise (required <=2). Zero of
40 lower bounds exceeded exact gain; minimum noise-floor MSE was 0.000225
(normalized), and no transition collided. The control's zero certificates do
not demonstrate useful discrimination when the mismatch also fails.

Sensitivity diagnosis: for mismatch, exact gains ranged 0.000223--0.003595
(mean 0.001903), whereas full-unit-cube Hoeffding radii ranged
0.002298--0.009847 (mean 0.006030); per case the radius exceeds the exact gain.
The observed lower bounds ranged -0.006365 to -0.002081. Thus at the frozen
512 readings the bound could not certify any of the 20 realized mismatch
comparisons, even if every test draw took the most favorable value in its
finite support. Enumerating the eight support corners gave a maximum possible
lower bound of -0.001647 across those fixed fitted predictors.
This is a power limitation, not evidence that the mismatch is irreducible or
that the estimator can distinguish real noise. The oracle and offset are
experimental interventions, inaccessible to an operational policy. The
contingent goal-selection phase was not run because the gate failed.

Two offline runs matched byte for byte: `records.json` SHA256
`86fb047e7b19e113016cfd667c3fa569db8d2a0fe2e949cd181bd144953e65cd`,
`report.json` `1511f07264a5d8cba71cbcbf9ccfca0eb032c7a8f807ccb8d9501439d24c0dde`,
and `manifest.json` `d386337368d0940c36bf797c79d778c08294504cf40af767c80cbcf76f8365c7`.
Run with `python -m d4x.noise_discrimination --output <new-directory>`.
Python 3.12 and locked dependencies are recorded in the manifest. Focused
progress and new tests: 24 passed; Ruff and mypy passed. This does not validate
physical uncertainty, a reward policy, hardware, or complete TRA-55.
