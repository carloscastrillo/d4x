"""Measure observable-state aliasing using actual counterfactual simulator steps."""

import argparse
import hashlib
import math
import platform
import tomllib
from dataclasses import asdict
from itertools import combinations
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.observations import from_ground
from d4x.sim import Circle, Config, GroundEnv

Vector = tuple[float, float, float]


def population(first: Vector, second: Vector, amplitude: float) -> tuple[Vector, ...]:
    """Enumerate the known equal-world, independent two-point noise population."""
    return tuple(
        (target[0], target[1] + sign * amplitude, target[2])
        for target in (first, second)
        for sign in (-1, 1)
    )


def risk(prediction: Vector, outcomes: tuple[Vector, ...]) -> float:
    return math.fsum(
        (predicted - actual) ** 2
        for outcome in outcomes
        for predicted, actual in zip(prediction, outcome, strict=True)
    ) / (3 * len(outcomes))


def radius95(outcomes: tuple[Vector, ...]) -> float:
    # Four equal masses require all four points for95% coverage.
    return (
        max(
            max(row[axis] for row in outcomes) - min(row[axis] for row in outcomes)
            for axis in range(3)
        )
        / 2
    )


def best_central_coverage(outcomes: tuple[Vector, ...], radius: float) -> float:
    """Bound coverage by a width2r interval; exact when side coordinates agree."""
    values = [row[1] for row in outcomes]
    return max(
        sum(start <= value <= start + 2 * radius + 1e-12 for value in values) for start in values
    ) / len(values)


def read_protocol(path: Path) -> dict[str, Any]:
    protocol = tomllib.loads(path.read_text(encoding="utf-8"))
    if set(protocol) != {
        "schema_version",
        "commands",
        "near_distances_m",
        "far_distances_m",
        "near_radius_m",
        "far_radius_m",
        "noise_amplitudes_m",
        "minimum_gap_m",
        "probe_radius_m",
    }:
        raise ValueError("Unexpected aliasing protocol fields")
    if type(protocol["schema_version"]) is not int or protocol["schema_version"] != 1:
        raise ValueError("Unsupported aliasing protocol version")
    for name in ("commands", "near_distances_m", "far_distances_m", "noise_amplitudes_m"):
        if not isinstance(protocol[name], list) or not protocol[name]:
            raise ValueError("Need nonempty numeric protocol arrays")
    if len(protocol["commands"]) != len(protocol["near_distances_m"]) or len(
        protocol["commands"]
    ) != len(protocol["far_distances_m"]):
        raise ValueError("Need one near/far distance per command")
    scalars = [
        protocol[name]
        for name in ("near_radius_m", "far_radius_m", "minimum_gap_m", "probe_radius_m")
    ]
    positive = [
        *protocol["commands"],
        *protocol["near_distances_m"],
        *protocol["far_distances_m"],
        *scalars,
    ]
    numbers = [*positive, *protocol["noise_amplitudes_m"]]
    try:
        invalid = any(
            type(value) not in (int, float) or not math.isfinite(value) or value < 0
            for value in numbers
        )
    except OverflowError:
        invalid = True
    if (
        invalid
        or any(value <= 0 for value in positive)
        or any(value > 1 for value in protocol["commands"])
    ):
        raise ValueError(
            "Need finite nonnegative values, positive geometry/budgets and commands<=1"
        )
    if any(value > Config().range_m for value in protocol["noise_amplitudes_m"]):
        raise ValueError("Noise amplitude cannot exceed the sensor range")
    if len(set(protocol["commands"])) != len(protocol["commands"]) or len(
        set(protocol["noise_amplitudes_m"])
    ) != len(protocol["noise_amplitudes_m"]):
        raise ValueError("Commands and noise levels must be distinct")
    return protocol


