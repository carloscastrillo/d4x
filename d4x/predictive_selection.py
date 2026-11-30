"""Preregistered predictive goal-selection screening and conditional pilot."""

import argparse
import hashlib
import json
import platform
import random
import statistics
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

import numpy as np

from d4x.competence import CompetenceSelector
from d4x.experiment import write_json
from d4x.reaching import evaluate, load_protocol, train

Cell = tuple[int, int, int, int]


def category(value: float) -> int:
    return 0 if value < -0.25 else 2 if value > 0.25 else 1


def samples(result: dict[str, Any]) -> list[tuple[Cell, float, float]]:
    current = result["initial_ranges"]
    rows = []
    for step in result["trace"]:
        left, right = step["executed"]
        for channel, (before, after) in enumerate(zip(current, step["ranges"], strict=True)):
            cell = (
                channel,
                min(2, int(before * 3)),
                category(left + right),
                category(left - right),
            )
            rows.append((cell, before, after))
        current = step["ranges"]
    return rows


def fit(rows: list[tuple[Cell, float, float]]) -> dict[Cell, float]:
    groups: dict[Cell, list[float]] = defaultdict(list)
    for cell, before, after in rows:
        groups[cell].append(after - before)
    return {cell: statistics.mean(values) for cell, values in groups.items() if len(values) >= 20}


def losses(
    rows: list[tuple[Cell, float, float]], model: dict[Cell, float]
) -> tuple[float, float, int]:
    persistence = predictor = 0.0
    supported = 0
    for cell, before, after in rows:
        prediction = max(0.0, min(1.0, before + model.get(cell, 0.0)))
        persistence += (before - after) ** 2
        predictor += (prediction - after) ** 2
        supported += cell in model
    return persistence, predictor, supported


def selection(
    seed: int, histories: list[deque[float]], strategy: str, index: int
) -> tuple[int, dict[str, Any]]:
    draw = random.Random(f"d4x-coupled-selection-v1:{seed}:{index}").random()
    sizes = [len(h) for h in histories]
    warmup = min(sizes) < 8
    available = [g for g, size in enumerate(sizes) if size == min(sizes)]
    fraction = draw / 0.2 if draw < 0.2 else (draw - 0.2) / 0.8
    uniform = available[int(draw * len(available))] if warmup else int(fraction * len(sizes))
    weights = [max(0.0, statistics.mean(h)) if h else 0.0 for h in histories]
    weighted = not warmup and strategy == "predictive" and draw >= 0.2 and sum(weights) > 0
    goal = uniform
    if weighted:
        point = fraction * sum(weights)
        total = 0.0
        for g, weight in enumerate(weights):
            total += weight
            if point < total:
                goal = g
                break
    return goal, {
        "selection_draw": draw,
        "priorities": weights,
        "uniform_goal": uniform,
        "weighted": weighted,
        "diverted": weighted and goal != uniform,
        "warmup": warmup,
    }


