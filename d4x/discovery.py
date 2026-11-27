"""Select unlabeled sensory-effect options and test their transfer offline."""

import argparse
import hashlib
import io
import math
import platform
import random
import statistics
import tomllib
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from d4x.dataset import strict_json
from d4x.experiment import validate_seeds, write_json
from d4x.goals import STRATEGIES, coverage, nearest_distances, select_goals
from d4x.reaching import Array, load_protocol, log_row, train, vector
from d4x.sim import Action, Config, GroundEnv


@dataclass(frozen=True)
class Option:
    """Retain one observed constant primitive with its actual duration and effect."""

    attempt: int
    scene: int
    initial: tuple[float, ...]
    final: tuple[float, ...]
    parameters: Action
    duration: int

    @property
    def effect(self) -> Array:
        return np.asarray(self.final) - self.initial


def candidates(
    rows: Iterable[dict[str, Any]], source: str, seed: int, scenes: list[int], steps: int
) -> list[Option]:
    """Extract effects only from executed TRAIN attempts, without goal labels."""
    result = []
    for index, row in enumerate(rows):
        if (
            row["scene"] not in scenes
            or row["strategy"] != source
            or row["seed"] != seed
            or type(row["attempt"]) is not int
            or row["attempt"] != index
            or type(row["steps"]) is not int
            or not 0 <= row["steps"] <= steps
            or len(row["trace"]) != row["steps"]
        ):
            raise ValueError("Invalid TRAIN attempt provenance or duration")
        initial = vector(row["initial_ranges"], 3)
        final = vector(row["final_ranges"], 3)
        if not row["steps"]:
            continue
        commands = vector(row["trace"][0]["executed"], 2, -1.0)
        if any(
            not np.array_equal(vector(step["executed"], 2, -1.0), commands) for step in row["trace"]
        ) or not np.array_equal(vector(row["trace"][-1]["ranges"], 3), final):
            raise ValueError("Candidate must retain constant executed commands and final sensors")
        result.append(
            Option(
                index,
                row["scene"],
                tuple(initial.tolist()),
                tuple(final.tolist()),
                (float(commands[0]), float(commands[1])),
                row["steps"],
            )
        )
    return result


def execute(parameters: Action, duration: int, scene: int) -> dict[str, Any]:
    """Replay a bounded option through the simulator supervisor, without a goal."""
    vector(parameters, 2, -1.0)
    if type(duration) is not int or not 1 <= duration <= 20:
        raise ValueError("Option duration must be an integer in 1..20")
    env = GroundEnv(Config(max_steps=duration))
    initial = np.asarray(env.reset(seed=scene).ranges_m) / env.config.range_m
    final = initial
    trace = []
    while not env.done:
        step = env.step(parameters)
        final = np.asarray(step.observation.ranges_m) / env.config.range_m
        trace.append(
            {
                "ranges": final.tolist(),
                "proposed": step.proposed,
                "executed": step.executed,
                "safety": step.safety,
                "collision": step.collision,
                "reason": step.reason,
                "energy_used_j": step.energy_used_j,
            }
        )
    return {
        "initial_ranges": initial.tolist(),
        "final_ranges": final.tolist(),
        "effect": (final - initial).tolist(),
        "steps": len(trace),
        "collision_steps": sum(step["collision"] for step in trace),
        "energy_used_j": sum(step["energy_used_j"] for step in trace),
        "trace": trace,
    }


