# Causal sensor alignment (TRA-50)

[ADR 0016](adr/0016-causal-sensor-alignment.md) freezes the contract and fault
protocol. [Session 15](../experiments/session-15-fusion/RESULTS.md) records the
actual simulator replay and its independent last-delivered hold control.

`Synchronizer(episode_id, templates, max_age_ns)` uses the immutable
[Frame v1](observations.md) channels as schema templates, never as initial
measurements. Declare one age budget per expected channel. A new episode,
calibration, shape, unit or coordinate convention requires a new synchronizer.
All input channels must already share one episode-local clock.

`push(frame)` validates the whole packet before any state changes. Packet
sequences increase; assembly times cannot regress, but sequence gaps and equal
assembly times are allowed. Channel captures older than the stored capture are
ignored and their names returned. Equal captures may repeat exactly; conflicting
values or metadata at the same capture time are rejected. A failed packet does
not advance the ordering cursor or partially replace another channel.

`sample(time_ns)` emits an immutable Frame with a new sequence in template
order. Requested ticks cannot decrease or precede the latest ingested packet.
Equal ticks are allowed with distinct output sequences; earlier output objects
are never revised. Captures keep their original timestamps. Freshness includes
the exact age boundary, and no interpolation, extrapolation, numeric blending
or coordinate conversion is performed.

| Diagnostic state | Output |
|---|---|
| unseen | No capture received; all values None, age None, placeholder capture time0 |
| fresh | All components present, age within budget |
| partial | Fresh capture with some components explicitly None |
| missing | Fresh capture with every component explicitly None |
| stale | Capture older than budget; all components and confidence masked to None |

Absent channels retain their last capture only until its budget expires. A new
partial/all-missing capture immediately supersedes the old valid components;
there is no per-component backfill. Ages and capture skew are separate diagnostics,
not automatically learned features. Skew is max minus min capture time among
currently valid channels (zero for one, None for none). It does not estimate
clock drift or compensate delivery delay. Storage is one capture per expected
channel, five in the current experiment.

```python
from d4x.fusion import Synchronizer
from d4x.observations import from_ground
from d4x.sim import GroundEnv

packet = from_ground(GroundEnv().reset(seed=42), "fusion-example", 0)
sync = Synchronizer(
    packet.episode_id, packet.channels, {"ranges": 100_000_000, "energy": 500_000_000}
)
sync.push(packet)
aligned = sync.sample(50_000_000)
assert all(age.state == "fresh" and age.age_ns == 50_000_000 for age in aligned.ages)
later = sync.sample(200_000_000)
assert not any(later.frame.channels[0].valid)
assert later.frame.channels[1].valid == (True,)
```

Run the frozen engineering study in a provisioned environment with a new output
directory:

```powershell
uv run --offline --frozen python -m d4x.fusion_experiment --output experiments/runs/fusion-run
```

Six files preserve calibration samples/fit, real source packets, injected delivery
stream, aligned/baseline packets, results and provenance. Actual source audit truth
is never passed into the synchronizer. Replay checks run with the Python test
socket/connection/DNS hooks denied; this does not isolate the OS or native code.

This prototype is not connected to a controller. Its freshness budgets and delays
are simulated test values, not measured hardware limits or safe motor-response
thresholds. Existing experiments/learners keep their prior observation contracts;
asynchronous masked frames require an explicitly compatible consumer. No physical
latency, multi-clock synchronization, estimator accuracy, policy improvement or
flight safety is established here.

The fault study drops raw gyro channel deliveries after source generation. The
upstream IMU remains active and relative_yaw is still delivered. Whole-device
failure and propagation through dependent estimates require separate validation.
