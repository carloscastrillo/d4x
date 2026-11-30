"""Practice bounded sensor goals with a nearest-neighbor inverse memory offline."""

import argparse
import hashlib
import json
import math
import platform
import random
import statistics
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any, TextIO

import numpy as np
from numpy.typing import NDArray

from d4x.competence import CompetenceSelector
from d4x.experiment import validate_seeds, write_json
from d4x.policies import RandomPolicy, heuristic
from d4x.sim import Action, Config, GroundEnv, Observation

Array = NDArray[np.float64]


def vector(values: Sequence[float], size: int, lower: float = 0.0) -> Array:
    result = np.asarray(values, dtype=np.float64)
    if (
        result.shape != (size,)
        or any(isinstance(value, (bool, np.bool_)) for value in values)
        or not np.isfinite(result).all()
        or np.any((result < lower) | (result > 1))
    ):
        raise ValueError("Need finite sensor ranges or motor parameters in their declared bounds")
    return result


class InverseMemory:
    """Retrieve constant commands from initial and achieved sensor ranges."""

    def __init__(self, capacity: int) -> None:
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Memory capacity must be a positive integer")
        self.keys = np.empty((capacity, 6), dtype=np.float64)
        self.parameters = np.empty((capacity, 2), dtype=np.float64)
        self.count = 0
        self.frozen = False

    def record(
        self, initial: Sequence[float], achieved: Sequence[float], parameters: Sequence[float]
    ) -> None:
        if self.frozen:
            raise RuntimeError("Evaluation memory is frozen")
        if self.count == len(self.keys):
            raise ValueError("Inverse memory capacity reached")
        key = np.concatenate((vector(initial, 3), vector(achieved, 3)))
        commands = vector(parameters, 2, -1.0)
        self.keys[self.count] = key
        self.parameters[self.count] = commands
        self.count += 1

    def query(self, initial: Sequence[float], desired: Sequence[float]) -> Action:
        key = np.concatenate((vector(initial, 3), vector(desired, 3)))
        if not self.count:
            raise ValueError("No executed examples in inverse memory")
        nearest = int(np.argmin(np.sum((self.keys[: self.count] - key) ** 2, axis=1)))
        return float(self.parameters[nearest, 0]), float(self.parameters[nearest, 1])

    def freeze(self) -> None:
        self.frozen = True
        self.keys.setflags(write=False)
        self.parameters.setflags(write=False)

    def export(self) -> dict[str, Any]:
        return {
            "initial_achieved_ranges": self.keys[: self.count].tolist(),
            "executed_parameters": self.parameters[: self.count].tolist(),
            "examples": self.count,
            "capacity": len(self.keys),
            "frozen": self.frozen,
        }


def error(ranges: Sequence[float], desired: Sequence[float]) -> float:
    return float(np.max(np.abs(vector(ranges, 3) - vector(desired, 3))))


def competence(initial_error: float, final_error: float, epsilon: float) -> float:
    if any(not math.isfinite(v) or v < 0 for v in (initial_error, final_error, epsilon)):
        raise ValueError("Distances and epsilon must be finite and nonnegative")
    if epsilon == 0:
        raise ValueError("Competence epsilon must be positive")
    return 1 - min(1.0, final_error / max(initial_error, epsilon))


def attempt(
    env: GroundEnv,
    scene: int,
    desired: Sequence[float],
    policy: Callable[[Observation], Action],
    tolerance: float,
    epsilon: float,
    fixed_horizon: bool = False,
) -> dict[str, Any]:
    """Run a reset attempt until success, or to the time limit when opted in."""
    if not math.isfinite(tolerance) or not 0 < tolerance < 1:
        raise ValueError("Success tolerance must lie strictly between zero and one")
    observation = env.reset(seed=scene)
    initial = [v / env.config.range_m for v in observation.ranges_m]
    initial_error = error(initial, desired)
    final, final_error = initial, initial_error
    trace: list[dict[str, Any]] = []
    while (fixed_horizon or final_error > tolerance) and not env.done:
        step = env.step(policy(observation))
        observation = step.observation
        final = [v / env.config.range_m for v in observation.ranges_m]
        final_error = error(final, desired)
        trace.append(
            {
                "ranges": final,
                "proposed": step.proposed,
                "executed": step.executed,
                "safety": step.safety,
                "collision": step.collision,
                "reason": step.reason,
            }
        )
    return {
        "initial_ranges": initial,
        "final_ranges": final,
        "initial_error": initial_error,
        "final_error": final_error,
        "initially_achieved": initial_error <= tolerance,
        "success": final_error <= tolerance,
        "competence": (
            competence(initial_error, final_error, epsilon) if initial_error > tolerance else 0.0
        ),
        "steps": len(trace),
        "collision_steps": sum(row["collision"] for row in trace),
        "trace": trace,
    }


