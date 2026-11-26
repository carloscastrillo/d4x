# Session 16 — identical inputs, different next ranges

TRA-55 follow-up; [protocol6e9ae0d](https://github.com/carloscastrillo/d4x/commit/6e9ae0db11050b436dbd96636b4d68108aa47355)
was published before fixture generation or outcomes. [ADR0017](../../docs/adr/0017-observation-aliasing.md)
and [aliasing.toml](../aliasing.toml) fix all geometry, commands and thresholds.

Five actual simulator pairs have byte-identical current Frame packets and the
same accepted executed action, but next central ranges differ by about0.55m.
No contact or clipping occurred. This certifies an observable-state ambiguity
for these controlled pairs under the current three-range/action representation.

## Exact finite-population results

Worlds A/B have equal assumed probability in this diagnostic. Independent bounded
noise adds +/-sigma only to the next central range. All four outcomes are
explicitly enumerated, not sampled from an unknown sensor distribution. MSE
averages three ranges in meters squared; normalized MSE divides by2m squared.

| Across all five pairs | No added noise | +/-0.03m noise |
|---|---:|---:|
| Conditional aliasing MSE floor(m2) | ~0.025208333 | ~0.025208333 |
| Known added-noise MSE floor(m2) | 0 | 0.000300000 |
| Conditional-mean oracle MSE(m2) | ~0.025208333 | ~0.025508333 |
| Conditional-mean oracle normalized MSE | ~0.006302083 | ~0.006377083 |
| Minimum L-infinity radius for95% | ~0.275m | ~0.305m |
| Best coverage at radius0.2m | 50% | 50% |

The conditional-mean oracle knows the full population, but cannot identify the
hidden world from the common input. The hidden-world oracle knows the clean
future target and leaves only the added-noise floor. Both are audit controls;
no learned predictor or new policy is evaluated. Independent known-number tests
verify the risk/coverage formulas, and an identical-world negative control
removes the aliasing floor while preserving only known added noise.

The checked identity is:

    risk(p) = MSE(p, mean(A,B)) + sum((A-B)^2)/12 + sigma^2/3

The observed clean gap is0.5499999999999985--0.5500000000000005m. The largest
identity error is below1e-12. A predictor using identical inputs must make the
same point prediction for both worlds; more data alone cannot remove this
conditional ambiguity with that representation. A richer observation/history
may resolve it. This floor is not irreducible physical sensor noise.

## Scope and evidence

The body is placed at arena center and the map is explicitly intervened after
reset(seed=0). These are ten designed one-step transitions with unchanged physics,
not natural procedural holdout scenes, independent statistical replications or
measurements of failure frequency. Geometry/body validity is checked at the
intervened pose; reachability from the standard reset distribution is not tested.
Reserve100--104 and existing natural-scene holdouts remain untouched.

A positive expected prediction error persists even at the known conditional mean.
It therefore cannot, by itself, establish novelty. This is an inference from the
finite-population identity, not a noisy-loop policy experiment or a deployed
uncertainty estimator. TRA-55 stays In Progress at its broader learning/reward
acceptance boundary. Previous failed data-scaling/planning/skill/exploration gates
and every physical gate remain open.

Nine focused tests pass (0.37s), including actual packet/step equality, known-number
risk/coverage, identical-world control, malformed parameter rejection and the full
protocol twice under Python socket/connection/DNS denial. Three artifacts match
byte for byte:45,302 bytes/run. Earlier/final pair/report bytes also match after
strengthening rejection of impossible noise parameters; the frozen protocol and
all scientific outputs are unchanged. Source/protocol/lock/test hashes were
checked against working and staged Git bytes. This is within-platform replay;
no OS isolation or cross-platform byte identity is certified.

Full [pairs](pairs.json), [report](report.json), [manifest](manifest.json) and
[verification](verification.json) are preserved here; the complete small synthetic
source pairs are reviewable without regenerating them. Run with a new directory:

```powershell
uv run --offline --frozen python -m d4x.aliasing --output experiments/runs/aliasing-run
```
