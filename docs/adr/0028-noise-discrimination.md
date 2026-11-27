# ADR 0028: distinguish fitted mismatch from repeated measurement noise (TRA-55)

Status: proposed; frozen before implementation and results. Base main
83d14e60baef4b0ab4e034870e9eca7c03598322. This is a controlled simulation
experiment, not an estimator of physical sensor noise or a robot policy.

For each fresh ordinary GroundEnv scene seed 28700--28719, reset and execute
(0.7, 0.7) once. Fix this state/action and its three clean next-range values.
Construct an iid measurement population by adding independently per channel
+/- 0.06 m with equal probability, clipping to [0, 2] m. Its exact conditional
mean is computed from the two clipped values, only for constructing and auditing
controls. For each scene two matched populations share the same measurement
law, train and test draws: mismatch initializes old prediction to clip(mean +
0.12 m), noise control initializes it to the exact mean. This deliberately
artificial mismatch and oracle control isolate learning opportunity, not natural
model error. Fitting gets only 128 noisy training readings and returns their
channel means; no labels, true outcome, noise amplitude or scene identifier enter
the fitted predictor. Predictions freeze before 512 independently drawn test
readings. SHA256-domain separate train and test streams for each scene; use a
uniform Rademacher noise per channel. No previously used scenes or reserved
100--104 and 28400--28439 are consumed.

Reuse ADR0019's paired MSE-gain lower bound, with delta 0.05/40 for all 40
comparisons. Primary discrimination passes only if >=16/20 mismatch cases
certify positive gain and <=2/20 oracle noise controls do so. Report each
certificate and exact expected gain and residual single-reading MSE as audit
truth. Also check each bound against exact gain and report violations separately;
the confidence guarantee is family-wise probabilistic, not deterministic. A
positive residual with no certified gain illustrates persistent feedback noise,
not proof that its cause can be identified without intervention. No tuning.

Contingent phase, preregistered now: even if discrimination passes, do not run
goal selection in this experiment. The artificial oracle initialization and
fixed-state samples cannot give a deployable goal selector without granting it
hidden truth; an equal-budget goal-selection comparison would be misleading.
No hidden outcomes or audit labels are policy inputs. No conclusions about
real-world generalization, safety, or completion of TRA-55.

Run twice offline to distinct create-only directories and compare all artifact
hashes; pin source, protocol, lock and runtime. Include each scene, prediction,
sampled reading, comparison and exact-population audit; test stream separation,
clipping, fixed state/action, and gain math. Record results and limitations in
session-24 and LOG. No new dependencies, hardware, policy or prior gates.