def motor_draws(seed: int, index: int) -> tuple[float, Action, Action]:
    rng = random.Random(f"d4x-reaching-motor-v1:{seed}:{index}")
    return (
        rng.random(),
        (rng.uniform(-1, 1), rng.uniform(-1, 1)),
        (rng.gauss(0, 1), rng.gauss(0, 1)),
    )


def log_row(handle: TextIO, row: dict[str, Any]) -> None:
    handle.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")


def train(
    protocol: dict[str, Any],
    goals: list[list[float]],
    seed: int,
    strategy: str,
    log: TextIO,
    feedback: Callable[[float, int], float] | None = None,
    selection: Callable[[CompetenceSelector, str, int], tuple[int, dict[str, Any]]] | None = None,
    fixed_horizon: bool = False,
    observer: Callable[[int, dict[str, Any]], None] | None = None,
) -> tuple[InverseMemory, dict[str, Any]]:
    memory = InverseMemory(protocol["attempts"])
    selector = CompetenceSelector(
        len(goals),
        protocol["window"],
        protocol["selector_exploration"],
        protocol["noise_penalty"],
        seed,
    )
    counts, scores = [0] * len(goals), []
    trivial, collision_steps, steps = 0, 0, 0
    priority_slots = 0
    env = GroundEnv(Config(max_steps=protocol["steps"]))
    for index in range(protocol["attempts"]):
        if feedback is not None:
            priority_slots += sum(selector.priority(goal) > 0 for goal in range(len(goals)))
        goal, selection_log = (
            (selector.choose(strategy), {})
            if selection is None
            else selection(selector, strategy, index)
        )
        scene = protocol["train_scenes"][index % len(protocol["train_scenes"])]
        initial = [v / env.config.range_m for v in env.reset(seed=scene).ranges_m]
        explore, random_commands, noise = motor_draws(seed, index)
        if explore < protocol["motor_exploration"] or not memory.count:
            parameters = random_commands
        else:
            retrieved = memory.query(initial, goals[goal])
            parameters = (
                max(-1.0, min(1.0, retrieved[0] + protocol["motor_sigma"] * noise[0])),
                max(-1.0, min(1.0, retrieved[1] + protocol["motor_sigma"] * noise[1])),
            )

        def policy(observation: Observation, commands: Action = parameters) -> Action:
            return commands

        result = attempt(
            env,
            scene,
            goals[goal],
            policy,
            protocol["success_tolerance"],
            protocol["competence_epsilon"],
            fixed_horizon=fixed_horizon,
        )
        if fixed_horizon and result["steps"] != protocol["steps"]:
            raise RuntimeError("Fixed-horizon attempt exhausted early")
        if result["steps"]:
            executed = result["trace"][0]["executed"]
            if any(row["executed"] != executed for row in result["trace"]):
                raise RuntimeError("Constant primitive execution changed within attempt")
            memory.record(result["initial_ranges"], result["final_ranges"], executed)
        if observer is not None:
            observer(goal, result)
        observed = (
            result["competence"] if feedback is None else feedback(result["competence"], index)
        )
        selector.record(goal, observed)
        counts[goal] += 1
        scores.append(result["competence"])
        trivial += result["initially_achieved"]
        collision_steps += result["collision_steps"]
        steps += result["steps"]
        log_row(
            log,
            {
                "strategy": strategy,
                "seed": seed,
                "attempt": index,
                "scene": scene,
                "goal": goal,
                **selection_log,
                "parameters": parameters,
                **({"observed_competence": observed} if feedback is not None else {}),
                **result,
            },
        )
    memory.freeze()
    return memory, {
        "attempts_by_goal": counts,
        "mean_competence": statistics.mean(scores),
        "initially_achieved": trivial,
        "collision_steps": collision_steps,
        "steps": steps,
        "memory_examples": memory.count,
        **({"positive_priority_slots": priority_slots} if feedback is not None else {}),
    }


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    primary = [r for r in rows if not r["initially_achieved"]]
    if not primary:
        raise ValueError("Evaluation needs nontrivial scene-goal pairs")
    return {
        "nontrivial_pairs": len(primary),
        "initially_achieved_pairs": len(rows) - len(primary),
        "success_fraction": statistics.mean(r["success"] for r in primary),
        "mean_final_error": statistics.mean(r["final_error"] for r in primary),
        "mean_competence": statistics.mean(r["competence"] for r in primary),
        "collision_steps": sum(r["collision_steps"] for r in primary),
        "steps": sum(r["steps"] for r in primary),
    }


