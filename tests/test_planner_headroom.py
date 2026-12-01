"""Contracts for the frozen planner diagnostic."""

import json
from pathlib import Path

from d4x.planner_headroom import run


def test_headroom_partition_and_pairing(tmp_path: Path) -> None:
    output = tmp_path / "run"
    report = run(output)
    scenes = json.loads((output / "scenes.json").read_text())
    assert len(scenes) == 20
    assert all(len(s["candidates"]) == 64 and len(s["choices"]) == 3 for s in scenes)
    assert report["chosen_success"] + report["recoverable_misses"] + report["no_safe_success"] == 60
    assert report["gap_negative"] == 0
