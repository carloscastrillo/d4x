"""Evaluate fixed planning versus causal replanning under ADR 0026."""

import argparse
import hashlib
import platform
import random
import statistics
from itertools import product
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.movement_planning import ADVANCE, TURNS, choose
from d4x.sim import Action, Config, GroundEnv
from d4x.vision import scan

NOOP: Action = (0.0, 0.0)
ACTIONS = (*TURNS, ADVANCE)
CONDITIONS = ("ideal", "noisy", "missing")
GOALS = (0.65, 1.0, 1.45)


def observed_profile(
    env: GroundEnv, seed: int, tick: int, condition: str
) -> tuple[float | None, ...]:
    """Apply paired per-ray perturbations to the current compact stripe."""
    profile: list[float | None] = []
    for ray, value in enumerate(scan(env)[::2]):
        rng = random.Random(f"{seed}:{tick}:{ray}:adr0026")
        noise, mask = rng.gauss(0, 0.03), rng.random()
        if condition == "missing" and mask < 0.10:
            profile.append(None)
        else:
            profile.append(value if condition == "ideal" else max(0.0, min(2.0, value + noise)))
    return tuple(profile)


def select(profile: tuple[float | None, ...], goal: float, remaining: int) -> tuple[Action, ...]:
    """Select a causal plan or conservative no-op fallback."""
    if not 1 <= remaining <= 3 or len(profile) != 9:
        raise ValueError("Expected nine rays and a horizon of one to three")
    if any(value is None for value in profile):
        return (NOOP,) * remaining
    complete = tuple(value for value in profile if value is not None)
    candidates = tuple(
        plan + (NOOP,) * (3 - remaining) for plan in product(ACTIONS, repeat=remaining)
    )
    plan, _ = choose(complete, goal, candidates)
    return plan[:remaining]


def run(output: Path) -> dict[str, Any]:
    """Evaluate matched episodes and retain observations and outcomes."""
    output.mkdir(parents=True, exist_ok=False)
    env = GroundEnv(Config(max_steps=3))
    episodes: list[dict[str, Any]] = []
    for seed in range(28300, 28320):
        for goal in GOALS:
            for condition in CONDITIONS:
                for mode in ("fixed", "replan"):
                    env.reset(seed=seed)
                    steps: list[dict[str, Any]] = []
                    fixed_plan: tuple[Action, ...] = ()
                    fixed_fallback = False
                    for tick in range(3):
                        profile = (
                            observed_profile(env, seed, tick, condition)
                            if mode == "replan" or tick == 0
                            else None
                        )
                        if profile is not None:
                            plan = select(profile, goal, 3 - tick)
                            fallback = any(value is None for value in profile)
                            if mode == "fixed":
                                fixed_plan, fixed_fallback = plan, fallback
                        else:
                            plan, fallback = fixed_plan[tick:], fixed_fallback
                        step = env.step(plan[0])
                        steps.append(
                            {
                                "profile": profile,
                                "plan": plan,
                                "fallback": fallback,
                                "proposed": step.proposed,
                                "executed": step.executed,
                                "safety": step.safety,
                                "collision": step.collision,
                            }
                        )
                        if step.terminated or (step.truncated and tick != 2):
                            raise ValueError("Unexpected simulator termination")
                    error = abs(step.observation.ranges_m[1] - goal)
                    incident = any(s["collision"] or s["safety"] != "accepted" for s in steps)
                    episodes.append(
                        {
                            "seed": seed,
                            "goal_m": goal,
                            "condition": condition,
                            "mode": mode,
                            "steps": steps,
                            "final_m": step.observation.ranges_m[1],
                            "error_m": error,
                            "incident": incident,
                            "success": not incident and error <= 0.1,
                        }
                    )
    summaries = {}
    for condition in CONDITIONS:
        modes = {}
        for mode in ("fixed", "replan"):
            rows = [e for e in episodes if e["condition"] == condition and e["mode"] == mode]
            modes[mode] = {
                "success_count": sum(e["success"] for e in rows),
                "mean_error_m": statistics.mean(e["error_m"] for e in rows),
                "incident_count": sum(e["incident"] for e in rows),
                "fallback_ticks": sum(s["fallback"] for e in rows for s in e["steps"]),
                "executed_steps": sum(len(e["steps"]) for e in rows),
            }
        wins = sum(
            sum(
                e["success"]
                for e in episodes
                if e["seed"] == seed and e["condition"] == condition and e["mode"] == "replan"
            )
            > sum(
                e["success"]
                for e in episodes
                if e["seed"] == seed and e["condition"] == condition and e["mode"] == "fixed"
            )
            for seed in range(28300, 28320)
        )
        summaries[condition] = {"modes": modes, "scene_wins_replan": wins}
    ideal = summaries["ideal"]
    gate = (
        ideal["modes"]["replan"]["success_count"] - ideal["modes"]["fixed"]["success_count"] >= 6
        and ideal["scene_wins_replan"] >= 12
        and all(
            s["modes"][m]["incident_count"] == 0
            for s in summaries.values()
            for m in ("fixed", "replan")
        )
    )
    report = {
        "scene_count": 20,
        "queries_per_condition": 60,
        "conditions": summaries,
        "gate_passed": gate,
        "physical_validation": False,
    }
    write_json(output / "episodes.json", episodes)
    write_json(output / "report.json", report)
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": hashlib.sha256(
                Path("docs/adr/0026-closed-loop-replanning.md").read_text(encoding="utf-8").encode()
            ).hexdigest(),
            "lock_sha256": hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
            "source_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(Path("d4x").glob("*.py"))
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
