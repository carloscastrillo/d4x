# ADR 0013: explicit observation frames (TRA-44)

Status: proposed contract; accept after schema/adapter tests, offline checks and
review. Blocker TRA-38 is Done. This is a contract deliverable, not a new sensor,
fusion algorithm or change to prior experiment features.

## Context and decision

Three ideal rays alias context; open-loop effects do not reliably transfer and
the tested global exploration calibration abstains. Additional sensing needs
explicit timestamps, missing-data semantics, units and calibration provenance
before it enters any learner. Current GroundEnv/Gym/dataset observation versions
already underpin reproducible evidence; preserve those APIs and archived hashes.

Add one standard-library packet module with frozen `Channel` and `Frame`, strict
JSON decode and a real GroundEnv adapter. Reuse duplicate/nonfinite JSON checks.
Each channel has a vector of finite numbers or None, capture timestamp, unit,
coordinate-frame name, optional calibration ID and optional confidence.
The wire format carries a Boolean validity vector derived from None values;
decoding rejects disagreement. Never fill unavailable camera/audio/IMU values
with zeros. Absent modalities are absent channels; an all-missing channel is an
explicit sensor failure, retaining its vector dimension.

Frames contain an episode/clock-domain ID, nonnegative sequence, assembly time
and distinct channel names. Capture times cannot exceed assembly time. Clocks
are monotonic nanoseconds within an episode, not wall time. A new simulator
reset needs a new episode ID; sequence/time ordering across packets remains the
ingestor's responsibility. This format does not perform synchronization, clock
conversion, freshness rejection or fusion (TRA-50).

## Integration and alternatives

The only current producer maps actual simulator ranges and synthetic energy,
using rounded virtual seconds-to-nanoseconds. It exposes no pose/map/scene seed.
It does not change GroundEnv, Gym, datasets or policies. The executable example
`python -m d4x.observations` emits and validates a real frame; tests exercise a
complete simulator episode, malformed packets, missing components and replay.

JSON/tuples avoid a new dependency, transport or storage subsystem. Protobuf,
ROS messages, schemas for raw images/audio, generic sensor registries and
multi-clock transports are deferred until actual producers require them.
Feature-vector dimension/unit/frame conventions are specified in
`docs/observations.md`. Unsupported wire versions/units and unknown fields fail
explicitly. Extending vocabulary/semantics requires a versioned decision;
numeric feature normalization remains a separate, fitted learner operation.

## Consequences and acceptance

Deliver typed immutable frames, deterministic JSON round-trip, strict decoder,
current sensor adapter, documented calibration/confidence semantics and executable
offline tests. No new scientific holdout scenes or model tuning are required
for this serialization contract; no physical-sensor calibration is invented.
TRA-44 may be accepted once code/review/check evidence and traceability exist;
TRA-45--49 and the perception epic remain separate. Additional sensor channels
cannot bypass independent safety or silently become policy features.
