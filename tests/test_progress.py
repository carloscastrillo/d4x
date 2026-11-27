import hashlib
import json
import math
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from d4x.progress import certify, run


def test_known_loss_gain_radius_and_identical_predictors() -> None:
    result = certify((2, 2, 2), (0, 0, 0), ((0, 0, 0),) * 32, 2, math.exp(-4))
    assert result["empirical_gain"] == 1
    assert result["range_width"] == 2
    assert result["radius"] == 0.5
    assert result["lower_bound"] == result["progress_signal"] == 0.5
    equal = certify((2, 1, 0), (2, 1, 0), ((0, 1, 2),) * 8, 2, 0.01)
    assert all(
        equal[key] == 0
        for key in ("empirical_gain", "range_width", "radius", "lower_bound", "progress_signal")
    )


def test_range_width_matches_all_unit_cube_corners_with_mixed_prediction_directions() -> None:
    old, new = (0.2, 0.8, 0.5), (0.7, 0.1, 0.5)
    targets = tuple((x, y, z) for x, y, z in product((0.0, 1.0), repeat=3))
    result = certify(old, new, targets, 1, math.exp(-4))
    differences = [
        sum((a - y) ** 2 - (b - y) ** 2 for a, b, y in zip(old, new, row, strict=True)) / 3
        for row in targets
    ]
    assert result["range_width"] == pytest.approx(max(differences) - min(differences))
    assert result["range_width"] == pytest.approx(0.8)
    assert result["empirical_gain"] == pytest.approx(-1 / 150)
    assert result["radius"] == pytest.approx(0.4)
    assert result["progress_signal"] == 0


@pytest.mark.parametrize(
    "change",
    [
        {"old": (True, 0, 0)},
        {"old": (-1, 0, 0)},
        {"new": (math.nan, 0, 0)},
        {"new": (0, 0)},
        {"targets": ()},
        {"targets": ((0, 0, 3),)},
        {"targets": ((0, math.inf, 0),)},
        {"targets": ((0, True, 0),)},
        {"sensor_range": 0},
        {"sensor_range": math.inf},
        {"sensor_range": True},
        {"sensor_range": 10**1000},
        {"delta": 0},
        {"delta": 1},
        {"delta": math.nan},
        {"delta": True},
    ],
)
def test_invalid_certificate_inputs_fail_at_measurement_boundary(change: dict[str, Any]) -> None:
    arguments: dict[str, Any] = {
        "old": (2, 2, 2),
        "new": (1, 1, 1),
        "targets": ((0, 1, 2),),
        "sensor_range": 2,
        "delta": 0.05,
    }
    with pytest.raises(ValueError):
        certify(**(arguments | change))


def test_frozen_study_records_samples_and_replays_every_artifact_offline(tmp_path: Path) -> None:
    config, aliasing = Path("experiments/progress.toml"), Path("experiments/aliasing.toml")
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(config, aliasing, first)
    run(config, aliasing, replay)
    assert report["comparisons"] == 300 and report["family_delta"] == 0.05
    assert report["persistence_at64"] == 50
    assert not report["reward_policy_evaluated"] and not report["physical_safety_validated"]
    for path in first.iterdir():
        assert path.read_bytes() == (replay / path.name).read_bytes()
    manifest = json.loads((first / "manifest.json").read_bytes())
    for name, digest in manifest["artifacts_sha256"].items():
        assert hashlib.sha256((first / name).read_bytes()).hexdigest() == digest
    samples = json.loads((first / "samples.json").read_bytes())
    assert len(samples) == 50
    assert all(
        len(row["training_targets"]) == 64 and len(row["validation_targets"]) == 512
        for row in samples
    )
    comparisons = json.loads((first / "comparisons.json").read_bytes())
    sample = samples[0]
    record = next(
        row
        for row in comparisons
        if row["case"] == sample["case"]
        and row["seed"] == sample["seed"]
        and row["amplitude_m"] == sample["amplitude_m"]
        and row["training_count"] == 4
        and row["control"] == "persistence"
    )
    expected = [
        math.fsum(row[axis] for row in sample["training_targets"][:4]) / 4 for axis in range(3)
    ]
    np.testing.assert_allclose(record["fitted_prediction_m"], expected, rtol=0, atol=1e-15)
    with pytest.raises(FileExistsError):
        run(config, aliasing, first)


@pytest.mark.parametrize(
    "old,new,reason",
    [
        (
            'aliasing_protocol_sha256 = "7',
            'aliasing_protocol_sha256 = "0',
            "changed aliasing source",
        ),
        ("11, 23, 37, 51, 71", "0, 1, 2, 3, 4", "frozen five seeds"),
        ("11, 23, 37, 51, 71", "11, 23, 37, 51, 71, 83", "frozen five seeds"),
    ],
    ids=["source", "seeds", "seed_count"],
)
def test_protocol_drift_is_rejected_before_creating_output(
    tmp_path: Path, old: str, new: str, reason: str
) -> None:
    source = Path("experiments/progress.toml").read_text()
    config = tmp_path / "changed.toml"
    config.write_text(source.replace(old, new))
    with pytest.raises(ValueError, match=reason):
        run(config, Path("experiments/aliasing.toml"), tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists()
