"""Measure nested training-scene scaling and known, unclipped target noise offline."""

import argparse
import hashlib
import platform
import statistics
import tomllib
from pathlib import Path
from typing import Any

import numpy as np

from d4x.dataset import content_fingerprint, strict_json, verify
from d4x.dynamics import Array, RidgeModel, Samples, fit, load_split, scene_errors, validate_alphas
from d4x.experiment import write_json


def subset(samples: Samples, scenes: set[str]) -> Samples:
    """Keep complete scenes without changing their transition order."""
    mask = np.array([scene in scenes for scene in samples.scenes])
    if set(samples.scenes).intersection(scenes) != scenes or not np.any(mask):
        raise ValueError("Requested training scenes are missing")
    return Samples(
        samples.ranges[mask],
        samples.actions[mask],
        samples.targets[mask],
        [scene for scene, keep in zip(samples.scenes, mask, strict=True) if keep],
        [policy for policy, keep in zip(samples.policies, mask, strict=True) if keep],
    )


def error_metrics(samples: Samples, prediction: Array) -> dict[str, Any]:
    """Summarize scene-weighted MSE and descriptive transition tails by policy."""
    squared = (samples.targets - prediction) ** 2
    transition_mse = squared.mean(axis=1)
    scene_mse = scene_errors(samples, prediction)

    def summarize(policy: str | None) -> dict[str, Any]:
        tails = {}
        for scene in sorted(set(samples.scenes)):
            mask = np.array(
                [
                    identity == scene and (policy is None or name == policy)
                    for identity, name in zip(samples.scenes, samples.policies, strict=True)
                ]
            )
            errors = transition_mse[mask]
            tails[scene] = {
                "mse": float(errors.mean()),
                "transition_mse_p95": float(np.quantile(errors, 0.95, method="higher")),
                "transition_mse_p99": float(np.quantile(errors, 0.99, method="higher")),
                "max_transition_mse": float(errors.max()),
                "max_absolute_sensor_error": float(np.sqrt(squared[mask]).max()),
                "transitions": int(mask.sum()),
            }
        return {
            "scenes": tails,
            "mean_scene_mse": statistics.mean(t["mse"] for t in tails.values()),
            "scene_mse_sample_sd": statistics.stdev(t["mse"] for t in tails.values()),
            "worst_scene_mse": max(t["mse"] for t in tails.values()),
            "mean_scene_p95": statistics.mean(t["transition_mse_p95"] for t in tails.values()),
            "mean_scene_p99": statistics.mean(t["transition_mse_p99"] for t in tails.values()),
            "worst_transition_mse": float(transition_mse.max())
            if policy is None
            else max(t["max_transition_mse"] for t in tails.values()),
        }

    return {
        **summarize(None),
        "scene_mse": scene_mse,
        "policy": {policy: summarize(policy) for policy in sorted(set(samples.policies))},
    }


