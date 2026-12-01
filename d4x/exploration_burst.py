"""Calibrate Gaussian motor exploration against held-out sensory response."""

import argparse
import hashlib
import platform
import random
import statistics
from dataclasses import asdict
from pathlib import Path
from typing import Any, TextIO

import numpy as np

from d4x.experiment import write_json
from d4x.exploration import choose_intensity, perturb, read_protocol
from d4x.reaching import InverseMemory, error, log_row, train
from d4x.sim import Action, Config, GroundEnv


def execute_schedule(base: Action, changed: Action, duration: int, scene: int) -> dict[str, Any]:
    """Execute a fixed 20-tick schedule through the unchanged supervisor."""
    env = GroundEnv(Config(max_steps=20))
    initial = np.asarray(env.reset(seed=scene).ranges_m) / env.config.range_m
    final = initial
    trace: list[dict[str, Any]] = []
    while not env.done:
        step = env.step(changed if len(trace) < duration else base)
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


def trial(
    memory: InverseMemory,
    goals: list[list[float]],
    source: str,
    seed: int,
    scene: int,
    intensities: dict[str, tuple[float, int]],
    handle: TextIO,
) -> dict[str, dict[str, Any]]:
    """Execute independent paired schedules with common query and noise."""
    if not memory.frozen or "zero" in intensities:
        raise ValueError("Need a frozen memory and reserved zero control")
    rng = random.Random(f"d4x-exploration-query-v1:{source}:{seed}:{scene}")
    goal = rng.randrange(len(goals))
    noise = (rng.gauss(0, 1), rng.gauss(0, 1))
    env = GroundEnv()
    initial = [value / env.config.range_m for value in env.reset(seed=scene).ranges_m]
    base = memory.query(initial, goals[goal])
    baseline = execute_schedule(base, base, 0, scene)
    results = {}
    for name, (sigma, duration) in {"zero": (0.0, 0), **intensities}.items():
        parameters = perturb(base, noise, sigma)
        result = baseline if name == "zero" else execute_schedule(base, parameters, duration, scene)
        baseline_trace = baseline["trace"]
        row = {
            "source": source,
            "seed": seed,
            "scene": scene,
            "goal": goal,
            "policy": name,
            "sigma": sigma,
            "duration": duration,
            "noise": noise,
            "base_parameters": base,
            "parameters": parameters,
            "motor_changed": parameters != base and duration > 0,
            "motor_clipped": any(abs(base[i] + sigma * noise[i]) > 1 for i in (0, 1)),
            "proposed_changed_ticks": sum(
                a["proposed"] != b["proposed"]
                for a, b in zip(result["trace"], baseline_trace, strict=True)
            ),
            "applied_changed_ticks": sum(
                a["executed"] != b["executed"]
                for a, b in zip(result["trace"], baseline_trace, strict=True)
            ),
            "response": error(result["final_ranges"], baseline["final_ranges"]),
            "goal_error": error(result["final_ranges"], goals[goal]),
            **result,
        }
        log_row(handle, row)
        results[name] = row
    return results


