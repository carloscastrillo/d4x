"""Fit a frozen one-step sensor-dynamics baseline without evaluation leakage."""

import argparse
import hashlib
import platform
import statistics
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from d4x.dataset import content_fingerprint, strict_json, verify
from d4x.experiment import write_json

Array = NDArray[np.float64]


@dataclass
class Samples:
    ranges: Array
    actions: Array
    targets: Array
    scenes: list[str]
    policies: list[str]
    past: Array | None = None


def load_split(
    directory: Path, split: str, sensor_range: float, *, history: bool = False
) -> Samples:
    with (directory / f"{split}.jsonl").open(encoding="utf-8") as handle:
        rows = [strict_json(line) for line in handle]
    past = None
    if history:
        previous: dict[str, Any] = {}
        matched, predecessors = [], []
        for row in rows:
            prior = previous.get(row["episode_id"])
            if prior is not None:
                if (
                    prior["scene_id"] != row["scene_id"]
                    or prior["step"] + 1 != row["step"]
                    or prior["terminated"]
                    or prior["truncated"]
                ):
                    raise ValueError("History crosses an episode boundary or broken chain")
                matched.append(row)
                predecessors.append(prior)
            elif row["step"] != 1:
                raise ValueError("History episode must begin at step 1")
            previous[row["episode_id"]] = row
        if not matched:
            raise ValueError("No transitions with a preceding observation/action")
        rows = matched
        past = np.column_stack(
            (
                np.array([r["observation"]["ranges_m"] for r in predecessors]) / sensor_range,
                np.array([r["action_executed"] for r in predecessors], dtype=np.float64),
            )
        )
    return Samples(
        np.array([r["observation"]["ranges_m"] for r in rows]) / sensor_range,
        np.array([r["action_executed"] for r in rows], dtype=np.float64),
        np.array([r["next_observation"]["ranges_m"] for r in rows]) / sensor_range,
        [r["scene_id"] for r in rows],
        [r["episode_id"].split(":")[0] for r in rows],
        past,
    )


def features(ranges: Array, actions: Array, with_actions: bool) -> Array:
    inputs = np.column_stack((ranges, actions)) if with_actions else ranges
    products = [
        inputs[:, i] * inputs[:, j]
        for i in range(inputs.shape[1])
        for j in range(i, inputs.shape[1])
    ]
    return np.column_stack((inputs, *products))


@dataclass
class RidgeModel:
    mean: Array
    scale: Array
    weights: Array
    with_actions: bool

    def delta(self, ranges: Array, actions: Array) -> Array:
        matrix = (features(ranges, actions, self.with_actions) - self.mean) / self.scale
        design = np.column_stack((np.ones(len(matrix)), matrix))
        return design @ self.weights

    def predict(self, samples: Samples) -> Array:
        return np.clip(samples.ranges + self.delta(samples.ranges, samples.actions), 0.0, 1.0)

    def export(self) -> dict[str, Any]:
        return {
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "weights": self.weights.tolist(),
            "with_actions": self.with_actions,
        }


def fit(samples: Samples, alpha: float, with_actions: bool) -> RidgeModel:
    if not np.isfinite(alpha) or alpha <= 0:
        raise ValueError("alpha must be finite and positive")
    matrix = features(samples.ranges, samples.actions, with_actions)
    mean, scale = matrix.mean(axis=0), matrix.std(axis=0)
    scale = np.where(scale < 1e-12, 1.0, scale)
    design = np.column_stack((np.ones(len(matrix)), (matrix - mean) / scale))
    penalty = np.eye(design.shape[1]) * alpha
    penalty[0, 0] = 0.0
    weights = np.linalg.solve(
        design.T @ design / len(design) + penalty,
        design.T @ (samples.targets - samples.ranges) / len(design),
    )
    return RidgeModel(mean, scale, weights, with_actions)


