import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from d4x.goals import fit_goal_space, goal_metrics, nearest_distances, run, select_goals


def test_goal_space_learns_an_independently_defined_sensor_plane() -> None:
    rng = np.random.default_rng(7)
    xy = rng.uniform(-0.15, 0.15, (160, 2))
    observations = 0.5 + np.column_stack((xy, xy.sum(axis=1)))
    train, held_out = observations[:120], observations[120:]
    model = fit_goal_space(train, 2)
    reconstructed = model.encode(held_out) @ model.basis + model.center
    assert reconstructed == pytest.approx(held_out, abs=1e-12)
    assert model.center == pytest.approx(train.mean(axis=0))
    normal = np.array([-1.0, -1.0, 1.0]) / np.sqrt(3)
    assert model.encode(held_out + 0.01 * normal) == pytest.approx(model.encode(held_out))
    assert sum(model.explained_variance_ratio) == pytest.approx(1)
    assert np.all(model.encode(train) >= model.lower)
    assert np.all(model.encode(train) <= model.upper)


def test_diverse_generator_covers_observed_square_and_repeated_control_collapses() -> None:
    square = np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0], [0.5, 0.5]])
    # Five copies per corner retain an empirical-frequency sampling control.
    codes = np.repeat(square, 5, axis=0)
    selected = select_goals(codes, 4, 11, "farthest")
    repeated = select_goals(codes, 4, 11, "repeated")
    random = select_goals(codes, 4, 11, "random")
    metrics = goal_metrics(codes, codes[selected])
    assert selected[0] == repeated[0]
    assert len(set(selected)) == 4
    assert metrics["unique_codes"] == 4
    assert metrics["maximum_support_distance"] == 0
    assert metrics["minimum_pairwise_distance"] >= np.sqrt(0.5)
    assert metrics["train_nearest_goal_distance"]["maximum"] <= 1
    assert len(set(random)) == 4
    assert goal_metrics(codes, codes[repeated])["unique_codes"] == 1
    assert goal_metrics(codes, codes[repeated])["mean_pairwise_distance"] == 0
    assert select_goals(codes, 4, 11, "farthest").tolist() == selected.tolist()
    assert nearest_distances(np.array([[0.0, 0.0], [0.5, 0.5]]), square[:2]) == pytest.approx(
        [0.0, np.sqrt(0.5)]
    )
    exhausted = goal_metrics(codes, codes[select_goals(codes, 7, 11, "farthest")])
    assert exhausted["unique_codes"] == 5
    assert exhausted["minimum_pairwise_distance"] == 0


@pytest.mark.parametrize(
    "ranges,dimensions",
    [
        (np.empty((0, 3)), 2),
        (np.zeros((3, 2)), 2),
        (np.full((4, 3), np.nan), 2),
        (np.full((4, 3), 1.1), 2),
        (np.zeros((4, 3)), 2),
        (np.eye(3), True),
        (np.eye(3), 4),
    ],
)
def test_goal_space_rejects_invalid_sensor_contract(ranges: Any, dimensions: int) -> None:
    with pytest.raises(ValueError):
        fit_goal_space(ranges, dimensions)


@pytest.mark.parametrize(
    "count,seed,strategy",
    [(0, 1, "farthest"), (4, 1, "random"), (2, -1, "repeated"), (2, 1, "walk")],
)
def test_generator_rejects_invalid_goal_contract(count: int, seed: int, strategy: str) -> None:
    with pytest.raises(ValueError):
        select_goals(np.eye(3), count, seed, strategy)


def write_fixture(directory: Path, shift: float = 0) -> Path:
    directory.mkdir()
    (directory / "dataset.toml").write_text("[environment]\nrange_m = 2.0\n", encoding="utf-8")
    grid = np.array([[x, y, 0.5] for x in (0.1, 0.3, 0.7, 0.9) for y in (0.1, 0.3, 0.7, 0.9)])
    for split, scene, seed in (("train", "training", 1000), ("validation", "diagnostic", 2000)):
        values = grid if split == "train" else grid + shift
        rows = [
            {
                "schema_version": 1,
                "split": split,
                "scene_id": f"{scene}-{seed + index % 5}",
                "episode_id": f"random:{seed + index % 5}",
                "observation": {
                    "ranges_m": (2 * value).tolist(),
                    "time_s": 99999,
                    "energy_fraction": -99999,
                },
                "next_observation": {"ranges_m": [99999, -99999, 99999]},
                "action_executed": [99999, -99999],
            }
            for index, value in enumerate(values)
        ]
        (directory / f"{split}.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
        )
    # No test file or audit directory exists: they are unnecessary at this boundary.
    manifest = {
        "splits": {"train": list(range(1000, 1005)), "validation": list(range(2000, 2005))},
        "scenes": {
            "train": {str(seed): f"training-{seed}" for seed in range(1000, 1005)},
            "validation": {str(seed): f"diagnostic-{seed}" for seed in range(2000, 2005)},
        },
        "counts": {split: {"transitions": 16} for split in ("train", "validation")},
    }
    (directory / "dataset-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    hashes = {
        name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
        for name in ("dataset.toml", "train.jsonl", "validation.jsonl")
    }
    protocol = directory / "goals.toml"
    protocol.write_text(
        "dimensions = 2\ngoal_count = 4\nseeds = [11, 22, 33, 44, 55]\n"
        "minimum_train_p95_reduction = 0.1\n"
        + "[input_sha256]\n"
        + "".join(f'"{name}" = "{digest}"\n' for name, digest in hashes.items())
        + "[scenes]\ntrain = [1000, 1001, 1002, 1003, 1004]\n"
        + "validation = [2000, 2001, 2002, 2003, 2004]\n",
        encoding="utf-8",
    )
    return protocol


def test_pipeline_is_reproducible_and_validation_cannot_change_frozen_goals(tmp_path: Path) -> None:
    directory = tmp_path / "data"
    protocol = write_fixture(directory)
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(directory, protocol, first)
    run(directory, protocol, replay)
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {
        p.name: p.read_bytes() for p in replay.iterdir()
    }
    assert report["observation_counts"] == {"train": 16, "validation": 16}
    assert report["reconstruction_mse"] == pytest.approx({"train": 0, "validation": 0}, abs=1e-30)
    assert report["reachability_or_competence_evaluated"] is False
    frozen = json.loads((first / "goals.json").read_text())
    for strategy in frozen.values():
        for batch in strategy.values():
            assert len(batch["train_row_indices"]) == 4
            assert all(0 <= index < 16 for index in batch["train_row_indices"])
    changed = tmp_path / "changed-data"
    changed_protocol = write_fixture(changed, 0.05)
    changed_output = tmp_path / "changed-output"
    changed_report = run(changed, changed_protocol, changed_output)
    assert (first / "goal-space.json").read_bytes() == (
        changed_output / "goal-space.json"
    ).read_bytes()
    assert (first / "goals.json").read_bytes() == (changed_output / "goals.json").read_bytes()
    assert changed_report["reconstruction_mse"]["validation"] > 0.0008
    manifest = json.loads((first / "manifest.json").read_text())
    for name, digest in manifest["artifacts_sha256"].items():
        assert hashlib.sha256((first / name).read_bytes()).hexdigest() == digest
    with pytest.raises(FileExistsError):
        run(directory, protocol, first)
    (directory / "train.jsonl").write_text("corrupted", encoding="utf-8")
    with pytest.raises(ValueError, match="Input checksum mismatch: train.jsonl"):
        run(directory, protocol, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