def run(protocol_path: Path, practice_path: Path, goals_path: Path, output: Path) -> dict[str, Any]:
    protocol, practice, goals = read_protocol(protocol_path, practice_path, goals_path)
    if (set(protocol["calibration_scenes"]) | set(protocol["evaluation_scenes"])) & set(
        range(28400, 28440)
    ):
        raise ValueError("Scenes overlap reserved TRA-57 block")
    output.mkdir(parents=True, exist_ok=False)
    memories: dict[str, dict[int, InverseMemory]] = {
        source: {} for source in ("progress", "uniform")
    }
    with (output / "training.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for source, seeds in memories.items():
            for seed in practice["seeds"]:
                memory, _ = train(practice, goals, seed, source, handle)
                seeds[seed] = memory
                write_json(output / f"model-{source}-{seed}.json", memory.export())
    calibrated: dict[str, Any] = {}
    with (output / "calibration-executions.jsonl").open(
        "w", encoding="utf-8", newline="\n"
    ) as handle:
        for source, seeds in memories.items():
            calibrated[source] = {}
            for seed, memory in seeds.items():
                scores: dict[float, dict[str, float]] = {sigma: {} for sigma in protocol["sigmas"]}
                for scene in protocol["calibration_scenes"]:
                    trial_rows = trial(
                        memory,
                        goals,
                        source,
                        seed,
                        scene,
                        {str(sigma): (sigma, 2) for sigma in protocol["sigmas"]},
                        handle,
                    )
                    for sigma in scores:
                        scores[sigma][str(scene)] = trial_rows[str(sigma)]["response"]
                calibrated[source][str(seed)] = {
                    **choose_intensity(
                        scores, protocol["miscoverage"], protocol["response_tolerance"]
                    ),
                    "scores": {str(sigma): values for sigma, values in scores.items()},
                }
    # Calibration for every model is saved before the first evaluation execution.
    write_json(output / "calibration.json", calibrated)
    results: dict[str, Any] = {}
    with (output / "evaluation.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for source, seeds in memories.items():
            results[source] = {}
            for seed, memory in seeds.items():
                selected = calibrated[source][str(seed)]
                per_scene = {
                    str(scene): trial(
                        memory,
                        goals,
                        source,
                        seed,
                        scene,
                        {
                            "calibrated": (selected["sigma"], 2),
                            "matched_full": (selected["sigma"], 20),
                            "fixed": (0.2, 20),
                        },
                        handle,
                    )
                    for scene in protocol["evaluation_scenes"]
                }
                results[source][str(seed)] = {}
                for name in ("zero", "calibrated", "matched_full", "fixed"):
                    rows = [policies[name] for policies in per_scene.values()]
                    results[source][str(seed)][name] = {
                        "sigma": rows[0]["sigma"],
                        "tolerance_coverage": statistics.mean(
                            row["response"] <= protocol["response_tolerance"] for row in rows
                        ),
                        "selected_radius_coverage": statistics.mean(
                            row["response"] <= selected["radius"] for row in rows
                        )
                        if name == "calibrated"
                        else None,
                        "mean_response": statistics.mean(row["response"] for row in rows),
                        "max_response": max(row["response"] for row in rows),
                        "motor_change_fraction": statistics.mean(
                            row["motor_changed"] for row in rows
                        ),
                        "proposed_changed_ticks": sum(
                            row["proposed_changed_ticks"] for row in rows
                        ),
                        "applied_changed_ticks": sum(row["applied_changed_ticks"] for row in rows),
                        "motor_clip_fraction": statistics.mean(
                            row["motor_clipped"] for row in rows
                        ),
                        "mean_goal_error": statistics.mean(row["goal_error"] for row in rows),
                        "steps": sum(row["steps"] for row in rows),
                        "collision_steps": sum(row["collision_steps"] for row in rows),
                        "energy_used_j": sum(row["energy_used_j"] for row in rows),
                        "scene_responses": {str(row["scene"]): row["response"] for row in rows},
                    }
    means, gates = {}, {}
    for source, seeds in results.items():
        means[source] = {
            name: {
                metric: statistics.mean(seed[name][metric] for seed in seeds.values())
                for metric in (
                    "tolerance_coverage",
                    "mean_response",
                    "motor_change_fraction",
                    "motor_clip_fraction",
                    "mean_goal_error",
                    "steps",
                    "collision_steps",
                    "energy_used_j",
                )
            }
            for name in ("zero", "calibrated", "matched_full", "fixed")
        }
        active = sum(row["active"] for row in calibrated[source].values())
        gates[source] = {
            "active_training_seeds": active,
            "passed": active >= protocol["minimum_active_seeds"]
            and means[source]["calibrated"]["tolerance_coverage"] >= 1 - protocol["miscoverage"]
            and sum(seed["calibrated"]["collision_steps"] for seed in seeds.values()) == 0,
        }
    report = {
        "calibrated": calibrated,
        "results": results,
        "means": means,
        "gates": gates,
        "gate_passed": all(gate["passed"] for gate in gates.values()),
        "physical_safety_validated": False,
        "learning_benefit_validated": False,
    }
    write_json(output / "report.json", report)
    hashes = {}
    for path in sorted(output.iterdir()):
        with path.open("rb") as handle:
            hashes[path.name] = hashlib.file_digest(handle, "sha256").hexdigest()
    scenes: dict[str, Any] = {}
    for split in ("calibration_scenes", "evaluation_scenes"):
        scenes[split] = {}
        for scene in protocol[split]:
            env = GroundEnv()
            env.reset(seed=scene)
            scenes[split][str(scene)] = {
                "theta": env.theta,
                "obstacles": [asdict(o) for o in env.obstacles],
            }
    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "protocol": protocol,
            "practice_protocol": practice,
            "scenes": scenes,
            "input_sha256": {
                name: hashlib.sha256(path.read_bytes()).hexdigest()
                for name, path in (
                    ("exploration.toml", protocol_path),
                    ("reaching.toml", practice_path),
                    ("goals.json", goals_path),
                )
            },
            "source_sha256": {
                name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                for name in (
                    "exploration_burst.py",
                    "exploration.py",
                    "calibration.py",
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
            "artifacts_sha256": hashes,
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=Path("experiments/exploration-burst.toml"))
    parser.add_argument("--practice", type=Path, default=Path("experiments/reaching.toml"))
    parser.add_argument(
        "--goals", type=Path, default=Path("experiments/session-06-goals/goals.json")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.protocol, args.practice, args.goals, args.output)["means"])


if __name__ == "__main__":
    main()
