import filecmp
import hashlib
import io
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from d4x.imu import BiasFit, Noise, episode
from d4x.memory import Encoder, Memory
from d4x.memory_experiment import fit_readout, read_data, run
from d4x.observations import Frame
from d4x.sim import Config


def encoder() -> Encoder:
    return Encoder(
        np.zeros(2), np.ones(2), np.array([[0, 1, 0], [0, 0, 1]], dtype=float), np.eye(2) * 0.5, 0.5
    )


def test_readout_preserves_intercept_and_shrinks_known_linear_slope() -> None:
    # X=[1,x], x=(-1,0,1), and three deltas k*(2+3*x), k=(1,2,3).
    gram = np.array([[1.0, 0], [0, 2 / 3]])
    rhs = np.array([[2.0, 4, 6], [2, 4, 6]])
    np.testing.assert_allclose(
        fit_readout(gram, rhs, 1.0), [[2.0, 4.0, 6.0], [1.2, 2.4, 3.6]], atol=1e-14
    )


def test_recurrent_state_has_real_history_boundedness_and_contraction() -> None:
    model = encoder()
    first = model.next(np.array([1.0, 0]), np.zeros(2))
    np.testing.assert_allclose(first, [0.3807970779778824, 0], atol=1e-15)
    remembered = model.next(np.zeros(2), first)
    assert remembered[0] > 0 and np.array_equal(model.next(np.zeros(2), np.zeros(2)), [0, 0])
    one = model.next(np.array([0.1, -0.2]), np.ones(2))
    zero = model.next(np.array([0.1, -0.2]), np.zeros(2))
    assert np.linalg.norm(one - zero) <= 0.75 * math.sqrt(2) + 1e-14
    assert np.all(np.abs(one) <= 1)
    with pytest.raises(ValueError):
        model.next(np.array([math.nan, 0]), first)


def test_fifo_quota_earliest_tie_freeze_and_episode_cursor() -> None:
    zero_model = Encoder(np.zeros(2), np.ones(2), np.zeros((1, 3)), np.zeros((1, 1)), 0.5)
    memory = Memory(zero_model, 2, 4096)
    for sequence, target in enumerate((0.1, 0.2, 0.3), start=1):
        memory.advance(np.zeros(2), "episode-a", sequence)
        memory.remember(np.full(3, target))
    assert len(memory.records) == 2 and memory.records[0][3] == 2
    np.testing.assert_array_equal(memory.recall(), [0.2, 0.2, 0.2])
    memory.freeze()
    with pytest.raises(RuntimeError, match="frozen"):
        memory.remember(np.zeros(3))
    for name, sequence in (("episode-a", 3), ("episode-a", 5), ("new", 7)):
        with pytest.raises(ValueError):
            memory.advance(np.zeros(2), name, sequence)
    assert memory.sequence == 3
    memory.advance(np.zeros(2), "new", 1)
    assert memory.sequence == 1 and len(memory.records) == 2


def test_checkpoint_preserves_nonzero_state_continuation_and_contextual_recall(
    tmp_path: Path,
) -> None:
    model = encoder()
    memory = Memory(model, 2, 8192)
    for sequence, values in enumerate(([1.0, 0], [0.25, 0.5]), start=1):
        memory.advance(np.asarray(values), "episode-a", sequence)
        memory.remember(np.full(3, sequence / 10))
    assert np.linalg.norm(memory.state) > 0
    path = tmp_path / "state.json"
    memory.save(path)
    restored = Memory.load(path, model.identity, 2, 8192)
    np.testing.assert_array_equal(restored.state, memory.state)
    np.testing.assert_array_equal(restored.recall(), memory.recall())
    following = np.array([0.7, -0.1])
    np.testing.assert_array_equal(
        memory.advance(following, "episode-a", 3), restored.advance(following, "episode-a", 3)
    )
    np.testing.assert_array_equal(restored.recall(), memory.recall())
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        memory.save(path)
    assert path.read_bytes() == original
    with pytest.raises(ValueError, match="different encoder"):
        Memory.load(
            path,
            Encoder(np.zeros(2), np.ones(2), np.zeros((2, 3)), np.eye(2) * 0.5, 0.5).identity,
            2,
            8192,
        )


@pytest.mark.parametrize("fault", ["checksum", "shape", "records", "cursor", "version"])
def test_corruption_and_recomputed_invalid_payloads_are_rejected(
    tmp_path: Path, fault: str
) -> None:
    memory = Memory(encoder(), 1, 8192)
    memory.advance(np.zeros(2), "episode-a", 1)
    memory.remember(np.zeros(3))
    path = tmp_path / "corrupt.json"
    memory.save(path)
    document = json.loads(path.read_text())
    if fault == "checksum":
        document["payload"]["state"][0] = 0.1
    elif fault == "shape":
        document["payload"]["state"] = [0]
    elif fault == "records":
        document["payload"]["records"] *= 2
    elif fault == "cursor":
        document["payload"]["sequence"] = None
    else:
        document["schema_version"] = 2
    if fault != "checksum":
        body = {key: document[key] for key in ("schema_version", "payload")}
        document["sha256"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        ).hexdigest()
    path.write_text(json.dumps(document))
    with pytest.raises(ValueError):
        Memory.load(path, memory.encoder.identity, 1, 8192)