def run(output: Path) -> dict[str, Any]:
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    protocol.update(attempts=800, steps=20, selector_exploration=0.2)
    output.mkdir(parents=True, exist_ok=False)
    splits: dict[str, list[tuple[Cell, float, float]]] = {"fit": [], "validation": []}
    calibration: dict[str, Any] = {}
    with (output / "calibration.jsonl").open("w", encoding="utf-8", newline="\n") as log:
        for split, seeds, scenes in (
            ("fit", (61400, 61401), range(61300, 61310)),
            ("validation", (61402, 61403), range(61310, 61320)),
        ):
            protocol["train_scenes"] = list(scenes)
            for seed in seeds:
                histories: list[deque[float]] = [deque(maxlen=8) for _ in goals]

                def choose(
                    _selector: CompetenceSelector,
                    strategy: str,
                    index: int,
                    seed: int = seed,
                    histories: list[deque[float]] = histories,
                ) -> tuple[int, dict[str, Any]]:
                    return selection(seed, histories, strategy, index)

                def observe(
                    goal: int,
                    result: dict[str, Any],
                    split: str = split,
                    histories: list[deque[float]] = histories,
                ) -> None:
                    splits[split].extend(samples(result))
                    histories[goal].append(0.0)

                _, summary = train(
                    protocol,
                    goals,
                    seed,
                    "uniform",
                    log,
                    selection=choose,
                    fixed_horizon=True,
                    observer=observe,
                )
                if summary["steps"] != 16000 or summary["memory_examples"] != 800:
                    raise RuntimeError("Calibration budget mismatch")
                calibration[str(seed)] = summary
    model = fit(splits["fit"])
    p, m, supported = losses(splits["validation"], model)
    count = len(splits["validation"])
    passed = supported / count >= 0.8 and p > 0 and m < p
    report: dict[str, Any] = {
        "calibration": calibration,
        "fit_transitions": len(splits["fit"]),
        "validation_transitions": count,
        "supported_fraction": supported / count,
        "persistence_mse": p / count,
        "predictor_mse": m / count,
        "relative_gain": (p - m) / p if p else None,
        "calibration_passed": passed,
        "model": {"/".join(map(str, cell)): value for cell, value in sorted(model.items())},
        "policy": None,
    }
    if passed:
        protocol.update(
            train_scenes=list(range(61100, 61110)), evaluation_scenes=list(range(61200, 61220))
        )
        results: dict[str, Any] = {}
        with (
            (output / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as attempts,
            (output / "evaluation.jsonl").open("w", encoding="utf-8", newline="\n") as evaluations,
        ):
            for seed in range(61000, 61005):
                results[str(seed)] = {}
                for strategy in ("predictive", "uniform"):
                    histories = [deque(maxlen=8) for _ in goals]

                    def choose(
                        _selector: CompetenceSelector,
                        strategy: str,
                        index: int,
                        seed: int = seed,
                        histories: list[deque[float]] = histories,
                    ) -> tuple[int, dict[str, Any]]:
                        return selection(seed, histories, strategy, index)

                    def observe_policy(
                        goal: int, result: dict[str, Any], histories: list[deque[float]] = histories
                    ) -> None:
                        p0, m0, _ = losses(samples(result), model)
                        histories[goal].append(max(-1.0, min(1.0, (p0 - m0) / max(p0, 60e-12))))

                    memory, summary = train(
                        protocol,
                        goals,
                        seed,
                        strategy,
                        attempts,
                        selection=choose,
                        fixed_horizon=True,
                        observer=observe_policy,
                    )
                    if summary["steps"] != 16000 or summary["memory_examples"] != 800:
                        raise RuntimeError("Policy budget mismatch")
                    write_json(output / f"model-{seed}-{strategy}.json", memory.export())
                    results[str(seed)][strategy] = {
                        "training": summary,
                        "evaluation": evaluate(
                            protocol, goals, seed, strategy, memory, evaluations
                        ),
                    }
        diffs = [
            results[str(s)]["predictive"]["evaluation"]["success_fraction"]
            - results[str(s)]["uniform"]["evaluation"]["success_fraction"]
            for s in range(61000, 61005)
        ]
        diversions = {str(s): 0 for s in range(61000, 61005)}
        for line in (output / "attempts.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["strategy"] == "predictive" and row["diverted"]:
                diversions[str(row["seed"])] += 1
        report["policy"] = {
            "results": results,
            "differences": diffs,
            "diversions": diversions,
            "gate_passed": statistics.mean(diffs) >= 0.05
            and sum(x > 0 for x in diffs) >= 4
            and sum(diversions.values()) > 0,
        }
    write_json(output / "report.json", report)
    paths = [
        Path("docs/adr/0041-predictive-goal-selection.md"),
        Path("uv.lock"),
        Path("experiments/reaching.toml"),
        Path("experiments/session-06-goals/goals.json"),
        *(
            Path("d4x") / name
            for name in (
                "predictive_selection.py",
                "reaching.py",
                "competence.py",
                "sim.py",
                "policies.py",
                "experiment.py",
            )
        ),
    ]

    def digest(path: Path) -> str:
        data = path.read_bytes()
        if path in paths:
            data = data.replace(b"\r\n", b"\n")
        return hashlib.sha256(data).hexdigest()

    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "sources": {p.as_posix(): digest(p) for p in paths},
            "artifacts": {p.name: digest(p) for p in sorted(output.iterdir())},
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.output), sort_keys=True))


if __name__ == "__main__":
    main()
