"""Test bounded recurrent/episodic memory on fresh, scene-disjoint sensor data."""

import argparse
import hashlib
import math
import platform
import random
import statistics
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from d4x.dataset import strict_json
from d4x.dynamics import validate_alphas
from d4x.experiment import validate_seeds, write_json
from d4x.imu import Noise, Reading, episode, fit_bias
from d4x.imu import read_protocol as read_imu
from d4x.memory import Array, Encoder, Memory, checked
from d4x.observations import Frame
from d4x.reaching import log_row
from d4x.sim import Config, GroundEnv


@dataclass
class Data:
    inputs: Array
    current: Array
    targets: Array
    episodes: list[str]
    sequences: list[int]
    scenes: list[str]
    policies: list[str]


def read_data(path: Path, scenes: list[int], seed: int, steps: int, sensor_range: float) -> Data:
    inputs, current, targets, episodes, sequences, groups, policies = [], [], [], [], [], [], []
    previous: tuple[Frame, dict[str, Array], dict[str, Any]] | None = None
    seen_episodes: set[str] = set()
    seen_groups: set[tuple[int, str]] = set()
    expected = {
        "ranges": (3, "m", "sim-planar"),
        "gyro": (3, "rad/s", "body-flu"),
        "accel": (3, "m/s^2", "body-flu"),
        "relative_yaw": (1, "rad", "episode-heading"),
        "energy": (1, "1", "body"),
    }
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            row = strict_json(line)
            if (
                row["seed"] != seed
                or row["scene"] not in scenes
                or row["policy"] not in ("random", "heuristic")
            ):
                raise ValueError("Sensor row belongs to the wrong partition or device")
            frame = Frame.from_dict(row["packet"])
            if {channel.name for channel in frame.channels} != set(expected):
                raise ValueError("Memory study requires the declared five sensor channels")
            channels = {}
            for channel in frame.channels:
                size, unit, coordinate = expected[channel.name]
                if (
                    channel.unit != unit
                    or channel.frame_id != coordinate
                    or channel.time_ns != frame.time_ns
                    or not all(channel.valid)
                ):
                    raise ValueError(
                        "Memory features need valid synchronized channels in declared units/frames"
                    )
                channels[channel.name] = checked(channel.values, (size,))
            checked(channels["ranges"] / sensor_range, (3,), (0, 1))
            if previous is None or frame.episode_id != previous[0].episode_id:
                if previous is not None and previous[0].sequence != steps:
                    raise ValueError("Truncated episode before a boundary")
                group = (row["scene"], row["policy"])
                if frame.sequence != 1 or frame.episode_id in seen_episodes or group in seen_groups:
                    raise ValueError("Repeated or incomplete sensor episode")
                seen_episodes.add(frame.episode_id)
                seen_groups.add(group)
            else:
                prior, values, metadata = previous
                if (
                    frame.sequence != prior.sequence + 1
                    or frame.time_ns <= prior.time_ns
                    or (row["scene"], row["policy"]) != (metadata["scene"], metadata["policy"])
                ):
                    raise ValueError("Broken memory transition chain")
                action = checked(row["executed"], (2,), (-1, 1))
                ranges = values["ranges"] / sensor_range
                yaw = float(values["relative_yaw"][0])
                inputs.append(
                    np.r_[
                        ranges,
                        values["gyro"][2],
                        values["accel"][:2],
                        math.sin(yaw),
                        math.cos(yaw),
                        action,
                    ]
                )
                current.append(ranges)
                targets.append(channels["ranges"] / sensor_range)
                episodes.append(prior.episode_id)
                sequences.append(prior.sequence)
                groups.append(str(row["scene"]))
                policies.append(row["policy"])
            previous = frame, channels, row
    if (
        previous is None
        or previous[0].sequence != steps
        or len(seen_groups) != len(scenes) * 2
        or len(inputs) != len(scenes) * 2 * (steps - 1)
    ):
        raise ValueError("Incomplete scene-disjoint memory partition")
    return Data(
        np.asarray(inputs),
        np.asarray(current),
        np.asarray(targets),
        episodes,
        sequences,
        groups,
        policies,
    )


def designs(data: Data, memory: Memory, *, add: bool) -> tuple[dict[str, Array], Array | None]:
    normalized = (data.inputs - memory.encoder.mean) / memory.encoder.scale
    linear = np.column_stack((np.ones(len(normalized)), normalized))
    recurrent, reset, recalled = [], [], []
    zero = np.zeros(len(memory.state))
    for index, values in enumerate(data.inputs):
        recurrent.append(memory.advance(values, data.episodes[index], data.sequences[index]))
        reset.append(memory.encoder.next(values, zero))
        if add:
            memory.remember(data.targets[index])
        elif memory.records:
            recalled.append(memory.recall())
    return {
        "linear": linear,
        "reset": np.column_stack((linear, reset)),
        "recurrent": np.column_stack((linear, recurrent)),
    }, np.asarray(recalled) if recalled else None


def fit_readout(gram: Array, rhs: Array, alpha: float) -> Array:
    penalty = np.eye(len(gram)) * alpha
    penalty[0, 0] = 0
    result: Array = np.linalg.solve(gram + penalty, rhs)
    return result


