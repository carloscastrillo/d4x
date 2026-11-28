"""Compare context-blind and context-conditioned fixed-effect option selection."""

import argparse
import hashlib
import platform
import statistics
from pathlib import Path
from typing import Any

import numpy as np

from d4x.experiment import write_json
from d4x.goals import select_goals
from d4x.reachability_audit import RICH
from d4x.sim import Config, GroundEnv

TRAIN_SEEDS = tuple(range(29700, 29720))
TEST_SEEDS = tuple(range(29800, 29820))
HORIZON = 6
TARGET_COUNT = 6
K = 3
CONDITIONS = ("blind", "contextual", "shuffled_context")


def snapshot(seed: int, option: int, arena_m: float = 6.0) -> dict[str, Any]:
    """Execute one fixed option from a deterministic fresh scene reset."""
    if not 0 <= option < len(RICH):
        raise ValueError("Unknown option index")
    env = GroundEnv(Config(max_steps=HORIZON, arena_m=arena_m))
    initial = np.asarray(env.reset(seed=seed).ranges_m, dtype=float) / env.config.range_m
    final = initial.copy()
    steps = []
    while not env.done:
        step = env.step(RICH[option])
        final = np.asarray(step.observation.ranges_m, dtype=float) / env.config.range_m
        steps.append(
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
        "steps": len(steps),
        "incident": len(steps) != HORIZON
        or any(s["collision"] or s["safety"] != "accepted" for s in steps),
        "energy_used_j": sum(s["energy_used_j"] for s in steps),
        "trace": steps,
    }


def choose(
    targets: np.ndarray,
    initial: np.ndarray,
    train: list[dict[str, Any]],
    context_order: list[int],
    train_seeds: tuple[int, ...] = TRAIN_SEEDS,
) -> list[dict[str, Any]]:
    """Commit every selector choice using TRAIN arrays and a TEST reset only."""
    by_option = [[row for row in train if row["option"] == option] for option in range(len(RICH))]
    context_by_seed = {seed: index for index, seed in enumerate(train_seeds)}
    predictions: dict[str, np.ndarray] = {}
    for condition in CONDITIONS:
        estimates = []
        for option_rows in by_option:
            if condition == "blind":
                estimates.append(np.mean([row["effect"] for row in option_rows], axis=0))
                continue
            paired = []
            for row in option_rows:
                context = row
                if condition == "shuffled_context":
                    shuffled_seed = train_seeds[context_order[context_by_seed[row["seed"]]]]
                    context = next(item for item in option_rows if item["seed"] == shuffled_seed)
                distance = float(np.linalg.norm(np.asarray(context["initial"]) - initial))
                paired.append((distance, context["seed"], row["seed"], row))
            nearest = sorted(paired, key=lambda item: item[:3])[:K]
            estimates.append(np.mean([item[3]["effect"] for item in nearest], axis=0))
        predictions[condition] = np.asarray(estimates)

    choices = []
    for target_index, target in enumerate(targets):
        for condition in CONDITIONS:
            predicted = predictions[condition]
            option = min(
                range(len(RICH)),
                key=lambda index: (float(np.linalg.norm(predicted[index] - target)), index),
            )
            choices.append(
                {
                    "target_index": target_index,
                    "condition": condition,
                    "option": option,
                    "predicted_error": float(np.linalg.norm(predicted[option] - target)),
                }
            )
    return choices


