# Local storage formats

TRA-88, [ADR0018](adr/0018-local-storage-formats.md). `d4x.storage` keeps an
immutable local telemetry chunk and the existing Memory checkpoint together.
It changes no sensor, learner or checkpoint schema. Use a private local directory
without external synchronization in deployment; see the
[privacy policy proposal](https://github.com/carloscastrillo/d4x/pull/12).

| File | Format | Fixed v1 quota |
|---|---|---:|
| frames.jsonl | canonical UTF-8 Frame v1, one LF-terminated row per capture | 1MiB, 1--256 rows |
| memory.json | unchanged Memory checkpoint v1, bound to expected encoder | 1MiB, capacity <=256 |
| manifest.json | telemetry bundle v1, counts/bytes/SHA256, written last | 4KiB |

A chunk has one episode, contiguous sequence numbers, nondecreasing assembly
times and a final frame matching the memory cursor. Frame owns capture times,
masks, units and calibration. A chunk can start midway through an episode;
it does not recreate the preceding world, actions, readout models or safety state.
The writer also requires the memory object's declared byte quota within1MiB.
SHA256 detects accidental changes; a matching checksum is not authentication.
Readers assume files remain stable while reading an immutable directory.

```python
from pathlib import Path

import numpy as np

from d4x.memory import Encoder, Memory
from d4x.observations import from_ground
from d4x.sim import Config, GroundEnv
from d4x.storage import read_bundle, write_bundle

env = GroundEnv(Config(max_steps=3))
env.reset(seed=20000)  # already-used engineering scene, no fresh holdout
encoder = Encoder.fit(
    np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]),
    seed=11,
    units=4,
    recurrent_norm=0.8,
    input_gain=0.5,
    leak=0.5,
)
memory = Memory(encoder, capacity=2, max_bytes=1048576)
frames = []
for sequence in range(1, 4):
    observation = env.step((0.2, 0.2)).observation  # fixture commands
    frames.append(from_ground(observation, "storage-demo", sequence))
    values = np.asarray(observation.ranges_m) / 2
    memory.advance(values, "storage-demo", sequence)
    memory.remember(values)
memory.freeze()
path = Path("experiments/runs/storage-demo")  # must not exist
path.parent.mkdir(parents=True, exist_ok=True)
write_bundle(path, frames, memory)
reloaded, restored = read_bundle(path, encoder.identity)
assert reloaded == tuple(frames)
assert np.array_equal(restored.state, memory.state)
assert np.array_equal(restored.recall(), memory.recall())
```

This fixture validates storage, not a trained policy or predictive improvement.
A reader returns the complete valid chunk or raises ValueError/FileNotFoundError;
ordinary OS IO errors propagate. The application must retain an earlier valid
checkpoint and handle rejection explicitly. A failed writer may leave an
unsealed new directory; readers reject it and never silently repair/erase it.
Files are create-only. No fsync, atomic power-cut recovery or boot selection is
claimed; those need TRA-90. These checks never issue motor or safety commands.

`migrate_imu(source, destination, memory)` explicitly projects existing IMU JSONL
rows through their `packet` field, with a 4MiB input cap and source SHA256 in the
manifest. It preserves source bytes and each Frame, deliberately discarding
policy, seed, scene, executed actions, collisions, safety and audit truth. The
caller supplies memory at the final packet's cursor. This is archival sensor
telemetry, not a replacement for training input or the original audit log.
Unsupported bundle, Frame and checkpoint versions fail closed. There is no
invented telemetry v0 or automatic conversion; a future schema migration must
specify source/target versions and compatibility fixtures before deployment.

[Recorded verification](../experiments/session-17-storage/RESULTS.md) reports
serialized bytes and exact replay, not energy/RAM savings. Physical energy,
retention, encryption, OS isolation and radio acceptance remain unmeasured.