def metrics(data: Data, prediction: Array) -> dict[str, Any]:
    errors = np.mean((prediction - data.targets) ** 2, axis=1)
    scenes = np.asarray(data.scenes)
    policies = np.asarray(data.policies)
    per_scene = {scene: float(errors[scenes == scene].mean()) for scene in sorted(set(data.scenes))}
    return {
        "mean_scene_mse": statistics.mean(per_scene.values()),
        "scene_mse": per_scene,
        "policy_mse": {
            name: float(errors[policies == name].mean()) for name in ("random", "heuristic")
        },
    }


def read_protocol(path: Path, imu_path: Path) -> tuple[dict[str, Any], dict[str, Any], Noise]:
    protocol = tomllib.loads(path.read_text(encoding="utf-8"))
    if set(protocol) != {
        "imu_protocol_sha256",
        "train_scenes",
        "validation_scenes",
        "test_scenes",
        "source_noise_seed",
        "reservoir_seeds",
        "units",
        "recurrent_norm",
        "leak",
        "input_gain",
        "alphas",
        "capacity",
        "max_snapshot_bytes",
        "minimum_predictive_reduction",
        "minimum_improved_seeds",
    }:
        raise ValueError("Unexpected memory study fields")
    if hashlib.sha256(imu_path.read_bytes()).hexdigest() != protocol["imu_protocol_sha256"]:
        raise ValueError("IMU protocol checksum mismatch")
    imu, noise = read_imu(imu_path)
    all_scenes: set[int] = set()
    for key in ("train_scenes", "validation_scenes", "test_scenes"):
        values = validate_seeds(protocol[key])
        if any(value < 21000 for value in values) or all_scenes.intersection(values):
            raise ValueError("Memory scene splits must be fresh and disjoint")
        all_scenes.update(values)
    seeds = validate_seeds(protocol["reservoir_seeds"])
    for key in ("units", "capacity", "max_snapshot_bytes", "minimum_improved_seeds"):
        if type(protocol[key]) is not int or protocol[key] < 1:
            raise ValueError(f"Invalid {key}")
    if (
        type(protocol["source_noise_seed"]) is not int
        or protocol["source_noise_seed"] < 0
        or protocol["minimum_improved_seeds"] > len(seeds)
    ):
        raise ValueError("Invalid device seed or comparison gate")
    for key in ("leak", "recurrent_norm", "minimum_predictive_reduction"):
        if type(protocol[key]) not in (int, float) or not 0 < protocol[key] < 1:
            raise ValueError(f"Invalid {key}")
    if (
        type(protocol["input_gain"]) not in (int, float)
        or not math.isfinite(protocol["input_gain"])
        or protocol["input_gain"] <= 0
    ):
        raise ValueError("Invalid input gain")
    validate_alphas(protocol["alphas"])
    return protocol, imu, noise


