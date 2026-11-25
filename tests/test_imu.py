import filecmp
import hashlib
import io
import json
import math
from pathlib import Path

import pytest

from d4x.imu import BiasFit, Noise, PlanarIMU, Reading, RelativeYaw, episode, fit_bias, run
from d4x.observations import Frame
from d4x.sim import Config, GroundEnv


def ideal_noise() -> Noise:
    return Noise((0, 0, 0), (0, 0, 0), 0, 0, 9.80665)


def test_stationary_fit_uses_measured_vectors_and_nominal_gravity_only() -> None:
    samples = [Reading(0, (1, 2, 3), (1, 2, 12.8)), Reading(100_000_000, (3, 4, 5), (3, 4, 14.8))]
    fit = fit_bias(samples, 9.8)
    assert fit.gyro_bias == (2, 3, 4)
    assert fit.accel_bias == pytest.approx((2, 3, 4))
    assert fit.samples == 2 and fit.calibration_id == fit_bias(samples, 9.8).calibration_id
    assert fit.calibration_id != BiasFit((0, 0, 0), (0, 0, 0), 2).calibration_id
    with pytest.raises(ValueError):
        fit_bias([], 9.8)


def test_noiseless_inertial_axes_gravity_velocity_change_and_wrap() -> None:
    env = GroundEnv()
    env.reset(seed=42)
    env.theta = 0
    sensor = PlanarIMU(env, ideal_noise(), "test")
    with pytest.raises(ValueError, match="increase"):
        sensor.sample(env)
    env.step((0.5, 0.5))
    reading, _ = sensor.sample(env)
    assert reading.gyro == (0, 0, 0)
    assert reading.accel == pytest.approx((3, 0, 9.80665))
    env.step((0.5, 0.5))
    reading, _ = sensor.sample(env)
    assert reading.accel == pytest.approx((0, 0, 9.80665), abs=1e-12)
    env = GroundEnv()
    env.reset(seed=42)
    env.theta = math.pi - 0.01
    sensor = PlanarIMU(env, ideal_noise(), "wrap")
    env.step((-0.5, 0.5))
    reading, _ = sensor.sample(env)
    assert env.theta < 0
    assert reading.gyro == pytest.approx((0, 0, 2.4))
    estimate = RelativeYaw()
    assert estimate.update(reading.gyro[2], reading.time_ns) == pytest.approx(0.24)


def test_contact_sensor_reports_body_motion_rather_than_commanded_rotation() -> None:
    env = GroundEnv()
    env.reset(seed=42)
    env.x, env.theta = 0.13, math.pi
    sensor = PlanarIMU(env, ideal_noise(), "contact")
    step = env.step((0.5, 1))
    assert step.collision
    reading, _ = sensor.sample(env)
    assert reading.gyro[2] == 0
    commanded_yaw = (step.executed[1] - step.executed[0]) * 0.6 / 0.25 * 0.1
    assert commanded_yaw == pytest.approx(0.12)
    assert RelativeYaw().update(reading.gyro[2], reading.time_ns) == 0


def test_estimator_handles_variable_dt_and_rejects_invalid_or_repeated_captures() -> None:
    estimator = RelativeYaw(0.2)
    assert estimator.update(0.7, 1_000_000_000) == pytest.approx(0.5)
    assert estimator.update(0.7, 1_500_000_000) == pytest.approx(0.75)
    for rate, timestamp in ((0.7, 1_500_000_000), (0.7, -1), (math.nan, 2_000_000_000)):
        with pytest.raises(ValueError):
            estimator.update(rate, timestamp)
    assert estimator.yaw == pytest.approx(0.75)
    env = GroundEnv(Config(dt_s=1))
    env.reset(seed=42)
    with pytest.raises(ValueError, match="ambiguous"):
        PlanarIMU(env, ideal_noise(), "undersampled")


@pytest.mark.parametrize("fault", ["sigma", "bias", "gravity"])
def test_nonphysical_noise_configuration_is_rejected(fault: str) -> None:
    bias = (math.nan, 0, 0) if fault == "bias" else (0, 0, 0)
    sigma = -0.1 if fault == "sigma" else 0.01
    gravity = 0 if fault == "gravity" else 9.8
    with pytest.raises(ValueError):
        Noise(bias, (0, 0, 0), sigma, 0.05, gravity)


def test_real_packets_include_inertial_measurements_but_keep_truth_in_audit() -> None:
    handle = io.StringIO()
    result = episode(
        Config(max_steps=2),
        ideal_noise(),
        BiasFit((0, 0, 0), (0, 0, 0), 2),
        11,
        20000,
        "random",
        handle,
    )
    rows = [json.loads(line) for line in handle.getvalue().splitlines()]
    assert result["steps"] == len(rows) == 2
    for row in rows:
        frame = Frame.from_json(json.dumps(row["packet"]))
        channels = {channel.name: channel for channel in frame.channels}
        assert set(channels) == {"ranges", "energy", "gyro", "accel", "relative_yaw"}
        assert channels["gyro"].unit == "rad/s" and channels["accel"].unit == "m/s^2"
        calibration_id = channels["relative_yaw"].calibration_id
        assert calibration_id is not None and calibration_id.startswith("sim-imu-fit:")
        assert all(channel.confidence is None for channel in frame.channels)
        assert "relative_truth_yaw" in row["audit"] and "audit" not in row["packet"]
    assert result["endpoint_errors"]["corrected"] < 1e-12


def test_full_frozen_imu_protocol_replays_offline_with_five_saved_calibrations(
    tmp_path: Path,
) -> None:
    first, replay = tmp_path / "first", tmp_path / "replay"
    config = Path("experiments/imu.toml")
    report = run(config, first)
    run(config, replay)
    assert {p.name for p in first.iterdir()} == {p.name for p in replay.iterdir()}
    for path in first.iterdir():
        assert filecmp.cmp(path, replay / path.name, shallow=False), path.name
    manifest = json.loads((first / "manifest.json").read_text())
    for name, digest in manifest["artifacts_sha256"].items():
        with (first / name).open("rb") as handle:
            assert hashlib.file_digest(handle, "sha256").hexdigest() == digest
    assert hashlib.sha256(config.read_bytes()).hexdigest() == manifest["protocol_sha256"]
    calibration = json.loads((first / "calibration.json").read_text())
    assert len(calibration) == 5 and all(len(row["samples"]) == 200 for row in calibration.values())
    episodes = json.loads((first / "episodes.json").read_text())
    assert len(episodes) == 200 and all(row["steps"] == 200 for row in episodes)
    with (first / "telemetry.jsonl").open() as handle:
        assert sum(1 for _ in handle) == 40000
    assert report["relative_planar_orientation_only"] and not report["physical_safety_validated"]
    assert all(
        abs(error) <= math.pi for row in episodes for error in row["endpoint_errors"].values()
    )
    with pytest.raises(FileExistsError):
        run(config, first)


def test_old_scene_blocks_fail_before_creating_evidence(tmp_path: Path) -> None:
    config = tmp_path / "old-scenes.toml"
    config.write_text(Path("experiments/imu.toml").read_text().replace("20000,", "100,"))
    with pytest.raises(ValueError, match="previously used"):
        run(config, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
