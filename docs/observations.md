# Observation frame v1

TRA-44, [ADR 0013](adr/0013-versioned-observation-frames.md).

`Frame.to_json()` emits canonical sorted-key JSON. `Frame.from_json()` validates
all fields and returns frozen tuples/classes. Every field below is required on
the wire; optional metadata is represented as null. Duplicate/unknown fields,
unsupported versions/units, NaN/infinity, booleans as numeric readings/times,
negative timestamps/sequences, duplicate channel names, future captures and
inconsistent masks are rejected.

| Frame field | Meaning |
|---|---|
| schema_version | Integer1 |
| episode_id | Nonempty identifier for one continuous monotonic clock domain |
| sequence | Nonnegative packet index, increasing within that episode |
| time_ns | Nonnegative monotonic assembly time in nanoseconds |
| channels | Nonempty array of distinct named sensor vectors |

| Channel field | Meaning |
|---|---|
| name | Unique sensor/feature-vector name within this frame |
| time_ns | Capture time in the same episode clock, <=frame time |
| frame_id | Named coordinate convention; never infer axes from vector size |
| unit | One of1, m, s, rad, rad/s, m/s^2 (SI vocabulary) |
| values | Nonempty vector of finite numbers or null |
| valid | Boolean vector; true exactly where values is not null |
| calibration_id | Local immutable calibration/model revision, or null if unknown |
| confidence | Optional [0,1] producer score; null if unknown; not assumed probabilistically calibrated |

Consumers must check modality-specific dimensions, physical domains and frame
conventions before normalization. Unit vocabulary alone cannot certify that a
producer measured the right quantity. Do not consume episode/sequence/metadata
as learned numeric features. A mask is obligatory input when using a channel with
missing components; no decoder silently converts null into zero. Confidence0
is a score, not automatic permission to use a reading; validity is separate.

No channel means the modality is unavailable. An all-null vector records a known
channel failure at an explicit capture time. Stale data can be represented with
an earlier timestamp; the application must apply its own measured freshness
policy. Frames neither merge timebases nor enforce cross-frame order. A consumer
must reject duplicates/out-of-order packets within an episode and reset ordering
state only on an explicitly new episode. Serialization itself makes no timing,
privacy, physical-safety or transport-integrity guarantee.

## Current simulation producer

`from_ground(observation, episode_id, sequence)` maps actual readings, without
pose, obstacle map or scene identity. It does not replace legacy vectors.

| Channel | Shape/unit | Frame and calibration |
|---|---|---|
| ranges | 3,m | sim-planar: ray offsets(-pi/4,0,+pi/4) relative to simulator heading, in stored order; sim-ideal-range-v1 |
| energy | 1,dimensionless | body: remaining fraction; sim-energy-proxy-v1 |

`sim-ideal-range-v1` means ideal zero-noise analytic ray distance, identity scale1
and offset0, clipped by the simulator's configured range. The full simulator
config/source hash belongs in run provenance; this ID does not fix a2m range
for every future Config. `sim-energy-proxy-v1` identifies the documented
uncalibrated synthetic energy model; it is not hardware battery calibration.
Both producer confidence scores remain null. No confidence probability or absent
hardware observation is invented.

```python
from d4x.observations import Frame, from_ground
from d4x.sim import GroundEnv

env = GroundEnv()
frame = from_ground(env.reset(seed=42), "episode-42-a", 0)
restored = Frame.from_json(frame.to_json())
assert restored == frame
```

CLI: `uv run --offline --frozen python -m d4x.observations`.
`Frame.to_dict()` exports the same wire fields as independent mutable containers
for embedding in a larger local log; changing them cannot mutate the frame.

## Planar inertial extension (TRA-45)

The [IMU protocol](adr/0014-planar-inertial-sensing.md) adds three channels:

| Channel | Shape/unit | Frame and calibration |
|---|---|---|
| gyro | 3,rad/s | body-flu(x forward,y left,z up), raw sampled rates; sim-imu-noisy-v1 |
| accel | 3,m/s^2 | body-flu, raw specific force(+g on z at level rest); sim-imu-noisy-v1 |
| relative_yaw | 1,rad | episode-heading(initial yaw0, positive counterclockwise), bias-corrected; sim-imu-fit:SHA256 |

Raw inertial channels include modeled bias/noise; their model ID does not mean
that fitted bias was subtracted. The fitted ID on relative_yaw references the
saved measurement-derived BiasFit used by the integrator. All confidence values
stay null. Ground truth is separate audit data, not a channel. This surrogate
resolves only planar motion and finite-difference acceleration, not3D flight,
real impact dynamics, absolute heading or drift-free localization.

Adding a producer requires its dimensions/unit/axes/calibration/clock description
and tests. Camera/audio/tactile producers, temporal fusion, deployment and
sensor-loss motor responses remain separate work.
