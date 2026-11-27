"""Audit the frozen paired reachability ceilings in ADR 0029."""

import argparse
import hashlib
import platform
import statistics
from itertools import product
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.movement_planning import ADVANCE, GOALS, LONG_ADVANCE, TURNS
from d4x.sim import Config, GroundEnv

BASE = (*TURNS, ADVANCE)
RICH = (*BASE, LONG_ADVANCE, (0.0, 0.90), (0.90, 0.0))
SETS = {"baseline": tuple(product(BASE, repeat=3)), "richer": tuple(product(RICH, repeat=3))}


def summarize(scenes: list[dict[str, Any]]) -> dict[str, Any]:
    """Calculate safe ceilings and paired wins from complete candidate evidence."""
    for scene in scenes:
        scene["goals"] = []
        for goal in GOALS:
            row: dict[str, Any] = {"goal_m": goal}
            for name, plans in SETS.items():
                errors = [
                    abs(candidate["steps"][-1]["observed_m"] - goal)
                    for candidate in scene["candidates"]
                    if candidate["safe"] and candidate["plan"] in plans
                ]
                if not errors:
                    raise ValueError("No safe candidate")
                best = min(errors)
                row[name] = {"error_m": best, "reachable": best <= 0.1}
            scene["goals"].append(row)
    modes = {
        name: {
            "ceiling_count": sum(row[name]["reachable"] for s in scenes for row in s["goals"]),
            "mean_best_safe_error_m": statistics.mean(
                row[name]["error_m"] for s in scenes for row in s["goals"]
            ),
            "candidate_incidents": sum(
                not c["safe"] for s in scenes for c in s["candidates"] if c["plan"] in plans
            ),
        }
        for name, plans in SETS.items()
    }
    wins = sum(
        sum(row["richer"]["reachable"] for row in s["goals"])
        > sum(row["baseline"]["reachable"] for row in s["goals"])
        for s in scenes
    )
    return {
        "scene_count": len(scenes),
        "query_count": len(scenes) * len(GOALS),
        "candidates_per_scene": {name: len(plans) for name, plans in SETS.items()},
        "audited_steps": sum(len(c["steps"]) for s in scenes for c in s["candidates"]),
        "modes": modes,
        "scene_wins_richer": wins,
        "gate_passed": modes["richer"]["ceiling_count"] - modes["baseline"]["ceiling_count"] >= 6
        and wins >= 12,
        "physical_validation": False,
    }


def run(output: Path, seeds: range = range(28500, 28520)) -> dict[str, Any]:
    """Run each fixed sequence once per scene; retain all evidence."""
    output.mkdir(parents=True, exist_ok=False)
    env = GroundEnv(Config(max_steps=3))
    scenes: list[dict[str, Any]] = []
    for seed in seeds:
        candidates = []
        for plan in SETS["richer"]:
            env.reset(seed=seed)
            steps = []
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
            candidates.append(
                {
                    "plan": plan,
                    "steps": steps,
                    "safe": all(s["safety"] == "accepted" and not s["collision"] for s in steps),
                }
            )
        scenes.append({"seed": seed, "candidates": candidates})
    report = summarize(scenes)
    write_json(output / "scenes.json", scenes)
    write_json(output / "report.json", report)
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": hashlib.sha256(
                Path("docs/adr/0029-paired-reachability.md").read_text(encoding="utf-8").encode()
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
