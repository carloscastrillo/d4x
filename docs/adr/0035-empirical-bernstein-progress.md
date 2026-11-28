# ADR 0035: paired empirical Bernstein sensitivity (TRA-55)

Status: preregistered before implementation and outcomes, 2026-11-28. Base main: `93ceea9442e36164247e2afc1641db948d2382e4`. Synthetic fixed-state measurement study only. ADR 0034's 10/20 forward gate failure remains unchanged.

## Decision and design

Use 20 fresh natural GroundEnv reset seeds 29600--29619 and fixed safe action (0.7, 0.7). Freeze the old prediction from one observed reading and the refined prediction from the mean of 128 independently trained readings. Measurements use independent uniform [-0.06, 0.06] m noise clipped to physical [0, 2] m sensor bounds. Use a new explicitly recorded SHA256 seed namespace with independent old, train and holdout domains. The fitter and certificates receive only observed data and the full physical 2 m bound; neither clean truth nor synthetic noise support is supplied to them. Evaluate the frozen predictions on the same 8,192 independent holdout readings per scene. Do not use reserved scenes 28400--28439 or 100--104.

Four comparisons per scene: forward old to refined; a measurement-derived positive control shifted from refined by +0.12 m per coordinate when at most 1 m and -0.12 m otherwise, clipped to [0, 2], to refined; refined to itself (identity); and reverse refined to old. Classify true nulls and positives only retrospectively in the simulator audit. Identity is an arithmetic sanity check, not an independent null.

For paired per-reading loss difference d, use unbiased sample variance s², n=8192, full physical range width W=(2/3) sum(abs(old_norm-new_norm)), and delta=0.05/80. The one-sided lower bound is mean(d) - sqrt(2 s² ln(2/delta)/n) - 7 W ln(2/delta)/(3(n-1)). This follows Theorem 4 of Maurer and Pontil (2009), https://www.cs.mcgill.ca/~colt2009/papers/012.pdf, applied to -d affinely mapped to [0,1]; W=0 has exact zero gain and bound. This requires independent identically distributed holdout readings conditional on the frozen predictions; the sample size, predictions and comparison family are fixed before the holdout. The 80 bounds use a union bound. Run the existing paired Hoeffding certificate on the same observations and delta as a diagnostic comparator; no joint statistical claim is made for the diagnostic.

Primary gate: at least 12/20 forward certificates, at least 16/20 shifted positive certificates, at least three additional forward certificates over same-budget Hoeffding, zero audited nonpositive forward or reverse certificates, and zero identity certificates. Count a certificate only for a strictly positive lower bound. Record violations and exact conditional gains retrospectively, including probabilistically possible violations. No post-outcome retuning.

## Alternatives and consequences

ADR 0034's full-range Hoeffding approach is retained as diagnostic; empirical Bernstein may improve sensitivity when observed variance is low but adds a variance estimate and finite-sample penalty. The previous runner remains exactly reproducible. Preserve compact moments, hashes, source/protocol Git blob provenance, reconstruction instructions, and two independent offline byte-identical replay directories, with one retained in ignored runs. Report failures as well as passes. This study does not prove operational goal selection, real state dynamics, physical safety, or hardware performance.
