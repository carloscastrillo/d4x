"""Generate supported latent goal candidates offline; do not infer reachability."""

import argparse
import hashlib
import math
import platform
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from d4x.dataset import OBSERVATION_KEYS, strict_json
from d4x.experiment import validate_seeds, write_json

Array = NDArray[np.float64]
STRATEGIES = ("farthest", "random", "repeated")


def validate_ranges(ranges: Array) -> None:
    if (
        ranges.ndim != 2
        or ranges.shape[1] != 3
        or len(ranges) == 0
        or not np.isfinite(ranges).all()
        or np.any((ranges < 0) | (ranges > 1))
    ):
        raise ValueError("Need finite nonempty normalized ranges of shape (N, 3) in [0, 1]")


@dataclass
class GoalSpace:
    center: Array
    basis: Array
    explained_variance_ratio: Array
    lower: Array
    upper: Array

    def encode(self, ranges: Array) -> Array:
        validate_ranges(ranges)
        return (ranges - self.center) @ self.basis.T

    def export(self) -> dict[str, Any]:
        return {
            "center": self.center.tolist(),
            "basis": self.basis.tolist(),
            "explained_variance_ratio": self.explained_variance_ratio.tolist(),
            "train_code_lower": self.lower.tolist(),
            "train_code_upper": self.upper.tolist(),
        }


def fit_goal_space(train: Array, dimensions: int) -> GoalSpace:
    """Fit an unwhitened PCA goal space using training sensor ranges only."""
    validate_ranges(train)
    if type(dimensions) is not int or not 1 <= dimensions <= min(len(train) - 1, 3):
        raise ValueError("Invalid latent dimension")
    center = train.mean(axis=0)
    centered = train - center
    if np.linalg.matrix_rank(centered) < dimensions:
        raise ValueError("Training ranges have insufficient rank for the latent dimension")
    _, singular, vectors = np.linalg.svd(centered, full_matrices=False)
    basis = vectors[:dimensions].copy()
    for vector in basis:
        if vector[np.argmax(np.abs(vector))] < 0:
            vector *= -1
    codes = centered @ basis.T
    explained = singular[:dimensions] ** 2 / np.sum(singular**2)
    return GoalSpace(center, basis, explained, codes.min(axis=0), codes.max(axis=0))


def select_goals(codes: Array, count: int, seed: int, strategy: str) -> NDArray[np.int64]:
    """Select only observed code rows, with independent seeded strategy controls."""
    if (
        codes.ndim != 2
        or codes.shape[1] == 0
        or not np.isfinite(codes).all()
        or type(count) is not int
        or not 1 <= count <= len(codes)
        or type(seed) is not int
        or not 0 <= seed < 2**32
        or strategy not in STRATEGIES
    ):
        raise ValueError("Invalid observed codes, count, seed or strategy")
    rng = np.random.default_rng(seed)
    if strategy == "random":
        return rng.choice(len(codes), count, replace=False)
    first = int(rng.integers(len(codes)))
    if strategy == "repeated":
        return np.full(count, first, dtype=np.int64)
    selected = np.empty(count, dtype=np.int64)
    nearest = np.full(len(codes), np.inf)
    index = first
    for step in range(count):
        selected[step] = index
        nearest = np.minimum(nearest, np.sum((codes - codes[index]) ** 2, axis=1))
        nearest[selected[: step + 1]] = -np.inf
        index = int(np.argmax(nearest))
    return selected


def nearest_distances(observations: Array, goals: Array) -> Array:
    """Calculate Euclidean distance to the nearest goal in the same latent space."""
    if (
        observations.ndim != 2
        or goals.ndim != 2
        or observations.shape[1] != goals.shape[1]
        or not len(observations)
        or not len(goals)
        or not np.isfinite(observations).all()
        or not np.isfinite(goals).all()
    ):
        raise ValueError("Need finite nonempty observation and goal code matrices")
    return np.sqrt(np.min(np.sum((observations[:, None] - goals) ** 2, axis=2), axis=1))


def coverage(distances: Array) -> dict[str, float]:
    return {
        "mean": float(distances.mean()),
        "p95": float(np.quantile(distances, 0.95)),
        "maximum": float(distances.max()),
    }


