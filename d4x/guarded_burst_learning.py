"""Compare guarded inverse-memory learning with and without a short motor burst."""

import argparse
import hashlib
import json
import platform
import random
import socket
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

from d4x.experiment import write_json
from d4x.preventive_advance import guard
from d4x.reaching import InverseMemory, load_protocol, motor_draws
from d4x.sim import Action, Config, GroundEnv, Observation
from d4x.supervised_reaching import Route, attempt, deny

SIGMAS = {11: 0.01, 22: 0.01, 33: 0.01, 44: 0.05, 55: 0.0}


def proposal(base: Action, noise: Action, sigma: float, tick: int) -> Action:
    if tick >= 4:
        return base
    return tuple(max(-1.0, min(1.0, base[i] + sigma * noise[i])) for i in range(2))  # type: ignore[return-value]


def train(
    protocol: dict[str, Any], goals: list[list[float]], seed: int, burst: bool
) -> tuple[InverseMemory, list[dict[str, Any]]]:
    memory = InverseMemory(protocol["attempts"])
    rows = []
    for index in range(protocol["attempts"]):
        goal = random.Random(f"d4x-guarded-burst-goal-v1:{seed}:{index}").randrange(len(goals))
        scene = protocol["train_scenes"][index % len(protocol["train_scenes"])]
        env = GroundEnv(Config(dt_s=0.05, max_steps=40))
        observation = env.reset(seed=scene)
        initial = [v / env.config.range_m for v in observation.ranges_m]
        explore, random_action, noise = motor_draws(seed, index)
        base = (
            random_action
            if explore < protocol["motor_exploration"] or not memory.count
            else memory.query(initial, goals[goal])
        )
        route = Route()
        contacts = interventions = changed = stopped = 0
        applied_changed = 0
        for tick in range(40):
            action = proposal(base, noise, SIGMAS[seed] if burst else 0.0, tick)
            limited = guard(observation, action)
            applied = route.tick(1 + 50 * tick, limited)
            stopped += int(route.supervisor.watchdog.latched)
            changed += int(action != base)
            interventions += int(limited != action)
            applied_changed += int(applied != action)
            step = env.step(applied)
            observation = step.observation
            contacts += int(step.collision)
        if stopped:
            raise RuntimeError("Unexpected training supervisor stop")
        final = [v / env.config.range_m for v in observation.ranges_m]
        memory.record(initial, final, base)
        rows.append(
            {
                "seed": seed,
                "attempt": index,
                "scene": scene,
                "goal": goal,
                "base": base,
                "noise": noise,
                "contacts": contacts,
                "ticks": env.steps,
                "changed_proposals": changed,
                "guard_interventions": interventions,
                "applied_changed": applied_changed,
                "updates": 1,
            }
        )
    memory.freeze()
    return memory, rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    eligible = [r for r in rows if not r["initially_achieved"]]
    return {
        "episodes": len(rows),
        "eligible": len(eligible),
        "excluded": len(rows) - len(eligible),
        "success": sum(r["success"] for r in eligible),
        "rate": sum(r["success"] for r in eligible) / len(eligible),
        "contacts": sum(r["contacts"] for r in rows),
        "contact_episodes": sum(r["contacts"] > 0 for r in rows),
        "zero_failed": sum(r["zero_failed"] for r in rows),
        "unexpected_stop": sum(r["unexpected_stop"] for r in rows),
        "hold_motion": sum(r["hold_distance_m"] > 0 for r in rows),
        "departed": sum(r["departed"] for r in rows),
    }


def run(output: Path) -> dict[str, Any]:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    output.mkdir(parents=True, exist_ok=False)
    models = {}
    training = {}
    for seed in protocol["seeds"]:
        for name in ("control", "burst"):
            model, rows = train(protocol, goals, seed, name == "burst")
            models[name, seed] = model
            write_json(output / f"model-{name}-{seed}.json", model.export())
            training[f"{name}-{seed}"] = {
                "attempts": len(rows),
                "ticks": sum(r["ticks"] for r in rows),
                "proposals": sum(r["ticks"] for r in rows),
                "executions": sum(r["ticks"] for r in rows),
                "updates": sum(r["updates"] for r in rows),
                "changed_proposals": sum(r["changed_proposals"] for r in rows),
                "guard_interventions": sum(r["guard_interventions"] for r in rows),
                "applied_changed": sum(r["applied_changed"] for r in rows),
                "contact_episodes": sum(r["contacts"] > 0 for r in rows),
                "contact_ticks": sum(r["contacts"] for r in rows),
            }
            write_json(output / f"training-{name}-{seed}.json", rows)
    rows = []
    for seed in protocol["seeds"]:
        for scene in range(65400, 65420):
            for index, goal in enumerate(goals):
                env = GroundEnv(Config(dt_s=0.05, max_steps=44))
                observation = env.reset(seed=scene)
                initial = [v / env.config.range_m for v in observation.ranges_m]
                for name in ("control", "burst"):
                    model = models[name, seed]
                    if not model.frozen:
                        raise RuntimeError("Evaluation model must be frozen")
                    base = model.query(initial, goal)

                    def policy(observation: Observation, base: Action = base) -> Action:
                        return base

                    rows.append(
                        {
                            "seed": seed,
                            "scene": scene,
                            "goal": index,
                            "arm": name,
                            **attempt(scene, goal, policy, guard=guard),
                        }
                    )
    results = {
        name: {
            str(seed): summarize([r for r in rows if r["arm"] == name and r["seed"] == seed])
            for seed in protocol["seeds"]
        }
        for name in ("control", "burst")
    }
    aggregate = {name: summarize([r for r in rows if r["arm"] == name]) for name in results}
    wins = sum(
        results["burst"][str(seed)]["rate"] > results["control"][str(seed)]["rate"]
        for seed in protocol["seeds"]
    )
    contact_totals = {
        name: sum(training[f"{name}-{seed}"]["contact_episodes"] for seed in protocol["seeds"])
        for name in results
    }
    advantage = aggregate["burst"]["rate"] - aggregate["control"]["rate"]
    violations = sum(
        aggregate[name][field]
        for name in results
        for field in ("zero_failed", "unexpected_stop", "hold_motion")
    )
    report = {
        "training": training,
        "results": results,
        "aggregate": aggregate,
        "advantage": advantage,
        "wins": wins,
        "training_contact_episodes": contact_totals,
        "violations": violations,
        "gate": advantage >= 0.05
        and wins >= 4
        and contact_totals["burst"] <= contact_totals["control"]
        and violations == 0,
    }
    write_json(output / "episodes.json", rows)
    write_json(output / "report.json", report)
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())}
    sources = {
        p.as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for p in (
            Path("d4x/guarded_burst_learning.py"),
            Path("d4x/preventive_advance.py"),
            Path("d4x/supervised_reaching.py"),
            Path("d4x/reaching.py"),
            Path("d4x/sim.py"),
            Path("d4x/operator_rearm.py"),
            Path("d4x/experiment.py"),
            Path("experiments/reaching.toml"),
            Path("experiments/session-06-goals/goals.json"),
            Path("uv.lock"),
            Path("docs/adr/0060-tra63-guarded-burst-learning.md"),
        )
    }
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    write_json(
        output / "manifest.json",
        {
            "head": head,
            "sources_lf_sha256": sources,
            "artifacts": files,
            "runtime": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "platform": platform.platform(),
            },
        },
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    socket.socket = deny  # type: ignore[misc, assignment]
    socket.create_connection = deny
    socket.getaddrinfo = deny
    print(json.dumps(run(args.output), sort_keys=True))
