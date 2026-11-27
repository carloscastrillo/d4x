"""Measure the value of a compact simulated depth stripe before adding cameras."""

import argparse
import hashlib
import math
import platform
import statistics
from dataclasses import replace
from pathlib import Path
from typing import Any

from d4x.aliasing import make_case, read_protocol
from d4x.experiment import write_json
from d4x.observations import Channel, Frame, from_ground
from d4x.sim import Circle, Config, GroundEnv, Observation

HALF_FOV = math.pi / 4
ANGLES = tuple((index - 8) * math.pi / 32 for index in range(17))
TURNS = (-0.85, -0.65, -0.45, 0.45, 0.65, 0.85)


def scan(env: GroundEnv) -> tuple[float, ...]:
    """Capture ideal depth at 17 evenly spaced body-relative angles."""
    return tuple(env.range_at(angle) for angle in ANGLES)


def encode_depth(samples: tuple[float | None, ...], range_m: float, time_ns: int) -> Channel:
    """Keep even samples, normalized to the declared range, with missing values intact."""
    try:
        valid_range = type(range_m) in (int, float) and math.isfinite(range_m) and range_m > 0
    except OverflowError:
        valid_range = False
    if not valid_range or len(samples) != len(ANGLES):
        raise ValueError("Depth encoder requires 17 samples and a finite positive range")
    if any(
        value is not None and (type(value) not in (float, int) or not 0 <= value <= range_m)
        for value in samples
    ):
        raise ValueError("Depth samples must be missing or within the declared range")
    return Channel(
        "depth_stripe",
        time_ns,
        "body-yaw-increasing-v1",
        "1",
        tuple(None if value is None else value / range_m for value in samples[::2]),
        f"sim-depth-stripe-decimate-v1:range={float(range_m).hex()}",
    )


def interpolate(profile: tuple[float, ...], yaw: float) -> float:
    """Interpolate a complete uniform profile at one angle within the front stripe."""
    if len(profile) < 2 or not -HALF_FOV <= yaw <= HALF_FOV:
        raise ValueError("Prediction needs a complete profile and yaw within the stripe")
    index = (yaw + HALF_FOV) / (2 * HALF_FOV) * (len(profile) - 1)
    left = min(int(index), len(profile) - 2)
    fraction = index - left
    return (1 - fraction) * profile[left] + fraction * profile[left + 1]


def capture(env: GroundEnv, episode: str) -> tuple[Frame, tuple[float, ...]]:
    """Return a same-state Frame and its original 17-ray stripe for audit."""
    raw = scan(env)
    observation = Observation(
        env.time_s, (raw[0], raw[8], raw[16]), env.energy / env.config.energy_j
    )
    base = from_ground(observation, episode, env.steps)
    encoded = encode_depth(raw, env.config.range_m, base.time_ns)
    return replace(base, channels=(*base.channels, encoded)), raw


