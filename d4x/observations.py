"""Exchange versioned, masked sensor vectors without inventing missing readings."""

import json
import math
from dataclasses import asdict, dataclass
from typing import Any

from d4x.dataset import strict_json
from d4x.sim import GroundEnv, Observation

UNITS = frozenset({"1", "m", "s", "rad", "rad/s", "m/s^2"})


def nonnegative_integer(value: int, label: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")


def identifier(value: str) -> None:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("Identifiers must be nonempty strings without surrounding whitespace")


@dataclass(frozen=True)
class Channel:
    """Keep one timestamped vector in declared units, with missing components."""

    name: str
    time_ns: int
    frame_id: str
    unit: str
    values: tuple[float | None, ...]
    calibration_id: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        identifier(self.name)
        identifier(self.frame_id)
        nonnegative_integer(self.time_ns, "Channel capture time")
        if self.calibration_id is not None:
            identifier(self.calibration_id)
        if not isinstance(self.unit, str) or self.unit not in UNITS:
            raise ValueError("Unknown unit; use the versioned SI unit vocabulary")
        if not isinstance(self.values, tuple) or not self.values:
            raise ValueError("Need a nonempty immutable vector")
        if any(
            v is not None and (type(v) not in (int, float) or not math.isfinite(v))
            for v in self.values
        ):
            raise ValueError("Values must be finite numbers or explicit None for missing data")
        if self.confidence is not None and (
            type(self.confidence) not in (int, float) or not 0 <= self.confidence <= 1
        ):
            raise ValueError("Confidence must be None or a finite number in [0,1]")

    @property
    def valid(self) -> tuple[bool, ...]:
        return tuple(value is not None for value in self.values)


@dataclass(frozen=True)
class Frame:
    """Group independent sensor captures under one episode-local virtual clock."""

    episode_id: str
    sequence: int
    time_ns: int
    channels: tuple[Channel, ...]

    def __post_init__(self) -> None:
        identifier(self.episode_id)
        nonnegative_integer(self.sequence, "Frame sequence")
        nonnegative_integer(self.time_ns, "Frame assembly time")
        if (
            not isinstance(self.channels, tuple)
            or not self.channels
            or any(not isinstance(channel, Channel) for channel in self.channels)
        ):
            raise ValueError("Need a nonempty immutable collection of sensor channels")
        if len({channel.name for channel in self.channels}) != len(self.channels):
            raise ValueError("Channel names must be unique within a frame")
        if any(channel.time_ns > self.time_ns for channel in self.channels):
            raise ValueError("A capture cannot come from after frame assembly")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "episode_id": self.episode_id,
            "sequence": self.sequence,
            "time_ns": self.time_ns,
            "channels": [
                {**asdict(channel), "values": list(channel.values), "valid": list(channel.valid)}
                for channel in self.channels
            ],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, allow_nan=False, separators=(",", ":"))

    @classmethod
    def from_json(cls, payload: str) -> "Frame":
        return cls.from_dict(strict_json(payload))

    @classmethod
    def from_dict(cls, document: Any) -> "Frame":
        if not isinstance(document, dict) or set(document) != {
            "schema_version",
            "episode_id",
            "sequence",
            "time_ns",
            "channels",
        }:
            raise ValueError("Unexpected observation frame fields")
        if type(document["schema_version"]) is not int or document["schema_version"] != 1:
            raise ValueError("Unsupported observation schema version")
        if not isinstance(document["channels"], list):
            raise ValueError("Channels must be a JSON array")
        channels = []
        for item in document["channels"]:
            if not isinstance(item, dict) or set(item) != {
                "name",
                "time_ns",
                "frame_id",
                "unit",
                "values",
                "valid",
                "calibration_id",
                "confidence",
            }:
                raise ValueError("Unexpected channel fields")
            if (
                not isinstance(item["values"], list)
                or not isinstance(item["valid"], list)
                or any(type(bit) is not bool for bit in item["valid"])
            ):
                raise ValueError("Need JSON value and Boolean validity arrays")
            channel = Channel(
                item["name"],
                item["time_ns"],
                item["frame_id"],
                item["unit"],
                tuple(item["values"]),
                item["calibration_id"],
                item["confidence"],
            )
            if tuple(item["valid"]) != channel.valid:
                raise ValueError("Validity must agree exactly with explicit missing values")
            channels.append(channel)
        return cls(
            document["episode_id"], document["sequence"], document["time_ns"], tuple(channels)
        )


def from_ground(observation: Observation, episode_id: str, sequence: int) -> Frame:
    """Adapt real simulator readings; preserve its existing learner observation API."""
    time_ns = observation.time_s * 1_000_000_000
    if not math.isfinite(time_ns) or time_ns < 0:
        raise ValueError("Simulation capture time must be finite and nonnegative")
    capture = round(time_ns)
    ranges = Channel(
        "ranges", capture, "sim-planar", "m", observation.ranges_m, "sim-ideal-range-v1"
    )
    energy = Channel(
        "energy", capture, "body", "1", (observation.energy_fraction,), "sim-energy-proxy-v1"
    )
    if (
        len(ranges.values) != 3
        or any(value is None or value < 0 for value in ranges.values)
        or not 0 <= observation.energy_fraction <= 1
    ):
        raise ValueError(
            "Ground adapter needs three nonnegative ranges and energy fraction in [0,1]"
        )
    return Frame(episode_id, sequence, capture, (ranges, energy))


if __name__ == "__main__":
    print(from_ground(GroundEnv().reset(seed=42), "example-episode", 0).to_json())
