"""Simulate planar inertial sensing and estimate relative yaw from measurements."""

import argparse
import hashlib
import json
import math
import platform
import random
import statistics
import tomllib
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, TextIO

from d4x.experiment import validate_seeds, write_json
from d4x.observations import Channel, Frame, from_ground, nonnegative_integer
from d4x.policies import RandomPolicy, heuristic
from d4x.reaching import log_row
from d4x.sim import Config, GroundEnv

Vector3 = tuple[float, float, float]


def vector3(values: Sequence[float]) -> Vector3:
    if len(values) != 3 or any(
        type(value) not in (int, float) or not math.isfinite(value) for value in values
    ):
        raise ValueError("Need three finite inertial components")
    return float(values[0]), float(values[1]), float(values[2])


@dataclass(frozen=True)
class Noise:
    gyro_bias: Vector3
    accel_bias: Vector3
    gyro_std_per_sample: float
    accel_std_per_sample: float
    gravity_m_s2: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "gyro_bias", vector3(self.gyro_bias))
        object.__setattr__(self, "accel_bias", vector3(self.accel_bias))
        for value in (self.gyro_std_per_sample, self.accel_std_per_sample, self.gravity_m_s2):
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError("Noise scales must be finite/nonnegative and gravity positive")
        if self.gravity_m_s2 == 0:
            raise ValueError("Gravity must be positive")

    def measure(self, gyro: Vector3, accel: Vector3, rng: random.Random) -> tuple[Vector3, Vector3]:
        measured_gyro = vector3(
            [
                value + bias + self.gyro_std_per_sample * rng.gauss(0, 1)
                for value, bias in zip(gyro, self.gyro_bias, strict=True)
            ]
        )
        measured_accel = vector3(
            [
                value + bias + self.accel_std_per_sample * rng.gauss(0, 1)
                for value, bias in zip(accel, self.accel_bias, strict=True)
            ]
        )
        return measured_gyro, measured_accel


@dataclass(frozen=True)
class Reading:
    time_ns: int
    gyro: Vector3
    accel: Vector3


@dataclass(frozen=True)
class BiasFit:
    gyro_bias: Vector3
    accel_bias: Vector3
    samples: int

    @property
    def calibration_id(self) -> str:
        payload = json.dumps(asdict(self), sort_keys=True, allow_nan=False).encode()
        return "sim-imu-fit:" + hashlib.sha256(payload).hexdigest()


def fit_bias(samples: Sequence[Reading], gravity: float) -> BiasFit:
    """Fit stationary bias using measurements and nominal gravity, without truth."""
    if len(samples) < 2 or not math.isfinite(gravity) or gravity <= 0:
        raise ValueError("Need stationary samples and positive nominal gravity")
    for sample in samples:
        vector3(sample.gyro)
        vector3(sample.accel)
    return BiasFit(
        vector3([statistics.mean(sample.gyro[axis] for sample in samples) for axis in range(3)]),
        vector3(
            [
                statistics.mean(sample.accel[axis] for sample in samples)
                - (gravity if axis == 2 else 0)
                for axis in range(3)
            ]
        ),
        len(samples),
    )