def target_noise_study(
    samples: Samples,
    predictions: dict[str, Array],
    deviations: list[float],
    repeats: int,
    seed: int,
) -> dict[str, Any]:
    """Decompose repeated target error using clean targets and known added noise."""
    if (
        type(repeats) is not int
        or repeats < 2
        or type(seed) is not int
        or seed < 0
        or not deviations
        or any(not np.isfinite(sigma) or sigma < 0 for sigma in deviations)
    ):
        raise ValueError("Invalid repeated target-noise settings")
    rng = np.random.default_rng(seed)
    result: dict[str, Any] = {}
    for sigma in deviations:
        noise = rng.normal(0.0, sigma, (repeats, *samples.targets.shape))
        noise_mean = noise.mean(axis=0)
        noise_square = (noise**2).mean(axis=(0, 2))
        models = {}
        for name, prediction in predictions.items():
            residual = prediction - samples.targets
            clean_mse = (residual**2).mean(axis=1)
            cross = -2 * (residual[None, :, :] * noise).mean(axis=(0, 2))
            noisy_mse = ((residual[None, :, :] - noise) ** 2).mean(axis=(0, 2))
            decomposition = clean_mse + noise_square + cross
            if not np.allclose(noisy_mse, decomposition, rtol=1e-12, atol=1e-15):
                raise AssertionError("Repeated target-noise decomposition failed")
            values = {
                "clean_mse": clean_mse,
                "noisy_target_mse": noisy_mse,
                "mean_noise_square": noise_square,
                "cross_term": cross,
                "mean_target_mse": ((residual - noise_mean) ** 2).mean(axis=1),
                "noise_mean_square": (noise_mean**2).mean(axis=1),
                "noise_variance_ddof0": noise.var(axis=0).mean(axis=1),
            }
            scene_values = {
                scene: {
                    metric: float(value[np.array(samples.scenes) == scene].mean())
                    for metric, value in values.items()
                }
                for scene in sorted(set(samples.scenes))
            }
            policy_values = {}
            for policy in sorted(set(samples.policies)):
                policy_values[policy] = {
                    metric: statistics.mean(
                        float(
                            value[
                                (np.array(samples.scenes) == scene)
                                & (np.array(samples.policies) == policy)
                            ].mean()
                        )
                        for scene in sorted(set(samples.scenes))
                    )
                    for metric, value in values.items()
                }
            models[name] = {
                "scenes": scene_values,
                "mean_scene": {
                    metric: statistics.mean(v[metric] for v in scene_values.values())
                    for metric in values
                },
                "policy": policy_values,
            }
        result[str(sigma)] = {
            "expected_single_target_added_mse": sigma**2,
            "expected_mean_target_added_mse": sigma**2 / repeats,
            "repeats": repeats,
            "models": models,
        }
    return result


