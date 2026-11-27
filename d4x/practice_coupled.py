"""Isolate progress-based selection using coupled random draws."""

import argparse
import hashlib
import json
import platform
import random
import statistics
from pathlib import Path
from typing import Any

import numpy as np

from d4x.competence import CompetenceSelector
from d4x.experiment import write_json
from d4x.reaching import evaluate, load_protocol, train


def select(
    selector: CompetenceSelector, strategy: str, seed: int, index: int
) -> tuple[int, dict[str, Any]]:
    draw = random.Random(f"d4x-coupled-selection-v1:{seed}:{index}").random()
    sizes = [len(h) for h in selector.histories]
    available = [g for g, size in enumerate(sizes) if size == min(sizes)]
    warmup = min(sizes) < 2 * selector.window
    fraction = (
        draw / selector.exploration
        if draw < selector.exploration
        else (draw - selector.exploration) / (1 - selector.exploration)
    )
    uniform = available[int(draw * len(available))] if warmup else int(fraction * len(sizes))
    weights = [selector.priority(g) for g in range(len(sizes))]
    goal = uniform
    weighted = (
        not warmup and strategy == "progress" and draw >= selector.exploration and sum(weights) > 0
    )
    if weighted:
        point = (draw - selector.exploration) / (1 - selector.exploration) * sum(weights)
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
    protocol.update(
        attempts=800,
        train_scenes=list(range(28100, 28110)),
        evaluation_scenes=list(range(28200, 28220)),
    )
    output.mkdir(parents=True, exist_ok=False)
    results: dict[str, Any] = {}
    training: dict[str, Any] = {}
    with (
        (output / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as attempts,
        (output / "evaluation.jsonl").open("w", encoding="utf-8", newline="\n") as evaluations,
    ):
        for seed in protocol["seeds"]:
            results[str(seed)], training[str(seed)] = {}, {}
            for strategy in ("progress", "uniform"):

                def selection(
                    selector: CompetenceSelector, strategy: str, index: int, seed: int = seed
                ) -> tuple[int, dict[str, Any]]:
                    return select(selector, strategy, seed, index)

                memory, summary = train(
                    protocol, goals, seed, strategy, attempts, selection=selection
                )
                write_json(output / f"model-{seed}-{strategy}.json", memory.export())
                training[str(seed)][strategy] = summary
                results[str(seed)][strategy] = evaluate(
                    protocol, goals, seed, strategy, memory, evaluations
                )
    differences = [
        results[str(s)]["progress"]["success_fraction"]
        - results[str(s)]["uniform"]["success_fraction"]
        for s in protocol["seeds"]
    ]
    diversions = {str(s): 0 for s in protocol["seeds"]}
    with (output / "attempts.jsonl").open(encoding="utf-8") as attempts:
        for line in attempts:
            row = json.loads(line)
            if row["strategy"] == "progress" and row["diverted"]:
                diversions[str(row["seed"])] += 1
    report = {
        "protocol": protocol,
        "training": training,
        "results": results,
        "paired_differences": differences,
        "diversions": diversions,
        "gate_passed": statistics.mean(differences) >= 0.05
        and sum(x > 0 for x in differences) >= 4
        and sum(diversions.values()) > 0,
    }
    write_json(output / "report.json", report)
    sources = [
        Path("docs/adr/0025-coupled-progress-practice.md"),
        Path("uv.lock"),
        Path("experiments/reaching.toml"),
        Path("experiments/session-06-goals/goals.json"),
        *(
            Path("d4x") / name
            for name in (
                "practice_coupled.py",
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
        if path.suffix == ".md":
            data = data.replace(b"\r\n", b"\n")
        return hashlib.sha256(data).hexdigest()

    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "sources": {p.as_posix(): digest(p) for p in sources},
            "artifacts": {p.name: digest(p) for p in sorted(output.iterdir())},
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.output)["paired_differences"])


if __name__ == "__main__":
    main()
