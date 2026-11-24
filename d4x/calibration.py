"""Evaluate frozen point predictors and scene-block uncertainty on fresh scenes."""

import argparse
import hashlib
import math
import platform
import statistics
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from d4x.dataset import content_fingerprint, strict_json, verify
from d4x.dynamics import Array, RidgeModel, Samples, fit, load_split, scene_errors, validate_alphas
from d4x.experiment import write_json


@dataclass
class LatentModel:
    center: Array
    basis: Array
    dynamics: RidgeModel

    def predict(self, samples: Samples) -> Array:
        latent = (samples.ranges - self.center) @ self.basis.T
        future = latent + self.dynamics.delta(latent, samples.actions)
        return np.clip(future @ self.basis + self.center, 0.0, 1.0)

    def export(self) -> dict[str, Any]:
        return {
            "center": self.center.tolist(),
            "basis": self.basis.tolist(),
            "dynamics": self.dynamics.export(),
        }


def history_inputs(samples: Samples, mode: str) -> Samples:
    if mode == "current":
        return samples
    if mode == "history":
        if samples.past is None:
            raise ValueError("History predictor requires preceding observation/action")
        past = samples.past
    elif mode == "duplicate_current":
        past = np.column_stack((samples.ranges, samples.actions))
    else:
        raise ValueError("Unknown history input mode")
    return Samples(
        samples.ranges,
        np.column_stack((samples.actions, past)),
        samples.targets,
        samples.scenes,
        samples.policies,
    )


@dataclass
class HistoryModel:
    mode: str
    dynamics: RidgeModel

    def predict(self, samples: Samples) -> Array:
        return self.dynamics.predict(history_inputs(samples, self.mode))

    def export(self) -> dict[str, Any]:
        return {"mode": self.mode, "dynamics": self.dynamics.export()}


def fit_latent(train: Samples, dimensions: int, alpha: float) -> LatentModel:
    if type(dimensions) is not int or not 1 <= dimensions <= min(train.ranges.shape):
        raise ValueError("Invalid latent dimension")
    center = train.ranges.mean(axis=0)
    _, _, vectors = np.linalg.svd(train.ranges - center, full_matrices=False)
    basis = vectors[:dimensions].copy()
    # Canonicalize arbitrary SVD signs for stable model artifacts on the same platform.
    for vector in basis:
        if vector[np.argmax(np.abs(vector))] < 0:
            vector *= -1
    latent = Samples(
        (train.ranges - center) @ basis.T,
        train.actions,
        (train.targets - center) @ basis.T,
        train.scenes,
        train.policies,
    )
    return LatentModel(center, basis, fit(latent, alpha, True))


def scene_max_errors(samples: Samples, prediction: Array) -> dict[str, float]:
    errors = np.max(np.abs(samples.targets - prediction), axis=1)
    return {
        scene: max(
            float(error)
            for error, identity in zip(errors, samples.scenes, strict=True)
            if identity == scene
        )
        for scene in sorted(set(samples.scenes))
    }


def conformal_radius(scores: dict[str, float], miscoverage: float) -> float:
    if (
        not 0 < miscoverage < 1
        or not scores
        or any(not np.isfinite(value) or value < 0 for value in scores.values())
    ):
        raise ValueError("Need finite nonnegative scene scores and 0 < miscoverage < 1")
    rank = math.ceil((len(scores) + 1) * (1 - miscoverage))
    if rank > len(scores):
        raise ValueError("Too few calibration scenes for a finite conformal radius")
    return float(np.sort(list(scores.values()))[rank - 1])


def interval_metrics(samples: Samples, prediction: Array, radius: float) -> dict[str, Any]:
    if not np.isfinite(radius) or radius < 0:
        raise ValueError("Radius must be finite and nonnegative")
    lower = np.maximum(0.0, np.nextafter(prediction - radius, -np.inf))
    upper = np.minimum(1.0, np.nextafter(prediction + radius, np.inf))
    covered = np.all((samples.targets >= lower) & (samples.targets <= upper), axis=1)
    scene_covered = {
        scene: all(
            bool(value)
            for value, identity in zip(covered, samples.scenes, strict=True)
            if identity == scene
        )
        for scene in sorted(set(samples.scenes))
    }
    return {
        "scene_covered": scene_covered,
        "scene_coverage": statistics.mean(scene_covered.values()),
        "simultaneous_transition_coverage": float(np.mean(covered)),
        "mean_width": float(np.mean(upper - lower)),
    }


