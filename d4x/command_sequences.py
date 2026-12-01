"""ADR 0054: compare fixed two-command sequences with repeated primitives."""

import argparse
import json
import platform
import statistics
from pathlib import Path
from typing import Any

import numpy as np

from d4x.experience_bank import digest, git_digest
from d4x.experience_diversity import pool_from_attempts
from d4x.experiment import write_json
from d4x.goals import select_goals
from d4x.reaching import load_protocol, train
from d4x.sim import Action, Config, GroundEnv

TRAIN = tuple(range(64800, 64820))
TEST = tuple(range(64900, 64920))


def snapshot(seed: int, option: int, actions: tuple[Action, Action]) -> dict[str, Any]:
    env = GroundEnv(Config(max_steps=6))
    initial = np.asarray(env.reset(seed=seed).ranges_m) / env.config.range_m
    final = initial.copy()
    trace: list[dict[str, Any]] = []
    while not env.done:
        step = env.step(actions[0] if len(trace) < 3 else actions[1])
        final = np.asarray(step.observation.ranges_m) / env.config.range_m
        trace.append(
            {
                "proposed": step.proposed,
                "executed": step.executed,
                "safety": step.safety,
                "collision": step.collision,
                "energy_used_j": step.energy_used_j,
            }
        )
    return {
        "seed": seed,
        "option": option,
        "initial": initial.tolist(),
        "final": final.tolist(),
        "effect": (final - initial).tolist(),
        "trace": trace,
        "steps": len(trace),
        "incident": len(trace) != 6
        or any(s["collision"] or s["safety"] != "accepted" for s in trace),
        "energy_used_j": sum(s["energy_used_j"] for s in trace),
    }


def choose(
    targets: np.ndarray, initial: np.ndarray, rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    predictions = []
    for option in range(7):
        nearest = sorted(
            (float(np.linalg.norm(np.asarray(r["initial"]) - initial)), r["seed"], r)
            for r in rows
            if r["option"] == option
        )[:3]
        predictions.append(np.mean([item[2]["effect"] for item in nearest], axis=0))
    choices = []
    for index, target in enumerate(targets):
        option = min(range(7), key=lambda i: (float(np.linalg.norm(predictions[i] - target)), i))
        choices.append(
            {"target_index": index, "option": option, "prediction": predictions[option].tolist()}
        )
    return choices


def gate(repeated: float, composed: float, wins: int, incidents: tuple[int, int]) -> bool:
    return repeated > 0 and composed <= 0.9 * repeated and wins >= 16 and incidents == (0, 0)


def run(output: Path) -> dict[str, Any]:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    protocol.update(attempts=400, train_scenes=list(range(64700, 64710)))
    output.mkdir(parents=True, exist_ok=False)
    with (output / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as log:
        memory, training = train(protocol, goals, 61, "uniform", log)
    rows = [
        json.loads(line)
        for line in (output / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    pool = pool_from_attempts(rows)[:7]
    if len(pool) != 7:
        raise RuntimeError("Fewer than seven eligible commands; stopped")
    actions = [tuple(item["parameters"]) for item in pool]
    arms = {
        "repeated": [(a, a) for a in actions],
        "composed": [(a, actions[(i + 1) % 7]) for i, a in enumerate(actions)],
    }
    write_json(
        output / "pool.json",
        {"pool": pool, "arms": arms, "training": training, "memory": memory.export()},
    )
    trained = {
        name: [snapshot(seed, i, action) for seed in TRAIN for i, action in enumerate(options)]
        for name, options in arms.items()
    }
    effects = np.asarray([row["effect"] for name in arms for row in trained[name]])
    indices = select_goals(effects, count=6, seed=61, strategy="farthest").tolist()
    targets = effects[indices]
    write_json(output / "train.json", trained)
    write_json(output / "targets.json", {"indices": indices, "targets": targets.tolist()})
    committed: list[dict[str, Any]] = []
    for name in arms:
        for seed in TEST:
            env = GroundEnv(Config(max_steps=6))
            initial = np.asarray(env.reset(seed=seed).ranges_m) / env.config.range_m
            committed.extend(
                {"arm": name, "seed": seed, "initial": initial.tolist(), **choice}
                for choice in choose(targets, initial, trained[name])
            )
    write_json(output / "choices.json", committed)
    write_json(output / "commitment.json", {"choices_sha256": digest(output / "choices.json")})
    audited = {
        name: [snapshot(seed, i, action) for seed in TEST for i, action in enumerate(options)]
        for name, options in arms.items()
    }
    selected = [
        {"choice": c, "outcome": snapshot(c["seed"], c["option"], arms[c["arm"]][c["option"]])}
        for c in committed
    ]
    reports = {}
    for name in arms:
        group = [r for r in selected if r["choice"]["arm"] == name]
        errors = [
            float(
                np.linalg.norm(
                    np.asarray(r["outcome"]["effect"]) - targets[r["choice"]["target_index"]]
                )
            )
            for r in group
        ]
        scenes = {
            str(seed): statistics.mean(
                e for r, e in zip(group, errors, strict=True) if r["choice"]["seed"] == seed
            )
            for seed in TEST
        }
        audit = audited[name]
        reports[name] = {
            "mean_target_error": statistics.mean(errors),
            "per_scene": scenes,
            "selected_count": len(group),
            "selected_incidents": sum(r["outcome"]["incident"] for r in group),
            "selected_steps": sum(r["outcome"]["steps"] for r in group),
            "selected_energy_j": sum(r["outcome"]["energy_used_j"] for r in group),
            "audit_count": len(audit),
            "audit_steps": sum(r["steps"] for r in audit),
            "audit_incidents": sum(r["incident"] for r in audit),
            "audit_energy_j": sum(r["energy_used_j"] for r in audit),
        }
    base, comp = reports["repeated"], reports["composed"]
    wins = sum(comp["per_scene"][str(s)] < base["per_scene"][str(s)] for s in TEST)
    losses = sum(comp["per_scene"][str(s)] > base["per_scene"][str(s)] for s in TEST)
    report = {
        "arms": reports,
        "scene_wins_losses_ties": [wins, losses, 20 - wins - losses],
        "relative_improvement": (base["mean_target_error"] - comp["mean_target_error"])
        / base["mean_target_error"]
        if base["mean_target_error"]
        else None,
        "gate_passed": gate(
            base["mean_target_error"],
            comp["mean_target_error"],
            wins,
            (base["selected_incidents"], comp["selected_incidents"]),
        ),
    }
    for name, value in (("auditor", audited), ("selected", selected), ("report", report)):
        write_json(output / f"{name}.json", value)
    sources = [
        Path("d4x") / n
        for n in (
            "command_sequences.py",
            "experience_diversity.py",
            "experience_bank.py",
            "reaching.py",
            "competence.py",
            "experiment.py",
            "goals.py",
            "reachability_audit.py",
            "sim.py",
            "policies.py",
        )
    ]
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "protocol_sha256": git_digest(Path("docs/adr/0054-tra61-two-command-sequences.md")),
            "lock_sha256": git_digest(Path("uv.lock")),
            "reaching_protocol_sha256": git_digest(Path("experiments/reaching.toml")),
            "goals_sha256": git_digest(Path("experiments/session-06-goals/goals.json")),
            "source_sha256": {p.as_posix(): git_digest(p) for p in sources},
            "artifacts_sha256": {p.name: digest(p) for p in sorted(output.iterdir())},
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(run(parser.parse_args().output)["gate_passed"])


if __name__ == "__main__":
    main()
