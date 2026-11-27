import hashlib
import json
from pathlib import Path

import pytest

from d4x.observation_disambiguation import run
from d4x.observations import Frame


def test_added_sample_separates_matched_compact_inputs_and_replays_offline(
    tmp_path: Path,
) -> None:
    first, replay = tmp_path / "first", tmp_path / "replay"
    report = run(first)
    run(replay)
    files = {path.name: path.read_bytes() for path in first.iterdir()}
    assert files == {path.name: path.read_bytes() for path in replay.iterdir()}
    manifest = json.loads(files["manifest.json"])
    for name, digest in manifest["artifacts_sha256"].items():
        assert hashlib.sha256(files[name]).hexdigest() == digest

    rows = json.loads(files["pairs.json"])
    assert [row["seed"] for row in rows] == list(range(28600, 28620))
    assert report["augmented_correct_worlds"] == 40
    assert report["baseline_correct_worlds"] == 20
    for row in rows:
        positive, negative = row["worlds"]
        assert (
            Frame.from_dict(positive["frame"]).channels[:-1]
            == Frame.from_dict(negative["frame"]).channels[:-1]
        )
        assert (
            Frame.from_dict(positive["frame"]).channels[-1].values
            == Frame.from_dict(negative["frame"]).channels[-1].values
        )
        distance = 0.90 + 0.003 * (row["seed"] - 28600)
        assert positive["added_range_m"] == pytest.approx(distance - 0.05)
        assert negative["added_range_m"] == 2.0
        assert positive["added_range_m"] < 1.5 <= negative["added_range_m"]
        for world in row["worlds"]:
            oracle = max(
                world["candidates"].values(), key=lambda candidate: candidate["central_range_m"]
            )
            assert world["oracle_action"] == oracle["action"]
            assert world["oracle_margin_m"] == pytest.approx(2.0 - distance + 0.05)
            assert world["augmented_correct"]
            assert all(
                candidate["safety"] == "accepted" for candidate in world["candidates"].values()
            )
        assert row["compact9_equal"] and row["distinct_oracle_actions"]
    assert report["gate_passed"]
    with pytest.raises(FileExistsError):
        run(first)