def goal_metrics(train_codes: Array, goal_codes: Array) -> dict[str, Any]:
    distances = nearest_distances(train_codes, goal_codes)
    pairs = np.linalg.norm(goal_codes[:, None] - goal_codes, axis=2)
    pairwise = pairs[np.triu_indices(len(goal_codes), k=1)]
    return {
        "unique_codes": len(np.unique(goal_codes, axis=0)),
        "mean_pairwise_distance": float(pairwise.mean()) if len(pairwise) else 0.0,
        "minimum_pairwise_distance": float(pairwise.min()) if len(pairwise) else 0.0,
        "maximum_support_distance": float(nearest_distances(goal_codes, train_codes).max()),
        "train_nearest_goal_distance": coverage(distances),
    }


def load_observations(
    directory: Path, split: str, scenes: dict[str, str], sensor_range: float
) -> tuple[Array, list[str]]:
    """Read current sensor observations and provenance, without opening test or audit data."""
    if split not in ("train", "validation"):
        raise ValueError("Only train and validation observations are allowed")
    ranges, groups = [], []
    with (directory / f"{split}.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = strict_json(line)
            if row["schema_version"] != 1 or row["split"] != split:
                raise ValueError("Observation split provenance mismatch")
            policy, seed = row["episode_id"].split(":")
            if policy not in ("random", "heuristic") or scenes.get(seed) != row["scene_id"]:
                raise ValueError("Observation scene provenance mismatch")
            observation = row["observation"]
            if set(observation) != OBSERVATION_KEYS:
                raise ValueError("Learner observation has unexpected fields")
            ranges.append(observation["ranges_m"])
            groups.append(row["scene_id"])
    normalized = np.asarray(ranges, dtype=np.float64) / sensor_range
    validate_ranges(normalized)
    return normalized, groups


def run(directory: Path, protocol_path: Path, output: Path) -> dict[str, Any]:
    """Freeze a TRAIN-only goal model and candidates before validation diagnostics."""
    protocol = tomllib.loads(protocol_path.read_text(encoding="utf-8"))
    if set(protocol) != {
        "dimensions",
        "goal_count",
        "seeds",
        "minimum_train_p95_reduction",
        "input_sha256",
        "scenes",
    }:
        raise ValueError("Unexpected goal protocol fields")
    seeds = validate_seeds(protocol["seeds"])
    margin = protocol["minimum_train_p95_reduction"]
    if isinstance(margin, bool) or not isinstance(margin, (int, float)) or not 0 < margin < 1:
        raise ValueError("Need a coverage reduction margin between zero and one")
    names = {"dataset.toml", "train.jsonl", "validation.jsonl"}
    if set(protocol["input_sha256"]) != names or set(protocol["scenes"]) != {"train", "validation"}:
        raise ValueError("Pin exactly config, train and validation inputs")
    for name in sorted(names):
        if (
            hashlib.sha256((directory / name).read_bytes()).hexdigest()
            != protocol["input_sha256"][name]
        ):
            raise ValueError(f"Input checksum mismatch: {name}")
    manifest_path = directory / "dataset-manifest.json"
    manifest = strict_json(manifest_path.read_text(encoding="utf-8"))
    scene_sets: list[set[str]] = []
    for split in ("train", "validation"):
        expected = validate_seeds(protocol["scenes"][split])
        scenes = manifest["scenes"][split]
        if manifest["splits"][split] != expected or set(scenes) != {str(s) for s in expected}:
            raise ValueError("Dataset scene seeds do not match protocol")
        scene_sets.append(set(scenes.values()))
        if len(scene_sets[-1]) != len(expected):
            raise ValueError("Duplicate scene identities")
    if scene_sets[0] & scene_sets[1]:
        raise ValueError("Training and validation scenes overlap")
    config = tomllib.loads((directory / "dataset.toml").read_text(encoding="utf-8"))
    sensor_range = config["environment"]["range_m"]
    if (
        not isinstance(sensor_range, (float, int))
        or not math.isfinite(sensor_range)
        or sensor_range <= 0
    ):
        raise ValueError("Need a positive finite sensor range")
    train, _ = load_observations(directory, "train", manifest["scenes"]["train"], sensor_range)
    model = fit_goal_space(train, protocol["dimensions"])
    train_codes = model.encode(train)
    goals: dict[str, Any] = {}
    metrics: dict[str, Any] = {}
    for strategy in STRATEGIES:
        goals[strategy], metrics[strategy] = {}, {}
        for seed in seeds:
            selected = select_goals(train_codes, protocol["goal_count"], seed, strategy)
            codes = train_codes[selected]
            goals[strategy][str(seed)] = {
                "train_row_indices": selected.tolist(),
                "codes": codes.tolist(),
                "observed_normalized_ranges": train[selected].tolist(),
            }
            metrics[strategy][str(seed)] = goal_metrics(train_codes, codes)
            metrics[strategy][str(seed)]["observed_examples_in_sensor_bounds_fraction"] = 1.0
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "goal-space.json", model.export())
    write_json(output / "goals.json", goals)
    validation, validation_scenes = load_observations(
        directory, "validation", manifest["scenes"]["validation"], sensor_range
    )
    for split, values in (("train", train), ("validation", validation)):
        if len(values) != manifest["counts"][split]["transitions"]:
            raise ValueError("Observation count does not match dataset manifest")
    validation_codes = model.encode(validation)
    for strategy in STRATEGIES:
        for seed in seeds:
            distances = nearest_distances(
                validation_codes, np.array(goals[strategy][str(seed)]["codes"])
            )
            entry = metrics[strategy][str(seed)]
            entry["validation_nearest_goal_distance"] = coverage(distances)
            entry["validation_scene_nearest_goal_distance"] = {
                scene: coverage(distances[np.array(validation_scenes) == scene])
                for scene in sorted(set(validation_scenes))
            }
    averages = {
        strategy: {
            "train_p95_nearest_goal_distance": float(
                np.mean(
                    [
                        metrics[strategy][str(seed)]["train_nearest_goal_distance"]["p95"]
                        for seed in seeds
                    ]
                )
            ),
            "minimum_pairwise_distance": float(
                np.mean(
                    [metrics[strategy][str(seed)]["minimum_pairwise_distance"] for seed in seeds]
                )
            ),
        }
        for strategy in STRATEGIES
    }
    farthest, random = averages["farthest"], averages["random"]
    checks = {
        "farthest_unique_and_supported": all(
            entry["unique_codes"] == protocol["goal_count"]
            and entry["maximum_support_distance"] == 0
            for entry in metrics["farthest"].values()
        ),
        "repeated_control_collapses": all(
            entry["unique_codes"] == 1 and entry["mean_pairwise_distance"] == 0
            for entry in metrics["repeated"].values()
        ),
        "train_p95_coverage_reduction": (
            random["train_p95_nearest_goal_distance"] > 0
            and farthest["train_p95_nearest_goal_distance"]
            <= (1 - margin) * random["train_p95_nearest_goal_distance"]
        ),
        "minimum_separation_above_random": (
            farthest["minimum_pairwise_distance"] > random["minimum_pairwise_distance"]
        ),
    }
    report = {
        "schema_version": 1,
        "observation_counts": {"train": len(train), "validation": len(validation)},
        "reconstruction_mse": {
            split: float(np.mean((model.encode(values) @ model.basis + model.center - values) ** 2))
            for split, values in (("train", train), ("validation", validation))
        },
        "strategies": metrics,
        "seed_means": averages,
        "limited_research_gate": {"checks": checks, "passed": all(checks.values())},
        "reachability_or_competence_evaluated": False,
    }
    write_json(output / "report.json", report)
    source_names = (
        "__init__.py",
        "goals.py",
        "dataset.py",
        "experiment.py",
        "sim.py",
        "policies.py",
    )
    write_json(
        output / "manifest.json",
        {
            "schema_version": 1,
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
            "protocol": protocol,
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "input_sha256": protocol["input_sha256"],
            "dataset_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "source_sha256": {
                name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                for name in source_names
            },
            "artifacts_sha256": {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(output.iterdir())
            },
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=Path("experiments/goals.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.dataset, args.protocol, args.output)
    print(report["limited_research_gate"])


if __name__ == "__main__":
    main()
