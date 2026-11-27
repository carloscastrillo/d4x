"""Compare causal turn-only and turn-plus-advance plans in simulation."""

import argparse
import hashlib
import math
import platform
import statistics
from itertools import product
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.sim import Action, Config, GroundEnv
from d4x.vision import HALF_FOV, capture, interpolate

TURNS: tuple[Action, ...] = ((-0.45, 0.45), (0.0, 0.0), (0.45, -0.45))
ADVANCE: Action = (0.45, 0.45)
LONG_ADVANCE: Action = (0.90, 0.90)
SETS = {
    "turn": tuple(product(TURNS, repeat=3)),
    "advance": tuple(product((*TURNS, ADVANCE), repeat=3)),
}
GOALS = (0.65, 1.0, 1.45)


def predict(profile: tuple[float, ...], plan: tuple[Action, ...]) -> tuple[float, ...]:
    """Predict each prefix using only the initial profile and nominal motion."""
    if len(profile) != 9 or any(type(v) not in (int, float) or not 0 <= v <= 2 for v in profile):
        raise ValueError("Need a complete nine-value profile within 2m")
    if len(plan) != 3 or any(action not in (*TURNS, ADVANCE, LONG_ADVANCE) for action in plan):
        raise ValueError("Need exactly three allowed actions")
    cfg = Config()
    yaw = 0.0
    advances: list[tuple[float, float]] = []
    predictions = []
    for left, right in plan:
        yaw += (right - left) * cfg.wheel_speed_m_s * cfg.dt_s / cfg.wheel_base_m
        if abs(yaw) > HALF_FOV:
            raise ValueError("Plan leaves the measured stripe")
        if left == right and left > 0:
            advances.append((yaw, left))
        projected = sum(
            magnitude * cfg.wheel_speed_m_s * cfg.dt_s * math.cos(yaw - angle)
            for angle, magnitude in advances
        )
        predictions.append(max(0.0, min(cfg.range_m, interpolate(profile, yaw) - projected)))
    return tuple(predictions)


def choose(
    profile: tuple[float, ...], goal: float, candidates: tuple[tuple[Action, ...], ...]
) -> tuple[tuple[Action, ...], tuple[float, ...]]:
    """Select a plan without access to simulator outcomes."""
    if type(goal) not in (int, float) or not 0 <= goal <= 2:
        raise ValueError("Goal must be within 2m")
    plan = min(
        candidates,
        key=lambda p: (abs(predict(profile, p)[-1] - goal), sum(abs(v) for a in p for v in a), p),
    )
    return plan, predict(profile, plan)


def run(
    output: Path,
    *,
    sets: dict[str, tuple[tuple[Action, ...], ...]] = SETS,
    seeds: range = range(26000, 26020),
    protocol: Path = Path("docs/adr/0022-turn-and-advance.md"),
) -> dict[str, Any]:
    """Fix all choices, then audit the candidates and save replay evidence."""
    env = GroundEnv(Config(max_steps=3))
    output.mkdir(parents=True, exist_ok=False)
    scenes: list[dict[str, Any]] = []
    for seed in seeds:
        obs = env.reset(seed=seed)
        frame, raw = capture(env, f"movement-{seed}")
        channel = frame.channels[-1]
        if frame.channels[0].values != obs.ranges_m or not all(channel.valid):
            raise ValueError("Expected a complete same-state profile")
        profile = tuple(v * env.config.range_m for v in channel.values if v is not None)
        choices = [
            {
                "goal_m": goal,
                "selected": {name: choose(profile, goal, plans) for name, plans in sets.items()},
            }
            for goal in GOALS
        ]
        scenes.append({"seed": seed, "frame": frame.to_dict(), "raw_m": raw, "choices": choices})

    for scene in scenes:
        actual: dict[tuple[Action, ...], dict[str, Any]] = {}
        for plan in sets["advance"]:
            env.reset(seed=scene["seed"])
            steps: list[dict[str, Any]] = []
            for action in plan:
                step = env.step(action)
                steps.append(
                    {
                        "proposed": step.proposed,
                        "executed": step.executed,
                        "safety": step.safety,
                        "collision": step.collision,
                        "distance_m": step.distance_m,
                        "observed_m": step.observation.ranges_m[1],
                    }
                )
                if step.terminated and step.safety == "rejected":
                    break
                if step.terminated:
                    raise ValueError("Unexpected simulator termination")
            actual[plan] = {
                "steps": steps,
                "safe": all(s["safety"] == "accepted" and not s["collision"] for s in steps),
            }
        scene["audit_candidates"] = [{"plan": plan, **outcome} for plan, outcome in actual.items()]
        for choice in scene["choices"]:
            goal = choice["goal_m"]
            choice["outcomes"] = {}
            for name, plans in sets.items():
                safe_errors = [
                    abs(actual[p]["steps"][-1]["observed_m"] - goal)
                    for p in plans
                    if actual[p]["safe"]
                ]
                if not safe_errors:
                    raise ValueError("No incident-free candidate")
                best = min(safe_errors)
                selected = actual[choice["selected"][name][0]]
                error = abs(selected["steps"][-1]["observed_m"] - goal)
                choice["outcomes"][name] = {
                    "error_m": error,
                    "safe": selected["safe"],
                    "success": selected["safe"] and error <= 0.1,
                    "oracle_error_m": best,
                    "ceiling": best <= 0.1,
                    "regret_m": error - best if selected["safe"] else None,
                }
    rows = [choice for scene in scenes for choice in scene["choices"]]
    summary = {}
    for name in sets:
        outcomes = [row["outcomes"][name] for row in rows]
        safe_regrets = [o["regret_m"] for o in outcomes if o["regret_m"] is not None]
        summary[name] = {
            "success_count": sum(o["success"] for o in outcomes),
            "ceiling_count": sum(o["ceiling"] for o in outcomes),
            "incident_count": sum(not o["safe"] for o in outcomes),
            "mean_error_m": statistics.mean(o["error_m"] for o in outcomes),
            "mean_safe_oracle_error_m": statistics.mean(o["oracle_error_m"] for o in outcomes),
            "mean_safe_regret_m": statistics.mean(safe_regrets) if safe_regrets else None,
        }
    wins = sum(
        sum(c["outcomes"]["advance"]["success"] for c in scene["choices"])
        > sum(c["outcomes"]["turn"]["success"] for c in scene["choices"])
        for scene in scenes
    )
    report = {
        "scene_count": len(scenes),
        "query_count": len(rows),
        "candidates_per_scene": {name: len(plans) for name, plans in sets.items()},
        "audited_steps": sum(len(c["steps"]) for s in scenes for c in s["audit_candidates"]),
        "modes": summary,
        "scene_wins_advance": wins,
        "gate_passed": summary["advance"]["success_count"] - summary["turn"]["success_count"] >= 6
        and wins >= 12
        and summary["advance"]["incident_count"] == 0,
        "physical_validation": False,
    }
    write_json(output / "scenes.json", scenes)
    write_json(output / "report.json", report)
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": hashlib.sha256(
                protocol.read_text(encoding="utf-8").encode()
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