class PlanarIMU:
    """Keep truth inside a simulated transducer; expose separate measurement/audit data."""

    def __init__(self, env: GroundEnv, noise: Noise, seed: str) -> None:
        if env.steps != 0 or env.time_s != 0 or env.done:
            raise ValueError("Initialize inertial sensor immediately after reset")
        if 2 * env.config.wheel_speed_m_s * env.config.dt_s / env.config.wheel_base_m >= math.pi:
            raise ValueError("Sample interval permits ambiguous wrapped step rotations")
        self.previous = (env.x, env.y, env.theta, env.time_s)
        self.velocity = (0.0, 0.0)
        self.noise, self.rng = noise, random.Random(seed)

    def sample(self, env: GroundEnv) -> tuple[Reading, dict[str, Any]]:
        x, y, theta, time_s = self.previous
        elapsed = env.time_s - time_s
        if not math.isfinite(elapsed) or elapsed <= 0:
            raise ValueError("Inertial capture time must increase")
        if 2 * env.config.wheel_speed_m_s * elapsed / env.config.wheel_base_m >= math.pi:
            raise ValueError("Capture gap permits ambiguous wrapped rotations")
        velocity = ((env.x - x) / elapsed, (env.y - y) / elapsed)
        ax, ay = ((velocity[axis] - self.velocity[axis]) / elapsed for axis in range(2))
        cosine, sine = math.cos(env.theta), math.sin(env.theta)
        gyro = (0.0, 0.0, math.remainder(env.theta - theta, math.tau) / elapsed)
        accel = (cosine * ax + sine * ay, -sine * ax + cosine * ay, self.noise.gravity_m_s2)
        measured_gyro, measured_accel = self.noise.measure(gyro, accel, self.rng)
        self.previous = (env.x, env.y, env.theta, env.time_s)
        self.velocity = velocity
        return Reading(round(env.time_s * 1e9), measured_gyro, measured_accel), {
            "gyro_truth": gyro,
            "accel_truth": accel,
            "elapsed_s": elapsed,
        }


class RelativeYaw:
    """Integrate measured gyro z and fitted bias, without pose or global heading."""

    def __init__(self, bias: float = 0.0) -> None:
        if type(bias) not in (int, float) or not math.isfinite(bias):
            raise ValueError("Yaw bias must be finite")
        self.bias, self.yaw, self.time_ns = bias, 0.0, 0

    def update(self, gyro_z: float, time_ns: int) -> float:
        nonnegative_integer(time_ns, "Gyro timestamp")
        if time_ns <= self.time_ns or type(gyro_z) not in (int, float) or not math.isfinite(gyro_z):
            raise ValueError("Need finite measured rate and strictly increasing capture time")
        self.yaw += (gyro_z - self.bias) * (time_ns - self.time_ns) / 1e9
        self.time_ns = time_ns
        return self.yaw


def episode(
    config: Config,
    noise: Noise,
    fit: BiasFit,
    seed: int,
    scene: int,
    policy_name: str,
    handle: TextIO,
) -> dict[str, Any]:
    env = GroundEnv(config)
    observation = env.reset(seed=scene)
    heading_initial = env.theta
    sensor = PlanarIMU(env, noise, f"d4x-imu-motion-v1:{seed}:{scene}:{policy_name}")
    policy = RandomPolicy(scene) if policy_name == "random" else heuristic
    corrected, raw = RelativeYaw(fit.gyro_bias[2]), RelativeYaw()
    command_yaw = 0.0
    calibration_id = fit.calibration_id
    squared = {name: 0.0 for name in ("gyro_raw", "gyro_corrected", "accel_raw", "accel_corrected")}
    contacts = 0
    endpoint_errors: dict[str, float] = {}
    while not env.done:
        step = env.step(policy(observation))
        observation = step.observation
        reading, audit = sensor.sample(env)
        estimates = {
            "raw": raw.update(reading.gyro[2], reading.time_ns),
            "corrected": corrected.update(reading.gyro[2], reading.time_ns),
        }
        command_yaw += (
            (step.executed[1] - step.executed[0])
            * config.wheel_speed_m_s
            / config.wheel_base_m
            * audit["elapsed_s"]
        )
        estimates["command"] = command_yaw
        truth_yaw = math.remainder(env.theta - heading_initial, math.tau)
        endpoint_errors = {
            name: abs(math.remainder(estimate - truth_yaw, math.tau))
            for name, estimate in estimates.items()
        }
        for name, measured, truth, bias in (
            ("gyro", reading.gyro, audit["gyro_truth"], fit.gyro_bias),
            ("accel", reading.accel, audit["accel_truth"], fit.accel_bias),
        ):
            squared[f"{name}_raw"] += sum(
                (value - target) ** 2 for value, target in zip(measured, truth, strict=True)
            )
            squared[f"{name}_corrected"] += sum(
                (value - offset - target) ** 2
                for value, target, offset in zip(measured, truth, bias, strict=True)
            )
        base_frame = from_ground(observation, f"imu-{seed}-{scene}-{policy_name}", env.steps)
        frame = Frame(
            base_frame.episode_id,
            base_frame.sequence,
            base_frame.time_ns,
            (
                *base_frame.channels,
                Channel(
                    "gyro", reading.time_ns, "body-flu", "rad/s", reading.gyro, "sim-imu-noisy-v1"
                ),
                Channel(
                    "accel", reading.time_ns, "body-flu", "m/s^2", reading.accel, "sim-imu-noisy-v1"
                ),
                Channel(
                    "relative_yaw",
                    reading.time_ns,
                    "episode-heading",
                    "rad",
                    (corrected.yaw,),
                    calibration_id,
                ),
            ),
        )
        contacts += step.collision
        log_row(
            handle,
            {
                "seed": seed,
                "scene": scene,
                "policy": policy_name,
                "packet": frame.to_dict(),
                "executed": step.executed,
                "safety": step.safety,
                "collision": step.collision,
                "audit": {
                    **audit,
                    "relative_truth_yaw": truth_yaw,
                    "estimates": estimates,
                    "angular_errors": endpoint_errors,
                },
            },
        )
    return {
        "seed": seed,
        "scene": scene,
        "policy": policy_name,
        "steps": env.steps,
        "duration_s": env.time_s,
        "collision_steps": contacts,
        "endpoint_errors": endpoint_errors,
        "inertial_squared_error_sums": squared,
    }


