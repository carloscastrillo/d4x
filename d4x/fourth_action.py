"""Frozen ADR 0040 matched fourth-action experiment."""

import argparse
import hashlib
import platform
import statistics
from pathlib import Path
from typing import Any

from d4x.experiment import write_json
from d4x.movement_planning import GOALS, SETS, choose
from d4x.sim import Action, Config, GroundEnv
from d4x.vision import capture

NOOP: Action = (0.0, 0.0)
ARMS = ("noop", "repeat", "conditional")


def profile(env: GroundEnv) -> tuple[float, ...]:
    frame, _ = capture(env, "fourth")
    channel = frame.channels[-1]
    if not all(channel.valid) or any(v is None for v in channel.values):
        raise ValueError("Incomplete profile")
    return tuple(float(v) * env.config.range_m for v in channel.values if v is not None)


def fourth(
    initial: tuple[float, ...], final: tuple[float, ...], goal: float, steps: list[dict[str, Any]]
) -> dict[str, Action]:
    forward = [s["executed"] for s in steps if sum(s["executed"]) > 0]
    eligible = bool(forward) and all(
        s["safety"] == "accepted" and not s["collision"] for s in steps
    )
    repeat = forward[-1] if eligible else NOOP
    error = abs(final[4] - goal)
    conditional = repeat if error > 0.1 and error < abs(initial[4] - goal) else NOOP
    return {"noop": NOOP, "repeat": repeat, "conditional": conditional}


def step_record(env: GroundEnv, action: Action, tick: int) -> dict[str, Any]:
    step = env.step(action)
    if step.terminated or (step.truncated != (tick == 4)):
        raise ValueError("Unexpected episode end")
    return {
        "proposed": step.proposed,
        "executed": step.executed,
        "safety": step.safety,
        "collision": step.collision,
        "profile": profile(env),
        "terminated": step.terminated,
        "truncated": step.truncated,
        "reason": step.reason,
    }


def run(output: Path, seeds: range = range(60700, 60720)) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=False)
    rows: list[dict[str, Any]] = []
    for seed in seeds:
        env = GroundEnv(Config(max_steps=4))
        env.reset(seed=seed)
        initial = profile(env)
        for goal in GOALS:
            plan, prediction = choose(initial, goal, SETS["advance"])
            rows.append(
                {
                    "seed": seed,
                    "goal": goal,
                    "initial": initial,
                    "plan": plan,
                    "prediction": prediction,
                }
            )
    pending: list[tuple[dict[str, Any], str, GroundEnv, list[dict[str, Any]]]] = []
    for row in rows:
        prefixes = []
        for arm in ARMS:
            env = GroundEnv(Config(max_steps=4))
            env.reset(seed=row["seed"])
            if profile(env) != row["initial"]:
                raise ValueError("Reset mismatch")
            steps = [step_record(env, a, i) for i, a in enumerate(row["plan"], 1)]
            prefixes.append(steps)
            pending.append((row, arm, env, steps))
        if not prefixes[0] == prefixes[1] == prefixes[2]:
            raise ValueError("Prefix mismatch")
        row["prefix"] = prefixes[0]
        row["fourth"] = fourth(row["initial"], prefixes[0][-1]["profile"], row["goal"], prefixes[0])
        row["outcomes"] = {}
    for row, arm, env, steps in pending:
        last = step_record(env, row["fourth"][arm], 4)
        incident = any(s["safety"] != "accepted" or s["collision"] for s in [*steps, last])
        error = abs(last["profile"][4] - row["goal"])
        row["outcomes"][arm] = {
            "step": last,
            "incident": incident,
            "error": error,
            "success": not incident and error <= 0.1,
        }
    modes = {
        arm: {
            "success": sum(r["outcomes"][arm]["success"] for r in rows),
            "incidents": sum(r["outcomes"][arm]["incident"] for r in rows),
            "mae": statistics.mean(r["outcomes"][arm]["error"] for r in rows),
            "repeats": sum(r["fourth"][arm] != NOOP for r in rows),
            "fallbacks": sum(r["fourth"][arm] == NOOP for r in rows),
        }
        for arm in ARMS
    }
    comparisons = {}
    for control in ("noop", "repeat"):
        diffs = [
            sum(
                r["outcomes"]["conditional"]["success"] - r["outcomes"][control]["success"]
                for r in rows
                if r["seed"] == seed
            )
            for seed in seeds
        ]
        comparisons[control] = {
            "gain": modes["conditional"]["success"] - modes[control]["success"],
            "wins": sum(d > 0 for d in diffs),
            "losses": sum(d < 0 for d in diffs),
            "ties": sum(d == 0 for d in diffs),
        }
    groups: dict[str, list[int]] = {}
    import json

    for row in rows:
        history = [(s["executed"], s["safety"], s["collision"]) for s in row["prefix"]]
        key = json.dumps([row["initial"], row["goal"], row["prefix"][-1]["profile"], history])
        effect = int(row["outcomes"]["repeat"]["success"]) - int(row["outcomes"]["noop"]["success"])
        groups.setdefault(key, []).append(effect)
    report = {
        "queries": len(rows),
        "modes": modes,
        "comparisons": comparisons,
        "gate_passed": comparisons["noop"]["gain"] >= 6
        and comparisons["noop"]["wins"] >= 12
        and modes["conditional"]["incidents"] == 0,
        "observable_groups": len(groups),
        "repeated_groups": sum(len(v) > 1 for v in groups.values()),
        "heterogeneous_groups": sum(len(set(v)) > 1 for v in groups.values()),
        "inversion_groups": sum(-1 in v and 1 in v for v in groups.values()),
        "initial_capped": sum(r["initial"][4] == 2 for r in rows),
        "prefix_capped": sum(r["prefix"][-1]["profile"][4] == 2 for r in rows),
        "physical_validation": False,
    }
    write_json(output / "scenes.json", rows)
    write_json(output / "report.json", report)

    def digest(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": digest(Path("docs/adr/0040-causal-fourth-action.md")),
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
