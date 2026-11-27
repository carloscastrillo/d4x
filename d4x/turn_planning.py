"""Compare observed depth profiles for causal, simulated in-place planning."""

import argparse
import hashlib
import math
import platform
import statistics
from itertools import product
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.sim import Config, GroundEnv
from d4x.vision import HALF_FOV, capture, interpolate

Plan = tuple[float, float, float]
PLANS: tuple[Plan, ...] = tuple(
    (first, second, third) for first, second, third in product((-0.45, 0.0, 0.45), repeat=3)
)
GOALS = (0.65, 1.0, 1.45)
MODES = ("legacy3", "compact9", "raw17", "stationary")


def choose(
    profile: tuple[float, ...], goal_m: float, yaw_per_command: float
) -> tuple[Plan, tuple[float, ...]]:
    """Choose a three-turn plan from a current profile and nominal yaw rate."""
    if (
        len(profile) not in (3, 9, 17)
        or any(type(value) not in (int, float) or not 0 <= value <= 2 for value in profile)
        or type(goal_m) not in (int, float)
        or not 0 <= goal_m <= 2
        or type(yaw_per_command) not in (int, float)
        or not 0 < yaw_per_command <= HALF_FOV / (3 * 0.45)
    ):
        raise ValueError("Need a valid 2m depth profile, goal and yaw entirely within the stripe")

    def score(commands: Plan) -> tuple[float, float, Plan]:
        final = interpolate(profile, math.fsum(commands) * yaw_per_command)
        return abs(final - goal_m), sum(abs(command) for command in commands), commands

    plan = min(PLANS, key=score)
    return plan, tuple(
        interpolate(profile, math.fsum(plan[:tick]) * yaw_per_command) for tick in (1, 2, 3)
    )


def run(output: Path) -> dict[str, Any]:
    config = Config(max_steps=3)
    yaw_per_command = 2 * config.wheel_speed_m_s * config.dt_s / config.wheel_base_m
    env = GroundEnv(config)
    output.mkdir(parents=True, exist_ok=False)
    scenes: list[dict[str, Any]] = []
    for seed in range(25000, 25020):
        observation = env.reset(seed=seed)
        frame, raw = capture(env, f"planning-{seed}")
        if frame.channels[0].values != observation.ranges_m:
            raise ValueError("Recorded legacy ranges must match the baseline input")
        compact = frame.channels[-1]
        if not all(compact.valid):
            raise ValueError("Planning experiment requires complete ideal profiles")
        profiles = {
            "legacy3": observation.ranges_m,
            "compact9": tuple(
                value * config.range_m for value in compact.values if value is not None
            ),
            "raw17": raw,
        }
        choices = []
        for goal in GOALS:
            selected = {
                mode: choose(profile, goal, yaw_per_command) for mode, profile in profiles.items()
            }
            selected["stationary"] = ((0.0, 0.0, 0.0), (observation.ranges_m[1],) * 3)
            choices.append({"goal_m": goal, "selected": selected})
        scenes.append({"seed": seed, "frame": frame.to_dict(), "raw_m": raw, "choices": choices})

    # The oracle measures candidates only after all observable-only choices have been fixed.
    scores: dict[str, list[float]] = {mode: [] for mode in MODES}
    regrets: dict[str, list[float]] = {mode: [] for mode in MODES}
    wins = 0
    unreachable = 0
    for scene in scenes:
        actual: dict[Plan, list[float]] = {}
        for commands in PLANS:
            env.reset(seed=scene["seed"])
            measured = []
            for turn in commands:
                step = env.step((-turn, turn))
                if step.safety != "accepted" or step.collision or step.distance_m != 0:
                    raise ValueError("A candidate violated the contact-free in-place contract")
                measured.append(step.observation.ranges_m[1])
            actual[commands] = measured
        scene["audit_candidates"] = [
            {"plan": plan, "observed_m": measured} for plan, measured in actual.items()
        ]
        errors: dict[str, list[float]] = {mode: [] for mode in MODES}
        for choice in scene["choices"]:
            goal = choice["goal_m"]
            best_error = min(abs(readings[-1] - goal) for readings in actual.values())
            unreachable += best_error > 0.1
            choice["oracle_error_m"] = best_error
            choice["outcomes"] = {}
            for mode, (plan, _) in choice["selected"].items():
                readings = actual[plan]
                error = abs(readings[-1] - goal)
                errors[mode].append(error)
                regrets[mode].append(error - best_error)
                choice["outcomes"][mode] = {"observed_m": readings, "error_m": error}
        for mode in MODES:
            scores[mode].append(statistics.mean(errors[mode]))
        wins += scores["compact9"][-1] < scores["legacy3"][-1]

    mean_error = {mode: statistics.mean(values) for mode, values in scores.items()}
    report = {
        "mean_absolute_goal_error_m": mean_error,
        "mean_regret_m": {mode: statistics.mean(values) for mode, values in regrets.items()},
        "scene_wins_compact9_vs_legacy3": wins,
        "scene_count": len(scenes),
        "query_count": len(scenes) * len(GOALS),
        "oracle_goals_over_0_1m_error": unreachable,
        "gate_passed": mean_error["legacy3"] > 0
        and mean_error["compact9"] <= 0.8 * mean_error["legacy3"]
        and wins >= 12,
        "physical_validation": False,
    }
    write_json(output / "scenes.json", scenes)
    write_json(output / "report.json", report)
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": hashlib.sha256(
                Path("docs/adr/0021-causal-turn-planning.md").read_text(encoding="utf-8").encode()
            ).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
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
    print(run(parser.parse_args().output))


if __name__ == "__main__":
    main()