def run(output: Path) -> dict[str, Any]:
    config = Config(max_steps=1)
    protocol_path = Path("experiments/aliasing.toml")
    aliasing_sha256 = hashlib.sha256(protocol_path.read_bytes()).hexdigest()
    if aliasing_sha256 != ("7bd9e339106f2cbbfe5faa17c93e34d59d7be93accf309e0363cfe3172d11ca1"):
        raise ValueError("Counterfactual protocol differs from the frozen source")
    protocol = read_protocol(protocol_path)
    output.mkdir(parents=True, exist_ok=False)
    env = GroundEnv(config)
    pairs = []
    for index in range(len(protocol["commands"])):
        pair, prior = make_case(config, protocol, index)
        if not prior["gate_passed"]:
            raise ValueError("Counterfactual fixture no longer passes its original gate")
        profiles, worlds = [], []
        for world in pair["worlds"]:
            env.reset(seed=0)
            env.x, env.y, env.theta = world["audit"]["body_before"]
            env.obstacles = tuple(Circle(**circle) for circle in world["audit"]["obstacles"])
            frame, raw = capture(env, f"aliasing-{index}")
            if frame.channels[:2] != Frame.from_dict(world["current"]).channels:
                raise ValueError("Counterfactual legacy ranges must match the original fixture")
            step = env.step(world["executed"])
            if step.safety != "accepted" or step.collision or step.distance_m != 0:
                raise ValueError("Counterfactual must have an accepted contact-free turn")
            profiles.append(frame.channels[-1].values)
            worlds.append(
                {
                    "world": world["world"],
                    "frame": frame.to_dict(),
                    "raw_m": raw,
                    "executed": step.executed,
                    "target_m": step.observation.ranges_m[1],
                }
            )
        difference = max(
            abs(a - b) for a, b in zip(*profiles, strict=True) if a is not None and b is not None
        )
        pairs.append(
            {
                "case": index,
                "worlds": worlds,
                "max_feature_difference": difference,
                "target_gap_m": abs(worlds[0]["target_m"] - worlds[1]["target_m"]),
            }
        )
    probes: list[dict[str, Any]] = []
    scenes: list[dict[str, Any]] = []
    for seed in range(24000, 24020):
        errors: dict[str, list[float]] = {"legacy3": [], "compact9": [], "raw17": []}
        for turn in TURNS:
            observation = env.reset(seed=seed)
            frame, raw = capture(env, f"vision-{seed}-{turn}")
            if frame.channels[0].values != observation.ranges_m:
                raise ValueError("Recorded legacy ranges must match the baseline input")
            encoded = frame.channels[-1]
            if not all(encoded.valid):
                raise ValueError("Ideal depth profile must be complete for this evaluation")
            compact = tuple(value * config.range_m for value in encoded.values if value is not None)
            yaw = 2 * turn * config.wheel_speed_m_s * config.dt_s / config.wheel_base_m
            predictions = {
                name: interpolate(values, yaw)
                for name, values in (
                    ("legacy3", observation.ranges_m),
                    ("compact9", compact),
                    ("raw17", raw),
                )
            }
            step = env.step((-turn, turn))
            if step.safety != "accepted" or step.collision or step.distance_m != 0:
                raise ValueError("Evaluation expects an accepted contact-free turn")
            target = step.observation.ranges_m[1]
            for name, prediction in predictions.items():
                errors[name].append((prediction - target) ** 2)
            probes.append(
                {
                    "scene_seed": seed,
                    "turn": turn,
                    "frame": frame.to_dict(),
                    "raw_m": raw,
                    "prediction_m": predictions,
                    "target_m": target,
                }
            )
        scenes.append(
            {"scene_seed": seed, "mse_m2": {k: statistics.mean(v) for k, v in errors.items()}}
        )
    mse = {
        name: statistics.mean(scene["mse_m2"][name] for scene in scenes)
        for name in ("legacy3", "compact9", "raw17")
    }
    wins = sum(scene["mse_m2"]["compact9"] < scene["mse_m2"]["legacy3"] for scene in scenes)
    separated = sum(pair["max_feature_difference"] >= 0.125 for pair in pairs)
    report = {
        "mse_m2": mse,
        "wins": wins,
        "scenes": scenes,
        "alias_pairs_separated": separated,
        "probe_count": len(probes),
        "alias_gate_passed": separated >= 4,
        "prediction_gate_passed": mse["legacy3"] > 0
        and mse["compact9"] <= 0.8 * mse["legacy3"]
        and wins >= 12,
        "physical_camera_validated": False,
        "sensor_energy_measured": False,
    }
    write_json(output / "pairs.json", pairs)
    write_json(output / "probes.json", probes)
    write_json(output / "report.json", report)
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": hashlib.sha256(
                Path("docs/adr/0020-compact-depth.md").read_text(encoding="utf-8").encode("utf-8")
            ).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
            "aliasing_protocol_sha256": aliasing_sha256,
            "source_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(Path(__file__).parent.glob("*.py"))
            },
            "artifacts_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.output)
    print({name: value for name, value in report.items() if name != "scenes"})


if __name__ == "__main__":
    main()
