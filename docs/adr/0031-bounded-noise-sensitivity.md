# ADR 0031: bounded-noise sensitivity of paired progress (TRA-55)

Status: frozen before implementation and results. Base main
3e0a47664cb4aeb35f61c3cfba634537f991a5a7. This is a controlled synthetic
sensitivity experiment, not an operational noise estimator or robot policy.

Repeat ADR 0028's fixed action (0.7, 0.7), paired artificial mismatch and
oracle-noise control on 20 fresh ordinary GroundEnv resets 28800--28819.
Each channel has independently sampled +/-0.06 m noise, clipped to [0, 2] m;
128 training readings fit channel means and 512 independent test readings
are used for both paired comparisons. The exact conditional mean is used only
to construct the artificial old predictions and audit results. The fitter and
certificate receive neither clean truth nor the mean; the certificate assumes
the known synthetic support span at most 0.06 per channel after division by 2 m.
Train and test streams remain SHA256-domain-separated. No reserved scenes
28400--28439 or 100--104, hardware, policy, or other studies are touched.

Use paired normalized three-channel MSE differences d with family-wise delta
0.05/40. For frozen old and fitted predictions, define
W = (2/3) * sum(abs(old_norm - new_norm)) * 0.06 and
LCB = mean(d) - W * sqrt(log(40/0.05)/(2*512)). Certify positive iff LCB > 0.
Preserve the existing certify function and its defaults. The primary gate is
at least 16/20 positive mismatch certificates and at most 2/20 positive oracle
controls. Compare every bound with the exact population gain for audit; this
probabilistic family-wise guarantee permits violations. A full-cube bound on
the same frozen draws may be reported as a secondary control. Known answer:
with no clipping, perfect fitted mean and old shifted 0.12 m in all channels,
exact gain is 0.0036, W is 0.0072, radius approximately 0.000582 and expected
sample LCB approximately 0.003018. Clipping and small mismatch reduce power.

Run twice offline in distinct create-only directories and compare artifact bytes,
source and protocol hashes. Record individual draws, certificates, exact audit,
reproduction, limitations and tests under session-25 and LOG. Retain ADR 0028's
failed result. Even a positive synthetic gate does not justify operational goal
selection: privileged old initialization and the assumed noise support must be
replaced by independently validated, observable initialization and support,
then tested under realistic conditions and equal-budget controls. No new policy
or home deployment follows from this experiment.