def evaluate_options(
    options: list[Option], scene: int, reference: Array, tolerance: float
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    rows = []
    for index, option in enumerate(options):
        result = execute(option.parameters, option.duration, scene)
        result["option"] = index
        result["source_attempt"] = option.attempt
        result["effect_error"] = float(np.max(np.abs(np.asarray(result["effect"]) - option.effect)))
        result["transferred"] = result["effect_error"] <= tolerance
        rows.append(result)
    effects = np.asarray([row["effect"] for row in rows])
    pairwise = np.linalg.norm(effects[:, None] - effects, axis=2)
    return {
        "reference_coverage": coverage(nearest_distances(reference, effects)),
        "transfer_fraction": statistics.mean(row["transferred"] for row in rows),
        "mean_effect_error": statistics.mean(row["effect_error"] for row in rows),
        "unique_executed_effects": len(np.unique(effects, axis=0)),
        "mean_pairwise_distance": float(pairwise[np.triu_indices(len(options), k=1)].mean()),
        "steps": sum(row["steps"] for row in rows),
        "collision_steps": sum(row["collision_steps"] for row in rows),
        "energy_used_j": sum(row["energy_used_j"] for row in rows),
    }, rows


def read_protocol(
    path: Path, practice_path: Path, goals_path: Path
) -> tuple[dict[str, Any], dict[str, Any], list[list[float]]]:
    protocol = tomllib.loads(path.read_text(encoding="utf-8"))
    expected = {
        "practice_protocol_sha256",
        "evaluation_scenes",
        "skill_count",
        "reference_count",
        "transfer_tolerance",
        "minimum_transfer_fraction",
        "minimum_coverage_reduction",
        "minimum_improved_seeds",
    }
    if set(protocol) != expected:
        raise ValueError("Unexpected discovery protocol fields")
    if (
        hashlib.sha256(practice_path.read_bytes()).hexdigest()
        != protocol["practice_protocol_sha256"]
    ):
        raise ValueError("Practice protocol checksum mismatch")
    practice, goals = load_protocol(practice_path, goals_path)
    scenes = validate_seeds(protocol["evaluation_scenes"])
    forbidden = set(
        practice["train_scenes"] + practice["evaluation_scenes"] + list(range(100, 105))
    )
    if set(scenes) & forbidden:
        raise ValueError("Discovery evaluation must be disjoint from TRAIN, spent TEST and reserve")
    if practice["steps"] > 20:
        raise ValueError("Discovery only supports primitives up to 20 steps")
    for key in ("skill_count", "reference_count", "minimum_improved_seeds"):
        if type(protocol[key]) is not int or protocol[key] < 1:
            raise ValueError(f"Invalid {key}")
    if not 2 <= protocol["skill_count"] <= practice["attempts"]:
        raise ValueError("Need at least two options and enough TRAIN attempts")
    if protocol["minimum_improved_seeds"] > len(practice["seeds"]):
        raise ValueError("Improvement threshold exceeds training seed count")
    for key in ("transfer_tolerance", "minimum_transfer_fraction", "minimum_coverage_reduction"):
        if (
            type(protocol[key]) not in (int, float)
            or not math.isfinite(protocol[key])
            or not 0 < protocol[key] < 1
        ):
            raise ValueError(f"Invalid {key}")
    return protocol, practice, goals


def run(protocol_path: Path, practice_path: Path, goals_path: Path, output: Path) -> dict[str, Any]:
    protocol, practice, goals = read_protocol(protocol_path, practice_path, goals_path)
    output.mkdir(parents=True, exist_ok=False)
    repertoires: dict[str, dict[str, dict[str, list[Option]]]] = {}
    discovery: dict[str, Any] = {}
    with (output / "training.jsonl").open("w", encoding="utf-8", newline="\n") as training:
        for source in ("progress", "uniform"):
            repertoires[source], discovery[source] = {}, {}
            for seed in practice["seeds"]:
                with io.StringIO() as buffer:
                    _, summary = train(practice, goals, seed, source, buffer)
                    body = buffer.getvalue()
                training.write(body)
                pool = candidates(
                    (strict_json(line) for line in body.splitlines()),
                    source,
                    seed,
                    practice["train_scenes"],
                    practice["steps"],
                )
                effects = np.asarray([option.effect for option in pool])
                repertoires[source][str(seed)], discovery[source][str(seed)] = {}, {}
                for strategy in STRATEGIES:
                    indices = select_goals(effects, protocol["skill_count"], seed, strategy)
                    selected = [pool[int(index)] for index in indices]
                    repertoires[source][str(seed)][strategy] = selected
                    discovery[source][str(seed)][strategy] = {
                        "training": summary,
                        "candidates": len(pool),
                        "unique_selected_effects": len(np.unique(effects[indices], axis=0)),
                        "source_attempts": [option.attempt for option in selected],
                    }
    write_json(
        output / "repertoires.json",
        {
            source: {
                seed: {
                    strategy: [asdict(option) for option in options]
                    for strategy, options in strategies.items()
                }
                for seed, strategies in seeds.items()
            }
            for source, seeds in repertoires.items()
        },
    )
    # Every repertoire is fixed before collecting any held-out reference or execution.
    reference_effects = {}
    scenes = {}
    with (output / "reference.jsonl").open("w", encoding="utf-8", newline="\n") as reference_log:
        for scene in protocol["evaluation_scenes"]:
            env = GroundEnv()
            env.reset(seed=scene)
            scenes[str(scene)] = {
                "theta": env.theta,
                "obstacles": [asdict(o) for o in env.obstacles],
            }
            effects_list = []
            for index in range(protocol["reference_count"]):
                rng = random.Random(f"d4x-discovery-reference-v1:{scene}:{index}")
                commands = (rng.uniform(-1, 1), rng.uniform(-1, 1))
                duration = rng.randint(1, practice["steps"])
                result = execute(commands, duration, scene)
                effects_list.append(result["effect"])
                log_row(
                    reference_log,
                    {
                        "scene": scene,
                        "reference": index,
                        "parameters": commands,
                        "duration": duration,
                        **result,
                    },
                )
            reference_effects[scene] = np.asarray(effects_list)
    results: dict[str, Any] = {}
    with (output / "evaluation.jsonl").open("w", encoding="utf-8", newline="\n") as evaluation:
        for source, seeds in repertoires.items():
            results[source] = {}
            for seed, strategies in seeds.items():
                results[source][seed] = {}
                for strategy, options in strategies.items():
                    for option in options:
                        replay = execute(option.parameters, option.duration, option.scene)
                        if not np.array_equal(replay["effect"], option.effect):
                            raise RuntimeError(
                                "Stored option fails exact same-scene training replay"
                            )
                    per_scene = {}
                    for scene in protocol["evaluation_scenes"]:
                        metrics, rows = evaluate_options(
                            options, scene, reference_effects[scene], protocol["transfer_tolerance"]
                        )
                        per_scene[str(scene)] = metrics
                        for row in rows:
                            log_row(
                                evaluation,
                                {
                                    "source": source,
                                    "seed": int(seed),
                                    "strategy": strategy,
                                    "scene": scene,
                                    **row,
                                },
                            )
                    results[source][seed][strategy] = {
                        "scenes": per_scene,
                        "mean_scene_p95_coverage": statistics.mean(
                            row["reference_coverage"]["p95"] for row in per_scene.values()
                        ),
                        "mean_transfer_fraction": statistics.mean(
                            row["transfer_fraction"] for row in per_scene.values()
                        ),
                        "mean_effect_error": statistics.mean(
                            row["mean_effect_error"] for row in per_scene.values()
                        ),
                        "steps": sum(row["steps"] for row in per_scene.values()),
                        "collision_steps": sum(
                            row["collision_steps"] for row in per_scene.values()
                        ),
                        "energy_used_j": sum(row["energy_used_j"] for row in per_scene.values()),
                    }
    means, gates = {}, {}
    for source, seeds in results.items():
        means[source] = {
            strategy: {
                metric: statistics.mean(seed[strategy][metric] for seed in seeds.values())
                for metric in (
                    "mean_scene_p95_coverage",
                    "mean_transfer_fraction",
                    "mean_effect_error",
                    "steps",
                    "collision_steps",
                    "energy_used_j",
                )
            }
            for strategy in STRATEGIES
        }
        farthest, random_mean = means[source]["farthest"], means[source]["random"]
        random_coverage = random_mean["mean_scene_p95_coverage"]
        reduction = (
            (1 - farthest["mean_scene_p95_coverage"] / random_coverage) if random_coverage else 0.0
        )
        improved = sum(
            seed["farthest"]["mean_scene_p95_coverage"] < seed["random"]["mean_scene_p95_coverage"]
            for seed in seeds.values()
        )
        gates[source] = {
            "coverage_reduction": reduction,
            "improved_training_seeds": improved,
            "passed": reduction >= protocol["minimum_coverage_reduction"]
            and improved >= protocol["minimum_improved_seeds"]
            and farthest["mean_transfer_fraction"] >= protocol["minimum_transfer_fraction"],
        }
    report = {
        "discovery": discovery,
        "results": results,
        "means": means,
        "gates": gates,
        "gate_passed": all(gate["passed"] for gate in gates.values()),
        "same_scene_option_replay_passed": True,
        "physical_safety_validated": False,
    }
    write_json(output / "report.json", report)
    artifact_hashes = {}
    for path in sorted(output.iterdir()):
        with path.open("rb") as handle:
            artifact_hashes[path.name] = hashlib.file_digest(handle, "sha256").hexdigest()
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "protocol": protocol,
            "practice_protocol": practice,
            "evaluation_scenes": scenes,
            "input_sha256": {
                name: hashlib.sha256(path.read_bytes()).hexdigest()
                for name, path in (
                    ("discovery.toml", protocol_path),
                    ("reaching.toml", practice_path),
                    ("goals.json", goals_path),
                )
            },
            "source_sha256": {
                name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                for name in (
                    "discovery.py",
                    "reaching.py",
                    "competence.py",
                    "goals.py",
                    "dataset.py",
                    "experiment.py",
                    "policies.py",
                    "sim.py",
                )
            },
            "artifacts_sha256": artifact_hashes,
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=Path("experiments/discovery.toml"))
    parser.add_argument("--practice", type=Path, default=Path("experiments/reaching.toml"))
    parser.add_argument(
        "--goals", type=Path, default=Path("experiments/session-06-goals/goals.json")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.protocol, args.practice, args.goals, args.output)["means"])


if __name__ == "__main__":
    main()