def run(protocol_path: Path, imu_path: Path, output: Path) -> dict[str, Any]:
    protocol, imu, noise = read_protocol(protocol_path, imu_path)
    config = Config(max_steps=imu["steps"])
    output.mkdir(parents=True, exist_ok=False)
    seed = protocol["source_noise_seed"]
    rng = random.Random(f"d4x-imu-calibration-v1:{seed}")
    samples = []
    for index in range(imu["calibration_samples"]):
        gyro, accel = noise.measure((0, 0, 0), (0, 0, noise.gravity_m_s2), rng)
        samples.append(Reading(round(index * config.dt_s * 1e9), gyro, accel))
    bias = fit_bias(samples, noise.gravity_m_s2)
    write_json(
        output / "calibration.json",
        {
            "samples": [asdict(row) for row in samples],
            "fit": asdict(bias),
            "calibration_id": bias.calibration_id,
        },
    )

    def collect(name: str) -> Data:
        scenes = protocol[f"{name}_scenes"]
        path = output / f"{name}.jsonl"
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            for scene in scenes:
                for policy in ("random", "heuristic"):
                    episode(config, noise, bias, seed, scene, policy, handle)
        return read_data(path, scenes, seed, config.max_steps, config.range_m)

    train, validation = collect("train"), collect("validation")
    encoders: dict[int, Encoder] = {}
    selected_models: dict[str, Any] = {}
    snapshot_info = {}
    for reservoir_seed in protocol["reservoir_seeds"]:
        encoder = Encoder.fit(
            train.inputs,
            reservoir_seed,
            protocol["units"],
            protocol["recurrent_norm"],
            protocol["input_gain"],
            protocol["leak"],
        )
        encoders[reservoir_seed] = encoder
        memory = Memory(encoder, protocol["capacity"], protocol["max_snapshot_bytes"])
        training_designs, _ = designs(train, memory, add=True)
        memory.freeze()
        val_memory = Memory(encoder, protocol["capacity"], protocol["max_snapshot_bytes"])
        val_memory.freeze()
        validation_designs, _ = designs(validation, val_memory, add=False)
        models = {}
        for name, design in training_designs.items():
            gram = design.T @ design / len(design)
            rhs = design.T @ (train.targets - train.current) / len(design)
            candidates = [fit_readout(gram, rhs, alpha) for alpha in protocol["alphas"]]
            errors = [
                metrics(
                    validation,
                    np.clip(validation.current + validation_designs[name] @ weights, 0, 1),
                )["mean_scene_mse"]
                for weights in candidates
            ]
            best = min(range(len(errors)), key=errors.__getitem__)
            models[name] = {
                "alpha": protocol["alphas"][best],
                "weights": candidates[best].tolist(),
                "validation_scene_mse": errors,
            }
        selected_models[str(reservoir_seed)] = {
            "encoder": encoder.export(),
            "encoder_id": encoder.identity,
            "readouts": models,
        }
        path = output / f"memory-{reservoir_seed}.json"
        memory.save(path)
        restored = Memory.load(
            path, encoder.identity, protocol["capacity"], protocol["max_snapshot_bytes"]
        )
        if not np.array_equal(memory.state, restored.state) or not np.array_equal(
            memory.recall(), restored.recall()
        ):
            raise RuntimeError("Saved memory failed exact state/recall recovery")
        snapshot_info[str(reservoir_seed)] = {
            "bytes": path.stat().st_size,
            "records": len(restored.records),
            "exact_recovery": True,
        }
    # No TEST sensor is collected or read until all readouts/checkpoints are fixed.
    write_json(output / "models.json", selected_models)
    test = collect("test")
    results: dict[str, Any] = {}
    with (output / "predictions.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for reservoir_seed, encoder in encoders.items():
            memory = Memory.load(
                output / f"memory-{reservoir_seed}.json",
                encoder.identity,
                protocol["capacity"],
                protocol["max_snapshot_bytes"],
            )
            test_designs, nearest = designs(test, memory, add=False)
            if nearest is None:
                raise RuntimeError("Frozen TRAIN memory unexpectedly empty")
            predictions = {"persistence": test.current, "episodic": nearest}
            for name, design in test_designs.items():
                weights = np.asarray(
                    selected_models[str(reservoir_seed)]["readouts"][name]["weights"]
                )
                predictions[name] = np.clip(test.current + design @ weights, 0, 1)
            results[str(reservoir_seed)] = {
                name: metrics(test, value) for name, value in predictions.items()
            }
            for index in range(len(test.inputs)):
                log_row(
                    handle,
                    {
                        "seed": reservoir_seed,
                        "scene": test.scenes[index],
                        "policy": test.policies[index],
                        "episode": test.episodes[index],
                        "step": test.sequences[index],
                        "target": test.targets[index].tolist(),
                        "predictions": {
                            name: value[index].tolist() for name, value in predictions.items()
                        },
                    },
                )
    means = {
        name: statistics.mean(row[name]["mean_scene_mse"] for row in results.values())
        for name in ("persistence", "linear", "reset", "recurrent", "episodic")
    }
    reduction = 1 - means["recurrent"] / means["reset"] if means["reset"] else 0.0
    improved = sum(
        row["recurrent"]["mean_scene_mse"] < row["reset"]["mean_scene_mse"]
        for row in results.values()
    )
    report = {
        "results": results,
        "means": means,
        "snapshots": snapshot_info,
        "matched_transitions": {
            "train": len(train.inputs),
            "validation": len(validation.inputs),
            "test": len(test.inputs),
        },
        "predictive_gate": {
            "relative_reduction_vs_reset": reduction,
            "improved_reservoir_seeds": improved,
            "passed": reduction >= protocol["minimum_predictive_reduction"]
            and improved >= protocol["minimum_improved_seeds"]
            and means["recurrent"] < min(means["linear"], means["persistence"]),
        },
        "fixed_reservoir_learned_readout": True,
        "physical_safety_validated": False,
    }
    write_json(output / "report.json", report)
    hashes = {}
    for path in sorted(output.iterdir()):
        with path.open("rb") as artifact_handle:
            hashes[path.name] = hashlib.file_digest(artifact_handle, "sha256").hexdigest()
    scene_ids: dict[str, Any] = {}
    for split in ("train", "validation", "test"):
        scene_ids[split] = {}
        for scene in protocol[f"{split}_scenes"]:
            env = GroundEnv(config)
            env.reset(seed=scene)
            scene_ids[split][str(scene)] = {
                "heading": env.theta,
                "obstacles": [asdict(o) for o in env.obstacles],
            }
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "protocol": protocol,
            "environment": asdict(config),
            "scene_identities": scene_ids,
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "imu_protocol_sha256": hashlib.sha256(imu_path.read_bytes()).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
            "source_sha256": {
                name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                for name in (
                    "memory.py",
                    "memory_experiment.py",
                    "imu.py",
                    "observations.py",
                    "sim.py",
                    "policies.py",
                    "experiment.py",
                    "dataset.py",
                    "dynamics.py",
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
    parser.add_argument("--config", type=Path, default=Path("experiments/memory.toml"))
    parser.add_argument("--imu", type=Path, default=Path("experiments/imu.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.config, args.imu, args.output)["means"])


if __name__ == "__main__":
    main()