def read_protocol(path: Path) -> tuple[dict[str, Any], Noise]:
    protocol = tomllib.loads(path.read_text(encoding="utf-8"))
    if set(protocol) != {
        "noise_seeds",
        "scenes",
        "steps",
        "calibration_samples",
        "gyro_bias",
        "accel_bias",
        "gyro_std_per_sample",
        "accel_std_per_sample",
        "gravity_m_s2",
        "maximum_corrected_yaw_rmse",
        "minimum_relative_reduction",
        "minimum_improved_seeds",
    }:
        raise ValueError("Unexpected IMU protocol fields")
    seeds = validate_seeds(protocol["noise_seeds"])
    scenes = validate_seeds(protocol["scenes"])
    if any(scene < 20000 for scene in scenes):
        raise ValueError("IMU evaluation excludes all previously used scene blocks and reserve")
    for key in ("steps", "calibration_samples", "minimum_improved_seeds"):
        if type(protocol[key]) is not int or protocol[key] < 1:
            raise ValueError(f"Invalid {key}")
    if protocol["calibration_samples"] < 2 or protocol["minimum_improved_seeds"] > len(seeds):
        raise ValueError("Need stationary replicates and a feasible seed gate")
    for key in ("maximum_corrected_yaw_rmse", "minimum_relative_reduction"):
        if type(protocol[key]) not in (int, float) or not 0 < protocol[key] < 1:
            raise ValueError(f"Invalid {key}")
    noise = Noise(
        vector3(protocol["gyro_bias"]),
        vector3(protocol["accel_bias"]),
        protocol["gyro_std_per_sample"],
        protocol["accel_std_per_sample"],
        protocol["gravity_m_s2"],
    )
    return protocol, noise


