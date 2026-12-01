"""ADR 0045: diversity versus random from actual learner experience."""

import argparse
import json
import platform
import statistics
from pathlib import Path
from typing import Any

import numpy as np

from d4x.experience_bank import digest, git_digest, snapshot
from d4x.experiment import write_json
from d4x.goals import select_goals
from d4x.reachability_audit import RICH
from d4x.reaching import load_protocol, motor_draws, train
from d4x.sim import Config, GroundEnv

TRAIN = tuple(range(63300, 63320))
TEST = tuple(range(63400, 63420))


def pool_from_attempts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    pool: list[dict[str, Any]] = []
    previous = 0
    for row in rows:
        draw = motor_draws(61, row["attempt"])[0]
        trace = row["trace"]
        if row["attempt"] >= 320 and draw >= 0.2 and previous and trace:
            pair = trace[0]["executed"]
            if (
                all(step["executed"] == pair for step in trace)
                and pair == row["parameters"]
                and all(item["parameters"] != pair for item in pool)
            ):
                pool.append({k: row[k] for k in ("attempt", "scene", "goal", "parameters")})
                pool[-1]["draw"] = draw
                if len(pool) == 21:
                    break
        previous += bool(trace)
    return pool


def diversity(means: np.ndarray) -> list[int]:
    chosen = [min(range(len(means)), key=lambda i: (-float(np.linalg.norm(means[i])), i))]
    while len(chosen) < 7:
        chosen.append(
            min(
                (i for i in range(len(means)) if i not in chosen),
                key=lambda i: (-min(float(np.linalg.norm(means[i] - means[j])) for j in chosen), i),
            )
        )
    return chosen


def run(output: Path) -> dict[str, Any]:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    protocol.update(attempts=400, train_scenes=list(range(63200, 63210)))
    output.mkdir(parents=True, exist_ok=False)
    with (output / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as log:
        memory, training = train(protocol, goals, 61, "uniform", log)
    pool = pool_from_attempts(
        [
            json.loads(line)
            for line in (output / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
        ]
    )
    write_json(
        output / "pool.json", {"pool": pool, "training": training, "memory": memory.export()}
    )
    if len(pool) < 7:
        raise RuntimeError("Fewer than seven eligible commands; stopped")
    actions = [tuple(item["parameters"]) for item in pool]
    trained = [snapshot(seed, i, action) for seed in TRAIN for i, action in enumerate(actions)]
    rich_train = [snapshot(seed, i, action) for seed in TRAIN for i, action in enumerate(RICH)]
    effects = np.asarray([row["effect"] for row in trained])
    indices = select_goals(effects, count=6, seed=61, strategy="farthest").tolist()
    targets = effects[indices]
    means = np.asarray(
        [
            np.mean([r["effect"] for r in trained if r["option"] == i], axis=0)
            for i in range(len(pool))
        ]
    )
    banks = {
        "diversity": diversity(means),
        **{
            f"random_{seed}": np.random.default_rng(seed)
            .choice(len(pool), 7, replace=False)
            .tolist()
            for seed in (6101, 6102, 6103)
        },
        "rich": list(range(7)),
    }
    write_json(output / "banks.json", banks)
    write_json(output / "targets.json", {"indices": indices, "targets": targets.tolist()})
    write_json(output / "train.json", {"pool": trained, "rich": rich_train})
    committed = []
    for name, bank in banks.items():
        rows = rich_train if name == "rich" else trained
        for seed in TEST:
            env = GroundEnv(Config(max_steps=6))
            initial = np.asarray(env.reset(seed=seed).ranges_m) / env.config.range_m
            predictions = []
            for option in bank:
                nearest = sorted(
                    (float(np.linalg.norm(np.asarray(r["initial"]) - initial)), r["seed"], r)
                    for r in rows
                    if r["option"] == option
                )[:3]
                predictions.append(np.mean([r[2]["effect"] for r in nearest], axis=0))
            for target_index, target in enumerate(targets):
                chosen_index = min(
                    range(7), key=lambda i: (float(np.linalg.norm(predictions[i] - target)), i)
                )
                committed.append(
                    {
                        "bank": name,
                        "seed": seed,
                        "initial": initial.tolist(),
                        "target_index": target_index,
                        "option": chosen_index,
                        "prediction": predictions[chosen_index].tolist(),
                    }
                )
    write_json(output / "choices.json", committed)
    write_json(output / "commitment.json", {"choices_sha256": digest(output / "choices.json")})
    audited = {
        name: [
            snapshot(seed, i, (RICH if name == "rich" else actions)[option])
            for seed in TEST
            for i, option in enumerate(bank)
        ]
        for name, bank in banks.items()
    }
    selected = []
    for choice in committed:
        name = choice["bank"]
        action = (RICH if name == "rich" else actions)[banks[name][choice["option"]]]
        selected.append(
            {"choice": choice, "outcome": snapshot(choice["seed"], choice["option"], action)}
        )
    reports = {}
    for name in banks:
        rows = [r for r in selected if r["choice"]["bank"] == name]
        errors = [
            float(
                np.linalg.norm(
                    np.asarray(r["outcome"]["effect"]) - targets[r["choice"]["target_index"]]
                )
            )
            for r in rows
        ]
        scenes = {
            str(seed): statistics.mean(
                e for r, e in zip(rows, errors, strict=True) if r["choice"]["seed"] == seed
            )
            for seed in TEST
        }
        reports[name] = {
            "mean_target_error": statistics.mean(errors),
            "per_scene": scenes,
            "successes_015": sum(
                np.max(
                    np.abs(
                        np.asarray(r["outcome"]["effect"]) - targets[r["choice"]["target_index"]]
                    )
                )
                <= 0.15
                for r in rows
            ).item(),
            "selected_incidents": sum(r["outcome"]["incident"] for r in rows),
            "selected_steps": sum(r["outcome"]["steps"] for r in rows),
            "selected_energy": sum(r["outcome"]["energy_used_j"] for r in rows),
            "audit_count": len(audited[name]),
            "audit_steps": sum(r["steps"] for r in audited[name]),
            "audit_incidents": sum(r["incident"] for r in audited[name]),
            "audit_energy": sum(r["energy_used_j"] for r in audited[name]),
        }
    randoms = [reports[f"random_{seed}"] for seed in (6101, 6102, 6103)]
    random_mean = statistics.mean(r["mean_target_error"] for r in randoms)
    improvement = (
        (random_mean - reports["diversity"]["mean_target_error"]) / random_mean
        if random_mean
        else None
    )
    wins = sum(
        reports["diversity"]["per_scene"][str(seed)]
        < statistics.mean(r["per_scene"][str(seed)] for r in randoms)
        for seed in TEST
    )
    report = {
        "arms": reports,
        "random_mean_error": random_mean,
        "relative_improvement": improvement,
        "scene_wins": wins,
        "gate_passed": improvement is not None
        and improvement >= 0.1
        and wins >= 16
        and reports["diversity"]["selected_incidents"]
        <= statistics.mean(r["selected_incidents"] for r in randoms),
    }
    write_json(output / "auditor.json", audited)
    write_json(output / "selected.json", selected)
    write_json(output / "report.json", report)
    sources = [
        Path("d4x") / n
        for n in (
            "experience_diversity.py",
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
            "protocol_sha256": git_digest(Path("docs/adr/0045-experience-diversity.md")),
            "lock_sha256": git_digest(Path("uv.lock")),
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
