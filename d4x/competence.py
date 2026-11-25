"""Select goals using bounded histories of observed competence progress."""

import argparse
import hashlib
import json
import math
import platform
import random
import statistics
import tomllib
from collections import deque
from pathlib import Path
from typing import Any

from d4x.experiment import validate_seeds, write_json


class CompetenceSelector:
    def __init__(
        self, goal_count: int, window: int, exploration: float, noise_penalty: float, seed: int
    ) -> None:
        if (
            type(goal_count) is not int
            or goal_count < 1
            or type(window) is not int
            or window < 2
            or type(seed) is not int
            or seed < 0
            or type(exploration) not in (int, float)
            or not 0 <= exploration <= 1
            or type(noise_penalty) not in (int, float)
            or not math.isfinite(noise_penalty)
            or noise_penalty < 0
        ):
            raise ValueError("Invalid competence selector configuration")
        self.window = window
        self.exploration = exploration
        self.noise_penalty = noise_penalty
        self.histories: list[deque[float]] = [deque(maxlen=2 * window) for _ in range(goal_count)]
        self.rng = random.Random(f"d4x-competence-selector-v1:{seed}")

    def _history(self, goal: int) -> deque[float]:
        if type(goal) is not int or not 0 <= goal < len(self.histories):
            raise ValueError("Goal ID outside candidate batch")
        return self.histories[goal]

    def record(self, goal: int, competence: float) -> None:
        history = self._history(goal)
        if (
            isinstance(competence, bool)
            or not isinstance(competence, (int, float))
            or not math.isfinite(competence)
            or not 0 <= competence <= 1
        ):
            raise ValueError("Competence must be finite and in [0,1]")
        history.append(competence)

    def priority(self, goal: int) -> float:
        history = list(self._history(goal))
        if len(history) < 2 * self.window:
            return 0.0
        old, new = history[: self.window], history[self.window :]
        uncertainty = math.sqrt((statistics.variance(old) + statistics.variance(new)) / self.window)
        return max(
            0.0, statistics.mean(new) - statistics.mean(old) - self.noise_penalty * uncertainty
        )

    def choose(self, strategy: str = "progress") -> int:
        if strategy not in ("progress", "uniform", "error"):
            raise ValueError("Unknown competence selection strategy")
        sizes = [len(h) for h in self.histories]
        if min(sizes) < 2 * self.window:
            return self.rng.choice([g for g, size in enumerate(sizes) if size == min(sizes)])
        if strategy == "uniform" or self.rng.random() < self.exploration:
            return self.rng.randrange(len(sizes))
        weights = (
            [self.priority(g) for g in range(len(sizes))]
            if strategy == "progress"
            else [1 - statistics.mean(list(h)[-self.window :]) for h in self.histories]
        )
        if not any(weights):
            return self.rng.randrange(len(sizes))
        return self.rng.choices(range(len(sizes)), weights=weights)[0]


def run(protocol_path: Path, output: Path) -> dict[str, Any]:
    protocol = tomllib.loads(protocol_path.read_text(encoding="utf-8"))
    seeds = validate_seeds(protocol["seeds"])
    attempts = protocol["attempts"]
    if (
        type(attempts) is not int
        or attempts < 6 * 2 * protocol["window"]
        or type(protocol["fast_practices"]) is not int
        or protocol["fast_practices"] < 1
        or type(protocol["slow_practices"]) is not int
        or protocol["slow_practices"] < 1
    ):
        raise ValueError("Invalid controlled benchmark budget")
    labels = ("mastered", "impossible", "noise", "fast", "slow", "decreasing")
    output.mkdir(parents=True, exist_ok=False)
    results: dict[str, Any] = {}
    with (output / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as log:
        for strategy in ("progress", "uniform", "error"):
            results[strategy] = {}
            for seed in seeds:
                selector = CompetenceSelector(
                    6, protocol["window"], protocol["exploration"], protocol["noise_penalty"], seed
                )
                counts = [0] * 6
                for attempt in range(attempts):
                    goal = selector.choose(strategy)
                    counts[goal] += 1
                    n = counts[goal]
                    if goal == 0:
                        score = 1.0
                    elif goal == 1:
                        score = 0.0
                    elif goal == 2:
                        score = random.Random(
                            f"d4x-competence-outcome-v1:{seed}:{goal}:{n}"
                        ).random()
                    elif goal in (3, 4):
                        rate = (
                            protocol["fast_practices"] if goal == 3 else protocol["slow_practices"]
                        )
                        score = min(n / rate, 1.0)
                    else:
                        score = max(1 - n / protocol["fast_practices"], 0.0)
                    selector.record(goal, score)
                    log.write(
                        json.dumps(
                            {
                                "strategy": strategy,
                                "seed": seed,
                                "attempt": attempt,
                                "goal": goal,
                                "competence": score,
                            },
                            sort_keys=True,
                            allow_nan=False,
                        )
                        + "\n"
                    )
                results[strategy][str(seed)] = {
                    "counts": dict(zip(labels, counts, strict=True)),
                    "increasing_arm_competence": (
                        min(counts[3] / protocol["fast_practices"], 1)
                        + min(counts[4] / protocol["slow_practices"], 1)
                    )
                    / 2,
                    "noise_fraction": counts[2] / attempts,
                }
    means = {
        strategy: {
            metric: statistics.mean(r[metric] for r in runs.values())
            for metric in ("increasing_arm_competence", "noise_fraction")
        }
        for strategy, runs in results.items()
    }
    advantage = (
        means["progress"]["increasing_arm_competence"]
        - means["uniform"]["increasing_arm_competence"]
    )
    extra_noise = means["progress"]["noise_fraction"] - means["uniform"]["noise_fraction"]
    report = {
        "results": results,
        "means": means,
        "competence_advantage": advantage,
        "extra_noise_fraction": extra_noise,
        "limited_gate_passed": advantage >= protocol["minimum_competence_advantage"]
        and extra_noise <= protocol["maximum_extra_noise_fraction"],
        "robot_learning_evaluated": False,
    }
    write_json(output / "report.json", report)
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "protocol": protocol,
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "source_sha256": {
                n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest()
                for n in ("competence.py", "experiment.py", "sim.py", "policies.py")
            },
            "artifacts_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=Path("experiments/competence.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.protocol, args.output)["means"])


if __name__ == "__main__":
    main()