def validate_data(directory: Path, protocol: dict[str, Any]) -> dict[str, Any]:
    """Reject recipe drift, historical scene reuse and excessive episode budgets."""
    recipe = directory / "dataset.toml"
    if hashlib.sha256(recipe.read_bytes()).hexdigest() != protocol["data_recipe_sha256"]:
        raise ValueError("Dataset recipe does not match the frozen protocol")
    config = tomllib.loads(recipe.read_text(encoding="utf-8"))
    if not 1 <= config["environment"]["max_steps"] <= 400:
        raise ValueError("Episode budget must not exceed 400 steps")
    manifest = verify(directory)
    excluded_seeds = set(range(100, 105)) | set(range(5))
    excluded_scenes: set[str] = set()
    for excluded in protocol["excluded_manifests"]:
        raw = Path(excluded["path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != excluded["sha256"]:
            raise ValueError("Historical exclusion manifest checksum mismatch")
        prior = strict_json(raw.decode("utf-8"))
        for seeds in prior["splits"].values():
            excluded_seeds.update(seeds)
        for scenes in prior["scenes"].values():
            excluded_scenes.update(scenes.values())
    for split, seeds in manifest["splits"].items():
        if excluded_seeds.intersection(seeds) or excluded_scenes.intersection(
            manifest["scenes"][split].values()
        ):
            raise ValueError("Dataset reuses a historical or reserved scene")
    return manifest


def run(directory: Path, protocol_path: Path, output: Path) -> dict[str, Any]:
    protocol = tomllib.loads(protocol_path.read_text(encoding="utf-8"))
    alphas = validate_alphas(protocol["alphas"])
    counts = protocol["training_scene_counts"]
    if counts != [5, 20, 50]:
        raise ValueError("Expected nested 5, 20, 50 training scenes")
    manifest = validate_data(directory, protocol)
    seeds = manifest["splits"]["train"]
    if len(seeds) != 50 or seeds != sorted(seeds):
        raise ValueError("Training seeds must contain 50 ascending scenes")
    config = tomllib.loads((directory / "dataset.toml").read_text(encoding="utf-8"))
    sensor_range = float(config["environment"]["range_m"])
    train = load_split(directory, "train", sensor_range)
    selection_data = load_split(directory, "validation", sensor_range)
    selection: dict[str, Any] = {}
    models: dict[str, RidgeModel] = {}
    for count in counts:
        scene_ids = {manifest["scenes"]["train"][str(seed)] for seed in seeds[:count]}
        nested_train = subset(train, scene_ids)
        for control, with_actions in (("ridge", True), ("no_action", False)):
            name = f"{control}_{count}"
            candidates = [fit(nested_train, alpha, with_actions) for alpha in alphas]
            scores = [
                statistics.mean(scene_errors(selection_data, m.predict(selection_data)).values())
                for m in candidates
            ]
            best = min(range(len(alphas)), key=lambda i: scores[i])
            models[name] = candidates[best]
            selection[name] = {
                "alpha": alphas[best],
                "validation_scene_mse": scores,
                "training_seeds": seeds[:count],
                "training_transitions": len(nested_train.targets),
                "model": models[name].export(),
            }
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "selection.json", selection)
    # Freeze every fit/selection before reading numeric evaluation inputs or labels.
    evaluation = load_split(directory, "test", sensor_range)
    predictions = {name: model.predict(evaluation) for name, model in models.items()}
    metrics = {
        "persistence": error_metrics(evaluation, evaluation.ranges),
        **{name: error_metrics(evaluation, prediction) for name, prediction in predictions.items()},
    }
    comparisons = {}
    for count in counts[1:]:
        small, large = metrics["ridge_5"], metrics[f"ridge_{count}"]
        differences = {
            scene: large["scene_mse"][scene] - error for scene, error in small["scene_mse"].items()
        }
        comparisons[f"ridge_{count}_minus_5"] = {
            "scene_mse_differences": differences,
            "mean_difference": statistics.mean(differences.values()),
            "relative_mse_reduction": 1 - large["mean_scene_mse"] / small["mean_scene_mse"],
            "improved_scene_fraction": statistics.mean(d < 0 for d in differences.values()),
            "mean_scene_p99_difference": large["mean_scene_p99"] - small["mean_scene_p99"],
        }
    comparison = comparisons["ridge_50_minus_5"]
    gates = {
        "mean_mse_reduction": comparison["relative_mse_reduction"]
        >= protocol["min_relative_mse_reduction"],
        "improved_scenes": comparison["improved_scene_fraction"]
        >= protocol["min_improved_scene_fraction"],
        "tail_nonincrease": comparison["mean_scene_p99_difference"] <= 0,
        "both_policy_nonincrease": all(
            metrics["ridge_50"]["policy"][p]["mean_scene_mse"]
            <= metrics["ridge_5"]["policy"][p]["mean_scene_mse"]
            for p in ("random", "heuristic")
        ),
    }
    report = {
        "schema_version": 1,
        "models": metrics,
        "comparisons": comparisons,
        "data_scaling_gate": {**gates, "passes": all(gates.values())},
        "counts": manifest["counts"],
        "claim": "one-step prediction and known added-label-noise diagnostic only",
    }
    write_json(output / "report.json", report)
    write_json(
        output / "noise.json",
        target_noise_study(
            evaluation,
            {
                name: prediction
                for name, prediction in predictions.items()
                if name.startswith("ridge_")
            },
            protocol["noise_standard_deviations"],
            protocol["noise_repeats"],
            protocol["noise_seed"],
        ),
    )
    write_json(
        output / "manifest.json",
        {
            "schema_version": 1,
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "dataset_manifest_sha256": hashlib.sha256(
                (directory / "dataset-manifest.json").read_bytes()
            ).hexdigest(),
            "dataset_content_sha256": content_fingerprint(directory),
            "sources": {
                name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                for name in (
                    "uncertainty.py",
                    "dynamics.py",
                    "dataset.py",
                    "experiment.py",
                    "sim.py",
                    "policies.py",
                )
            },
            "artifacts": {
                name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                for name in ("selection.json", "report.json", "noise.json")
            },
        },
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=Path("experiments/uncertainty.toml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.dataset, args.protocol, args.output)
    print(report["data_scaling_gate"])


if __name__ == "__main__":
    main()