def make_case(
    config: Config, protocol: dict[str, Any], index: int
) -> tuple[dict[str, Any], dict[str, Any]]:
    command = protocol["commands"][index]
    angle = 2 * command * config.wheel_speed_m_s * config.dt_s / config.wheel_base_m
    center = config.arena_m / 2
    packets, features, targets, worlds = [], [], [], []
    accepted = True
    for label, distance, radius in (
        ("far", protocol["far_distances_m"][index], protocol["far_radius_m"]),
        ("near", protocol["near_distances_m"][index], protocol["near_radius_m"]),
    ):
        env = GroundEnv(config)
        env.reset(seed=0)
        env.x = env.y = center
        env.theta = 0.0
        env.obstacles = (
            Circle(
                center + distance * math.cos(angle), center + distance * math.sin(angle), radius
            ),
            Circle(1, 1, 0.25),
            Circle(1, config.arena_m - 1, 0.25),
            Circle(config.arena_m - 1, 1, 0.25),
        )
        inside = all(
            o.radius > 0
            and o.radius <= min(o.x, o.y)
            and max(o.x, o.y) <= config.arena_m - o.radius
            for o in env.obstacles
        )
        separate = all(
            math.hypot(a.x - b.x, a.y - b.y) > a.radius + b.radius
            for a, b in combinations(env.obstacles, 2)
        )
        clear = all(
            math.hypot(o.x - center, o.y - center) > o.radius + config.radius_m
            for o in env.obstacles
        )
        if not inside or not separate or not clear:
            raise ValueError("Invalid fixture geometry")
        observation = env.observe()
        current = from_ground(observation, f"aliasing-{index}", 0)
        step = env.step((-command, command))
        following = from_ground(step.observation, current.episode_id, 1)
        accepted = (
            accepted
            and step.safety == "accepted"
            and not step.collision
            and step.executed == (-command, command)
        )
        packets.append(current.to_json())
        features.append((*observation.ranges_m, *step.executed))
        targets.append(step.observation.ranges_m)
        worlds.append(
            {
                "world": label,
                "current": current.to_dict(),
                "following": following.to_dict(),
                "executed": step.executed,
                "safety": step.safety,
                "collision": step.collision,
                "audit": {
                    "body_before": [center, center, 0.0],
                    "body_after": [env.x, env.y, env.theta],
                    "obstacles": [asdict(o) for o in env.obstacles],
                },
            }
        )
    first, second = targets
    mean: Vector = (
        (first[0] + second[0]) / 2,
        (first[1] + second[1]) / 2,
        (first[2] + second[2]) / 2,
    )
    current_ranges: Vector = (features[0][0], features[0][1], features[0][2])
    aliasing_floor = math.fsum((a - b) ** 2 for a, b in zip(first, second, strict=True)) / 12
    gap = abs(first[1] - second[1])
    sides_equal = first[0] == second[0] and first[2] == second[2]
    levels = []
    for amplitude in protocol["noise_amplitudes_m"]:
        outcomes = population(first, second, amplitude)
        noisy_valid = all(0 <= value <= config.range_m for row in outcomes for value in row)
        noise_floor = amplitude**2 / 3
        mean_risk = risk(mean, outcomes)
        persistence_risk = risk(current_ranges, outcomes)
        world_oracle_risk = (
            math.fsum(risk(targets[i // 2], (outcome,)) for i, outcome in enumerate(outcomes)) / 4
        )
        bias = risk(current_ranges, (mean,))
        decomposition_error = max(
            abs(mean_risk - aliasing_floor - noise_floor),
            abs(persistence_risk - bias - aliasing_floor - noise_floor),
            abs(world_oracle_risk - noise_floor),
        )
        coverage = best_central_coverage(outcomes, protocol["probe_radius_m"])
        levels.append(
            {
                "noise_amplitude_m": amplitude,
                "outcomes_m": outcomes,
                "aliasing_mse_floor_m2": aliasing_floor,
                "known_noise_mse_floor_m2": noise_floor,
                "conditional_mean_oracle_mse_m2": mean_risk,
                "hidden_world_oracle_mse_m2": world_oracle_risk,
                "persistence_mse_m2": persistence_risk,
                "conditional_mean_oracle_normalized_mse": mean_risk / config.range_m**2,
                "decomposition_error": decomposition_error,
                "minimum_radius95_m": radius95(outcomes),
                "best_coverage_at_probe_radius": coverage,
                "valid_noisy_targets": noisy_valid,
                "gate_passed": noisy_valid and decomposition_error <= 1e-12 and coverage < 0.95,
            }
        )
    equal = packets[0] == packets[1] and features[0] == features[1]
    metrics = {
        "fixture": index,
        "observable_key": features[0],
        "identical_current_packets_and_features": equal,
        "accepted_unclipped_no_contact": accepted,
        "side_ranges_equal": sides_equal,
        "central_target_gap_m": gap,
        "levels": levels,
        "gate_passed": equal
        and accepted
        and sides_equal
        and gap >= protocol["minimum_gap_m"]
        and all(row["gate_passed"] for row in levels),
    }
    return {"fixture": index, "worlds": worlds}, metrics


def run(protocol_path: Path, output: Path) -> dict[str, Any]:
    protocol = read_protocol(protocol_path)
    config = Config(max_steps=1)
    output.mkdir(parents=True, exist_ok=False)
    pairs, results = [], []
    for index in range(len(protocol["commands"])):
        pair, metrics = make_case(config, protocol, index)
        pairs.append(pair)
        results.append(metrics)
    write_json(output / "pairs.json", pairs)
    report = {
        "cases": results,
        "gate_passed": all(row["gate_passed"] for row in results),
        "designed_interventions_not_holdout": True,
        "oracles_are_audit_controls": True,
        "learner_or_curiosity_policy_evaluated": False,
        "physical_safety_validated": False,
    }
    write_json(output / "report.json", report)
    hashes = {}
    for path in sorted(output.iterdir()):
        with path.open("rb") as handle:
            hashes[path.name] = hashlib.file_digest(handle, "sha256").hexdigest()
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "protocol": protocol,
            "environment": asdict(config),
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
            "source_sha256": {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(Path(__file__).parent.glob("*.py"))
            },
            "artifacts_sha256": hashes,
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("experiments/aliasing.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.config, args.output)
    print({"gate_passed": report["gate_passed"], "cases": len(report["cases"])})


if __name__ == "__main__":
    main()
