import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from d4x.dataset import build
from d4x.dynamics import Samples
from d4x.uncertainty import error_metrics, run, subset, target_noise_study, validate_data


def test_scene_weighting_and_tails_do_not_treat_correlated_rows_as_scenes() -> None:
    targets = np.repeat(np.array([0, 0, 0, 1, 2, 2], dtype=float)[:, None], 3, axis=1)
    samples = Samples(
        np.zeros((6, 3)),
        np.zeros((6, 2)),
        targets,
        ["a"] * 4 + ["b"] * 2,
        ["random", "random", "random", "heuristic", "random", "heuristic"],
    )
    metrics = error_metrics(samples, np.zeros((6, 3)))
    assert metrics["mean_scene_mse"] == 2.125
    assert metrics["mean_scene_p99"] == 2.5
    assert metrics["worst_transition_mse"] == 4
    assert metrics["policy"]["random"]["mean_scene_mse"] == 2
    assert metrics["policy"]["heuristic"]["mean_scene_mse"] == 2.5
    held = subset(samples, {"b"})
    assert held.scenes == ["b", "b"]
    assert held.policies == ["random", "heuristic"]
    assert held.targets.tolist() == [[2, 2, 2], [2, 2, 2]]
    with pytest.raises(ValueError, match="missing"):
        subset(samples, {"missing"})


def test_repeated_unclipped_noise_matches_known_floor_and_averages_down() -> None:
    samples = Samples(
        np.zeros((3000, 3)),
        np.zeros((3000, 2)),
        np.zeros((3000, 3)),
        ["a"] * 1500 + ["b"] * 1500,
        ["random", "heuristic"] * 1500,
    )
    results = target_noise_study(
        samples, {"perfect": samples.targets, "biased": np.full((3000, 3), 0.5)}, [0.0, 1.0], 64, 7
    )
    assert results["0.0"]["models"]["perfect"]["mean_scene"]["noisy_target_mse"] == 0
    assert results["0.0"]["models"]["biased"]["mean_scene"]["noisy_target_mse"] == 0.25
    noisy = results["1.0"]["models"]["perfect"]["mean_scene"]
    assert 0.98 < noisy["noisy_target_mse"] < 1.02
    assert 0.012 < noisy["mean_target_mse"] < 0.019
    assert noisy["clean_mse"] == 0
    assert 1.23 < results["1.0"]["models"]["biased"]["mean_scene"]["noisy_target_mse"] < 1.27
    with pytest.raises(ValueError, match="settings"):
        target_noise_study(samples, {"perfect": samples.targets}, [1.0], 1, 7)


def test_complete_short_recipe_replays_and_rejects_recipe_and_exclusion_drift(
    tmp_path: Path,
) -> None:
    recipe = tmp_path / "data.toml"
    recipe.write_text(
        Path("experiments/uncertainty-data.toml")
        .read_text()
        .replace("max_steps = 400", "max_steps = 2")
    )
    dataset = tmp_path / "data"
    build(recipe, dataset)
    protocol = tmp_path / "protocol.toml"
    protocol.write_text(
        Path("experiments/uncertainty.toml")
        .read_text()
        .replace(
            hashlib.sha256(Path("experiments/uncertainty-data.toml").read_bytes()).hexdigest(),
            hashlib.sha256(recipe.read_bytes()).hexdigest(),
        )
    )
    first, second = tmp_path / "first", tmp_path / "second"
    report = run(dataset, protocol, first)
    run(dataset, protocol, second)
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {
        p.name: p.read_bytes() for p in second.iterdir()
    }
    assert len(report["models"]) == 7
    selected = json.loads((first / "selection.json").read_text())
    assert [selected[f"ridge_{n}"]["training_transitions"] for n in (5, 20, 50)] == [20, 80, 200]
    assert report["counts"]["test"]["transitions"] == 80
    import tomllib

    parameters = tomllib.loads(protocol.read_text())
    parameters["data_recipe_sha256"] = "wrong"
    with pytest.raises(ValueError, match="frozen protocol"):
        validate_data(dataset, parameters)
    parameters = tomllib.loads(protocol.read_text())
    parameters["excluded_manifests"][0]["sha256"] = "wrong"
    with pytest.raises(ValueError, match="checksum"):
        validate_data(dataset, parameters)