def run(
    original: Path, fresh: Path, selection_path: Path, protocol_path: Path, output: Path
) -> dict[str, Any]:
    protocol = tomllib.loads(protocol_path.read_text(encoding="utf-8"))
    alphas = validate_alphas(protocol["alphas"])
    history_steps = protocol.get("history_steps", 0)
    if type(history_steps) is not int or history_steps not in (0, 1):
        raise ValueError("Only zero or one preceding transition is supported")
    dimensions = protocol["latent_dimensions"]
    if (
        not isinstance(dimensions, list)
        or any(type(d) is not int or not 1 <= d <= 3 for d in dimensions)
        or len(set(dimensions)) != len(dimensions)
        or bool(dimensions) == bool(history_steps)
    ):
        raise ValueError("Choose distinct latent dimensions 1 to 3 or the history comparison")
    if history_steps and (
        not 0 < protocol["min_relative_mse_reduction"] < 1
        or not 0 < protocol["min_improved_scene_fraction"] <= 1
    ):
        raise ValueError("Invalid history evidence thresholds")
    alpha, width_gate = protocol["miscoverage"], protocol["max_mean_interval_width"]
    if not 0 < alpha < 1 or not 0 < width_gate <= 1:
        raise ValueError("Invalid miscoverage or width gate")
    old_manifest, new_manifest = verify(original), verify(fresh)
    if content_fingerprint(original) != protocol["original_content_sha256"]:
        raise ValueError("Original dataset content does not match frozen identity")
    selection_bytes = selection_path.read_bytes()
    if hashlib.sha256(selection_bytes).hexdigest() != protocol["selection_sha256"]:
        raise ValueError("Frozen point-model artifact mismatch")
    old_config = tomllib.loads((original / "dataset.toml").read_text(encoding="utf-8"))
    new_config = tomllib.loads((fresh / "dataset.toml").read_text(encoding="utf-8"))
    if (
        old_config["environment"] != new_config["environment"]
        or old_manifest["files"]["train.jsonl"] != new_manifest["files"]["train.jsonl"]
    ):
        raise ValueError("Environment or original training records changed")
    for split, prefix in (("validation", "calibration"), ("test", "evaluation")):
        start, count = protocol[f"{prefix}_seed_start"], protocol[f"{prefix}_scene_count"]
        if type(start) is not int or type(count) is not int or start < 0 or count < 5:
            raise ValueError("Invalid scene seed range")
        if new_manifest["splits"][split] != list(range(start, start + count)):
            raise ValueError("Fresh dataset seed ranges do not match frozen protocol")
    # Reject insufficient calibration units before fitting or writing any output.
    conformal_radius({str(s): 0.0 for s in new_manifest["splits"]["validation"]}, alpha)
    old_seeds = {s for group in old_manifest["splits"].values() for s in group}
    old_scenes = {s for group in old_manifest["scenes"].values() for s in group.values()}
    if history_steps:
        excluded_bytes = Path(protocol["excluded_manifest"]).read_bytes()
        if hashlib.sha256(excluded_bytes).hexdigest() != protocol["excluded_manifest_sha256"]:
            raise ValueError("Excluded-scene manifest identity mismatch")
        excluded = strict_json(excluded_bytes.decode("utf-8"))
        old_seeds.update(s for group in excluded["splits"].values() for s in group)
        old_scenes.update(s for group in excluded["scenes"].values() for s in group.values())
    for split in ("validation", "test"):
        if old_seeds.intersection(new_manifest["splits"][split]) or old_scenes.intersection(
            new_manifest["scenes"][split].values()
        ):
            raise ValueError("Calibration/evaluation overlaps original or excluded scenes")
    sensor_range = float(old_config["environment"]["range_m"])
    train = load_split(original, "train", sensor_range, history=bool(history_steps))
    validation = load_split(original, "validation", sensor_range, history=bool(history_steps))
    saved = strict_json(selection_bytes.decode("utf-8"))
    predictors: dict[str, Callable[[Samples], Array]] = {
        "persistence": lambda samples: samples.ranges
    }
    selected: dict[str, Any] = {}
    for name in ("ridge", "no_action"):
        values = saved[name]["model"]
        model = RidgeModel(
            np.array(values["mean"]),
            np.array(values["scale"]),
            np.array(values["weights"]),
            values["with_actions"],
        )
        predictors[name] = model.predict
        selected[name] = saved[name]
    candidate_sets: dict[str, list[LatentModel] | list[HistoryModel]] = {
        f"pca{dimension}": [fit_latent(train, dimension, value) for value in alphas]
        for dimension in dimensions
    }
    if history_steps:
        candidate_sets.update(
            {
                mode: [
                    HistoryModel(mode, fit(history_inputs(train, mode), value, True))
                    for value in alphas
                ]
                for mode in ("current", "history", "duplicate_current")
            }
        )
    for name, candidates in candidate_sets.items():
        errors = [
            statistics.mean(scene_errors(validation, candidate.predict(validation)).values())
            for candidate in candidates
        ]
        best = min(range(len(alphas)), key=lambda index: errors[index])
        predictors[name] = candidates[best].predict
        selected[name] = {
            "alpha": alphas[best],
            "validation_scene_mse": errors,
            "model": candidates[best].export(),
        }
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "point-models.json", selected)
    calibration = load_split(fresh, "validation", sensor_range, history=bool(history_steps))
    calibrated: dict[str, Any] = {}
    for name, predict in predictors.items():
        scores = scene_max_errors(calibration, predict(calibration))
        calibrated[name] = {"scores": scores, "radius": conformal_radius(scores, alpha)}
    write_json(output / "calibration.json", calibrated)
    # Point predictors and radii are fixed before loading numeric evaluation features.
    evaluation = load_split(fresh, "test", sensor_range, history=bool(history_steps))
    report: dict[str, Any] = {
        "schema_version": 1,
        "nominal_scene_coverage": 1 - alpha,
        "utility_width_gate": width_gate,
        "models": {},
        "full_support_control": {"scene_coverage": 1.0, "mean_width": 1.0},
    }
    for name, predict in predictors.items():
        prediction = predict(evaluation)
        scores = scene_errors(evaluation, prediction)
        metrics = interval_metrics(evaluation, prediction, calibrated[name]["radius"])
        report["models"][name] = {
            "mean_scene_mse": statistics.mean(scores.values()),
            "scene_mse": scores,
            "radius": calibrated[name]["radius"],
            **metrics,
            "utility_gate_passed": metrics["scene_coverage"] >= 1 - alpha
            and metrics["mean_width"] <= width_gate,
            "policy_mse": {
                p: statistics.mean(scene_errors(evaluation, prediction, p).values())
                for p in ("random", "heuristic")
            },
        }
    if history_steps:
        models = report["models"]
        differences = {
            scene: models["history"]["scene_mse"][scene] - error
            for scene, error in models["current"]["scene_mse"].items()
        }
        current_error = models["current"]["mean_scene_mse"]
        relative = (
            1 - models["history"]["mean_scene_mse"] / current_error if current_error else None
        )
        improved = sum(value < 0 for value in differences.values())
        report["history_evidence"] = {
            "history_minus_current_scene_mse": differences,
            "mean_difference": statistics.mean(differences.values()),
            "relative_mse_reduction": relative,
            "improved_scenes": improved,
            "criterion_passed": relative is not None
            and relative >= protocol["min_relative_mse_reduction"]
            and improved / len(differences) >= protocol["min_improved_scene_fraction"]
            and models["history"]["mean_scene_mse"] < models["duplicate_current"]["mean_scene_mse"],
        }
        report["matched_transitions"] = {
            "train": len(train.ranges),
            "selection": len(validation.ranges),
            "calibration": len(calibration.ranges),
            "evaluation": len(evaluation.ranges),
        }
        report["excluded_first_transitions"] = {
            "train": old_manifest["counts"]["train"]["episodes"],
            "selection": old_manifest["counts"]["validation"]["episodes"],
            "calibration": new_manifest["counts"]["validation"]["episodes"],
            "evaluation": new_manifest["counts"]["test"]["episodes"],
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
            "original_content_sha256": content_fingerprint(original),
            "fresh_content_sha256": content_fingerprint(fresh),
            "original_manifest_sha256": hashlib.sha256(
                (original / "dataset-manifest.json").read_bytes()
            ).hexdigest(),
            "fresh_manifest_sha256": hashlib.sha256(
                (fresh / "dataset-manifest.json").read_bytes()
            ).hexdigest(),
            "source_sha256": sources,
            "artifacts_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
            },
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--fresh", type=Path, required=True)
    parser.add_argument(
        "--selection", type=Path, default=Path("experiments/session-03/selection.json")
    )
    parser.add_argument("--protocol", type=Path, default=Path("experiments/calibration.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.original, args.fresh, args.selection, args.protocol, args.output)
    print(
        {
            name: {
                k: value[k]
                for k in ("mean_scene_mse", "scene_coverage", "mean_width", "utility_gate_passed")
            }
            for name, value in report["models"].items()
        }
    )


if __name__ == "__main__":
    main()
