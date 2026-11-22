import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from d4x.dataset import build
from d4x.dynamics import Samples, fit, run


def test_fitted_model_recovers_action_dependent_held_out_dynamics() -> None:
    rng = np.random.default_rng(42)
    ranges = rng.uniform(0.2, 0.8, (250, 3))
    actions = rng.uniform(-1, 1, (250, 2))
    targets = ranges + 0.02 * actions[:, :1]
    train = Samples(ranges[:200], actions[:200], targets[:200], [], [])
    held_out = Samples(ranges[200:], actions[200:], targets[200:], [], [])
    prediction = fit(train, 1e-9, True).predict(held_out)
    assert prediction == pytest.approx(targets[200:], abs=1e-7)
    changed_targets = Samples(held_out.ranges, held_out.actions, held_out.targets + 100, [], [])
    assert fit(train, 1e-9, True).predict(changed_targets) == pytest.approx(prediction)
    assert np.mean((fit(train, 1e-9, False).predict(held_out) - targets[200:]) ** 2) > 1e-5
    with pytest.raises(ValueError, match="alpha"):
        fit(train, 0.0, True)


def test_experiment_is_reproducible_and_bound_to_its_dataset(tmp_path: Path) -> None:
    config = tmp_path / "data.toml"
    config.write_text(
        Path("experiments/dataset.toml").read_text().replace("max_steps = 400", "max_steps = 3")
    )
    dataset = tmp_path / "dataset"
    build(config, dataset)
    digest = hashlib.sha256((dataset / "dataset-manifest.json").read_bytes()).hexdigest()
    protocol = tmp_path / "protocol.toml"
    protocol.write_text(f'dataset_manifest_sha256 = "{digest}"\nalphas = [0.001, 1.0]\n')
    first, second = tmp_path / "first", tmp_path / "second"
    report = run(dataset, protocol, first)
    run(dataset, protocol, second)
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {
        p.name: p.read_bytes() for p in second.iterdir()
    }
    assert set(report["models"]) == {"ridge", "no_action", "persistence"}
    selection = json.loads((first / "selection.json").read_text())
    assert all(value["alpha"] in (0.001, 1.0) for value in selection.values())
    protocol.write_text('dataset_manifest_sha256 = "wrong"\nalphas = [0.001]\n')
    with pytest.raises(ValueError, match="frozen manifest"):
        run(dataset, protocol, tmp_path / "wrong")
    assert not (tmp_path / "wrong").exists()
