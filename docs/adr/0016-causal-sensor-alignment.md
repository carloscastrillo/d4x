# ADR 0016: causal sensor alignment and explicit dropout (TRA-50)

Status: protocol frozen before implementation or fault-study outcomes.
TRA-50 depends on TRA-45, accepted for planar inertial sensing. Linear access
currently fails; its last verified dependency state is recorded rather than
claiming a new tracker update. Branch `tra-50-temporal-fusion` starts at PR #11,
independent of the documentation-only privacy PR #12.

## Context and decision

Frame v1 preserves capture times and missing masks but does not enforce ordering
across packets. Replacing all timestamps with a fusion tick would hide sensor
age. Holding the last delivered value forever would conceal outages and could
regress to an older capture when a delayed packet arrives.

Implement a bounded causal synchronizer for one episode and one already shared
clock. Its explicit expected channel templates fix name, shape, unit, coordinate
frame and calibration identity; no template value becomes a sensor reading.
Keep at most the latest capture per expected channel. Reject episode/packet
order/time regressions, unexpected channels, incompatible metadata and conflicting
same-time readings before changing state. Sequence gaps are permitted: freshness
handles missing packets. Ignore delayed older channel captures and report them.

At a nondecreasing requested tick, emit a Frame v1 in stable configured order.
Keep actual capture times and values for fresh channels. Represent never-seen,
explicitly missing and stale readings with None, not zeros. New explicit missing
components supersede older valid components immediately. Report channel ages,
unseen/missing/partial/stale/fresh status and capture skew separately from learned
features. Freshness includes the exact configured age boundary. Do not sample
before the latest ingested assembly time or retrospectively revise output.

This is temporal multimodal composition with zero-order hold, not interpolation,
a Kalman attitude estimator, a learned encoder or clock-drift correction. Existing
producer/learner observation APIs and archived scientific results stay unchanged.
No controller is connected to this prototype. Sensor-loss motor responses remain
the independent safety supervisor's responsibility.

## Frozen engineering experiment

Configuration: `experiments/fusion.toml`. Reuse TRA-45's unchanged transducer,
stationary measured-bias fit, noise seed11 and the already used scenes20000/20001
under random/heuristic controllers: four 200-step episodes, 100ms source period.
This is fault-replay validation, not a new learning/generalization holdout. The
original reserve100--104 remains untouched. Source truth stays audit-only; the
aligner reads only actual Frame fields.

Deliver channels at configured integer step periods and simulated fixed delays;
sample at capture-grid time plus50ms. Suppress gyro steps50--99, explicitly mark
accel120 all-missing, mark the middle range component missing at126, and delay
range80 by500ms. These choices precede outcomes. They exercise initialization,
multiple rates, delay, outage, partial failure, recovery and late older delivery.
Delay/freshness budgets are engineering test values, not measured hardware limits.

Compare against an independent last-delivered hold baseline without freshness
or per-channel capture-order rejection. Both receive the same delivery stream.
Record source packets, ordered deliveries, aligned frames/diagnostics and baseline
ages/capture regressions; retain source/protocol/lock/artifact hashes. Write to
new output directories. Execute the complete protocol twice with Python sockets,
connections and DNS denied and compare every artifact byte for byte.

## Gates and limits

- No output capture from the future; every fresh numeric channel age is within
  its own configured budget. Stale and never-seen channels have no valid values.
- Preserve explicit missing components and metadata; record actual ages/skew.
  A delayed older packet cannot roll a channel back. Invalid packets must not
  partially mutate state. Storage remains bounded by the five expected channels.
- Demonstrate outage detection and first available fresh recovery, unseen startup
  and partial failure using analytical timeline/known-value unit checks as well
  as the actual simulator replay. The baseline must expose stale-valid readings
  and at least one capture regression, proving the faults reached the test.
- Require deterministic replay and passing targeted/full checks before accepting
  the simulated synchronization contract. Do not infer physical latency, clock
  synchronization, learning benefit, navigation or physical safety.

Keeping only one sample per channel avoids a queue, interpolation dependencies
and generic middleware. Its deliberate limit is online causal ticks only; upgrade
to bounded history/multi-clock estimation only when an actual producer requires
it and a separate protocol measures the effect. A changed calibration/schema
requires a new synchronizer rather than silently mixing old and new captures.
