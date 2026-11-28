# ADR 0038: state-conditioned predictive progress (TRA-55)

Status: preregistered before implementation, training and outcomes, 2026-11-28. Base main: `c6e7679e32feda1cea8880546bba754b9b70c31a`.

## Decision

Use disjoint fresh TRAIN resets 40100--40355 and TEST resets 41000--49191 inclusive, excluding reserved 28400--28439 and 100--104. Reuse ADR 0037's six commands, simulator supervisor, noise, observation generation, scoring and incident handling exactly. Each episode is one observation. No episode is dropped. Compare persistence, pooled TRAIN mean next-minus-current correction per time and channel, and a correction fitted on the same TRAIN episodes per time, channel and current observed scalar bin [0,1/3), [1/3,2/3), [2/3,1]. Bins with fewer than 20 training observations use that time/channel pooled correction. Freeze both fits before TEST; predict by clipping current observation plus correction to [0,1]. All methods receive the same observations, without hidden truth or online policy.

For each TEST episode use the mean across all 18 squared-loss differences, persistence minus conditioned and pooled minus conditioned. Conditional on frozen TRAIN fits, model the deterministic seeded TEST generation as IID episodes. For the former, W=(4/(3H)) sum over time/channel of max_bin |delta|; for the latter replace the maximum by max_bin |delta - pooled|. Clip is 1-Lipschitz; each paired difference is bounded in absolute value by twice that prediction difference, so W is a full width. Apply the one-sided empirical Bernstein lower bound of ADR 0035 (Maurer and Pontil Theorem 4), unbiased episode variance, n=8192, L=ln(2/0.025), mean - sqrt(2*s²*L/n) - 7*W*L/(3*(n-1)); zero width has exact zero gain. Allocate 0.025 to each of two confirmatory contrasts, union bounded at 0.05. The gate requires at least 5% relative gain versus persistence and both lower bounds strictly positive. No tuning against TEST.

## Consequences

Report both contrasts, episode variances, fits, widths, incidents and expected final-step time limits. Retain compact versioned results, source/lock/protocol hashes and two independent offline byte-identical replays. The synthetic fixed-command distribution and IID conditional model limit inference; this is neither online learning nor evidence of general goal selection, hardware performance or physical safety. Keep historical runs unchanged and TRA-55 open when its broader criteria remain unmet.