def run(protocol_path: Path, output: Path) -> dict[str, Any]:
    protocol, noise = read_protocol(protocol_path)
    config = Config(max_steps=protocol["steps"])
    output.mkdir(parents=True, exist_ok=False)
    fits, calibration = {}, {}
    for seed in protocol["noise_seeds"]:
        rng = random.Random(f"d4x-imu-calibration-v1:{seed}")
        samples = []
        for index in range(protocol["calibration_samples"]):
            gyro, accel = noise.measure((0, 0, 0), (0, 0, noise.gravity_m_s2), rng)
            samples.append(Reading(round(index * config.dt_s * 1e9), gyro, accel))
        fit = fit_bias(samples, noise.gravity_m_s2)
        fits[seed] = fit
        calibration[str(seed)] = {
            "fit": asdict(fit),
            "calibration_id": fit.calibration_id,
            "samples": [asdict(sample) for sample in samples],
        }
    write_json(output / "calibration.json", calibration)
    episodes = []
    with (output / "telemetry.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for seed, fit in fits.items():
            for scene in protocol["scenes"]:
                for policy in ("random", "heuristic"):
                    episodes.append(episode(config, noise, fit, seed, scene, policy, handle))
    write_json(output / "episodes.json", episodes)
    results: dict[str, Any] = {}
    means: dict[str, dict[str, float]] = {}
    gates: dict[str, Any] = {}
    for policy in ("random", "heuristic"):
        results[policy] = {}
        for seed in protocol["noise_seeds"]:
            selected = [row for row in episodes if row["seed"] == seed and row["policy"] == policy]
            steps = sum(row["steps"] for row in selected)
            results[policy][str(seed)] = {
                "endpoint_rmse": {
                    name: math.sqrt(
                        statistics.mean(row["endpoint_errors"][name] ** 2 for row in selected)
                    )
                    for name in ("raw", "corrected", "command")
                },
                "inertial_rmse": {
                    name: math.sqrt(
                        sum(row["inertial_squared_error_sums"][name] for row in selected)
                        / (3 * steps)
                    )
                    for name in ("gyro_raw", "gyro_corrected", "accel_raw", "accel_corrected")
                },
                "steps": steps,
                "collision_steps": sum(row["collision_steps"] for row in selected),
                "scene_endpoint_errors": {
                    str(row["scene"]): row["endpoint_errors"] for row in selected
                },
            }
        means[policy] = {
            name: statistics.mean(row["endpoint_rmse"][name] for row in results[policy].values())
            for name in ("raw", "corrected", "command")
        }
        reduction = (
            1 - means[policy]["corrected"] / means[policy]["raw"] if means[policy]["raw"] else 0.0
        )
        improved = sum(
            row["endpoint_rmse"]["corrected"] < row["endpoint_rmse"]["raw"]
            for row in results[policy].values()
        )
        gates[policy] = {
            "relative_reduction": reduction,
            "improved_seeds": improved,
            "passed": means[policy]["corrected"] <= protocol["maximum_corrected_yaw_rmse"]
            and reduction >= protocol["minimum_relative_reduction"]
            and improved >= protocol["minimum_improved_seeds"],
        }
    report = {
        "results": results,
        "mean_seed_endpoint_rmse": means,
        "gates": gates,
        "bias_estimation_errors": {
            str(seed): {
                "gyro": [a - b for a, b in zip(fit.gyro_bias, noise.gyro_bias, strict=True)],
                "accel": [a - b for a, b in zip(fit.accel_bias, noise.accel_bias, strict=True)],
            }
            for seed, fit in fits.items()
        },
        "gate_passed": all(row["passed"] for row in gates.values()),
        "relative_planar_orientation_only": True,
        "physical_safety_validated": False,
    }
    write_json(output / "report.json", report)
    hashes = {}
    for path in sorted(output.iterdir()):
        with path.open("rb") as handle:
            hashes[path.name] = hashlib.file_digest(handle, "sha256").hexdigest()
    scenes = {}
    for scene in protocol["scenes"]:
        env = GroundEnv(config)
        env.reset(seed=scene)
        scenes[str(scene)] = {
            "initial_heading": env.theta,
            "obstacles": [asdict(o) for o in env.obstacles],
        }
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "protocol": protocol,
            "environment": asdict(config),
            "scenes": scenes,
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
            "source_sha256": {
                name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                for name in (
                    "imu.py",
                    "observations.py",
                    "sim.py",
                    "policies.py",
                    "experiment.py",
                    "dataset.py",
                    "reaching.py",
                    "competence.py",
                )
            },
            "artifacts_sha256": hashes,
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("experiments/imu.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.config, args.output)["mean_seed_endpoint_rmse"])


if __name__ == "__main__":
    main()