def test_byte_and_record_quotas_fail_without_overwriting_evidence(tmp_path: Path) -> None:
    memory = Memory(encoder(), 2, 1)
    path = tmp_path / "small.json"
    with pytest.raises(ValueError, match="byte quota"):
        memory.save(path)
    assert not path.exists()
    memory = Memory(encoder(), 2, 8192)
    memory.save(path)
    with pytest.raises(ValueError, match="record quota"):
        Memory.load(path, memory.encoder.identity, 1, 8192)
    path.write_bytes(b"x" * 33)
    with pytest.raises(ValueError, match="byte quota"):
        Memory.load(path, memory.encoder.identity, 2, 32)


def test_real_transition_alignment_and_audit_firewall(tmp_path: Path) -> None:
    handle = io.StringIO()
    noise = Noise((0, 0, 0), (0, 0, 0), 0, 0, 9.80665)
    fit = BiasFit((0, 0, 0), (0, 0, 0), 2)
    for policy in ("random", "heuristic"):
        episode(Config(max_steps=3), noise, fit, 11, 21000, policy, handle)
    path = tmp_path / "sensor.jsonl"
    path.write_text(handle.getvalue())
    data = read_data(path, [21000], 11, 3, 2)
    rows = [json.loads(line) for line in handle.getvalue().splitlines()]
    assert data.inputs.shape == (4, 10) and data.sequences == [1, 2, 1, 2]
    np.testing.assert_array_equal(data.inputs[0, -2:], rows[1]["executed"])
    first = {channel.name: channel for channel in Frame.from_dict(rows[0]["packet"]).channels}
    second = {channel.name: channel for channel in Frame.from_dict(rows[1]["packet"]).channels}
    np.testing.assert_array_equal(data.current[0], np.asarray(first["ranges"].values) / 2)
    np.testing.assert_array_equal(data.targets[0], np.asarray(second["ranges"].values) / 2)
    for row in rows:
        row["audit"] = {"irrelevant_truth": 1e100}
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    without_audit = read_data(path, [21000], 11, 3, 2)
    np.testing.assert_array_equal(data.inputs, without_audit.inputs)
    np.testing.assert_array_equal(data.targets, without_audit.targets)
    rows[1]["packet"]["sequence"] = 1
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    with pytest.raises(ValueError, match="Broken"):
        read_data(path, [21000], 11, 3, 2)


def test_frozen_memory_study_replays_offline_and_saves_all_models_before_test(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = episode
    seen: set[Path] = set()

    def checked_episode(*args: Any, **kwargs: Any) -> Any:
        scene, handle = args[4], args[6]
        directory = Path(handle.name).parent
        if scene >= 23000 and directory not in seen:
            models = json.loads((directory / "models.json").read_text())
            assert len(models) == 5 and len(list(directory.glob("memory-*.json"))) == 5
            seen.add(directory)
        return original(*args, **kwargs)

    monkeypatch.setattr("d4x.memory_experiment.episode", checked_episode)
    config, imu = Path("experiments/memory.toml"), Path("experiments/imu.toml")
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(config, imu, first)
    run(config, imu, replay)
    assert {path.name for path in first.iterdir()} == {path.name for path in replay.iterdir()}
    for path in first.iterdir():
        assert filecmp.cmp(path, replay / path.name, shallow=False), path.name
    manifest = json.loads((first / "manifest.json").read_text())
    for name, digest in manifest["artifacts_sha256"].items():
        with (first / name).open("rb") as handle:
            assert hashlib.file_digest(handle, "sha256").hexdigest() == digest
    assert report["matched_transitions"] == {"train": 3980, "validation": 1990, "test": 7960}
    assert all(
        value["records"] == 256 and value["bytes"] <= 1048576 and value["exact_recovery"]
        for value in report["snapshots"].values()
    )
    assert len(seen) == 2 and not report["physical_safety_validated"]
    assert sum(1 for _ in (first / "predictions.jsonl").open()) == 39800
    with pytest.raises(FileExistsError):
        run(config, imu, first)


def test_split_overlap_is_rejected_before_collection(tmp_path: Path) -> None:
    source = Path("experiments/memory.toml").read_text()
    config = tmp_path / "overlap.toml"
    config.write_text(source.replace("23000,", "21000,"))
    with pytest.raises(ValueError, match="disjoint"):
        run(config, Path("experiments/imu.toml"), tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