def evaluate(
    protocol: dict[str, Any],
    goals: list[list[float]],
    seed: int,
    name: str,
    memory: InverseMemory | None,
    log: TextIO,
) -> dict[str, Any]:
    if memory is not None and not memory.frozen:
        raise ValueError("Freeze inverse memory before evaluation")
    env = GroundEnv(Config(max_steps=protocol["steps"]))
    rows = []
    for scene in protocol["evaluation_scenes"]:
        for goal, desired in enumerate(goals):
            rng = random.Random(f"d4x-reaching-evaluation-v1:{seed}:{scene}:{goal}")
            parameters = (rng.uniform(-1, 1), rng.uniform(-1, 1))
            if memory is not None and memory.count:
                observation = env.reset(seed=scene)
                parameters = memory.query(
                    [v / env.config.range_m for v in observation.ranges_m], desired
                )
            policy: Callable[[Observation], Action]
            if name == "random":
                policy = RandomPolicy(rng.randrange(2**32))
            elif name == "heuristic":
                policy = heuristic
            else:

                def policy(observation: Observation, commands: Action = parameters) -> Action:
                    return commands

            result = attempt(
                env,
                scene,
                desired,
                policy,
                protocol["success_tolerance"],
                protocol["competence_epsilon"],
            )
            result.update({"policy": name, "seed": seed, "scene": scene, "goal": goal})
            log_row(log, result)
            rows.append(result)
    return {
        **summarize(rows),
        "by_goal": {
            str(g): summarize([r for r in rows if r["goal"] == g]) for g in range(len(goals))
        },
    }


def load_protocol(
    protocol_path: Path, goals_path: Path
) -> tuple[dict[str, Any], list[list[float]]]:
    protocol = tomllib.loads(protocol_path.read_text(encoding="utf-8"))
    expected = {
        "seeds",
        "train_scenes",
        "evaluation_scenes",
        "attempts",
        "steps",
        "goal_count",
        "goal_strategy",
        "goal_seed",
        "goals_sha256",
        "success_tolerance",
        "motor_exploration",
        "motor_sigma",
        "competence_epsilon",
        "window",
        "selector_exploration",
        "noise_penalty",
        "minimum_success_advantage",
        "minimum_improved_seeds",
    }
    if set(protocol) != expected:
        raise ValueError("Unexpected reaching protocol fields")
    seeds = validate_seeds(protocol["seeds"])
    train_scenes = validate_seeds(protocol["train_scenes"])
    evaluation_scenes = validate_seeds(protocol["evaluation_scenes"])
    if set(train_scenes) & set(evaluation_scenes):
        raise ValueError("Training and evaluation scenes must be disjoint")
    if any(
        type(protocol[k]) is not int or protocol[k] < 1
        for k in ("attempts", "steps", "goal_count", "minimum_improved_seeds")
    ):
        raise ValueError("Invalid reaching budget")
    if protocol["minimum_improved_seeds"] > len(seeds):
        raise ValueError("Improvement seed threshold exceeds seed count")
    for name in ("success_tolerance", "motor_exploration", "minimum_success_advantage"):
        if type(protocol[name]) not in (int, float) or not 0 < protocol[name] < 1:
            raise ValueError(f"Invalid {name}")
    for name in ("motor_sigma", "competence_epsilon"):
        if (
            type(protocol[name]) not in (int, float)
            or not math.isfinite(protocol[name])
            or protocol[name] <= 0
        ):
            raise ValueError(f"Invalid {name}")
    CompetenceSelector(
        protocol["goal_count"],
        protocol["window"],
        protocol["selector_exploration"],
        protocol["noise_penalty"],
        seeds[0],
    )
    if protocol["attempts"] < protocol["goal_count"] * 2 * protocol["window"]:
        raise ValueError("Attempt budget must cover selector warm-up")
    if hashlib.sha256(goals_path.read_bytes()).hexdigest() != protocol["goals_sha256"]:
        raise ValueError("Goal input checksum mismatch")
    document = json.loads(goals_path.read_text(encoding="utf-8"))
    goals = document[protocol["goal_strategy"]][protocol["goal_seed"]]["observed_normalized_ranges"]
    if len(goals) < protocol["goal_count"]:
        raise ValueError("Not enough pinned goals")
    goals = goals[: protocol["goal_count"]]
    for desired in goals:
        vector(desired, 3)
    return protocol, goals