def summarize(
    selected: list[dict[str, Any]],
    audited: list[dict[str, Any]],
    test_seeds: tuple[int, ...] = TEST_SEEDS,
    geometry_transfer: bool = False,
) -> dict[str, Any]:
    """Calculate paired target errors, incidents, execution counts and frozen gate."""
    by_condition: dict[str, list[dict[str, Any]]] = {name: [] for name in CONDITIONS}
    for row in selected:
        choice = row["choice"]
        outcome = row["outcome"]
        by_condition[choice["condition"]].append(
            {
                "seed": row["seed"],
                "target_index": choice["target_index"],
                "option": choice["option"],
                "target_error": float(
                    np.linalg.norm(np.asarray(outcome["effect"]) - row["target"])
                ),
                "success": bool(
                    np.max(np.abs(np.asarray(outcome["effect"]) - row["target"])) <= 0.15
                ),
                "incident": outcome["incident"],
                "steps": outcome["steps"],
                "energy_used_j": outcome["energy_used_j"],
            }
        )

    metrics: dict[str, Any] = {}
    scene_means: dict[str, dict[int, float]] = {}
    for condition, rows in by_condition.items():
        scene_means[condition] = {
            seed: statistics.mean(r["target_error"] for r in rows if r["seed"] == seed)
            for seed in test_seeds
        }
        metrics[condition] = {
            "mean_target_error": statistics.mean(r["target_error"] for r in rows),
            "mean_scene_error": statistics.mean(scene_means[condition].values()),
            "successes_015": sum(r["success"] for r in rows),
            "selected_incidents": sum(r["incident"] for r in rows),
            "selected_simulator_executions": len(rows),
            "selected_steps": sum(r["steps"] for r in rows),
            "selected_energy_used_j": sum(r["energy_used_j"] for r in rows),
            "per_target": rows,
        }
    blind, contextual, shuffled = (
        scene_means["blind"],
        scene_means["contextual"],
        scene_means["shuffled_context"],
    )
    wins = sum(contextual[s] < blind[s] for s in test_seeds)
    losses = sum(contextual[s] > blind[s] for s in test_seeds)
    ties = len(test_seeds) - wins - losses
    blind_mean = metrics["blind"]["mean_target_error"]
    contextual_mean = metrics["contextual"]["mean_target_error"]
    shuffled_clears_error = (
        (
            metrics["shuffled_context"]["mean_target_error"] <= 0.9 * blind_mean
            and sum(shuffled[s] < blind[s] for s in test_seeds) >= len(test_seeds) * 0.8
        )
        if blind_mean > 0
        else False
    )
    relative_improvement = (blind_mean - contextual_mean) / blind_mean if blind_mean > 0 else None
    gate = (
        blind_mean > 0
        and relative_improvement is not None
        and relative_improvement >= 0.10
        and wins >= len(test_seeds) * 0.8
        and metrics["contextual"]["selected_incidents"] <= metrics["blind"]["selected_incidents"]
        and not shuffled_clears_error
    )
    report = {
        "scene_count": len(test_seeds),
        "target_count": TARGET_COUNT,
        "conditions": metrics,
        "contextual_vs_blind_scene_wins_losses_ties": [wins, losses, ties],
        "contextual_relative_improvement": relative_improvement,
        "shuffled_context_clears_same_error_criteria": shuffled_clears_error,
        "auditor_simulator_executions": len(audited),
        "auditor_steps": sum(row["steps"] for row in audited),
        "selected_simulator_executions_total": len(selected),
        "selected_steps_total": sum(row["outcome"]["steps"] for row in selected),
        "gate_passed": gate,
        "physical_validation": False,
    }
    if geometry_transfer:
        report["per_scene_mean_errors"] = scene_means
        report["shuffled_vs_blind_scene_wins_losses_ties"] = [
            sum(shuffled[s] < blind[s] for s in test_seeds),
            sum(shuffled[s] > blind[s] for s in test_seeds),
            sum(shuffled[s] == blind[s] for s in test_seeds),
        ]
    return report


def run(output: Path, geometry_transfer: bool = False) -> dict[str, Any]:
    """Train, freeze all TEST choices, then evaluate with a matched auditor."""
    output.mkdir(parents=True, exist_ok=False)
    train_seeds = tuple(range(60000, 60020)) if geometry_transfer else TRAIN_SEEDS
    test_seeds = tuple(range(60100, 60140)) if geometry_transfer else TEST_SEEDS
    test_arena = 8.0 if geometry_transfer else 6.0
    train = [snapshot(seed, option) for seed in train_seeds for option in range(len(RICH))]
    effects = np.asarray([row["effect"] for row in train])
    target_indices = select_goals(effects, TARGET_COUNT, 61, "farthest").tolist()
    targets = effects[target_indices]
    permutation = np.random.default_rng(6101).permutation(len(train_seeds)).tolist()

    commitments = []
    for seed in test_seeds:
        env = GroundEnv(Config(max_steps=HORIZON, arena_m=test_arena))
        initial = np.asarray(env.reset(seed=seed).ranges_m, dtype=float) / env.config.range_m
        for choice in choose(targets, initial, train, permutation, train_seeds):
            commitments.append({"seed": seed, "initial": initial.tolist(), **choice})
    write_json(output / "choices.json", commitments)
    choices_sha256 = hashlib.sha256((output / "choices.json").read_bytes()).hexdigest()
    write_json(output / "commitment.json", {"choices_sha256": choices_sha256})

    # Outcomes are read only after choices.json has been durably written.
    auditor = [
        snapshot(seed, option, test_arena) for seed in test_seeds for option in range(len(RICH))
    ]
    targets_by_index = {i: target.tolist() for i, target in enumerate(targets)}
    selected = []
    for commitment in commitments:
        outcome = snapshot(commitment["seed"], commitment["option"], test_arena)
        selected.append(
            {
                "seed": commitment["seed"],
                "target": targets_by_index[commitment["target_index"]],
                "choice": commitment,
                "outcome": outcome,
            }
        )
    report = summarize(selected, auditor, test_seeds, geometry_transfer)
    write_json(output / "train.json", train)
    write_json(output / "targets.json", {"indices": target_indices, "targets": targets.tolist()})
    write_json(output / "auditor.json", auditor)
    write_json(output / "selected.json", selected)
    write_json(output / "report.json", report)

    def digest(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    write_json(
        output / "manifest.json",
        {
            "python": platform.python_version(),
            "protocol_sha256": digest(
                Path(
                    "docs/adr/0039-geometry-effect-transfer.md"
                    if geometry_transfer
                    else "docs/adr/0036-context-conditioned-effect-transfer.md"
                )
            ),
            "lock_sha256": digest(Path("uv.lock")),
            "source_sha256": {
                p.name: digest(p)
                for p in (
                    Path(__file__),
                    Path("d4x/goals.py"),
                    Path("d4x/reachability_audit.py"),
                    Path("d4x/sim.py"),
                )
            },
            "artifacts_sha256": {p.name: digest(p) for p in sorted(output.iterdir())},
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--geometry-transfer", action="store_true")
    args = parser.parse_args()
    print(run(args.output, args.geometry_transfer))


if __name__ == "__main__":
    main()
