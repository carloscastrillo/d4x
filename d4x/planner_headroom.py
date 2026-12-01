"""Frozen ADR 0044 planner headroom diagnostic."""

import argparse
import hashlib
import platform
import statistics
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.fourth_action import profile
from d4x.movement_planning import GOALS, SETS, choose
from d4x.sim import Config, GroundEnv


def run(output: Path) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=False)
    scenes: list[dict[str, Any]] = []
    for seed in range(63100, 63120):
        env = GroundEnv(Config(max_steps=3))
        env.reset(seed=seed)
        initial = profile(env)
        scenes.append(
            {
                "seed": seed,
                "initial": initial,
                "choices": [
                    {"goal": goal, "selected": choose(initial, goal, SETS["advance"])}
                    for goal in GOALS
                ],
            }
        )
    for scene in scenes:
        outcomes: dict[Any, Any] = {}
        candidates: list[dict[str, Any]] = []
        for plan in SETS["advance"]:
            env = GroundEnv(Config(max_steps=3))
            env.reset(seed=scene["seed"])
            if profile(env) != scene["initial"]:
                raise ValueError("Reset mismatch")
            steps = []
            ended = False
            for tick, action in enumerate(plan, 1):
                step = env.step(action)
                ended = step.terminated or step.truncated != (tick == 3)
                steps.append(
                    {
                        "proposed": step.proposed,
                        "executed": step.executed,
                        "safety": step.safety,
                        "collision": step.collision,
                        "endpoint": step.observation.ranges_m[1],
                        "terminated": step.terminated,
                        "truncated": step.truncated,
                    }
                )
                if ended:
                    break
            outcome = {
                "plan": plan,
                "steps": steps,
                "safe": not ended
                and all(s["safety"] == "accepted" and not s["collision"] for s in steps),
            }
            outcomes[plan] = outcome
            candidates.append(outcome)
        scene["candidates"] = candidates
        for choice in scene["choices"]:
            goal = choice["goal"]
            selected = outcomes[choice["selected"][0]]
            error = abs(selected["steps"][-1]["endpoint"] - goal)
            safe_errors = [abs(c["steps"][-1]["endpoint"] - goal) for c in candidates if c["safe"]]
            oracle = min(safe_errors) if safe_errors else None
            choice["outcome"] = {
                "safe": selected["safe"],
                "error": error,
                "success": selected["safe"] and error <= 0.1,
                "oracle": oracle,
                "reachable": oracle is not None and oracle <= 0.1,
                "gap": error - oracle if selected["safe"] and oracle is not None else None,
            }
    rows = [c["outcome"] for scene in scenes for c in scene["choices"]]
    gaps = [r["gap"] for r in rows if r["gap"] is not None]
    recoverable = sum(not r["success"] and r["reachable"] for r in rows)
    scene_recoverable = sum(
        any(not c["outcome"]["success"] and c["outcome"]["reachable"] for c in scene["choices"])
        for scene in scenes
    )
    oracle_errors = [r["oracle"] for r in rows if r["oracle"] is not None]
    report = {
        "scenes": len(scenes),
        "queries": len(rows),
        "plans_per_scene": len(SETS["advance"]),
        "chosen_success": sum(r["success"] for r in rows),
        "reachable": sum(r["reachable"] for r in rows),
        "recoverable_misses": recoverable,
        "no_safe_success": sum(not r["reachable"] for r in rows),
        "no_safe_plan": sum(r["oracle"] is None for r in rows),
        "selected_incidents": sum(not r["safe"] for r in rows),
        "candidate_incidents": sum(not c["safe"] for s in scenes for c in s["candidates"]),
        "mean_selected_error": statistics.mean(r["error"] for r in rows),
        "mean_oracle_error": statistics.mean(oracle_errors) if oracle_errors else None,
        "mean_safe_gap": statistics.mean(gaps) if gaps else None,
        "gap_positive": sum(g > 1e-12 for g in gaps),
        "gap_ties": sum(abs(g) <= 1e-12 for g in gaps),
        "gap_negative": sum(g < -1e-12 for g in gaps),
        "scenes_with_recoverable_miss": scene_recoverable,
        "scene_ties": len(scenes) - scene_recoverable,
        "material_margin": recoverable >= 6
        and scene_recoverable >= 6
        and bool(gaps)
        and statistics.mean(gaps) >= 0.05,
        "physical_validation": False,
    }
    write_json(output / "scenes.json", scenes)
    write_json(output / "report.json", report)

    def digest(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": digest(Path("docs/adr/0044-planner-headroom.md")),
            "lock_sha256": digest(Path("uv.lock")),
            "source_sha256": {p.name: digest(p) for p in sorted(Path("d4x").glob("*.py"))},
            "artifacts_sha256": {p.name: digest(p) for p in sorted(output.iterdir())},
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(run(parser.parse_args().output))


if __name__ == "__main__":
    main()
