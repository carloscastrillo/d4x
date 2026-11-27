import hashlib
import json
import math
from pathlib import Path

import pytest

from d4x.observations import Frame
from d4x.sim import Circle, GroundEnv
from d4x.vision import capture, encode_depth, interpolate, run


def test_capture_uses_nearest_surface_and_keeps_legacy_values() -> None:
    env = GroundEnv()
    env.reset(seed=0)
    env.x = env.y = 3.0
    env.theta = 0.0
    # The first hit is a circle 1.5m ahead with a 0.25m radius.
    env.obstacles = (Circle(4.5, 3.0, 0.25), Circle(5.0, 3.0, 0.1))
    frame, raw = capture(env, "depth")
    assert len(raw) == 17 and (raw[0], raw[8], raw[-1]) == (2, 1.25, 2)
    assert frame.channels[0].values == env.observe().ranges_m == (2, 1.25, 2)
    assert frame.channels[-1].values[4] == 0.625
    assert Frame.from_json(frame.to_json()) == frame


def test_fixed_decimation_preserves_positions_and_distinguishes_range_calibrations() -> None:
    values = tuple(None if i in (1, 4) else i / 10 for i in range(17))
    channel = encode_depth(values, 2, 12)
    assert channel.values == (0, 0.1, None, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)
    assert channel.valid == (True, True, False, True, True, True, True, True, True)
    assert channel.time_ns == 12 and channel.unit == "1"
    assert channel.calibration_id != encode_depth(values, 4, 12).calibration_id


@pytest.mark.parametrize("value", [True, -0.01, 2.01, math.inf, math.nan])
def test_invalid_discarded_input_still_fails_validation(value: float) -> None:
    with pytest.raises(ValueError, match="within the declared range"):
        encode_depth((0, value, *(0,) * 15), 2, 0)


def test_profile_dimensions_and_interpolation_boundaries() -> None:
    with pytest.raises(ValueError, match="17 samples"):
        encode_depth((0,) * 16, 2, 0)
    with pytest.raises(ValueError, match="positive range"):
        encode_depth((0,) * 17, 0, 0)
    profile = (0.0, 0.5, 2.0)
    assert interpolate(profile, -math.pi / 4) == 0
    assert interpolate(profile, math.pi / 4) == 2
    assert interpolate(profile, math.pi / 8) == 1.25
    with pytest.raises(ValueError, match="within the stripe"):
        interpolate(profile, math.pi / 2)


def test_frozen_simulation_replays_and_aggregates_paired_scenes(tmp_path: Path) -> None:
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(first)
    run(replay)
    files = {path.name: path.read_bytes() for path in first.iterdir()}
    assert files == {path.name: path.read_bytes() for path in replay.iterdir()}
    manifest = json.loads(files["manifest.json"])
    for name, digest in manifest["artifacts_sha256"].items():
        assert hashlib.sha256(files[name]).hexdigest() == digest
    pairs = json.loads(files["pairs.json"])
    assert len(pairs) == 5
    for pair in pairs:
        far, near = pair["worlds"]
        assert far["frame"]["channels"][:2] == near["frame"]["channels"][:2]
        assert far["executed"] == near["executed"]
        assert pair["target_gap_m"] == pytest.approx(0.55)
    probes = json.loads(files["probes.json"])
    assert len(probes) == report["probe_count"] == 120
    assert {row["scene_seed"] for row in probes} == set(range(24000, 24020))
    for name in ("legacy3", "compact9", "raw17"):
        expected = math.fsum((r["prediction_m"][name] - r["target_m"]) ** 2 for r in probes) / 120
        assert report["mse_m2"][name] == pytest.approx(expected)
    with pytest.raises(FileExistsError):
        run(first)
