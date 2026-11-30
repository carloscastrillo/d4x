"""ADR 0042: compare a goal-practiced command bank with RICH offline."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
from typing import Any

import numpy as np

from d4x import contextual_effects as context
from d4x.experiment import write_json
from d4x.goals import select_goals
from d4x.reachability_audit import RICH
from d4x.reaching import load_protocol, motor_draws, train
from d4x.sim import Action, Config, GroundEnv

TRAIN = tuple(range(62100, 62120))
TEST = tuple(range(62200, 62220))


def bank_from_attempts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    bank: list[dict[str, Any]] = []
    previous = 0
    for row in rows:
        draw = motor_draws(61, row["attempt"])[0]
        trace = row["trace"]
        if row["attempt"] >= 320 and draw >= 0.2 and previous and trace:
            pair = trace[0]["executed"]
            if (
                all(step["executed"] == pair for step in trace)
                and pair == row["parameters"]
                and all(item["parameters"] != pair for item in bank)
            ):
                bank.append({k: row[k] for k in ("attempt", "scene", "goal", "parameters")})
                bank[-1]["draw"] = draw
                if len(bank) == 7:
                    break
        previous += bool(trace)
    return bank


def snapshot(seed: int, option: int, action: Action) -> dict[str, Any]:
    env = GroundEnv(Config(max_steps=6))
    initial = np.asarray(env.reset(seed=seed).ranges_m) / env.config.range_m
    final = initial.copy()
    trace = []
    while not env.done:
        step = env.step(action)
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


def choices(
    targets: np.ndarray, initial: np.ndarray, rows: list[dict[str, Any]], permutation: list[int]
) -> list[dict[str, Any]]:
    predictions: dict[str, list[np.ndarray]] = {name: [] for name in context.CONDITIONS}
    for option in range(7):
        by_seed = {r["seed"]: r for r in rows if r["option"] == option}
        predictions["blind"].append(np.mean([by_seed[s]["effect"] for s in TRAIN], axis=0))
        for condition in ("contextual", "shuffled_context"):
            pairs = []
            for i, seed in enumerate(TRAIN):
                context_seed = TRAIN[permutation[i]] if condition == "shuffled_context" else seed
                distance = float(
                    np.linalg.norm(np.asarray(by_seed[context_seed]["initial"]) - initial)
                )
                pairs.append((distance, context_seed, seed))
            nearest = sorted(pairs)[:3]
            predictions[condition].append(
                np.mean([by_seed[p[2]]["effect"] for p in nearest], axis=0)
            )
    result = []
    for index, target in enumerate(targets):
        for condition in context.CONDITIONS:
            option = min(
                range(7),
                key=lambda i: (float(np.linalg.norm(predictions[condition][i] - target)), i),
            )
            prediction = predictions[condition][option]
            result.append(
                {
                    "target_index": index,
                    "condition": condition,
                    "option": option,
                    "prediction": prediction.tolist(),
                    "predicted_error": float(np.linalg.norm(prediction - target)),
                }
            )
    return result


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def run(output: Path) -> dict[str, Any]:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    protocol.update(attempts=400, train_scenes=list(range(62000, 62010)))
    output.mkdir(parents=True, exist_ok=False)
    with (output / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as log:
        memory, training = train(protocol, goals, 61, "uniform", log)
    rows = [
        json.loads(line)
        for line in (output / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    bank = bank_from_attempts(rows)
    write_json(
        output / "bank.json", {"bank": bank, "training": training, "memory": memory.export()}
    )
    if len(bank) != 7:
        raise RuntimeError("Fewer than seven eligible commands; pilot stopped")
    repertoires: dict[str, list[Action]] = {
        "experience": [tuple(item["parameters"]) for item in bank],
        "rich": list(RICH),
    }
    trained = {
        name: [snapshot(seed, i, action) for seed in TRAIN for i, action in enumerate(options)]
        for name, options in repertoires.items()
    }
    effects = np.asarray([row["effect"] for name in repertoires for row in trained[name]])
    indices = select_goals(effects, count=6, seed=61, strategy="farthest").tolist()
    targets = effects[indices]
    permutation = np.random.default_rng(6101).permutation(len(TRAIN)).tolist()
    committed: list[dict[str, Any]] = []
    for name in repertoires:
        for seed in TEST:
            env = GroundEnv(Config(max_steps=6))
            initial = np.asarray(env.reset(seed=seed).ranges_m) / env.config.range_m
            committed.extend(
                {"repertoire": name, "seed": seed, "initial": initial.tolist(), **choice}
                for choice in choices(targets, initial, trained[name], permutation)
            )
    write_json(output / "choices.json", committed)
    write_json(output / "commitment.json", {"choices_sha256": digest(output / "choices.json")})
    audited = {
        name: [snapshot(seed, i, action) for seed in TEST for i, action in enumerate(options)]
        for name, options in repertoires.items()
    }
    selected: dict[str, list[dict[str, Any]]] = {name: [] for name in repertoires}
    for choice in committed:
        name = choice["repertoire"]
        selected[name].append(
            {
                "seed": choice["seed"],
                "target": targets[choice["target_index"]].tolist(),
                "choice": choice,
                "outcome": snapshot(
                    choice["seed"], choice["option"], repertoires[name][choice["option"]]
                ),
            }
        )
    reports = {
        name: context.summarize(selected[name], audited[name], TEST, True) for name in repertoires
    }
    for item in reports.values():
        item.pop("gate_passed")
        item.pop("shuffled_context_clears_same_error_criteria")
    exp = reports["experience"]["conditions"]["contextual"]
    rich = reports["rich"]["conditions"]["contextual"]
    exp_scenes = reports["experience"]["per_scene_mean_errors"]["contextual"]
    rich_scenes = reports["rich"]["per_scene_mean_errors"]["contextual"]
    wins = sum(exp_scenes[s] < rich_scenes[s] for s in TEST)
    losses = sum(exp_scenes[s] > rich_scenes[s] for s in TEST)
    improvement = (
        (rich["mean_target_error"] - exp["mean_target_error"]) / rich["mean_target_error"]
        if rich["mean_target_error"]
        else None
    )
    report = {
        "repertoires": reports,
        "contextual_wins_losses_ties": [wins, losses, 20 - wins - losses],
        "relative_improvement": improvement,
        "gate_passed": improvement is not None
        and improvement >= 0.10
        and wins >= 16
        and exp["selected_incidents"] <= rich["selected_incidents"],
        "audit": {
            name: {
                "count": len(audited[name]),
                "steps": sum(r["steps"] for r in audited[name]),
                "incidents": sum(r["incident"] for r in audited[name]),
                "energy_used_j": sum(r["energy_used_j"] for r in audited[name]),
            }
            for name in repertoires
        },
    }
    for name, value in (
        ("train", trained),
        ("targets", {"indices": indices, "targets": targets.tolist()}),
        ("auditor", audited),
        ("selected", selected),
        ("report", report),
    ):
        write_json(output / f"{name}.json", value)
    sources = [
        Path("d4x") / n
        for n in (
            "experience_bank.py",
            "contextual_effects.py",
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
            "protocol_sha256": git_digest(
                Path("docs/adr/0042-experience-command-bank-transfer.md")
            ),
            "lock_sha256": git_digest(Path("uv.lock")),
            "goals_sha256": git_digest(Path("experiments/session-06-goals/goals.json")),
            "source_sha256": {str(p): git_digest(p) for p in sources},
            "artifacts_sha256": {p.name: digest(p) for p in sorted(output.iterdir())},
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.output)["gate_passed"])


if __name__ == "__main__":
    main()
