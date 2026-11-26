# Session 15 — causal alignment under sensor faults

TRA-50. Protocol [6810328](https://github.com/carloscastrillo/d4x/commit/68103284713ca1999e29b4f82452131087c8d209)
predates implementation and outcomes. Config: [fusion.toml](../fusion.toml);
contract and gates: [ADR 0016](../../docs/adr/0016-causal-sensor-alignment.md).

The bounded synchronizer passes the simulated engineering gate. It masks expired
readings and preserves causal capture order; this does not demonstrate a learning
benefit, physical latency, clock-drift estimation or physical safety.

## Workload and controls

Four actual TRA-45 simulator episodes: scenes20000/20001, random/heuristic
controllers, noise seed11, 200 steps each at100ms. These are already spent scenes,
reused for engineering fault replay; no new generalization holdout is claimed.
The original reserve100--104 is untouched. Stationary bias is fit from measured
samples using the pinned, unchanged IMU protocol before motion collection.

Five channels arrive at different fixed simulated periods/delays. Ticks occur
50ms after the source grid. Gyro captures50--99 are suppressed, accel120 is
explicitly missing, the middle range component at126 is missing, and range80 is
delayed500ms. Both aligner and independent last-delivered hold receive the exact
same delivery stream. The aligner reads only decoded Frame fields, not audit truth.

## Observed results

| Quantity across four episodes | Result |
|---|---:|
| Source frames / aligned ticks | 800 /800 |
| Delivered single-channel packets | 2,760 |
| Baseline stale-but-valid channel/tick pairs | 208 |
| Aligned freshness/mask violations | 0 |
| Baseline capture regressions | 4 |
| Aligned valid-capture regressions | 0 |
| Older range captures explicitly ignored | 4 |
| Maximum stored channels | 5 |
| Gyro first fresh recovery | step100 in every episode |
| Maximum valid-channel capture skew | 400ms |

Each episode masks49 stale gyro ticks and2 stale range ticks. It exposes1 unseen
range tick,4 unseen energy ticks,2 partial range ticks and1 missing accel tick.
Maximum valid ages are range150ms, energy450ms, gyro150ms, accel/yaw50ms, all
within the predeclared per-channel budgets. Capture timestamps are preserved;
the400ms skew is reported, not hidden by retimestamping or claimed compensated.

The baseline keeps49 stale gyro and3 stale range channel/tick pairs per episode.
The extra stale range pair follows the delayed older packet replacing a newer
capture. The aligner rejects that replacement. Gyro recovers at the first
available live capture, without reusing old valid values behind a missing mask.
These are timing/validity outcomes, not sensor-value accuracy estimates.

## Reproducibility and limits

The focused suite passes11 tests, including analytical known-time/value cases,
atomic rejection, metadata/episode/order guards, missing/partial recovery and the
complete frozen protocol twice with Python socket/connection/DNS hooks denied.
All six artifacts match byte for byte:5,114,666 bytes per run. Compact
[report](report.json), [manifest](manifest.json) and [verification](verification.json)
reference the full ignored raw traces. Final full-suite and publication checks
are recorded in LOG and the PR.

No protocol, delay, age budget, scene or outcome threshold was tuned after results.
An initial implementation reused a validator requiring at least five statistical
seeds; that failed before any motion data was generated. Local scene validation
was corrected for this frozen two-scene engineering protocol, preserving the
existing statistical validator and all previous studies.

Single shared virtual clock, fixed synthetic delivery delays, known schema and
planar sensor model are deliberate limits. This is causal zero-order composition,
not interpolation or a probabilistic state estimator. There is no controller or
sensor-loss motor response connected. Freshness budgets require separate physical
measurement and safety validation before deployment. Previous failed prediction,
planning, skill-discovery and exploration gates stay open.

The fault study drops raw gyro channel deliveries after source generation. The
upstream IMU remains active and relative_yaw is still delivered. Whole-device
failure and propagation through dependent estimates require separate validation.
