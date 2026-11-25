# Bounded recurrent and episodic memory

TRA-54, [ADR0015](adr/0015-bounded-recurrent-episodic-memory.md).

`Encoder` fits TRAIN mean/std and generates fixed recurrent weights; its hidden
weights are not trained. The research runner separately fits supervised ridge
readouts. The32-state default reservoir has recurrent2-norm0.8 and leak0.5,
bounding state in[-1,1] and sensitivity to prior state for equal inputs.
No recurrent state is a physical-safety boundary.

`Memory.advance` updates context and returns a copy. A new episode begins at
sequence0 or1 and resets context; within an episode steps must be consecutive.
`remember` stores the current context plus a normalized next sensor triple.
FIFO capacity is explicit. `recall` returns the nearest stored target, earliest
remaining tie, as a copy. This is contextual retrieval, not a skill policy.
`freeze` blocks additions while allowing inference-state updates and recall.

```python
from pathlib import Path
import numpy as np
from d4x.memory import Encoder, Memory

train = np.array([[0., 0.], [1., 1.], [1., 0.]])
encoder = Encoder.fit(train, seed=11, units=4, recurrent_norm=0.8,
                      input_gain=0.5, leak=0.5)
memory = Memory(encoder, capacity=2, max_bytes=8192)
memory.advance(np.array([0.2, 0.3]), "episode-a", 1)
memory.remember(np.array([0.4, 0.5, 0.6]))
memory.freeze()
path = Path("experiments/runs/context-v1.json")  # must be new
path.parent.mkdir(parents=True, exist_ok=True)
memory.save(path)
restored = Memory.load(path, encoder.identity, capacity_limit=2, max_bytes=8192)
assert np.array_equal(restored.recall(), memory.recall())
```

Snapshots are create-only canonical JSON with schema/checksum/encoder binding,
cursor/state, capacity, frozen flag and records. Decode checks caller byte/record
quotas, shape/domain, checksum and cursor consistency. It never executes pickle,
overwrites an older checkpoint or silently discards corrupt data. A partial new
write is rejected on load; storage durability and authenticity are not certified.
Keep a known-valid earlier checkpoint and handle a rejected new file explicitly.

The default study uses256 records and1MiB, checkpoint sizes about221kB. Source
model IDs bind normalizer and recurrent weights; a changed encoder requires a
different state/store. The checkpoint is not the predictor readout file; the
runner records chosen readouts in models.json separately before TEST collection.

Frame.from_dict validates an already parsed mapping without a redundant JSON
encode/decode. Frame.from_json still performs duplicate-key/nonfinite checks on
raw JSON first; the NDJSON collector uses strict_json on complete rows. Only
packet sensor fields/executed controls enter features; audit truth is ignored.

The [study result](../experiments/session-13-memory/RESULTS.md) is negative for
history benefit. FIFO1NN is also a poor predictor in this configuration. Software
memory acceptance does not validate learned representations, policy competence,
planning or long-term retention on a physical robot.
