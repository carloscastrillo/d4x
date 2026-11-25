import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pytest

from d4x.dataset import build
from d4x.dynamics import RidgeModel
from d4x.experiment import write_json
from d4x.rollout import recursive, run


def test_recursive_prediction_accumulates_without_teacher_forcing() -> None:
    weights = np.zeros((21, 3))
    weights[0] = [0.1, -0.2, 0.3]
    model = RidgeModel(np.zeros(20), np.ones(20), weights, True)
    initial = np.array([[0.5, 0.5, 0.5]])
    predicted = recursive(model, initial, np.zeros((1, 3, 2)))
    assert predicted == pytest.approx(
        np.array([[[0.6, 0.3, 0.8], [0.7, 0.1, 1.0], [0.8, 0.0, 1.0]]])
    )
    assert initial == pytest.approx(np.array([[0.5, 0.5, 0.5]]))
    with pytest.raises(ValueError, match="bounded"):
        recursive(model, initial, np.full((1, 3, 2), np.nan))


def test_recursive_prediction_uses_actions_in_temporal_order() -> None:
    weights = np.zeros((21, 3))
    weights[4] = [0.1, 0.0, 0.0]
    weights[5] = [0.0, 0.2, -0.1]
    model = RidgeModel(np.zeros(20), np.ones(20), weights, True)
    actions = np.array([[[-1.0, 1.0], [1.0, 0.0], [0.0, -1.0]]])
    assert recursive(model, np.array([[0.5, 0.5, 0.5]]), actions) == pytest.approx(
        np.array([[[0.4, 0.7, 0.4], [0.5, 0.7, 0.4], [0.5, 0.5, 0.5]]])
    )


def test_rollout_matches_episode_windows_and_future_target_offsets(tmp_path: Path) -> None:
    recipe = tmp_path / "data.toml"
    recipe.write_text(
        Path("experiments/dataset.toml")
        .read_text()
        .replace("3000, 3001, 3002, 3003, 3004", "11000, 11001, 11002, 11003, 11004")
    )
    dataset = tmp_path / "data"
    build(recipe, dataset)
    # Unused training rows may have different serialization/platform lineage.
    train_path = dataset / "train.jsonl"
    train_path.write_text(
        "".join(
            json.dumps(json.loads(line), separators=(",", ":")) + "\n"
            for line in train_path.read_text().splitlines()
        ),
        encoding="utf-8",
        newline="\n",
    )
    manifest_path = dataset / "dataset-manifest.json"
    manifest = json.loads(manifest_path.read_text())
    original_digest = manifest["files"]["train.jsonl"]
    manifest["files"]["train.jsonl"] = hashlib.sha256(train_path.read_bytes()).hexdigest()
    assert manifest["files"]["train.jsonl"] != original_digest
    write_json(manifest_path, manifest)
    protocol = tmp_path / "rollout.toml"
    protocol.write_text(
        Path("experiments/rollout.toml")
        .read_text()
        .replace("evaluation_scene_count = 20", "evaluation_scene_count = 5")
    )
    report = run(dataset, protocol, tmp_path / "result")
    episodes = defaultdict(list)
    for line in (dataset / "test.jsonl").read_text().splitlines():
        row = json.loads(line)
        episodes[row["episode_id"]].append(row)
    assert len(episodes) == 10
    assert report["windows_per_horizon_and_predictor"] == 10 * 396
    for horizon in (1, 3, 5):
        errors: defaultdict[str, list[float]] = defaultdict(list)
        for rows in episodes.values():
            initial = np.array([row["observation"]["ranges_m"] for row in rows[:396]]) / 2
            target = (
                np.array(
                    [
                        rows[start + horizon - 1]["next_observation"]["ranges_m"]
                        for start in range(396)
                    ]
                )
                / 2
            )
            errors[rows[0]["scene_id"]].extend(np.mean((target - initial) ** 2, axis=1))
        expected = {scene: float(np.mean(values)) for scene, values in errors.items()}
        assert report["horizons"][str(horizon)]["persistence"]["scene_mse"] == pytest.approx(
            expected
        )
