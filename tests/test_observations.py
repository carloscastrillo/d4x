import json
from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from d4x.observations import Channel, Frame, from_ground
from d4x.policies import RandomPolicy
from d4x.sim import Config, GroundEnv, Observation


def packet() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "episode_id": "episode-a",
        "sequence": 5,
        "time_ns": 500_000_000,
        "channels": [
            {
                "name": "ranges",
                "time_ns": 400_000_000,
                "frame_id": "sim-planar",
                "unit": "m",
                "values": [0.0, None, 1.5],
                "valid": [True, False, True],
                "calibration_id": None,
                "confidence": 0.5,
            }
        ],
    }


def test_wire_packet_preserves_zero_missing_stale_and_calibration_metadata() -> None:
    frame = Frame.from_json(json.dumps(packet()))
    channel = frame.channels[0]
    assert Frame.from_dict(packet()) == frame
    assert channel.values == (0.0, None, 1.5)
    assert channel.valid == (True, False, True)
    assert channel.time_ns < frame.time_ns
    assert channel.confidence == 0.5 and channel.calibration_id is None
    assert json.loads(frame.to_json()) == packet()
    exported = frame.to_dict()
    assert exported == packet()
    exported["channels"][0]["values"][0] = 99
    assert channel.values == (0.0, None, 1.5)
    assert Frame.from_json(frame.to_json()).to_json() == frame.to_json()
    with pytest.raises(FrozenInstanceError):
        channel.unit = "rad"  # type: ignore[misc]
    missing = Channel("gyro", 500_000_000, "body-frd", "rad/s", (None, None, None))
    assert missing.valid == (False, False, False)
    combined = Frame("episode-a", 5, 500_000_000, (channel, missing))
    assert Frame.from_json(combined.to_json()) == combined


@pytest.mark.parametrize(
    "fault",
    [
        "version",
        "unknown",
        "future",
        "mask",
        "mask_type",
        "negative_time",
        "float_time",
        "bool_value",
        "nonfinite",
        "confidence",
        "unit",
        "duplicate_channel",
        "empty_values",
    ],
)
def test_malformed_external_packets_fail_explicitly(fault: str) -> None:
    document = packet()
    channel = document["channels"][0]
    if fault == "version":
        document["schema_version"] = 2
    elif fault == "unknown":
        document["pose"] = [0, 0, 0]
    elif fault == "future":
        channel["time_ns"] = 600_000_000
    elif fault == "mask":
        channel["valid"] = [False, False, True]
    elif fault == "mask_type":
        channel["valid"] = [1, 0, 1]
    elif fault == "negative_time":
        document["time_ns"] = -1
    elif fault == "float_time":
        channel["time_ns"] = 400_000_000.0
    elif fault == "bool_value":
        channel["values"][0] = True
    elif fault == "nonfinite":
        channel["values"][0] = float("nan")
    elif fault == "confidence":
        channel["confidence"] = 1.01
    elif fault == "unit":
        channel["unit"] = ["m"]
    elif fault == "duplicate_channel":
        document["channels"].append(channel)
    else:
        channel["values"], channel["valid"] = [], []
    with pytest.raises(ValueError):
        Frame.from_json(json.dumps(document))


def test_duplicate_fields_and_boolean_header_numbers_are_not_silently_coerced() -> None:
    text = json.dumps(packet())
    with pytest.raises(ValueError, match="Duplicate JSON"):
        Frame.from_json(
            text.replace('"schema_version": 1', '"schema_version": 1, "schema_version": 1')
        )
    for key in ("sequence", "time_ns", "schema_version"):
        document = packet()
        document[key] = True
        with pytest.raises(ValueError):
            Frame.from_json(json.dumps(document))


def test_real_ground_episode_round_trips_without_legacy_feature_changes() -> None:
    def replay() -> list[str]:
        env = GroundEnv(Config(max_steps=40))
        policy = RandomPolicy(7)
        observation = env.reset(seed=42)
        frames = []
        for sequence in range(41):
            frame = from_ground(observation, "ground-42-a", sequence)
            assert frame.time_ns == sequence * 100_000_000
            assert frame.channels[0].values == observation.ranges_m
            assert frame.channels[0].unit == "m" and len(frame.channels[0].values) == 3
            assert frame.channels[1].values == (observation.energy_fraction,)
            assert all(channel.confidence is None for channel in frame.channels)
            assert Frame.from_json(frame.to_json()) == frame
            frames.append(frame.to_json())
            if sequence < 40:
                observation = env.step(policy(observation)).observation
        assert env.done and len(frames) == 41
        return frames

    assert replay() == replay()


@pytest.mark.parametrize(
    "observation",
    [
        Observation(-1, (1, 1, 1), 1),
        Observation(0, (-1, 1, 1), 1),
        Observation(0, (1, 1, 1), 1.1),
        Observation(0, (1, float("inf"), 1), 1),
    ],
)
def test_ground_producer_cannot_wrap_invalid_physical_domains(observation: Observation) -> None:
    with pytest.raises(ValueError):
        from_ground(observation, "ground-a", 0)