def scene_errors(
    samples: Samples, prediction: Array, policy: str | None = None
) -> dict[str, float]:
    errors = np.mean((samples.targets - prediction) ** 2, axis=1)
    return {
        scene: float(
            np.mean(
                [
                    error
                    for error, identity, name in zip(
                        errors, samples.scenes, samples.policies, strict=True
                    )
                    if identity == scene and (policy is None or name == policy)
                ]
            )
        )
        for scene in sorted(set(samples.scenes))
    }


def validate_alphas(alphas: Any) -> list[float]:
    if (
        not isinstance(alphas, list)
        or not alphas
        or any(type(a) not in (int, float) or not np.isfinite(a) or a <= 0 for a in alphas)
    ):
        raise ValueError("alphas must be finite positive numbers")
    return alphas


def run(directory: Path, protocol_path: Path, output: Path) -> dict[str, Any]:
    protocol = tomllib.loads(protocol_path.read_text(encoding="utf-8"))
    alphas = validate_alphas(protocol["alphas"])
    verify(directory)
    manifest_bytes = (directory / "dataset-manifest.json").read_bytes()
    digest = hashlib.sha256(manifest_bytes).hexdigest()
    content_digest = content_fingerprint(directory)
    if content_digest != protocol["dataset_content_sha256"]:
        raise ValueError("Dataset does not match the frozen content")
    config = tomllib.loads((directory / "dataset.toml").read_text(encoding="utf-8"))
    sensor_range = float(config["environment"]["range_m"])
    train = load_split(directory, "train", sensor_range)
    validation = load_split(directory, "validation", sensor_range)
    models: dict[str, RidgeModel] = {}
    selection: dict[str, Any] = {}
    for name, with_actions in (("ridge", True), ("no_action", False)):
        candidates = [fit(train, alpha, with_actions) for alpha in alphas]
        errors = [
            statistics.mean(scene_errors(validation, m.predict(validation)).values())
            for m in candidates
        ]
        best = min(range(len(alphas)), key=lambda i: errors[i])
        models[name] = candidates[best]
        selection[name] = {
            "alpha": alphas[best],
            "validation_scene_mse": errors,
            "model": candidates[best].export(),
        }
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "selection.json", selection)
    # Persist train-only fits and validation-only selection before loading numeric test features.
    test = load_split(directory, "test", sensor_range)
    predictions = {
        "persistence": test.ranges,
        **{name: model.predict(test) for name, model in models.items()},
    }
    report: dict[str, Any] = {
        "schema_version": 1,
        "dataset_manifest_sha256": digest,
        "dataset_content_sha256": content_digest,
        "models": {},
        "learning_claim": "one-step supervised prediction only",
    }
    for name, prediction in predictions.items():
        scores = scene_errors(test, prediction)
        report["models"][name] = {
            "scene_mse": scores,
            "mean_scene_mse": statistics.mean(scores.values()),
            "sample_sd": statistics.stdev(scores.values()),
            "policy_mse": {
                p: statistics.mean(scene_errors(test, prediction, p).values())
                for p in ("random", "heuristic")
            },
        }
    differences = [
        report["models"]["ridge"]["scene_mse"][s] - report["models"]["persistence"]["scene_mse"][s]
        for s in sorted(set(test.scenes))
    ]
    mean = statistics.mean(differences)
    half = (
        2.7764451051977987 * statistics.stdev(differences) / 5**0.5
        if len(differences) == 5
        else None
    )
    report["ridge_minus_persistence"] = {
        "differences": differences,
        "mean": mean,
        "descriptive_t95": [mean - half, mean + half] if half is not None else None,
    }
    write_json(output / "report.json", report)
    sources = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path(__file__).parent.glob("*.py"))
    }
    write_json(
        output / "manifest.json",
        {
            "schema_version": 1,
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
            "protocol": protocol,
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "source_sha256": sources,
            "dataset_manifest_sha256": digest,
            "dataset_content_sha256": content_digest,
            "artifacts_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=Path("experiments/dynamics.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.dataset, args.protocol, args.output)
    print({name: data["mean_scene_mse"] for name, data in report["models"].items()})


if __name__ == "__main__":
    main()
