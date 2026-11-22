import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from d4x.dataset import build, strict_json, verify
from d4x.experiment import write_json


@pytest.fixture
def small_dataset(tmp_path: Path) -> Path:
    protocol = tmp_path / "protocol.toml"
    protocol.write_text(
        Path("experiments/dataset.toml").read_text().replace("max_steps = 400", "max_steps = 3"),
        encoding="utf-8",
    )
    output = tmp_path / "dataset"
    build(protocol, output)
    return output


def test_scene_split_dataset_reproduces_and_preserves_all_transition_provenance(
    tmp_path: Path,
) -> None:
    config = Path("experiments/dataset.toml")
    first, second = tmp_path / "first", tmp_path / "second"
    manifest = build(config, first)
    build(config, second)
    assert {p.relative_to(first): p.read_bytes() for p in first.rglob("*") if p.is_file()} == {
        p.relative_to(second): p.read_bytes() for p in second.rglob("*") if p.is_file()
    }
    assert manifest["counts"] == {
        name: {"episodes": 10, "transitions": 4000} for name in ("train", "validation", "test")
    }
    scene_sets = [set(manifest["scenes"][split].values()) for split in manifest["splits"]]
    assert len(set.union(*scene_sets)) == 15
    for split, seeds in manifest["splits"].items():
        rows = [json.loads(line) for line in (first / f"{split}.jsonl").read_text().splitlines()]
        assert {row["episode_id"] for row in rows} == {
            f"{policy}:{seed}" for seed in seeds for policy in ("random", "heuristic")
        }
        assert all("truth_before" not in row and "truth_after" not in row for row in rows)
        sample = rows[0]
        policy, seed = sample["episode_id"].split(":")
        raw = json.loads((first / split / f"{policy}-{seed}.jsonl").read_text().splitlines()[0])
        assert sample["observation"] == raw["observation"]
        assert sample["next_observation"] == raw["result"]["observation"]
        assert sample["action_proposed"] == raw["result"]["proposed"]
        assert sample["action_executed"] == raw["result"]["executed"]
    with pytest.raises(FileExistsError):
        build(config, first)


def test_scene_overlap_is_rejected_before_creating_dataset(tmp_path: Path) -> None:
    config = tmp_path / "overlap.toml"
    config.write_text(
        Path("experiments/dataset.toml")
        .read_text()
        .replace("validation = [2000", "validation = [1000"),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="disjoint"):
        build(config, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_corrupted_bytes_are_rejected(small_dataset: Path) -> None:
    with (small_dataset / "train.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("\n")
    with pytest.raises(ValueError, match="Checksum"):
        verify(small_dataset)


@pytest.mark.parametrize("failure", ["hidden_truth", "cross_scene", "broken_chain"])
def test_invalid_producer_records_are_rejected_even_with_matching_hash(
    small_dataset: Path, failure: str
) -> None:
    path = small_dataset / "train.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if failure == "hidden_truth":
        rows[0]["observation"]["truth_pose"] = [1, 2, 3]
    elif failure == "cross_scene":
        rows[0]["scene_id"] = rows[-1]["scene_id"]
    else:
        rows[1]["observation"]["time_s"] = 999.0
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    manifest_path = small_dataset / "dataset-manifest.json"
    manifest: dict[str, Any] = json.loads(manifest_path.read_text())
    manifest["files"]["train.jsonl"] = hashlib.sha256(path.read_bytes()).hexdigest()
    write_json(manifest_path, manifest)
    message = {
        "hidden_truth": "unexpected fields",
        "cross_scene": "provenance",
        "broken_chain": "chain",
    }[failure]
    with pytest.raises(ValueError, match=message):
        verify(small_dataset)


def test_artifact_paths_cannot_escape_dataset(small_dataset: Path) -> None:
    path = small_dataset / "dataset-manifest.json"
    manifest = json.loads(path.read_text())
    manifest["files"]["../outside"] = "not-a-digest"
    write_json(path, manifest)
    with pytest.raises(ValueError, match="escapes"):
        verify(small_dataset)


@pytest.mark.parametrize(
    "invalid", ['{"key": 1, "key": 2}', "NaN", "Infinity", "-Infinity", "1e309"]
)
def test_nonstandard_or_ambiguous_json_is_rejected(invalid: str) -> None:
    with pytest.raises(ValueError):
        strict_json(invalid)
