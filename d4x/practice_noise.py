"""Compare progress and uniform practice with controlled competence noise."""

import argparse
import hashlib
import platform
import random
import statistics
from pathlib import Path
from typing import Any

import numpy as np

from d4x.experiment import write_json
from d4x.reaching import evaluate, load_protocol, train


def observed_competence(score: float, seed: int, index: int, noisy: bool) -> float:
    """Return the selector's deterministic, bounded feedback."""
    if not noisy:
        return score
    noise = random.Random(f"d4x-practice-noise-v1:{seed}:{index}").uniform(-0.1, 0.1)
    return max(0.0, min(1.0, score + noise))


def run(output: Path) -> dict[str, Any]:
    """Run the frozen experiment and write create-only evidence."""
    protocol, goals = load_protocol(
        Path("experiments/reaching.toml"), Path("experiments/session-06-goals/goals.json")
    )
    protocol.update(
        attempts=400,
        train_scenes=list(range(27000, 27010)),
        evaluation_scenes=list(range(27100, 27120)),
    )
    output.mkdir(parents=True, exist_ok=False)
    results: dict[str, Any] = {}
    training: dict[str, Any] = {}
    with (
        (output / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as attempts,
        (output / "evaluation.jsonl").open("w", encoding="utf-8", newline="\n") as evaluations,
    ):
        for seed in protocol["seeds"]:
            results[str(seed)] = {
                "untrained": evaluate(protocol, goals, seed, "untrained", None, evaluations)
            }
            training[str(seed)] = {}
            for condition in ("clean", "noisy"):
                results[str(seed)][condition] = {}
                training[str(seed)][condition] = {}
                for strategy in ("progress", "uniform"):

                    def feedback(
                        score: float,
                        index: int,
                        seed: int = seed,
                        noisy: bool = condition == "noisy",
                    ) -> float:
                        return observed_competence(score, seed, index, noisy)

                    memory, summary = train(
                        protocol,
                        goals,
                        seed,
                        strategy,
                        attempts,
                        feedback,
                    )
                    name = f"{condition}-{strategy}"
                    write_json(output / f"model-{seed}-{name}.json", memory.export())
                    results[str(seed)][condition][strategy] = evaluate(
                        protocol, goals, seed, name, memory, evaluations
                    )
                    training[str(seed)][condition][strategy] = summary
    differences = {
        condition: [
            results[str(s)][condition]["progress"]["success_fraction"]
            - results[str(s)][condition]["uniform"]["success_fraction"]
            for s in protocol["seeds"]
        ]
        for condition in ("clean", "noisy")
    }
    report = {
        "protocol": protocol,
        "training": training,
        "results": results,
        "paired_differences": differences,
        "gate_passed": all(
            statistics.mean(v) >= 0.05 and sum(x > 0 for x in v) >= 4 for v in differences.values()
        ),
    }
    write_json(output / "report.json", report)
    sources = [
        Path("docs/adr/0023-noisy-goal-practice.md"),
        Path("uv.lock"),
        Path("experiments/reaching.toml"),
        Path("experiments/session-06-goals/goals.json"),
        Path("d4x/practice_noise.py"),
        *(
            Path("d4x") / name
            for name in ("reaching.py", "competence.py", "sim.py", "policies.py", "experiment.py")
        ),
    ]

    def digest(path: Path) -> str:
        data = path.read_bytes()
        if path == Path("docs/adr/0023-noisy-goal-practice.md"):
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
