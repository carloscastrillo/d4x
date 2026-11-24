import json
from pathlib import Path

import numpy as np
import pytest

from d4x.dataset import build, content_fingerprint
from d4x.dynamics import Samples, fit, run
from d4x.experiment import write_json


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
    digest = content_fingerprint(dataset)
    protocol = tmp_path / "protocol.toml"
    protocol.write_text(f'dataset_content_sha256 = "{digest}"\nalphas = [0.001, 1.0]\n')
    first, second = tmp_path / "first", tmp_path / "second"
    report = run(dataset, protocol, first)
    run(dataset, protocol, second)
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {
        p.name: p.read_bytes() for p in second.iterdir()
    }
    assert set(report["models"]) == {"ridge", "no_action", "persistence"}
    selection = json.loads((first / "selection.json").read_text())
    assert all(value["alpha"] in (0.001, 1.0) for value in selection.values())
    manifest_path = dataset / "dataset-manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["collector_note"] = "Same data collected with different provenance"
    write_json(manifest_path, manifest)
    equivalent = run(dataset, protocol, tmp_path / "equivalent")
    assert equivalent["models"] == report["models"]
    assert equivalent["dataset_manifest_sha256"] != report["dataset_manifest_sha256"]
    assert equivalent["dataset_content_sha256"] == report["dataset_content_sha256"]
    protocol.write_text('dataset_content_sha256 = "wrong"\nalphas = [0.001]\n')
    with pytest.raises(ValueError, match="frozen content"):
        run(dataset, protocol, tmp_path / "wrong")
    assert not (tmp_path / "wrong").exists()


@pytest.mark.parametrize("name", ["dataset.toml", "train.jsonl", "validation.jsonl", "test.jsonl"])
def test_content_identity_covers_configuration_and_all_learner_files(
    tmp_path: Path, name: str
) -> None:
    for filename in ("dataset.toml", "train.jsonl", "validation.jsonl", "test.jsonl"):
        (tmp_path / filename).write_text(filename)
    before = content_fingerprint(tmp_path)
    (tmp_path / name).write_text("changed bytes")
    assert content_fingerprint(tmp_path) != before
