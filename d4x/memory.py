"""Keep bounded recurrent context and create-only episodic checkpoints offline."""

import hashlib
import json
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from d4x.dataset import strict_json
from d4x.observations import identifier, nonnegative_integer

Array = NDArray[np.float64]


def checked(
    values: Any, shape: tuple[int, ...], bounds: tuple[float, float] | None = None
) -> Array:
    objects = np.asarray(values, dtype=object)
    if objects.shape != shape or any(
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, float, np.integer, np.floating))
        for value in objects.flat
    ):
        raise ValueError("Invalid memory array shape or numeric type")
    try:
        result = np.array(values, dtype=np.float64, copy=True)
    except OverflowError as error:
        raise ValueError("Memory numbers exceed finite floating point range") from error
    if not np.isfinite(result).all() or (
        bounds is not None and np.any((result < bounds[0]) | (result > bounds[1]))
    ):
        raise ValueError("Memory array must be finite and inside its declared domain")
    return result


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


@dataclass(frozen=True)
class Encoder:
    mean: Array
    scale: Array
    input_weights: Array
    recurrent_weights: Array
    leak: float

    def __post_init__(self) -> None:
        if self.mean.ndim != 1 or not len(self.mean) or self.recurrent_weights.ndim != 2:
            raise ValueError("Invalid encoder dimensions")
        inputs, units = len(self.mean), len(self.recurrent_weights)
        for name, shape in (
            ("mean", (inputs,)),
            ("scale", (inputs,)),
            ("input_weights", (units, inputs + 1)),
            ("recurrent_weights", (units, units)),
        ):
            values = checked(getattr(self, name), shape)
            values.setflags(write=False)
            object.__setattr__(self, name, values)
        if not units or np.any(self.scale <= 0) or np.linalg.norm(self.recurrent_weights, 2) >= 1:
            raise ValueError("Encoder needs positive scales and a contractive recurrent matrix")
        if type(self.leak) not in (int, float) or not 0 < self.leak <= 1:
            raise ValueError("Leak must lie in (0,1]")

    @classmethod
    def fit(
        cls,
        train: Array,
        seed: int,
        units: int,
        recurrent_norm: float,
        input_gain: float,
        leak: float,
    ) -> "Encoder":
        if train.ndim != 2 or not train.shape[0] or not train.shape[1]:
            raise ValueError("Need a nonempty TRAIN feature matrix")
        train = checked(train, train.shape)
        if type(seed) is not int or type(units) is not int or units < 1:
            raise ValueError("Need integer seed and positive reservoir size")
        if not 0 < recurrent_norm < 1 or not np.isfinite(input_gain) or input_gain <= 0:
            raise ValueError("Invalid reservoir norm or input gain")
        domain = hashlib.sha256(f"d4x-memory-reservoir-v1:{seed}".encode()).digest()
        rng = np.random.default_rng(int.from_bytes(domain[:8], "big"))
        inputs = rng.uniform(-1, 1, (units, train.shape[1] + 1)) * input_gain
        recurrent = rng.uniform(-1, 1, (units, units))
        recurrent *= recurrent_norm / np.linalg.norm(recurrent, 2)
        scale = train.std(axis=0)
        return cls(train.mean(axis=0), np.where(scale < 1e-12, 1.0, scale), inputs, recurrent, leak)

    def normalize(self, values: Array) -> Array:
        return (checked(values, self.mean.shape) - self.mean) / self.scale

    def next(self, values: Array, state: Array) -> Array:
        prior = checked(state, (len(self.recurrent_weights),), (-1, 1))
        proposed = np.tanh(
            self.input_weights @ np.r_[1.0, self.normalize(values)] + self.recurrent_weights @ prior
        )
        result: Array = (1 - self.leak) * prior + self.leak * proposed
        return result

    def export(self) -> dict[str, Any]:
        return {
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "input_weights": self.input_weights.tolist(),
            "recurrent_weights": self.recurrent_weights.tolist(),
            "leak": self.leak,
        }

    @property
    def identity(self) -> str:
        return hashlib.sha256(canonical(self.export())).hexdigest()

    @classmethod
    def from_dict(cls, value: Any) -> "Encoder":
        if not isinstance(value, dict) or set(value) != {
            "mean",
            "scale",
            "input_weights",
            "recurrent_weights",
            "leak",
        }:
            raise ValueError("Unexpected encoder fields")
        if not isinstance(value["mean"], list) or not isinstance(value["recurrent_weights"], list):
            raise ValueError("Invalid serialized encoder arrays")
        inputs, units = len(value["mean"]), len(value["recurrent_weights"])
        return cls(
            checked(value["mean"], (inputs,)),
            checked(value["scale"], (inputs,)),
            checked(value["input_weights"], (units, inputs + 1)),
            checked(value["recurrent_weights"], (units, units)),
            value["leak"],
        )


