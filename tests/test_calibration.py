import hashlib
import json
import tomllib
from pathlib import Path

import numpy as np
import pytest

from d4x.calibration import conformal_radius, fit_latent, interval_metrics, run, scene_max_errors
from d4x.dataset import build, content_fingerprint
from d4x.dynamics import Samples
from d4x.dynamics import run as run_dynamics


def test_pca_bottleneck_learns_a_plane_and_predicts_held_out_transitions() -> None:
    rng = np.random.default_rng(5)
    coordinates = rng.uniform(-0.2, 0.2, (250, 2))
    ranges = 0.5 + np.column_stack((coordinates, coordinates.sum(axis=1)))
    actions = rng.uniform(-1, 1, (250, 2))
    targets = ranges + 0.01 * np.column_stack((actions, actions.sum(axis=1)))
    train = Samples(ranges[:200], actions[:200], targets[:200], [], [])
    held_out = Samples(ranges[200:], actions[200:], targets[200:], [], [])
    model = fit_latent(train, 2, 1e-9)
    predicted = model.predict(held_out)
    assert predicted == pytest.approx(held_out.targets, abs=1e-7)
    normal = np.array([-1.0, -1.0, 1.0]) / np.sqrt(3)
    discarded = Samples(
        held_out.ranges + 0.01 * normal, held_out.actions, held_out.targets + 100, [], []
    )
    assert model.predict(discarded) == pytest.approx(predicted, abs=1e-9)
    full = fit_latent(train, 3, 0.001)
    assert full.basis.T @ full.basis == pytest.approx(np.eye(3), abs=1e-12)


def test_conformal_radius_is_the_finite_sample_order_statistic() -> None:
    scores = {str(i): i / 20 for i in range(1, 21)}
    assert conformal_radius(scores, 0.1) == pytest.approx(19 / 20)
    with pytest.raises(ValueError, match="Too few"):
        conformal_radius({str(i): 0.1 for i in range(5)}, 0.1)


@pytest.mark.parametrize(
    "alpha,scores",
    [
        (0.0, {"a": 0.1}),
        (1.0, {"a": 0.1}),
        (float("nan"), {"a": 0.1}),
        (0.1, {}),
        (0.1, {"a": float("inf")}),
        (0.1, {"a": -1.0}),
    ],
)
def test_invalid_calibration_inputs_fail(alpha: float, scores: dict[str, float]) -> None:
    with pytest.raises(ValueError, match="Need finite"):
        conformal_radius(scores, alpha)


def test_scores_and_coverage_use_complete_scene_blocks() -> None:
    targets = np.full((4, 3), 0.5)
    targets[3, 0] = 0.7
    samples = Samples(
        np.zeros((4, 3)), np.zeros((4, 2)), targets, ["a", "a", "b", "b"], ["random"] * 4
    )
    prediction = np.full((4, 3), 0.5)
    assert scene_max_errors(samples, prediction) == pytest.approx({"a": 0.0, "b": 0.2})
    metrics = interval_metrics(samples, prediction, 0.1)
    assert metrics["scene_covered"] == {"a": True, "b": False}
    assert metrics["scene_coverage"] == 0.5
    assert metrics["simultaneous_transition_coverage"] == 0.75
    assert metrics["mean_width"] == pytest.approx(0.2)
    boundary = Samples(
        np.zeros((1, 3)), np.zeros((1, 2)), np.array([[0.0, 1.0, 0.5]]), ["c"], ["random"]
    )
    clipped = interval_metrics(boundary, boundary.targets, 0.1)
    assert clipped["scene_coverage"] == 1.0
    assert clipped["mean_width"] == pytest.approx(0.4 / 3)


@pytest.fixture
def inputs(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    original_config = tmp_path / "original.toml"
    original_config.write_text(
        Path("experiments/dataset.toml").read_text().replace("max_steps = 400", "max_steps = 3"),
        encoding="utf-8",
    )
    original = tmp_path / "original"
    build(original_config, original)
    model_protocol = tmp_path / "model.toml"
    model_protocol.write_text(
        f'dataset_content_sha256 = "{content_fingerprint(original)}"\nalphas = [0.001, 1.0]\n',
        encoding="utf-8",
    )
    run_dynamics(original, model_protocol, tmp_path / "model")
    selection = tmp_path / "model" / "selection.json"
    fresh_config = tmp_path / "fresh.toml"
    fresh_config.write_text(
        Path("experiments/calibration-data.toml")
        .read_text()
        .replace("max_steps = 400", "max_steps = 3"),
        encoding="utf-8",
    )
    fresh = tmp_path / "fresh"
    build(fresh_config, fresh)
    protocol = tmp_path / "calibration.toml"
    text = Path("experiments/calibration.toml").read_text()
    settings = tomllib.loads(text)
    text = text.replace(
        settings["original_content_sha256"],
        content_fingerprint(original),
    )
    text = text.replace(
        settings["selection_sha256"],
        hashlib.sha256(selection.read_bytes()).hexdigest(),
    )
    protocol.write_text(text, encoding="utf-8")
    return original, fresh, selection, protocol


def test_full_pipeline_freezes_models_and_reproduces_every_artifact(
    inputs: tuple[Path, Path, Path, Path], tmp_path: Path
) -> None:
    original, fresh, selection, protocol = inputs
    first, second = tmp_path / "first", tmp_path / "second"
    report = run(original, fresh, selection, protocol, first)
    run(original, fresh, selection, protocol, second)
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {
        p.name: p.read_bytes() for p in second.iterdir()
    }
    assert set(report["models"]) == {"ridge", "no_action", "persistence", "pca2", "pca3"}
    assert all(len(model["scene_covered"]) == 20 for model in report["models"].values())
    calibrated = json.loads((first / "calibration.json").read_text())
    assert all(len(model["scores"]) == 20 for model in calibrated.values())
    frozen = json.loads((first / "point-models.json").read_text())
    previous = json.loads(selection.read_text())
    assert frozen["ridge"] == previous["ridge"]
    assert frozen["no_action"] == previous["no_action"]
    with pytest.raises(FileExistsError):
        run(original, fresh, selection, protocol, first)


def test_wrong_model_identity_is_rejected_before_output(
    inputs: tuple[Path, Path, Path, Path], tmp_path: Path
) -> None:
    original, fresh, selection, protocol = inputs
    selection.write_text(selection.read_text() + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="artifact mismatch"):
        run(original, fresh, selection, protocol, tmp_path / "rejected")
    assert not (tmp_path / "rejected").exists()


def test_original_scene_cannot_be_used_for_calibration(
    inputs: tuple[Path, Path, Path, Path], tmp_path: Path
) -> None:
    original, _, selection, protocol = inputs
    config = tmp_path / "overlap.toml"
    config.write_text(
        Path("experiments/calibration-data.toml")
        .read_text()
        .replace("max_steps = 400", "max_steps = 3")
        .replace("40", "20"),
        encoding="utf-8",
    )
    fresh = tmp_path / "overlap"
    build(config, fresh)
    protocol.write_text(
        protocol.read_text().replace(
            "calibration_seed_start = 4000", "calibration_seed_start = 2000"
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="overlaps original"):
        run(original, fresh, selection, protocol, tmp_path / "rejected")
    assert not (tmp_path / "rejected").exists()