def run(goals_path: Path, protocol_path: Path, output: Path) -> dict[str, Any]:
    protocol, goals = load_protocol(protocol_path, goals_path)
    output.mkdir(parents=True, exist_ok=False)
    training: dict[str, Any] = {"progress": {}, "uniform": {}}
    results: dict[str, Any] = {
        n: {} for n in ("untrained", "random", "heuristic", "progress", "uniform")
    }
    with (output / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as attempts:
        with (output / "evaluation.jsonl").open("w", encoding="utf-8", newline="\n") as evaluation:
            for seed in protocol["seeds"]:
                models = {}
                for strategy in ("progress", "uniform"):
                    memory, summary = train(protocol, goals, seed, strategy, attempts)
                    models[strategy] = memory
                    training[strategy][str(seed)] = summary
                    write_json(output / f"model-{strategy}-{seed}.json", memory.export())
                for name in results:
                    results[name][str(seed)] = evaluate(
                        protocol, goals, seed, name, models.get(name), evaluation
                    )
    means = {
        name: {
            metric: statistics.mean(row[metric] for row in runs.values())
            for metric in ("success_fraction", "mean_final_error", "mean_competence")
        }
        for name, runs in results.items()
    }
    advantages = {
        name: means["progress"]["success_fraction"] - means[name]["success_fraction"]
        for name in ("untrained", "random", "heuristic")
    }
    improved_seeds = sum(
        results["progress"][str(seed)]["success_fraction"]
        > results["untrained"][str(seed)]["success_fraction"]
        for seed in protocol["seeds"]
    )
    report = {
        "training": training,
        "results": results,
        "means": means,
        "progress_success_advantages": advantages,
        "improved_training_seeds": improved_seeds,
        "gate_passed": all(v >= protocol["minimum_success_advantage"] for v in advantages.values())
        and improved_seeds >= protocol["minimum_improved_seeds"],
        "sensory_goals_only": True,
        "physical_safety_validated": False,
    }
    write_json(output / "report.json", report)
    scenes: dict[str, Any] = {}
    for split in ("train_scenes", "evaluation_scenes"):
        scenes[split] = {}
        for scene in protocol[split]:
            env = GroundEnv(Config(max_steps=protocol["steps"]))
            env.reset(seed=scene)
            identity = {"theta": env.theta, "obstacles": [asdict(o) for o in env.obstacles]}
            scenes[split][str(scene)] = hashlib.sha256(
                json.dumps(identity, sort_keys=True).encode()
            ).hexdigest()
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "protocol": protocol,
            "goals": goals,
            "scenes": scenes,
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "source_sha256": {
                n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest()
                for n in ("reaching.py", "competence.py", "experiment.py", "sim.py", "policies.py")
            },
            "artifacts_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--goals", type=Path, default=Path("experiments/session-06-goals/goals.json")
    )
    parser.add_argument("--protocol", type=Path, default=Path("experiments/reaching.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.goals, args.protocol, args.output)["means"])


if __name__ == "__main__":
    main()