class Memory:
    """Keep a recurrent cursor and FIFO examples, binding saved state to its encoder."""

    def __init__(self, encoder: Encoder, capacity: int, max_bytes: int) -> None:
        if any(type(value) is not int or value < 1 for value in (capacity, max_bytes)):
            raise ValueError("Memory capacity and byte quota must be positive integers")
        self.encoder, self.capacity, self.max_bytes = encoder, capacity, max_bytes
        self.state = np.zeros(len(encoder.recurrent_weights))
        self.episode_id: str | None = None
        self.sequence: int | None = None
        self.records: deque[tuple[Array, Array, str, int]] = deque(maxlen=capacity)
        self.frozen = False
        self._keys: Array | None = None

    def advance(self, values: Array, episode_id: str, sequence: int) -> Array:
        identifier(episode_id)
        nonnegative_integer(sequence, "Memory sequence")
        if episode_id == self.episode_id:
            if self.sequence is None or sequence != self.sequence + 1:
                raise ValueError("Memory requires contiguous unique episode steps")
            prior = self.state
        else:
            if sequence not in (0, 1):
                raise ValueError("New memory episode must begin at step0 or1")
            prior = np.zeros_like(self.state)
        state = self.encoder.next(values, prior)
        self.state, self.episode_id, self.sequence = state, episode_id, sequence
        return state.copy()

    def remember(self, target: Array) -> None:
        if self.frozen:
            raise RuntimeError("Episodic additions are frozen during evaluation")
        if self.episode_id is None or self.sequence is None:
            raise ValueError("Advance a real episode before storing an outcome")
        self.records.append(
            (self.state.copy(), checked(target, (3,), (0, 1)), self.episode_id, self.sequence)
        )
        self._keys = None

    def recall(self) -> Array:
        if not self.records:
            raise ValueError("No contextual experiences available")
        if self._keys is None:
            self._keys = np.stack([record[0] for record in self.records])
        index = int(np.argmin(np.sum((self._keys - self.state) ** 2, axis=1)))
        return self.records[index][1].copy()

    def freeze(self) -> None:
        self.frozen = True

    def save(self, path: Path) -> None:
        payload = {
            "encoder": self.encoder.export(),
            "encoder_id": self.encoder.identity,
            "state": checked(self.state, (len(self.encoder.recurrent_weights),), (-1, 1)).tolist(),
            "episode_id": self.episode_id,
            "sequence": self.sequence,
            "capacity": self.capacity,
            "frozen": self.frozen,
            "records": [
                {
                    "context": context.tolist(),
                    "target": target.tolist(),
                    "episode_id": episode,
                    "sequence": sequence,
                }
                for context, target, episode, sequence in self.records
            ],
        }
        data = {"schema_version": 1, "payload": payload}
        encoded = canonical({**data, "sha256": hashlib.sha256(canonical(data)).hexdigest()})
        if len(encoded) > self.max_bytes:
            raise ValueError("Checkpoint exceeds memory byte quota")
        with path.open("xb") as handle:
            handle.write(encoded)

    @classmethod
    def load(
        cls, path: Path, expected_encoder_id: str, capacity_limit: int, max_bytes: int
    ) -> "Memory":
        if any(type(value) is not int or value < 1 for value in (capacity_limit, max_bytes)):
            raise ValueError("Invalid checkpoint quotas")
        with path.open("rb") as handle:
            raw = handle.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise ValueError("Checkpoint exceeds caller byte quota")
        document = strict_json(raw.decode())
        if (
            not isinstance(document, dict)
            or set(document) != {"schema_version", "payload", "sha256"}
            or type(document["schema_version"]) is not int
            or document["schema_version"] != 1
        ):
            raise ValueError("Unsupported memory checkpoint schema")
        data = {key: document[key] for key in ("schema_version", "payload")}
        if hashlib.sha256(canonical(data)).hexdigest() != document["sha256"]:
            raise ValueError("Checkpoint checksum mismatch")
        payload = document["payload"]
        if not isinstance(payload, dict) or set(payload) != {
            "encoder",
            "encoder_id",
            "state",
            "episode_id",
            "sequence",
            "capacity",
            "frozen",
            "records",
        }:
            raise ValueError("Unexpected memory checkpoint fields")
        encoder = Encoder.from_dict(payload["encoder"])
        if encoder.identity != expected_encoder_id or payload["encoder_id"] != encoder.identity:
            raise ValueError("Checkpoint belongs to a different encoder")
        capacity = payload["capacity"]
        if type(capacity) is not int or not 1 <= capacity <= capacity_limit:
            raise ValueError("Checkpoint exceeds caller record quota")
        if (
            type(payload["frozen"]) is not bool
            or not isinstance(payload["records"], list)
            or len(payload["records"]) > capacity
        ):
            raise ValueError("Invalid frozen flag or record count")
        result = cls(encoder, capacity, max_bytes)
        result.state = checked(payload["state"], result.state.shape, (-1, 1))
        episode, sequence = payload["episode_id"], payload["sequence"]
        if episode is None:
            if sequence is not None or payload["records"] or np.any(result.state):
                raise ValueError("Fresh cursor cannot contain state or experiences")
        else:
            identifier(episode)
            nonnegative_integer(sequence, "Saved memory sequence")
        result.episode_id, result.sequence, result.frozen = episode, sequence, payload["frozen"]
        for record in payload["records"]:
            if not isinstance(record, dict) or set(record) != {
                "context",
                "target",
                "episode_id",
                "sequence",
            }:
                raise ValueError("Unexpected episodic record fields")
            identifier(record["episode_id"])
            nonnegative_integer(record["sequence"], "Record sequence")
            if record["episode_id"] == episode and record["sequence"] > sequence:
                raise ValueError("Record is from after the saved cursor")
            result.records.append(
                (
                    checked(record["context"], result.state.shape, (-1, 1)),
                    checked(record["target"], (3,), (0, 1)),
                    record["episode_id"],
                    record["sequence"],
                )
            )
        return result
